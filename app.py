import math

import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats

# ---------------------------------------------------------------
# Configuración de la página
# ---------------------------------------------------------------
st.set_page_config(page_title="Calidad del aire en Colombia - PM2.5", layout="wide")

st.title("Calidad del aire en Colombia: partículas finas PM2.5 (2011–2025)")

# [3b] Explicación de qué es el PM2.5
st.write(
    "El **PM2.5** son partículas de contaminación tan pequeñas que no se ven a simple vista "
    "y que, al respirarlas, pueden llegar hasta los pulmones y afectar la salud. "
    "Se miden en **microgramos por metro cúbico de aire (µg/m³)**: entre más alto el número, "
    "más contaminado está el aire."
)
st.write(
    "Este tablero muestra cómo ha cambiado esta contaminación en los departamentos de Colombia, "
    "con datos del IDEAM. Use los filtros de la izquierda para explorar la información."
)

NORMA_COLOMBIA = 25  # µg/m³, norma anual (Resolución 2254 de 2017)
GUIA_OMS = 5         # µg/m³, guía anual de la OMS (2021)


# ---------------------------------------------------------------
# Carga y limpieza de datos
# ---------------------------------------------------------------
@st.cache_data
def cargar_datos():
    df = pd.read_csv("calidad_aire_colombia.csv", thousands=",")

    # Eliminar filas duplicadas
    df = df.drop_duplicates()

    # Unificar nombres de departamentos (mayúsculas y sin tildes)
    df["Nombre del Departamento"] = (
        df["Nombre del Departamento"].str.upper()
        .str.replace("Á", "A").str.replace("É", "E").str.replace("Í", "I")
        .str.replace("Ó", "O").str.replace("Ú", "U")
    )

    # Filtrar solo PM2.5 con tiempo de exposición de 24 horas
    pm25 = df[(df["Variable"] == "PM2.5") & (df["Tiempo de exposición (horas)"] == 24)].copy()

    # Asegurar tipos de datos correctos
    pm25["Año"] = pm25["Año"].astype(int)
    pm25["Promedio"] = pd.to_numeric(pm25["Promedio"], errors="coerce")
    pm25["Percentil 98"] = pd.to_numeric(pm25["Percentil 98"], errors="coerce")

    # Niveles de PM2.5 (categorías de la Tarea 3)
    pm25["Nivel PM2.5"] = pd.cut(
        pm25["Promedio"],
        bins=[0, 10, 15, 25, float("inf")],
        labels=["Bajo", "Moderado", "Alto", "Muy alto"],
    )
    return pm25


# [1b] Adaptado: la prueba t se guarda en caché porque su resultado no cambia con los filtros
@st.cache_data
def prueba_t(datos):
    antioquia = datos[datos["Nombre del Departamento"] == "ANTIOQUIA"]["Promedio"]
    bogota = datos[datos["Nombre del Departamento"] == "BOGOTA, D.C."]["Promedio"]
    t, p = stats.ttest_ind(antioquia, bogota)
    return antioquia.mean(), bogota.mean(), p


pm25 = cargar_datos()

# ---------------------------------------------------------------
# Sidebar - Filtros
# ---------------------------------------------------------------
with st.sidebar:
    st.header("Filtros")

    # [2a] Adaptado: casilla para usar todos los departamentos sin llenar el filtro de etiquetas
    departamentos = sorted(pm25["Nombre del Departamento"].unique())
    todos = st.checkbox("Todos los departamentos", value=True)
    if todos:
        seleccion = departamentos
    else:
        seleccion = st.multiselect(
            "Elija uno o varios departamentos:",
            options=departamentos,
            default=["ANTIOQUIA", "BOGOTA, D.C."],
        )

    anio_min, anio_max = int(pm25["Año"].min()), int(pm25["Año"].max())
    rango_anios = st.slider(
        "Rango de años:",
        min_value=anio_min,
        max_value=anio_max,
        value=(anio_min, anio_max),
    )

    # [2b] Adaptado: slider del nivel de PM2.5 con el rango real de los datos
    pm_min = math.floor(pm25["Promedio"].min())
    pm_max = math.ceil(pm25["Promedio"].max())
    rango_pm = st.slider(
        "PM2.5 promedio (µg/m³):",
        min_value=pm_min,
        max_value=pm_max,
        value=(pm_min, pm_max),
        help="Mueva el extremo izquierdo hacia la derecha para ver solo los registros más contaminados.",
    )

df_filtrado = pm25[
    (pm25["Nombre del Departamento"].isin(seleccion))
    & (pm25["Año"].between(rango_anios[0], rango_anios[1]))
    & (pm25["Promedio"].between(rango_pm[0], rango_pm[1]))
]

if df_filtrado.empty:
    st.warning("No hay datos para los filtros seleccionados. Elija al menos un departamento o amplíe los rangos.")
    st.stop()

# ---------------------------------------------------------------
# Sección 1: Exploración de datos
# ---------------------------------------------------------------
st.header("1. Exploración de datos")

# [3a] Explicación de los términos técnicos con el parámetro help
col1, col2, col3, col4 = st.columns(4)
col1.metric(
    "PM2.5 promedio (µg/m³)", f"{df_filtrado['Promedio'].mean():.1f}",
    help="Nivel medio de contaminación de los registros seleccionados.",
)
col2.metric(
    "Desviación estándar (µg/m³)", f"{df_filtrado['Promedio'].std():.1f}",
    help="Indica qué tan diferentes son los valores entre sí. Un número alto significa que hay lugares o años muy distintos.",
)
col3.metric(
    "Número de registros", len(df_filtrado),
    help="Cada registro es el promedio de un año en una estación de medición.",
)
col4.metric(
    "Registros sobre la norma (25 µg/m³)", f"{(df_filtrado['Promedio'] > NORMA_COLOMBIA).mean() * 100:.1f} %",
    help="Porcentaje de registros que superan el límite anual permitido en Colombia.",
)

columnas_tabla = ["Año", "Nombre del Departamento", "Nombre del Municipio", "Estación",
                  "Tipo de Estación", "Promedio", "Percentil 98", "Nivel PM2.5"]
st.caption("El Percentil 98 indica los días de mayor contaminación del año en cada estación.")
# [4a] width="stretch" en lugar de use_container_width
st.dataframe(df_filtrado[columnas_tabla].sort_values("Año"), width="stretch", hide_index=True)

# [4c] Botón para descargar los datos filtrados
st.download_button(
    "Descargar datos filtrados (CSV)",
    data=df_filtrado[columnas_tabla].to_csv(index=False).encode("utf-8"),
    file_name="pm25_filtrado.csv",
    mime="text/csv",
)

# ---------------------------------------------------------------
# Sección 2: Visualizaciones
# ---------------------------------------------------------------
st.header("2. Visualizaciones")

tab1, tab2, tab3 = st.tabs(["Evolución en el tiempo", "Comparación por departamento", "Distribución de los valores"])

with tab1:
    tendencia = df_filtrado.groupby("Año")["Promedio"].mean().reset_index()
    fig, ax = plt.subplots(figsize=(10, 4.5))
    ax.plot(tendencia["Año"], tendencia["Promedio"], marker="o", color="steelblue", label="PM2.5 promedio")
    ax.axhline(NORMA_COLOMBIA, color="red", linestyle="--", label="Norma colombiana (25 µg/m³)")
    ax.axhline(GUIA_OMS, color="green", linestyle=":", label="Guía OMS (5 µg/m³)")
    ax.set_title("¿Cómo ha cambiado la contaminación por PM2.5 con los años?")
    ax.set_xlabel("Año")
    ax.set_ylabel("PM2.5 promedio (µg/m³)")
    ax.legend()
    st.pyplot(fig)
    plt.close(fig)  # [1a] liberar memoria
    st.caption("La línea azul muestra el promedio de todas las estaciones seleccionadas en cada año.")

with tab2:
    # [2c] Mostrar cuántos registros tiene cada departamento
    resumen = (df_filtrado.groupby("Nombre del Departamento")["Promedio"]
               .agg(["mean", "count"]).sort_values("mean"))
    fig, ax = plt.subplots(figsize=(10, max(4, len(resumen) * 0.4)))
    ax.barh(resumen.index, resumen["mean"], color="steelblue")
    for i, (valor, n) in enumerate(zip(resumen["mean"], resumen["count"])):
        ax.text(valor + 0.3, i, f"{n} reg.", va="center", fontsize=8, color="dimgray")
    ax.axvline(NORMA_COLOMBIA, color="red", linestyle="--", label="Norma colombiana (25 µg/m³)")
    ax.set_title("PM2.5 promedio por departamento (con número de registros)")
    ax.set_xlabel("PM2.5 promedio (µg/m³)")
    ax.set_ylabel("Departamento")
    ax.legend()
    st.pyplot(fig)
    plt.close(fig)  # [1a] liberar memoria
    st.caption("Los departamentos con pocos registros (por ejemplo, menos de 10) deben interpretarse con cuidado.")

with tab3:
    fig, ax = plt.subplots(figsize=(10, 4.5))
    sns.histplot(df_filtrado["Promedio"], bins=30, color="steelblue", ax=ax)
    ax.axvline(NORMA_COLOMBIA, color="red", linestyle="--", label="Norma colombiana (25 µg/m³)")
    ax.set_title("¿Qué tan frecuentes son los distintos niveles de PM2.5?")
    ax.set_xlabel("PM2.5 promedio anual (µg/m³)")
    ax.set_ylabel("Número de registros")
    ax.legend()
    st.pyplot(fig)
    plt.close(fig)  # [1a] liberar memoria
    st.caption("Las barras a la izquierda de la línea roja son los registros que cumplen la norma colombiana.")

# ---------------------------------------------------------------
# Sección 3: Prueba estadística
# ---------------------------------------------------------------
st.header("3. ¿Antioquia y Bogotá tienen niveles diferentes de PM2.5?")

media_ant, media_bog, p = prueba_t(pm25)

c1, c2, c3 = st.columns(3)
c1.metric("Promedio Antioquia (µg/m³)", f"{media_ant:.2f}")
c2.metric("Promedio Bogotá (µg/m³)", f"{media_bog:.2f}")
c3.metric(
    "Valor p", f"{p:.3f}",
    help="Si es menor que 0,05, la diferencia entre los dos departamentos se considera real. "
         "Si es mayor, la diferencia puede deberse al azar.",
)

if p < 0.05:
    st.write("La diferencia entre Antioquia y Bogotá es lo suficientemente grande como para no deberse al azar.")
else:
    st.write(
        "Antioquia y Bogotá tienen niveles de PM2.5 muy parecidos. La pequeña diferencia entre los dos "
        "promedios puede deberse al azar, por lo que no se puede decir que uno esté más contaminado que el otro."
    )
st.caption("Esta comparación usa todos los años disponibles y no cambia con los filtros.")

# ---------------------------------------------------------------
# Sección 4: Hallazgos (narrativa para audiencia no técnica, escrita por la autora)
# ---------------------------------------------------------------
st.header("4. Hallazgos: lo que nos dicen los datos")

st.subheader("¿Qué analicé?")
st.write(
    "Analicé información del IDEAM sobre la calidad del aire en Colombia, específicamente sobre las "
    "partículas finas PM2.5. Los datos fueron tomados de datos.gov.co y corresponden a mediciones "
    "realizadas en estaciones de 21 departamentos, entre los años 2011 y 2025. Cada registro muestra el "
    "promedio de contaminación de un año en una estación. Al organizar la información, encontré 13.938 "
    "filas repetidas, que eliminé para poder trabajar con datos más limpios. Al final, utilicé 1.292 "
    "registros para realizar el análisis."
)

st.subheader("¿Qué encontré?")
st.write(
    "Encontré que el nivel promedio de contaminación fue de 16,2 µg/m³. Aunque este valor está por debajo "
    "de la norma colombiana de 25, está por encima de lo que recomienda la OMS, que es 5. También observé "
    "que solo el 9 % de los registros supera la norma colombiana, pero casi todos superan la recomendación "
    "de la OMS. Además, la contaminación ha bajado con los años. En Bogotá, por ejemplo, pasó de 31 en 2011 "
    "a 13,7 en 2025. Antioquia y Bogotá tienen niveles muy parecidos, y los lugares con mayor contaminación "
    "durante el año también suelen tener los días más contaminados."
)
st.info(
    "Los lugares donde el aire está más contaminado durante el año también suelen tener días con niveles "
    "más altos de contaminación. Esto no significa que una cosa cause la otra, pero sí muestra que ambas "
    "están relacionadas. Por eso, se recomienda prestar atención a los lugares con mayor contaminación "
    "promedio y hacer seguimiento a los días en que se presentan niveles más altos."
)

# Visualizaciones de los hallazgos (con todos los datos, sin filtros)
g1, g2 = st.columns(2)

with g1:
    nacional = pm25.groupby("Año")["Promedio"].mean()
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.plot(nacional.index, nacional.values, marker="o", color="steelblue", label="Contaminación promedio")
    ax.axhline(NORMA_COLOMBIA, color="red", linestyle="--", label="Límite en Colombia (25)")
    ax.axhline(GUIA_OMS, color="green", linestyle=":", label="Recomendación OMS (5)")
    ax.set_title("La contaminación ha bajado, pero sigue lejos\nde lo que recomienda la OMS")
    ax.set_xlabel("Año")
    ax.set_ylabel("Nivel de partículas finas (µg/m³)")
    ax.legend(fontsize=8)
    st.pyplot(fig)
    plt.close(fig)

with g2:
    grupos = pd.cut(
        pm25["Promedio"],
        bins=[0, GUIA_OMS, NORMA_COLOMBIA, float("inf")],
        labels=["Cumple la OMS\n(5 o menos)", "Cumple Colombia,\nno la OMS (5 a 25)", "Supera el límite\nde Colombia (más de 25)"],
    )
    porcentajes = grupos.value_counts(normalize=True).sort_index() * 100
    fig, ax = plt.subplots(figsize=(6, 4))
    barras = ax.bar(porcentajes.index, porcentajes.values, color=["#8BC34A", "#FF9800", "#F44336"])
    for b, v in zip(barras, porcentajes.values):
        ax.text(b.get_x() + b.get_width() / 2, v + 1, f"{v:.0f} %", ha="center")
    ax.set_title("La mayoría de los registros cumple el límite\nde Colombia, pero no el de la OMS")
    ax.set_ylabel("Porcentaje de registros (%)")
    ax.set_ylim(0, 100)
    ax.tick_params(axis="x", labelsize=8)
    st.pyplot(fig)
    plt.close(fig)

st.subheader("¿Qué significa?")
st.write(
    "Esto significa que, aunque muchos registros cumplen con la norma colombiana, el aire todavía puede "
    "representar un problema para la salud, porque está por encima de lo recomendado por la OMS. También "
    "entendí que la contaminación no es igual en todos los lugares y que algunos departamentos tienen muy "
    "pocos datos. Por eso, no se puede conocer completamente la situación de esas zonas. La disminución que "
    "se observa con los años es positiva, pero hay que tener en cuenta que el número de estaciones cambió y "
    "esto puede influir en los resultados."
)

st.subheader("¿Qué recomendaría?")
st.write(
    "Recomendaría hacer un seguimiento más constante a los lugares que presentan mayores niveles de "
    "contaminación y revisar qué está pasando allí. También sería importante instalar más estaciones de "
    "medición en departamentos como Chocó, Casanare y Arauca, donde hay pocos registros. Además, revisaría "
    "los valores que parecen extraños, como el máximo de 5.006, para comprobar si son errores o situaciones "
    "reales. Así se podría tener información más completa y tomar mejores decisiones para cuidar la calidad del aire."
)

# [3c] Resumen que cambia según los filtros
st.subheader("Resumen según los filtros seleccionados")
resumen_desc = resumen.sort_values("mean", ascending=False).head(3)
top3_texto = ", ".join(f"{d} ({n} reg.)" for d, n in zip(resumen_desc.index, resumen_desc["count"]))

if len(tendencia) >= 2:
    primero, ultimo = tendencia.iloc[0], tendencia.iloc[-1]
    if ultimo["Promedio"] < primero["Promedio"]:
        texto_tendencia = (f"Entre {int(primero['Año'])} y {int(ultimo['Año'])}, el PM2.5 promedio bajó de "
                           f"{primero['Promedio']:.1f} a {ultimo['Promedio']:.1f} µg/m³.")
    else:
        texto_tendencia = (f"Entre {int(primero['Año'])} y {int(ultimo['Año'])}, el PM2.5 promedio subió de "
                           f"{primero['Promedio']:.1f} a {ultimo['Promedio']:.1f} µg/m³.")
else:
    texto_tendencia = "Seleccione al menos dos años para ver cómo cambia la contaminación en el tiempo."

st.markdown(
    f"""
- Los departamentos con mayor PM2.5 promedio en la selección son: **{top3_texto}**.
- El **{(df_filtrado['Promedio'] > NORMA_COLOMBIA).mean() * 100:.1f} %** de los registros supera la norma colombiana de 25 µg/m³.
- El **{(df_filtrado['Promedio'] > GUIA_OMS).mean() * 100:.1f} %** de los registros supera la guía de la OMS de 5 µg/m³.
- {texto_tendencia}
"""
)

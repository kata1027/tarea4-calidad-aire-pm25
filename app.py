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
MIN_REGISTROS = 10   # departamentos con menos registros se consideran "pocos datos"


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


@st.cache_data
def prueba_t(datos):
    antioquia = datos[datos["Nombre del Departamento"] == "ANTIOQUIA"]["Promedio"]
    bogota = datos[datos["Nombre del Departamento"] == "BOGOTA, D.C."]["Promedio"]
    t, p = stats.ttest_ind(antioquia, bogota)
    return antioquia.mean(), bogota.mean(), p


def grafico_cumplimiento(datos, titulo):
    """Porcentaje de registros que cumplen la OMS, solo Colombia, o ninguna."""
    grupos = pd.cut(
        datos["Promedio"],
        bins=[0, GUIA_OMS, NORMA_COLOMBIA, float("inf")],
        labels=["Cumple la OMS\n(5 o menos)", "Cumple Colombia,\nno la OMS (5 a 25)",
                "Supera el límite\nde Colombia (más de 25)"],
    )
    porcentajes = grupos.value_counts(normalize=True).sort_index() * 100
    fig, ax = plt.subplots(figsize=(7, 4))
    barras = ax.bar(porcentajes.index, porcentajes.values, color=["#8BC34A", "#FF9800", "#F44336"])
    for b, v in zip(barras, porcentajes.values):
        ax.text(b.get_x() + b.get_width() / 2, v + 1.5, f"{v:.0f} %", ha="center")
    ax.set_title(titulo)
    ax.set_ylabel("Porcentaje de registros (%)")
    ax.set_ylim(0, 105)
    ax.tick_params(axis="x", labelsize=8)
    return fig, porcentajes


pm25 = cargar_datos()

# ---------------------------------------------------------------
# Sidebar - Filtros
# ---------------------------------------------------------------
with st.sidebar:
    st.header("Filtros")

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

# Advertencia: el filtro de PM2.5 cambia los porcentajes
filtro_pm_activo = (rango_pm[0], rango_pm[1]) != (pm_min, pm_max)
if filtro_pm_activo:
    st.warning(
        f"Está viendo solo los registros con PM2.5 entre {rango_pm[0]} y {rango_pm[1]} µg/m³. "
        "Por eso, los promedios y porcentajes de las secciones 1 y 2 no representan todos los datos. "
        "Por ejemplo, si elige solo valores mayores a 25, el 100 % superará la norma."
    )

# ---------------------------------------------------------------
# Sección 1: Exploración de datos
# ---------------------------------------------------------------
st.header("1. Exploración de datos")
st.caption("Esta sección cambia según los filtros de la izquierda.")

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
st.dataframe(df_filtrado[columnas_tabla].sort_values("Año"), width="stretch", hide_index=True)

st.download_button(
    "Descargar datos filtrados (CSV)",
    data=df_filtrado[columnas_tabla].to_csv(index=False).encode("utf-8"),
    file_name="pm25_filtrado.csv",
    mime="text/csv",
)

# ---------------------------------------------------------------
# Sección 2: Visualizaciones principales (según los filtros)
# ---------------------------------------------------------------
st.header("2. Visualizaciones")
st.caption("Estos gráficos cambian según los filtros de la izquierda.")

# --- Gráfico 1: evolución en el tiempo ---
st.subheader("¿Cómo ha cambiado la contaminación con los años?")
tendencia = df_filtrado.groupby("Año")["Promedio"].agg(["mean", "count"]).reset_index()

fig, ax = plt.subplots(figsize=(10, 4.5))
ax.plot(tendencia["Año"], tendencia["mean"], marker="o", color="steelblue", label="PM2.5 promedio")
ax.axhline(NORMA_COLOMBIA, color="red", linestyle="--", label="Norma colombiana (25 µg/m³)")
ax.axhline(GUIA_OMS, color="green", linestyle=":", label="Guía OMS (5 µg/m³)")
ax.set_xlabel("Año")
ax.set_ylabel("PM2.5 promedio (µg/m³)")
ax.legend()
st.pyplot(fig)
plt.close(fig)

if len(tendencia) >= 2:
    primero, ultimo = tendencia.iloc[0], tendencia.iloc[-1]
    cambio = "bajó" if ultimo["mean"] < primero["mean"] else "subió"
    st.markdown(
        f"**Conclusión:** entre {int(primero['Año'])} y {int(ultimo['Año'])}, el PM2.5 promedio {cambio} de "
        f"{primero['mean']:.1f} a {ultimo['mean']:.1f} µg/m³. Tenga en cuenta que en {int(primero['Año'])} hubo "
        f"{int(primero['count'])} registros y en {int(ultimo['Año'])} hubo {int(ultimo['count'])}, así que la "
        "cantidad de estaciones cambió y eso puede influir en la comparación."
    )
else:
    st.markdown("**Conclusión:** seleccione al menos dos años para ver cómo cambia la contaminación en el tiempo.")

# --- Gráfico 2: comparación por departamento ---
st.subheader("¿Qué departamentos tienen más contaminación?")
resumen = (df_filtrado.groupby("Nombre del Departamento")["Promedio"]
           .agg(["mean", "count"]).sort_values("mean"))
colores_barras = ["steelblue" if n >= MIN_REGISTROS else "lightgray" for n in resumen["count"]]

fig, ax = plt.subplots(figsize=(10, max(4, len(resumen) * 0.4)))
ax.barh(resumen.index, resumen["mean"], color=colores_barras)
for i, (valor, n) in enumerate(zip(resumen["mean"], resumen["count"])):
    ax.text(valor + 0.3, i, f"{n} reg.", va="center", fontsize=8, color="dimgray")
ax.axvline(NORMA_COLOMBIA, color="red", linestyle="--", label="Norma colombiana (25 µg/m³)")
ax.set_xlabel("PM2.5 promedio (µg/m³)")
ax.set_ylabel("Departamento")
ax.legend()
st.pyplot(fig)
plt.close(fig)

confiables = resumen[resumen["count"] >= MIN_REGISTROS].sort_values("mean", ascending=False)
pocos = resumen[resumen["count"] < MIN_REGISTROS]

texto_conclusion = "**Conclusión:** "
if not confiables.empty:
    top = confiables.head(3)
    texto_conclusion += ("entre los departamentos con suficientes datos (10 registros o más), los de mayor "
                         "PM2.5 promedio son: " +
                         ", ".join(f"{d} ({m:.1f} µg/m³)" for d, m in zip(top.index, top["mean"])) + ". ")
if not pocos.empty:
    texto_conclusion += ("Las barras grises son **casos con pocos datos** (" +
                         ", ".join(f"{d}: {n} reg." for d, n in zip(pocos.index, pocos["count"])) +
                         "); sus valores no permiten sacar conclusiones firmes.")
st.markdown(texto_conclusion)

# --- Gráfico de detalle: distribución (Tarea 3) ---
with st.expander("Ver detalle: ¿qué tan frecuentes son los distintos niveles de PM2.5?"):
    fig, ax = plt.subplots(figsize=(10, 4.5))
    sns.histplot(df_filtrado["Promedio"], bins=30, color="steelblue", ax=ax)
    ax.axvline(NORMA_COLOMBIA, color="red", linestyle="--", label="Norma colombiana (25 µg/m³)")
    ax.set_xlabel("PM2.5 promedio anual (µg/m³)")
    ax.set_ylabel("Número de registros")
    ax.legend()
    st.pyplot(fig)
    plt.close(fig)
    st.caption("Las barras a la izquierda de la línea roja son los registros que cumplen la norma colombiana.")

# ---------------------------------------------------------------
# Sección 3: Prueba estadística
# ---------------------------------------------------------------
st.header("3. ¿Antioquia y Bogotá tienen niveles diferentes de PM2.5?")
st.caption("Esta comparación usa todos los años disponibles y no cambia con los filtros.")

media_ant, media_bog, p = prueba_t(pm25)

c1, c2 = st.columns(2)
c1.metric("Promedio Antioquia (µg/m³)", f"{media_ant:.2f}")
c2.metric("Promedio Bogotá (µg/m³)", f"{media_bog:.2f}")

if p < 0.05:
    st.write("Hay evidencia de que los niveles de PM2.5 de Antioquia y Bogotá son diferentes.")
else:
    st.write(
        "**No hay evidencia suficiente de una diferencia** entre los niveles de PM2.5 de Antioquia y Bogotá. "
        "La pequeña diferencia entre los dos promedios podría deberse a variaciones normales de los datos. "
        "Esto no demuestra que los dos departamentos tengan exactamente el mismo nivel de contaminación."
    )

with st.expander("Ver detalle técnico de la prueba"):
    st.write(
        f"Se usó una prueba t de Student para muestras independientes. El valor p fue de **{p:.3f}**. "
        "En palabras sencillas, el valor p indica qué tan fácil sería encontrar una diferencia como esta "
        "solo por casualidad. Como es mayor que 0,05, la diferencia observada se puede explicar por casualidad."
    )

# ---------------------------------------------------------------
# Sección 4: Hallazgos (narrativa para audiencia no técnica, escrita por la autora)
# ---------------------------------------------------------------
st.header("4. Hallazgos: lo que nos dicen los datos")
st.info("Esta sección y sus dos gráficos usan **todos los datos** (2011–2025, 21 departamentos) y no cambian con los filtros.")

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
    "de la OMS. Además, la contaminación ha bajado con los años. En Bogotá, por ejemplo, pasó de 20,4 µg/m³ "
    "en 2014 (con 10 registros) a 13,7 µg/m³ en 2025 (con 21 registros), aunque hay que tener en cuenta que "
    "la cantidad de registros también cambió, lo que puede influir en la comparación entre los dos años. "
    "No hay evidencia suficiente para decir que Antioquia y Bogotá tengan niveles diferentes, y los lugares "
    "con mayor contaminación durante el año también suelen tener los días más contaminados."
)
st.info(
    "Los lugares donde el aire está más contaminado durante el año también suelen tener días con niveles "
    "más altos de contaminación. Esto no significa que una cosa cause la otra, pero sí muestra que ambas "
    "están relacionadas. Por eso, se recomienda prestar atención a los lugares con mayor contaminación "
    "promedio y hacer seguimiento a los días en que se presentan niveles más altos."
)

g1, g2 = st.columns(2)

with g1:
    fig, porcentajes_todos = grafico_cumplimiento(
        pm25, "¿Cuántos registros cumplen el límite\nde Colombia y la recomendación de la OMS?"
    )
    st.pyplot(fig)
    plt.close(fig)
    st.markdown(
        f"**Conclusión:** el {porcentajes_todos.iloc[1] + porcentajes_todos.iloc[0]:.0f} % de los registros cumple "
        f"el límite de Colombia, pero solo el {porcentajes_todos.iloc[0]:.0f} % cumple la recomendación de la OMS."
    )

with g2:
    registros_anio = pm25.groupby("Año").size()
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.bar(registros_anio.index, registros_anio.values, color="slategray")
    ax.set_title("¿Cuántas mediciones hubo cada año?")
    ax.set_xlabel("Año")
    ax.set_ylabel("Número de registros")
    st.pyplot(fig)
    plt.close(fig)
    st.markdown(
        f"**Conclusión:** la cantidad de mediciones pasó de {registros_anio.iloc[0]} en "
        f"{registros_anio.index[0]} a {registros_anio.iloc[-1]} en {registros_anio.index[-1]}. "
        "Por eso, las comparaciones entre años deben hacerse con cuidado."
    )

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
    "medición en departamentos como Chocó, Casanare y Arauca, donde hay pocos registros. Además, el valor de "
    "5.006 µg/m³ corresponde a un registro de la estación de Pereira (Risaralda), en 2021, y representa el día "
    "de mayor contaminación registrado por esa estación (17 de mayo). Sin embargo, es un valor demasiado alto "
    "en comparación con los días más contaminados de las demás estaciones, que generalmente se encuentran "
    "entre 27 y 50 µg/m³. Por eso, se considera un dato atípico que puede afectar la interpretación de los "
    "resultados, y recomendaría revisarlo con el IDEAM para comprobar si es un error. Así se podría tener "
    "información más completa y tomar mejores decisiones para cuidar la calidad del aire."
)

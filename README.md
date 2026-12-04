# Calidad del aire en Colombia: partículas finas PM2.5 (2011–2025)

**Dashboard interactivo publicado:** https://calidad-aire-pm25-kata.streamlit.app

## Descripción del proyecto

Este proyecto presenta, en un dashboard interactivo hecho con Streamlit, el análisis exploratorio de datos (EDA) que realicé en la Tarea 3 sobre la calidad del aire en Colombia, especialmente sobre el material particulado fino PM2.5. Estas partículas son muy pequeñas, se encuentran suspendidas en el aire y pueden ingresar profundamente en los pulmones. Se generan principalmente por el tráfico vehicular, las emisiones industriales, la quema de combustibles y los incendios forestales, y su presencia puede afectar la salud de las personas.

Los datos provienen del dataset **"Calidad del Aire en Colombia (Promedio Anual)"** del Instituto de Hidrología, Meteorología y Estudios Ambientales (IDEAM), publicado en el portal de datos abiertos del Gobierno de Colombia (datos.gov.co). Para el análisis se eliminaron las filas duplicadas y se filtraron los registros de PM2.5 con tiempo de exposición de 24 horas, lo que dejó 1.292 registros de 21 departamentos entre 2011 y 2025.

Elegí este dataset porque permite conocer cómo se ha comportado la contaminación del aire en Colombia a través de los años y comparar los niveles de PM2.5 entre diferentes departamentos. El dashboard está pensado para personas no técnicas, como directivos o autoridades ambientales, por lo que presenta los resultados con filtros, gráficos y explicaciones en lenguaje sencillo.

## Captura del dashboard

![Captura del dashboard](captura_dashboard.png)

## Hallazgos principales

- El nivel promedio de PM2.5 fue de 16,2 µg/m³: está por debajo de la norma colombiana (25 µg/m³), pero por encima de lo recomendado por la OMS (5 µg/m³).
- Solo el 9 % de los registros supera la norma colombiana, pero casi todos superan la recomendación de la OMS.
- La contaminación ha bajado con los años; en Bogotá, por ejemplo, pasó de 20,4 µg/m³ en 2014 (10 registros) a 13,7 µg/m³ en 2025 (21 registros). Sin embargo, la cantidad de registros cambió y esto puede influir en la comparación.
- No hay evidencia suficiente para decir que Antioquia y Bogotá tengan niveles diferentes, y los lugares con mayor contaminación durante el año también suelen tener los días más contaminados.
- Algunos departamentos, como Chocó, Casanare y Arauca, tienen muy pocos registros (1, 2 y 9), por lo que se presentan como casos con pocos datos y no como los más contaminados.

## Estructura del repositorio

| Archivo | Descripción |
|---|---|
| `app.py` | Código principal del dashboard |
| `calidad_aire_colombia.csv` | Dataset del IDEAM |
| `requirements.txt` | Librerías necesarias para ejecutar la app |
| `README.md` | Este documento |

## Instalación y ejecución local

1. Instalar Python 3.10 o superior.
2. Clonar o descargar este repositorio:
   ```bash
   git clone https://github.com/kata1027/tarea4-calidad-aire-pm25.git
   cd tarea4-calidad-aire-pm25
   ```
3. Instalar las librerías necesarias:
   ```bash
   pip install -r requirements.txt
   ```
4. Ejecutar el dashboard:
   ```bash
   streamlit run app.py
   ```
5. Abrir en el navegador la dirección http://localhost:8501

## Autora

- **Estudiante:** Diana Catalina Rubiano Niño
- **Curso:** Programación para el análisis de datos (203008069) – Grupo 203008069_22
- **Universidad:** Universidad Nacional Abierta y a Distancia – UNAD
- **Fecha:** Diciembre de 2026

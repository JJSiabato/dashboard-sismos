# 🌎 Sismos significativos en el mundo, 1965–2016

Dashboard interactivo en Streamlit que comunica los resultados del análisis exploratorio de datos (EDA) del registro de sismos del Servicio Geológico de Estados Unidos (USGS).

**Dashboard publicado:** https://dashboard-sismos-unad.streamlit.app/

## Descripción del proyecto

Este proyecto presenta, de forma interactiva y en lenguaje sencillo, el análisis de los sismos de magnitud 5.5 o mayor registrados en todo el mundo entre 1965 y 2016. El objetivo es que una persona sin formación en estadística pueda explorar dónde ocurren los sismos fuertes, a qué profundidad, qué tan fuertes son y cómo ha cambiado el registro con los años.

Se usó el dataset **Significant Earthquakes, 1965–2016** del USGS, publicado en Kaggle (23 412 registros). Lo elegí porque es una fuente oficial, tiene ubicación y fecha de cada evento, y el tema es importante para Colombia, que está en una zona de alta actividad sísmica.

El dashboard es la extensión comunicativa del EDA hecho en la Tarea 3 del curso: usa los mismos datos, gráficos y conclusiones, pero dirigidos a un tomador de decisiones y no a un público técnico.

## Captura del dashboard

![Dashboard funcionando](captura_dashboard.jpg)

## Contenido del dashboard

- **Filtros** (barra lateral): tipo de evento, clase de profundidad, rango de magnitud y rango de años.
- **Exploración de datos:** cifras clave (número de sismos, magnitud promedio, desviación estándar y profundidad típica) y tabla filtrable.
- **Visualizaciones:** proporción por profundidad, magnitud por profundidad (violín), evolución anual, mapa de ubicación y boxplot de profundidad.
- **Validación estadística:** prueba t que compara la magnitud de sismos naturales y explosiones nucleares, explicada en lenguaje claro.
- **Hallazgos:** narrativa para audiencia no técnica (qué analicé, qué encontré, qué significa y qué se recomienda).

## Hallazgos principales

1. 8 de cada 10 sismos fuertes son poco profundos (menos de 70 km), que son los que más daño pueden causar.
2. Los sismos se concentran en los bordes de las placas tectónicas, sobre todo alrededor del océano Pacífico.
3. Cada año ocurren en promedio unos 14 sismos de magnitud 7 o más, sin una tendencia de aumento.
4. El número de sismos registrados creció con el tiempo por la mejora de los equipos de detección, no porque haya más actividad.
5. La magnitud no permite distinguir una explosión nuclear de un sismo natural; lo que las diferencia es la profundidad.

## Ejecución local

1. Clonar el repositorio:
   ```bash
   git clone https://github.com/JJSiabato/dashboard-sismos.git
   cd dashboard-sismos
   ```
2. (Opcional) Crear y activar un entorno virtual:
   ```bash
   python -m venv venv
   venv\Scripts\activate        # Windows
   source venv/bin/activate     # macOS / Linux
   ```
3. Instalar las dependencias:
   ```bash
   pip install -r requirements.txt
   ```
4. Ejecutar la aplicación:
   ```bash
   streamlit run app.py
   ```
5. Abrir en el navegador: http://localhost:8501

## Estructura del repositorio

| Archivo | Descripción |
|---|---|
| `app.py` | Código principal del dashboard |
| `database.csv` | Dataset de sismos del USGS (2.4 MB) |
| `requirements.txt` | Librerías necesarias |
| `captura_dashboard.jpg` | Captura de pantalla del dashboard |

## Fuente de datos

U.S. Geological Survey. (2017). *Significant earthquakes, 1965–2016* [Conjunto de datos]. Kaggle. https://www.kaggle.com/datasets/usgs/earthquake-database

## Autor

- **Estudiante:** John Jherzon Siabato Riaño
- **Curso:** Programación para el análisis de datos (203008069)
- **Universidad:** Universidad Nacional Abierta y a Distancia – UNAD
- **Fecha:** diciembre de 2026

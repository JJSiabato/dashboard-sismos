"""
Dashboard: Sismos significativos en el mundo 1965-2016 (USGS)
Tarea 4 - Programación para el análisis de datos (UNAD)
Autor: John Jherzon Siabato Riaño
"""
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import streamlit as st
from scipy import stats

st.set_page_config(page_title="Sismos significativos 1965-2016", layout="wide")
sns.set_theme(style="whitegrid")

CLASES = ["Superficial", "Intermedio", "Profundo"]
COLORES = ["#f4a261", "#2a9d8f", "#264653"]
TIPOS_ES = {"Earthquake": "Sismo natural", "Nuclear Explosion": "Explosión nuclear",
            "Explosion": "Explosión", "Rock Burst": "Estallido de roca"}


# ----------------------------------------------------------------------
# Carga y preparación de datos
# ----------------------------------------------------------------------
@st.cache_data
def cargar_datos():
    df = pd.read_csv(Path(__file__).parent / "database.csv")
    df["Date"] = pd.to_datetime(df["Date"], format="mixed", utc=True, errors="coerce")
    df["Año"] = df["Date"].dt.year
    df["Tipo de evento"] = df["Type"].map(TIPOS_ES)
    df["Clase de profundidad"] = pd.cut(df["Depth"], bins=[-np.inf, 70, 300, np.inf], labels=CLASES)
    return df


@st.cache_data
def resumen_anual(df):
    # Totales por año del dataset completo (no dependen de los filtros)
    return df.groupby("Año").agg(total=("Magnitude", "size"),
                                 grandes=("Magnitude", lambda s: (s >= 7).sum()))


df = cargar_datos()

# ----------------------------------------------------------------------
# Sidebar: filtros
# ----------------------------------------------------------------------
with st.sidebar:
    st.header("Filtros")
    st.caption("Todos los gráficos y cifras se actualizan con estos filtros.")

    tipos = st.multiselect("Tipo de evento", options=list(TIPOS_ES.values()),
                           default=list(TIPOS_ES.values()))
    clases = st.multiselect("Profundidad del sismo", options=CLASES, default=CLASES,
                            help="Superficial: 0-70 km · Intermedio: 70-300 km · Profundo: 300-700 km")
    mag_min, mag_max = st.slider("Rango de magnitud", min_value=5.5, max_value=9.1,
                                 value=(5.5, 9.1), step=0.1)
    anio_min, anio_max = st.slider("Rango de años", min_value=1965, max_value=2016,
                                   value=(1965, 2016))

filtro = (df["Tipo de evento"].isin(tipos)
          & df["Clase de profundidad"].isin(clases)
          & df["Magnitude"].between(mag_min, mag_max)
          & df["Año"].between(anio_min, anio_max))
dff = df[filtro]
st.sidebar.info(f"Mostrando **{len(dff):,}** de {len(df):,} sismos".replace(",", "."))

# ----------------------------------------------------------------------
# Encabezado
# ----------------------------------------------------------------------
st.title("Sismos significativos en el mundo, 1965-2016")
st.markdown(
    "Registro del **Servicio Geológico de Estados Unidos (USGS)** con todos los sismos de "
    "**magnitud 5.5 o mayor** ocurridos entre 1965 y 2016. Use los filtros de la izquierda "
    "para explorar los datos."
)

if dff.empty:
    st.warning("No hay registros con los filtros seleccionados. Amplíe los filtros para ver resultados.")
    st.stop()

tab_exp, tab_vis, tab_est, tab_hal = st.tabs(
    ["Exploración de datos", "Visualizaciones", "Validación estadística", "Hallazgos"])

# ----------------------------------------------------------------------
# Sección 1: Exploración de datos
# ----------------------------------------------------------------------
with tab_exp:
    st.subheader("Cifras clave según los filtros")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Número de sismos", f"{len(dff):,}".replace(",", "."))
    c2.metric("Magnitud promedio", f"{dff['Magnitude'].mean():.2f}")
    c3.metric("Desviación estándar de la magnitud", f"{dff['Magnitude'].std():.2f}",
              help="Indica qué tanto se alejan las magnitudes del promedio: entre más pequeña, "
                   "más parecidos son los sismos entre sí.")
    c4.metric("Profundidad típica (mediana)", f"{dff['Depth'].median():.0f} km",
              help="La mitad de los sismos ocurre a menos de esta profundidad.")

    st.subheader("Tabla de datos filtrados")
    columnas = ["Date", "Latitude", "Longitude", "Depth", "Magnitude", "Magnitude Type",
                "Tipo de evento", "Clase de profundidad"]
    tabla = dff[columnas].assign(Date=dff["Date"].dt.date).rename(
        columns={"Date": "Fecha", "Latitude": "Latitud", "Longitude": "Longitud",
                 "Depth": "Profundidad (km)", "Magnitude": "Magnitud",
                 "Magnitude Type": "Tipo de magnitud"})
    st.dataframe(tabla, use_container_width=True, hide_index=True, height=350)
    st.download_button("⬇️ Descargar datos filtrados (CSV)", tabla.to_csv(index=False).encode("utf-8"),
                       file_name="sismos_filtrados.csv", mime="text/csv")

# ----------------------------------------------------------------------
# Sección 2: Visualizaciones (gráficos de la Tarea 3, Parte 3)
# ----------------------------------------------------------------------
with tab_vis:
    col_a, col_b = st.columns(2)

    with col_a:
        st.subheader("¿A qué profundidad ocurren los sismos?")
        conteo = dff["Clase de profundidad"].value_counts().reindex(CLASES).fillna(0)
        conteo = conteo[conteo > 0]
        fig, ax = plt.subplots(figsize=(6, 5))
        ax.pie(conteo, labels=conteo.index, autopct="%1.1f%%", startangle=90,
               colors=[COLORES[CLASES.index(c)] for c in conteo.index])
        ax.set_title("Proporción de sismos por clase de profundidad")
        st.pyplot(fig)
        plt.close(fig)

    with col_b:
        st.subheader("¿Qué tan fuertes son según su profundidad?")
        fig, ax = plt.subplots(figsize=(6, 5))
        orden = [c for c in CLASES if c in dff["Clase de profundidad"].unique()]
        sns.violinplot(data=dff, x="Clase de profundidad", y="Magnitude", order=orden,
                       hue="Clase de profundidad", hue_order=CLASES, palette=COLORES,
                       inner="quartile", cut=0, legend=False, ax=ax)
        ax.set_title("Magnitud según la clase de profundidad")
        ax.set_xlabel("Clase de profundidad")
        ax.set_ylabel("Magnitud")
        st.pyplot(fig)
        plt.close(fig)

    st.subheader("¿Cómo ha cambiado el registro con los años?")
    anual = dff.groupby("Año").agg(eventos=("Magnitude", "size"), magnitud=("Magnitude", "mean"))
    fig, ax1 = plt.subplots(figsize=(12, 4))
    ax1.bar(anual.index, anual["eventos"], color="lightsteelblue", label="Número de sismos")
    ax1.set_xlabel("Año")
    ax1.set_ylabel("Número de sismos")
    ax2 = ax1.twinx()
    ax2.plot(anual.index, anual["magnitud"], color="firebrick", marker="o", markersize=3,
             label="Magnitud promedio")
    ax2.set_ylabel("Magnitud promedio")
    ax2.grid(False)
    fig.legend(loc="upper left", bbox_to_anchor=(0.07, 0.95))
    ax1.set_title("Sismos registrados por año y su magnitud promedio")
    st.pyplot(fig)
    plt.close(fig)

    st.subheader("¿Dónde ocurren?")
    fig, ax = plt.subplots(figsize=(12, 6))
    sns.scatterplot(data=dff.sort_values("Magnitude"), x="Longitude", y="Latitude",
                    hue="Clase de profundidad", hue_order=CLASES, palette=COLORES,
                    size="Magnitude", sizes=(4, 200), alpha=0.6, edgecolor=None, ax=ax)
    ax.set_xlim(-180, 180)
    ax.set_ylim(-90, 90)
    ax.set_title("Ubicación de los sismos: color = profundidad, tamaño = magnitud")
    ax.set_xlabel("Longitud (°)")
    ax.set_ylabel("Latitud (°)")
    ax.legend(bbox_to_anchor=(1.01, 1), loc="upper left", title="Profundidad / Magnitud")
    st.pyplot(fig)
    plt.close(fig)

    st.subheader("Distribución de la profundidad y valores extremos")
    fig, ax = plt.subplots(figsize=(12, 3))
    sns.boxplot(x=dff["Depth"], color="sandybrown", ax=ax)
    ax.set_title("Profundidad de los sismos (los puntos son valores poco comunes, no errores)")
    ax.set_xlabel("Profundidad (km)")
    st.pyplot(fig)
    plt.close(fig)

# ----------------------------------------------------------------------
# Sección 3: Validación estadística (prueba t de la Tarea 3, Parte 1)
# ----------------------------------------------------------------------
with tab_est:
    st.subheader("¿Una explosión nuclear se puede distinguir de un sismo por su magnitud?")
    st.markdown(
        "En la Tarea 3 comparé la magnitud promedio de los **sismos naturales** (5.88) con la de las "
        "**explosiones nucleares** de prueba (5.85) usando una prueba estadística (prueba t). "
        "La pregunta era: ¿esa pequeña diferencia es real o es casualidad?"
    )

    sismos = dff.loc[dff["Type"] == "Earthquake", "Magnitude"]
    nucleares = dff.loc[dff["Type"] == "Nuclear Explosion", "Magnitude"]

    if len(sismos) >= 2 and len(nucleares) >= 2:
        t, p = stats.ttest_ind(sismos, nucleares, equal_var=False)
        e1, e2, e3 = st.columns(3)
        e1.metric("Magnitud promedio - sismos", f"{sismos.mean():.2f}", f"{len(sismos):,} eventos".replace(",", "."), delta_color="off")
        e2.metric("Magnitud promedio - explosiones nucleares", f"{nucleares.mean():.2f}", f"{len(nucleares)} eventos", delta_color="off")
        e3.metric("Probabilidad de que sea casualidad (p)", f"{p:.3f}")

        if p >= 0.05:
            st.success(
                f"**Resultado: no hay una diferencia real.** Con los filtros actuales, la probabilidad de que "
                f"la diferencia sea casualidad es de {p:.0%}, mayor que el 5 % que se usa como límite. "
                "En la práctica, **la magnitud por sí sola no sirve para saber si un evento fue una "
                "explosión nuclear o un sismo**."
            )
        else:
            st.info(
                f"**Con estos filtros sí aparece una diferencia** (probabilidad de casualidad de {p:.1%}, "
                "menor al 5 %). Ojo: con el dataset completo la diferencia no es significativa, así que "
                "este resultado depende de los filtros elegidos."
            )

        fig, ax = plt.subplots(figsize=(10, 3.5))
        datos_box = dff[dff["Type"].isin(["Earthquake", "Nuclear Explosion"])]
        sns.boxplot(data=datos_box, x="Magnitude", y="Tipo de evento", color="lightgray", ax=ax)
        ax.set_title("Magnitud de sismos naturales y explosiones nucleares")
        ax.set_xlabel("Magnitud")
        ax.set_ylabel("")
        st.pyplot(fig)
        plt.close(fig)
    else:
        st.warning("Para hacer la comparación, los filtros deben incluir sismos naturales y explosiones "
                   "nucleares (las explosiones nucleares ocurrieron entre 1966 y 1996, todas superficiales).")

    st.markdown(
        "**¿Qué las diferencia entonces?** La profundidad: las explosiones nucleares ocurren prácticamente "
        "en la superficie (0.3 km en promedio), mientras que los sismos ocurren en promedio a 71 km."
    )
    with st.expander("Detalle técnico de la prueba"):
        st.markdown(
            "- Prueba t de Welch para muestras independientes (`scipy.stats.ttest_ind`, `equal_var=False`).\n"
            "- H0: las magnitudes medias son iguales. H1: son diferentes. Nivel de significancia α = 0.05.\n"
            "- Dataset completo: t = 1.568, p = 0.119 → no se rechaza H0."
        )

# ----------------------------------------------------------------------
# Sección 4: Hallazgos (narrativa para audiencia no técnica)
# ----------------------------------------------------------------------
with tab_hal:
    st.caption("Esta sección resume el análisis del registro completo, por eso no cambia con los filtros.")
    st.subheader("¿Qué analicé?")
    st.markdown(
        "Revisé el registro de más de **23 mil sismos fuertes** (magnitud 5.5 o mayor) ocurridos en todo "
        "el mundo entre 1965 y 2016. Para cada uno se conoce la fecha, el lugar, la profundidad a la que "
        "se originó y su magnitud. Me interesaba saber dónde y a qué profundidad ocurren, qué tan "
        "fuertes son y si el registro permite comparar distintas épocas."
    )

    st.subheader("¿Qué encontré?")
    st.markdown(
        "1. **La mayoría de los sismos fuertes son poco profundos.** 8 de cada 10 se originan a menos de "
        "70 km bajo la superficie, y estos son los que más se sienten y más daño pueden causar.\n"
        "2. **Ocurren casi siempre en los mismos lugares:** en los bordes de las placas tectónicas, "
        "sobre todo alrededor del océano Pacífico. Colombia está en una de estas zonas.\n"
        "3. **Los terremotos muy grandes son pocos pero constantes:** cada año hay en promedio unos "
        "14 sismos de magnitud 7 o más, y esa cifra no ha cambiado en 50 años.\n"
        "4. **Hoy se registran más sismos que antes**, pero no porque la Tierra tiemble más: los equipos "
        "de medición mejoraron y ahora detectan sismos moderados que antes pasaban desapercibidos."
    )

    g1, g2 = st.columns(2)
    with g1:
        fig, ax = plt.subplots(figsize=(6, 4))
        conteo = df["Clase de profundidad"].value_counts().reindex(CLASES)
        ax.bar(["Poco profundos\n(0-70 km)", "Intermedios\n(70-300 km)", "Muy profundos\n(300-700 km)"],
               conteo / len(df) * 100, color=COLORES)
        ax.set_title("8 de cada 10 sismos fuertes son poco profundos")
        ax.set_ylabel("Porcentaje de sismos (%)")
        for i, v in enumerate(conteo / len(df) * 100):
            ax.text(i, v + 1, f"{v:.0f} %", ha="center")
        st.pyplot(fig)
        plt.close(fig)
    with g2:
        anual_total = resumen_anual(df)
        fig, ax = plt.subplots(figsize=(6, 4))
        ax.plot(anual_total.index, anual_total["total"], label="Todos los sismos registrados")
        ax.plot(anual_total.index, anual_total["grandes"], label="Terremotos de magnitud 7 o más")
        ax.set_title("Se registran más sismos, pero los grandes no aumentan")
        ax.set_xlabel("Año")
        ax.set_ylabel("Sismos por año")
        ax.legend()
        st.pyplot(fig)
        plt.close(fig)

    st.subheader("¿Qué significa?")
    st.markdown(
        "- El peligro principal está en los sismos poco profundos cerca de zonas pobladas.\n"
        "- Las zonas de riesgo son predecibles: los sismos fuertes se repiten en las mismas regiones.\n"
        "- Comparar épocas con este registro puede engañar: más sismos registrados no significa más "
        "actividad sísmica.\n"
        "- Que dos datos aumenten juntos no quiere decir que uno cause el otro. Por ejemplo, los sismos "
        "registrados por más estaciones para calcular su profundidad también tienden a tener más "
        "estaciones para calcular su magnitud, pero eso pasa porque ambos datos dependen de qué tan "
        "grande fue el sismo y de cuántos equipos había cerca, no porque uno provoque el otro."
    )

    st.subheader("¿Qué se recomendaría?")
    st.markdown(
        "1. Priorizar la prevención (construcción sismorresistente, planes de emergencia) en las ciudades "
        "ubicadas en bordes de placas, como la región Andina y Pacífica de Colombia.\n"
        "2. Al estudiar tendencias, usar los datos más recientes o solo los sismos grandes, que siempre "
        "se han registrado bien.\n"
        "3. Mantener y ampliar las redes de estaciones sismológicas, porque de ellas depende la calidad "
        "de la información.\n"
        "4. Complementar este análisis con datos locales del Servicio Geológico Colombiano."
    )

st.divider()
st.caption("Fuente: U.S. Geological Survey - Significant Earthquakes 1965-2016 (Kaggle). "
           "Elaborado por John Jherzon Siabato Riaño · Programación para el análisis de datos · UNAD · 2026.")

# T4-A — Respuesta textual de la IA al prompt vago

Herramienta: Claude (Anthropic), en una conversación nueva, sin historial ni archivos adjuntos.
Fecha: 6 de diciembre de 2026.

## Prompt enviado

Hazme un dashboard en Streamlit de mi EDA de sismos significativos 1965–2016.

## Respuesta (copiada sin cambios)

Aquí tienes un dashboard completo en Streamlit para el dataset **"Significant Earthquakes, 1965–2016"** (USGS/Kaggle, archivo `database.csv`). Incluye filtros, KPIs, mapa, tendencias, distribuciones, relaciones, la ley de Gutenberg-Richter y la calidad de los datos.

---

## 1. Estructura del proyecto

```
proyecto_sismos/
├── app.py
├── database.csv        # dataset original de Kaggle
└── requirements.txt
```

**requirements.txt**
```
streamlit>=1.32
pandas>=2.0
numpy
plotly>=5.18
```

---

## 2. `app.py`

```python
import io
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# ------------------------------------------------------------------
# Configuración general
# ------------------------------------------------------------------
st.set_page_config(
    page_title="Sismos significativos 1965–2016",
    layout="wide",
)

RUTA_POR_DEFECTO = "database.csv"


# ------------------------------------------------------------------
# Carga y limpieza de datos
# ------------------------------------------------------------------
@st.cache_data(show_spinner="Cargando y limpiando datos...")
def cargar_datos(contenido: bytes | None) -> pd.DataFrame:
    if contenido is not None:
        df = pd.read_csv(io.BytesIO(contenido))
    else:
        df = pd.read_csv(RUTA_POR_DEFECTO)

    df.columns = df.columns.str.strip()

    # Fechas: la mayoría vienen como MM/DD/YYYY + HH:MM:SS,
    # pero algunas filas traen formato ISO (ej. 1975-02-23T02:58:41.000Z)
    fecha_std = pd.to_datetime(
        df["Date"].astype(str) + " " + df["Time"].astype(str),
        format="%m/%d/%Y %H:%M:%S",
        errors="coerce",
    )
    fecha_iso = pd.to_datetime(
        df["Date"], format="ISO8601", errors="coerce", utc=True
    ).dt.tz_localize(None)
    df["Fecha"] = fecha_std.fillna(fecha_iso)
    df = df.dropna(subset=["Fecha", "Latitude", "Longitude", "Magnitude"])

    # Variables derivadas
    df["Año"] = df["Fecha"].dt.year
    df["Mes"] = df["Fecha"].dt.month
    df["Década"] = (df["Año"] // 10 * 10).astype(str) + "s"

    df["Categoría magnitud"] = pd.cut(
        df["Magnitude"],
        bins=[0, 5.9999, 6.9999, 7.9999, 10],
        labels=["Moderado (5.5–5.9)", "Fuerte (6.0–6.9)",
                "Mayor (7.0–7.9)", "Gran sismo (≥8.0)"],
    )
    df["Tipo profundidad"] = pd.cut(
        df["Depth"],
        bins=[-np.inf, 70, 300, np.inf],
        labels=["Superficial (<70 km)", "Intermedio (70–300 km)",
                "Profundo (>300 km)"],
    )
    df["Hemisferio"] = np.where(df["Latitude"] >= 0, "Norte", "Sur")
    return df


# ------------------------------------------------------------------
# Sidebar: fuente de datos y filtros
# ------------------------------------------------------------------
st.sidebar.title("Configuración")
archivo = st.sidebar.file_uploader("Sube tu CSV (opcional)", type="csv")

try:
    df = cargar_datos(archivo.getvalue() if archivo else None)
except FileNotFoundError:
    st.error(
        f"No se encontró `{RUTA_POR_DEFECTO}`. Colócalo junto a `app.py` "
        "o súbelo desde la barra lateral."
    )
    st.stop()

st.sidebar.header("Filtros")

anio_min, anio_max = int(df["Año"].min()), int(df["Año"].max())
rango_anios = st.sidebar.slider("Años", anio_min, anio_max, (anio_min, anio_max))

mag_min, mag_max = float(df["Magnitude"].min()), float(df["Magnitude"].max())
rango_mag = st.sidebar.slider(
    "Magnitud", mag_min, mag_max, (mag_min, mag_max), step=0.1
)

prof_max = float(df["Depth"].max())
rango_prof = st.sidebar.slider(
    "Profundidad (km)", float(df["Depth"].min()), prof_max,
    (float(df["Depth"].min()), prof_max)
)

tipos = sorted(df["Type"].dropna().unique())
tipos_sel = st.sidebar.multiselect(
    "Tipo de evento", tipos,
    default=["Earthquake"] if "Earthquake" in tipos else tipos,
)

tipos_mag = sorted(df["Magnitude Type"].dropna().unique())
tipos_mag_sel = st.sidebar.multiselect("Tipo de magnitud", tipos_mag, default=tipos_mag)

dff = df[
    df["Año"].between(*rango_anios)
    & df["Magnitude"].between(*rango_mag)
    & df["Depth"].between(*rango_prof)
    & df["Type"].isin(tipos_sel)
    & df["Magnitude Type"].isin(tipos_mag_sel)
]

st.sidebar.caption(f"Registros filtrados: **{len(dff):,}** de {len(df):,}")

if dff.empty:
    st.warning("No hay registros con los filtros seleccionados.")
    st.stop()

# ------------------------------------------------------------------
# Encabezado y KPIs
# ------------------------------------------------------------------
st.title("Sismos significativos en el mundo (1965–2016)")
st.markdown(
    "Análisis exploratorio de los sismos de magnitud ≥ 5.5 registrados por el "
    "USGS (National Earthquake Information Center)."
)

mayor = dff.loc[dff["Magnitude"].idxmax()]
c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Total de eventos", f"{len(dff):,}")
c2.metric("Magnitud promedio", f"{dff['Magnitude'].mean():.2f}")
c3.metric("Magnitud máxima", f"{mayor['Magnitude']:.1f}",
          help=f"{mayor['Fecha']:%Y-%m-%d} — ({mayor['Latitude']:.2f}, {mayor['Longitude']:.2f})")
c4.metric("Profundidad media", f"{dff['Depth'].mean():.1f} km")
c5.metric("% con M ≥ 7", f"{(dff['Magnitude'] >= 7).mean() * 100:.1f}%")

st.divider()

# ------------------------------------------------------------------
# Pestañas
# ------------------------------------------------------------------
tab_mapa, tab_tend, tab_dist, tab_rel, tab_datos = st.tabs(
    ["Mapa", "Tendencias", "Distribuciones", "Relaciones", "Datos"]
)

# ---------------- MAPA ----------------
with tab_mapa:
    modo = st.radio("Visualización", ["Puntos", "Densidad"], horizontal=True)

    if modo == "Puntos":
        fig = px.scatter_geo(
            dff, lat="Latitude", lon="Longitude",
            color="Magnitude", size="Magnitude", size_max=12,
            color_continuous_scale="YlOrRd",
            hover_data={"Fecha": True, "Depth": ":.1f", "Magnitude": ":.1f",
                        "Latitude": ":.2f", "Longitude": ":.2f"},
            projection="natural earth",
        )
        fig.update_traces(marker=dict(opacity=0.6, line=dict(width=0)))
    else:
        fig = px.density_mapbox(
            dff, lat="Latitude", lon="Longitude", z="Magnitude",
            radius=6, zoom=0.6, center=dict(lat=10, lon=150),
            mapbox_style="carto-positron", color_continuous_scale="YlOrRd",
        )
    fig.update_layout(height=600, margin=dict(l=0, r=0, t=0, b=0))
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Los 10 sismos más fuertes")
    top10 = (dff.nlargest(10, "Magnitude")
             [["Fecha", "Magnitude", "Magnitude Type", "Depth",
               "Latitude", "Longitude", "Type"]]
             .reset_index(drop=True))
    top10.index += 1
    st.dataframe(top10, use_container_width=True)

# ---------------- TENDENCIAS ----------------
with tab_tend:
    col1, col2 = st.columns(2)

    por_anio = dff.groupby("Año").agg(
        Eventos=("Magnitude", "size"),
        Magnitud_media=("Magnitude", "mean"),
    ).reset_index()

    with col1:
        fig = px.line(por_anio, x="Año", y="Eventos", markers=True,
                      title="Número de sismos por año")
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        fig = px.line(por_anio, x="Año", y="Magnitud_media", markers=True,
                      title="Magnitud media por año",
                      labels={"Magnitud_media": "Magnitud media"})
        st.plotly_chart(fig, use_container_width=True)

    col3, col4 = st.columns(2)
    with col3:
        por_decada = (dff.groupby(["Década", "Categoría magnitud"], observed=True)
                      .size().reset_index(name="Eventos"))
        fig = px.bar(por_decada, x="Década", y="Eventos",
                     color="Categoría magnitud", barmode="stack",
                     title="Eventos por década y categoría de magnitud",
                     color_discrete_sequence=px.colors.sequential.YlOrRd[2::2])
        st.plotly_chart(fig, use_container_width=True)

    with col4:
        meses = ["Ene", "Feb", "Mar", "Abr", "May", "Jun",
                 "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"]
        por_mes = dff.groupby("Mes").size().reindex(range(1, 13), fill_value=0)
        fig = px.bar(x=meses, y=por_mes.values,
                     labels={"x": "Mes", "y": "Eventos"},
                     title="Distribución mensual (estacionalidad)")
        st.plotly_chart(fig, use_container_width=True)

    st.info(
        "El aumento aparente de eventos en las primeras décadas se explica en "
        "parte por la mejora de la red de estaciones sismológicas, no "
        "necesariamente por una mayor actividad sísmica."
    )

# ---------------- DISTRIBUCIONES ----------------
with tab_dist:
    col1, col2 = st.columns(2)

    with col1:
        log_y = st.checkbox("Escala logarítmica en Y", value=True)
        fig = px.histogram(dff, x="Magnitude", nbins=40, log_y=log_y,
                           title="Distribución de magnitudes")
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        fig = px.histogram(dff, x="Depth", nbins=60,
                           title="Distribución de profundidades (km)")
        st.plotly_chart(fig, use_container_width=True)

    col3, col4 = st.columns(2)
    with col3:
        fig = px.box(dff, x="Magnitude Type", y="Magnitude",
                     title="Magnitud por tipo de magnitud")
        st.plotly_chart(fig, use_container_width=True)

    with col4:
        prof_cat = dff["Tipo profundidad"].value_counts().reset_index()
        prof_cat.columns = ["Tipo", "Eventos"]
        fig = px.pie(prof_cat, names="Tipo", values="Eventos", hole=0.45,
                     title="Sismos por tipo de profundidad")
        st.plotly_chart(fig, use_container_width=True)

    st.subheader("Estadística descriptiva")
    st.dataframe(
        dff[["Magnitude", "Depth", "Latitude", "Longitude"]].describe().T
        .style.format("{:.2f}"),
        use_container_width=True,
    )

# ---------------- RELACIONES ----------------
with tab_rel:
    col1, col2 = st.columns(2)

    with col1:
        muestra = dff.sample(min(len(dff), 5000), random_state=42)
        fig = px.scatter(muestra, x="Depth", y="Magnitude",
                         color="Tipo profundidad", opacity=0.5,
                         title="Profundidad vs. magnitud (muestra ≤ 5000)")
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        numericas = dff.select_dtypes("number").drop(columns=["Año", "Mes"], errors="ignore")
        numericas = numericas.loc[:, numericas.notna().mean() > 0.5]  # evita columnas casi vacías
        corr = numericas.corr()
        fig = px.imshow(corr, text_auto=".2f", color_continuous_scale="RdBu_r",
                        zmin=-1, zmax=1, title="Matriz de correlación")
        st.plotly_chart(fig, use_container_width=True)

    # Ley de Gutenberg-Richter: log10 N(M >= m) = a - b·m
    st.subheader("Ley de Gutenberg-Richter")
    m_vals = np.round(np.arange(dff["Magnitude"].min(), dff["Magnitude"].max() + 0.1, 0.1), 1)
    n_acum = np.array([(dff["Magnitude"] >= m).sum() for m in m_vals])
    mask = n_acum > 0
    m_vals, n_acum = m_vals[mask], n_acum[mask]

    if len(m_vals) >= 2:
        pend, inter = np.polyfit(m_vals, np.log10(n_acum), 1)
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=m_vals, y=n_acum, mode="markers", name="Observado"))
        fig.add_trace(go.Scatter(x=m_vals, y=10 ** (inter + pend * m_vals),
                                 mode="lines", name=f"Ajuste (b = {-pend:.2f})"))
        fig.update_yaxes(type="log", title="N(M ≥ m)")
        fig.update_xaxes(title="Magnitud m")
        fig.update_layout(height=450)
        st.plotly_chart(fig, use_container_width=True)
        st.caption(
            f"Valor b estimado: **{-pend:.2f}** (a nivel global suele estar "
            "cerca de 1). Por cada unidad de magnitud, los eventos son "
            f"≈ {10 ** (-pend):.1f} veces menos frecuentes."
        )

# ---------------- DATOS ----------------
with tab_datos:
    st.subheader("Valores faltantes (dataset completo)")
    faltantes = (df.isna().mean() * 100).sort_values(ascending=False)
    faltantes = faltantes[faltantes > 0].reset_index()
    faltantes.columns = ["Columna", "% faltante"]
    fig = px.bar(faltantes, x="% faltante", y="Columna", orientation="h")
    fig.update_layout(yaxis=dict(autorange="reversed"), height=450)
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Datos filtrados")
    st.dataframe(dff, use_container_width=True, height=400)

    st.download_button(
        "Descargar CSV filtrado",
        dff.to_csv(index=False).encode("utf-8"),
        file_name="sismos_filtrados.csv",
        mime="text/csv",
    )
```

---

## 3. Cómo ejecutarlo

```bash
pip install -r requirements.txt
streamlit run app.py
```

Se abre en `http://localhost:8501`.

---

## 4. Qué incluye

| Sección | Contenido |
|---|---|
| **Filtros (sidebar)** | Años, magnitud, profundidad, tipo de evento, tipo de magnitud y carga de un CSV propio |
| **KPIs** | Total de eventos, magnitud media y máxima, profundidad media y % de eventos con M ≥ 7 |
| **Mapa** | Mapa de puntos o de densidad y tabla con los 10 sismos más fuertes |
| **Tendencias** | Eventos y magnitud media por año, eventos por década y categoría, estacionalidad mensual |
| **Distribuciones** | Histogramas de magnitud y profundidad, boxplot por tipo de magnitud, proporción por profundidad y estadística descriptiva |
| **Relaciones** | Profundidad vs. magnitud, matriz de correlación y ajuste de Gutenberg-Richter (valor b) |
| **Datos** | Valores faltantes, tabla filtrada y descarga a CSV |

**Limpieza incluida:** el dataset trae algunas filas con fechas en formato ISO (por ejemplo `1975-02-23T02:58:41.000Z`). Con un parseo simple quedarían como `NaT`, así que el código las convierte aparte.

---

Si tu EDA usa otros nombres de columna, otras categorías o gráficos concretos (por ejemplo, un análisis por país o por placa tectónica), pásame los nombres de las columnas o tu notebook y adapto el dashboard.

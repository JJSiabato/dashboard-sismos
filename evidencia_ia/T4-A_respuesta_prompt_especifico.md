# T4-A — Respuesta textual de la IA al prompt específico

Herramienta: Claude (Anthropic), en una conversación nueva, sin historial ni archivos adjuntos.
Fecha: 6 de diciembre de 2026.

## Prompt enviado

Genera el código `app.py` de un dashboard en Streamlit para el dataset "Significant Earthquakes 1965–2016" del USGS (archivo `database.csv`, 23 412 filas). Variables principales: `Type` (categórica: Earthquake, Nuclear Explosion, Explosion, Rock Burst), `Magnitude` (numérica, 5.5 a 9.1) y `Depth` (numérica, en km). Crea además la variable `Clase de profundidad` con `pd.cut` en Superficial (0–70 km), Intermedio (70–300 km) y Profundo (300–700 km), y una columna de año a partir de `Date`.
Filtros en el sidebar: `st.multiselect` para el tipo de evento y la clase de profundidad, y `st.slider` para el rango de magnitud y el de años. Todo debe actualizarse con los filtros.
Secciones en pestañas: 1) Exploración de datos con `st.metric` (conteo, media y desviación estándar de la magnitud) y `st.dataframe`; 2) Visualizaciones con matplotlib/seaborn: torta por clase de profundidad, violín de magnitud por clase, evolución anual y dispersión longitud–latitud con color por profundidad y tamaño por magnitud; 3) Validación estadística: prueba t de Welch de la magnitud entre Earthquake y Nuclear Explosion (en la Tarea 3 dio p = 0.119), explicada sin jerga; 4) Hallazgos respondiendo ¿Qué analicé?, ¿Qué encontré?, ¿Qué significa? y ¿Qué se recomendaría?
La audiencia es un directivo sin conocimientos de estadística: títulos y textos en español sencillo. Usa `st.cache_data` para la carga y controla el caso en que los filtros dejan la tabla vacía.

## Respuesta (copiada sin cambios)

Te entrego un `app.py` completo con los filtros en la barra lateral, las cuatro pestañas y textos en español sencillo para el directivo. No lo he ejecutado con `database.csv`, así que conviene correrlo una vez antes de presentarlo.

```python
# app.py
# Dashboard: Sismos significativos en el mundo (USGS, 1965–2016)
# Ejecutar con:  streamlit run app.py

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import streamlit as st
from scipy import stats

# ------------------------------------------------------------------
# Configuración general
# ------------------------------------------------------------------
st.set_page_config(
    page_title="Sismos significativos 1965–2016",
    layout="wide",
)
sns.set_theme(style="whitegrid")

RUTA_DATOS = "database.csv"
ORDEN_CLASES = ["Superficial", "Intermedio", "Profundo"]
COLORES_CLASE = {
    "Superficial": "#4C9BE8",
    "Intermedio": "#F2A541",
    "Profundo": "#7B4FA0",
}
TIPOS_ES = {
    "Earthquake": "Terremoto",
    "Nuclear Explosion": "Explosión nuclear",
    "Explosion": "Explosión",
    "Rock Burst": "Estallido de roca",
}
P_TAREA_3 = 0.119  # resultado obtenido en la Tarea 3 con todos los datos


# ------------------------------------------------------------------
# Funciones auxiliares de formato (estilo español: 1.234,56)
# ------------------------------------------------------------------
def fmt_entero(n):
    return f"{int(n):,}".replace(",", ".")


def fmt_decimal(x, decimales=2):
    return f"{x:,.{decimales}f}".replace(",", "X").replace(".", ",").replace("X", ".")


# ------------------------------------------------------------------
# Carga y preparación de datos (en caché)
# ------------------------------------------------------------------
@st.cache_data
def cargar_datos(ruta):
    df = pd.read_csv(
        ruta,
        usecols=["Date", "Latitude", "Longitude", "Type", "Depth", "Magnitude"],
    )

    # La mayoría de fechas vienen como mm/dd/aaaa; unas pocas vienen en
    # formato ISO (aaaa-mm-ddThh:mm:ss.000Z). Se leen ambos formatos.
    fecha = pd.to_datetime(df["Date"], format="%m/%d/%Y", errors="coerce")
    pendientes = fecha.isna()
    if pendientes.any():
        fecha.loc[pendientes] = (
            pd.to_datetime(df.loc[pendientes, "Date"], errors="coerce", utc=True)
            .dt.tz_localize(None)
        )
    df["Fecha"] = fecha
    df["Año"] = df["Fecha"].dt.year

    df = df.dropna(subset=["Año", "Magnitude", "Depth", "Type"]).copy()
    df["Año"] = df["Año"].astype(int)

    # Clase de profundidad. Las pocas profundidades negativas (medidas
    # sobre el nivel del mar) se tratan como 0 km, es decir, Superficial.
    df["Clase de profundidad"] = pd.cut(
        df["Depth"].clip(lower=0),
        bins=[0, 70, 300, 700],
        labels=ORDEN_CLASES,
        include_lowest=True,
    )
    return df


def prueba_welch(datos):
    """Prueba t de Welch: magnitud de terremotos vs. explosiones nucleares."""
    sismos = datos.loc[datos["Type"] == "Earthquake", "Magnitude"]
    nucleares = datos.loc[datos["Type"] == "Nuclear Explosion", "Magnitude"]
    if len(sismos) < 2 or len(nucleares) < 2:
        return None
    t, p = stats.ttest_ind(sismos, nucleares, equal_var=False)
    if np.isnan(p):
        return None
    return {
        "t": t,
        "p": p,
        "n_sismos": len(sismos),
        "n_nucleares": len(nucleares),
        "media_sismos": sismos.mean(),
        "media_nucleares": nucleares.mean(),
    }


# ------------------------------------------------------------------
# Carga
# ------------------------------------------------------------------
try:
    df = cargar_datos(RUTA_DATOS)
except FileNotFoundError:
    st.error(
        f"No se encontró el archivo **{RUTA_DATOS}**. "
        "Colóquelo en la misma carpeta que app.py y vuelva a cargar la página."
    )
    st.stop()

# ------------------------------------------------------------------
# Barra lateral: filtros
# ------------------------------------------------------------------
st.sidebar.header("Filtros")
st.sidebar.write("Ajuste los filtros y todo el tablero se actualizará.")

tipos_disponibles = sorted(df["Type"].unique())
tipos_sel = st.sidebar.multiselect(
    "Tipo de evento",
    options=tipos_disponibles,
    default=tipos_disponibles,
    format_func=lambda t: TIPOS_ES.get(t, t),
)

clases_sel = st.sidebar.multiselect(
    "Profundidad del evento",
    options=ORDEN_CLASES,
    default=ORDEN_CLASES,
    help="Superficial: 0–70 km · Intermedio: 70–300 km · Profundo: 300–700 km",
)

mag_min, mag_max = float(df["Magnitude"].min()), float(df["Magnitude"].max())
rango_mag = st.sidebar.slider(
    "Rango de magnitud",
    min_value=mag_min,
    max_value=mag_max,
    value=(mag_min, mag_max),
    step=0.1,
)

anio_min, anio_max = int(df["Año"].min()), int(df["Año"].max())
rango_anios = st.sidebar.slider(
    "Rango de años",
    min_value=anio_min,
    max_value=anio_max,
    value=(anio_min, anio_max),
    step=1,
)

# Aplicar filtros
filtro = (
    df["Type"].isin(tipos_sel)
    & df["Clase de profundidad"].isin(clases_sel)
    & df["Magnitude"].between(rango_mag[0] - 1e-9, rango_mag[1] + 1e-9)
    & df["Año"].between(rango_anios[0], rango_anios[1])
)
dff = df[filtro].copy()

st.sidebar.markdown("---")
st.sidebar.metric("Eventos seleccionados", fmt_entero(len(dff)),
                  help=f"De un total de {fmt_entero(len(df))} eventos")

# ------------------------------------------------------------------
# Encabezado
# ------------------------------------------------------------------
st.title("Sismos significativos en el mundo (1965–2016)")
st.write(
    "Este tablero resume los eventos sísmicos de magnitud 5,5 o mayor registrados "
    "por el Servicio Geológico de los Estados Unidos (USGS). Permite ver **cuántos** "
    "hubo, **qué tan fuertes** fueron, **a qué profundidad** ocurrieron y **dónde**."
)

# Control de tabla vacía
if dff.empty:
    st.warning(
        "Con los filtros elegidos no queda ningún evento para mostrar. "
        "Amplíe el rango de magnitud o de años, o seleccione más tipos de evento "
        "o clases de profundidad en la barra lateral."
    )
    st.stop()

# Cálculos compartidos entre pestañas
por_anio = (
    dff.groupby("Año").size()
    .reindex(range(rango_anios[0], rango_anios[1] + 1), fill_value=0)
)
resultado = prueba_welch(dff)

tab1, tab2, tab3, tab4 = st.tabs([
    "1. Los datos",
    "2. Gráficos",
    "3. ¿Hay diferencia real?",
    "4. Conclusiones",
])

# ------------------------------------------------------------------
# Pestaña 1: Exploración de datos
# ------------------------------------------------------------------
with tab1:
    st.header("¿Qué datos estamos viendo?")

    c1, c2, c3 = st.columns(3)
    c1.metric("Número de eventos", fmt_entero(len(dff)))
    c2.metric("Magnitud promedio", fmt_decimal(dff["Magnitude"].mean()))
    if len(dff) >= 2:
        c3.metric("Variación típica de la magnitud",
                  fmt_decimal(dff["Magnitude"].std()),
                  help="Indica cuánto se alejan, en promedio, las magnitudes del valor promedio. "
                       "Un número pequeño significa que los eventos tienen fuerzas parecidas.")
    else:
        c3.metric("Variación típica de la magnitud", "—",
                  help="Se necesitan al menos dos eventos para calcularla.")

    st.caption(
        "La magnitud mide la energía liberada. La escala es logarítmica: "
        "un sismo de magnitud 7 libera unas 32 veces más energía que uno de magnitud 6."
    )

    st.subheader("Resumen por tipo de evento")
    resumen = (
        dff.groupby("Type")["Magnitude"]
        .agg(Eventos="count", Promedio="mean", Máxima="max")
        .rename(index=TIPOS_ES)
        .sort_values("Eventos", ascending=False)
    )
    resumen.index.name = "Tipo de evento"
    st.dataframe(resumen.style.format({"Promedio": "{:.2f}", "Máxima": "{:.1f}"}),
                 use_container_width=True)

    st.subheader("Detalle de los eventos")
    tabla = dff[["Fecha", "Type", "Magnitude", "Depth", "Clase de profundidad",
                 "Latitude", "Longitude"]].rename(columns={
        "Type": "Tipo de evento",
        "Magnitude": "Magnitud",
        "Depth": "Profundidad (km)",
        "Latitude": "Latitud",
        "Longitude": "Longitud",
    })
    tabla["Tipo de evento"] = tabla["Tipo de evento"].map(lambda t: TIPOS_ES.get(t, t))
    tabla["Fecha"] = tabla["Fecha"].dt.date
    st.dataframe(tabla, use_container_width=True, hide_index=True, height=400)

# ------------------------------------------------------------------
# Pestaña 2: Visualizaciones
# ------------------------------------------------------------------
with tab2:
    st.header("Lo que muestran los gráficos")

    col_a, col_b = st.columns(2)

    # --- Torta por clase de profundidad
    with col_a:
        st.subheader("¿A qué profundidad ocurren?")
        conteo = (
            dff["Clase de profundidad"].value_counts()
            .reindex(ORDEN_CLASES).fillna(0)
        )
        conteo = conteo[conteo > 0]
        fig, ax = plt.subplots(figsize=(5, 5))
        ax.pie(
            conteo.values,
            labels=[f"{c}\n({fmt_entero(n)})" for c, n in conteo.items()],
            colors=[COLORES_CLASE[c] for c in conteo.index],
            autopct="%1.1f%%",
            startangle=90,
            wedgeprops={"edgecolor": "white", "linewidth": 2},
        )
        ax.axis("equal")
        st.pyplot(fig)
        plt.close(fig)
        st.caption("Cada porción muestra qué parte de los eventos ocurrió a esa profundidad.")

    # --- Violín de magnitud por clase
    with col_b:
        st.subheader("¿Qué tan fuertes son según la profundidad?")
        presentes = [c for c in ORDEN_CLASES if (dff["Clase de profundidad"] == c).any()]
        datos_violin = dff[dff["Clase de profundidad"].isin(presentes)]
        fig, ax = plt.subplots(figsize=(5, 5))
        sns.violinplot(
            data=datos_violin,
            x="Clase de profundidad",
            y="Magnitude",
            hue="Clase de profundidad",
            order=presentes,
            hue_order=presentes,
            palette=COLORES_CLASE,
            legend=False,
            cut=0,
            inner="quartile",
            ax=ax,
        )
        ax.set_xlabel("Profundidad")
        ax.set_ylabel("Magnitud")
        st.pyplot(fig)
        plt.close(fig)
        st.caption(
            "Las zonas más anchas indican las magnitudes más frecuentes. "
            "La línea central de cada figura marca el valor del medio."
        )

    # --- Evolución anual
    st.subheader("¿Cómo ha cambiado el número de eventos con los años?")
    fig, ax = plt.subplots(figsize=(11, 4))
    ax.plot(por_anio.index, por_anio.values, marker="o", color="#4C9BE8", linewidth=2)
    ax.axhline(por_anio.mean(), color="gray", linestyle="--", linewidth=1,
               label=f"Promedio: {fmt_decimal(por_anio.mean(), 0)} eventos por año")
    ax.set_xlabel("Año")
    ax.set_ylabel("Número de eventos")
    ax.legend(loc="upper left")
    st.pyplot(fig)
    plt.close(fig)
    st.caption("Cada punto es la cantidad de eventos registrados en ese año.")

    # --- Mapa de dispersión longitud–latitud
    st.subheader("¿Dónde ocurren?")

    def tamano(m):
        return np.power(np.clip(m - 5, 0.1, None), 2.5) * 6

    datos_mapa = dff.sort_values("Magnitude", ascending=False)
    fig, ax = plt.subplots(figsize=(12, 6))
    puntos = ax.scatter(
        datos_mapa["Longitude"],
        datos_mapa["Latitude"],
        c=datos_mapa["Depth"],
        s=tamano(datos_mapa["Magnitude"]),
        cmap="viridis_r",
        alpha=0.6,
        edgecolors="none",
    )
    barra = fig.colorbar(puntos, ax=ax, pad=0.01)
    barra.set_label("Profundidad (km)")
    for m in [6, 7, 8, 9]:
        ax.scatter([], [], s=tamano(m), color="gray", alpha=0.5, label=str(m))
    ax.legend(title="Magnitud", loc="lower left", scatterpoints=1, frameon=True)
    ax.set_xlim(-180, 180)
    ax.set_ylim(-90, 90)
    ax.set_xlabel("Longitud (oeste ← → este)")
    ax.set_ylabel("Latitud (sur ← → norte)")
    st.pyplot(fig)
    plt.close(fig)
    st.caption(
        "Cada círculo es un evento: mientras más grande, más fuerte; mientras más oscuro, más profundo. "
        "Los puntos dibujan los bordes de las placas tectónicas, como el «Cinturón de Fuego» del Pacífico."
    )

# ------------------------------------------------------------------
# Pestaña 3: Validación estadística
# ------------------------------------------------------------------
with tab3:
    st.header("¿Los terremotos y las explosiones nucleares tienen la misma fuerza?")
    st.write(
        "Queremos saber si la diferencia de magnitud promedio entre los **terremotos** "
        "y las **explosiones nucleares** es real o si podría deberse simplemente al azar. "
        "Para eso usamos una comparación de promedios (prueba t de Welch), adecuada "
        "cuando los dos grupos tienen tamaños muy distintos, como en este caso."
    )

    if resultado is None:
        st.info(
            "Para hacer esta comparación se necesitan al menos dos terremotos y dos "
            "explosiones nucleares dentro de los filtros actuales. Incluya ambos tipos "
            "de evento en la barra lateral o amplíe los rangos."
        )
    else:
        c1, c2, c3 = st.columns(3)
        c1.metric("Magnitud promedio: terremotos",
                  fmt_decimal(resultado["media_sismos"]),
                  help=f"{fmt_entero(resultado['n_sismos'])} eventos")
        c2.metric("Magnitud promedio: explosiones nucleares",
                  fmt_decimal(resultado["media_nucleares"]),
                  help=f"{fmt_entero(resultado['n_nucleares'])} eventos")
        c3.metric("Diferencia",
                  fmt_decimal(resultado["media_sismos"] - resultado["media_nucleares"]))

        p = resultado["p"]
        veces = p * 100

        fig, ax = plt.subplots(figsize=(8, 3.5))
        comparacion = dff[dff["Type"].isin(["Earthquake", "Nuclear Explosion"])].copy()
        comparacion["Tipo"] = comparacion["Type"].map(TIPOS_ES)
        sns.boxplot(data=comparacion, x="Magnitude", y="Tipo",
                    hue="Tipo", palette=["#4C9BE8", "#E05A47"], legend=False, ax=ax)
        ax.set_xlabel("Magnitud")
        ax.set_ylabel("")
        st.pyplot(fig)
        plt.close(fig)
        st.caption("Cada caja agrupa la mitad central de los eventos de ese tipo; la línea interior es el valor del medio.")

        st.subheader("¿Cómo se interpreta?")
        st.write(
            f"Si en realidad ambos tipos de evento tuvieran la misma magnitud promedio, "
            f"una diferencia como la observada (o mayor) aparecería por simple azar en "
            f"aproximadamente **{fmt_decimal(veces, 1)} de cada 100** casos "
            f"(valor p = {fmt_decimal(p, 3)})."
        )
        st.write(
            "La regla habitual es considerar una diferencia como «real» solo si esa "
            "posibilidad de azar es menor a **5 de cada 100** (valor p menor a 0,05)."
        )

        if p < 0.05:
            st.success(
                "**Conclusión:** con los datos seleccionados, la diferencia de fuerza entre "
                "terremotos y explosiones nucleares es demasiado grande para atribuirla al azar. "
                "Sí podemos decir que su magnitud promedio es distinta."
            )
        else:
            st.info(
                "**Conclusión:** con los datos seleccionados, la diferencia es pequeña y podría "
                "deberse al azar. **No hay evidencia suficiente** para afirmar que los terremotos "
                "y las explosiones nucleares tengan una magnitud promedio distinta."
            )

        st.caption(
            f"Referencia: con todos los datos, sin filtros, la Tarea 3 obtuvo un valor p = "
            f"{fmt_decimal(P_TAREA_3, 3)}. El resultado de esta página cambia al mover los filtros."
        )

        with st.expander("Detalle técnico (para analistas)"):
            st.write(
                f"- Prueba: t de Welch para dos muestras independientes (varianzas desiguales)\n"
                f"- Estadístico t = {resultado['t']:.3f}\n"
                f"- Valor p (dos colas) = {p:.4f}\n"
                f"- n terremotos = {resultado['n_sismos']}, "
                f"n explosiones nucleares = {resultado['n_nucleares']}"
            )

# ------------------------------------------------------------------
# Pestaña 4: Hallazgos
# ------------------------------------------------------------------
with tab4:
    st.header("Conclusiones para la toma de decisiones")

    pct_clase = (
        dff["Clase de profundidad"].value_counts(normalize=True)
        .reindex(ORDEN_CLASES).fillna(0) * 100
    )
    clase_top = pct_clase.idxmax()
    pct_menor_65 = (dff["Magnitude"] < 6.5).mean() * 100
    fuertes = int((dff["Magnitude"] >= 8).sum())
    anio_top = int(por_anio.idxmax())
    pct_terremotos = (dff["Type"] == "Earthquake").mean() * 100
    media_por_clase = dff.groupby("Clase de profundidad", observed=True)["Magnitude"].mean()

    st.subheader("¿Qué analicé?")
    st.write(
        f"Revisé **{fmt_entero(len(dff))} eventos** de magnitud 5,5 o mayor ocurridos entre "
        f"**{rango_anios[0]} y {rango_anios[1]}**, según los filtros elegidos. Para cada uno "
        "observé su tipo (terremoto o explosión), su fuerza (magnitud), su profundidad y su "
        "ubicación en el mapa."
    )

    st.subheader("¿Qué encontré?")
    hallazgos = [
        f"El **{fmt_decimal(pct_terremotos, 1)} %** de los eventos son terremotos naturales; "
        "las explosiones son una fracción muy pequeña.",
        f"La mayoría de los eventos son de profundidad **{clase_top.lower()}** "
        f"(**{fmt_decimal(pct_clase[clase_top], 1)} %** del total).",
        f"El **{fmt_decimal(pct_menor_65, 1)} %** de los eventos tiene magnitud menor a 6,5. "
        f"Los eventos muy fuertes (magnitud 8 o más) son raros: **{fmt_entero(fuertes)}** en total.",
        f"El año con más eventos registrados fue **{anio_top}**, con "
        f"**{fmt_entero(por_anio.max())}** eventos.",
        "Los eventos se concentran en franjas bien definidas del planeta, que coinciden con "
        "los bordes de las placas tectónicas.",
    ]
    if len(media_por_clase) > 1:
        detalle = ", ".join(f"{c.lower()}: {fmt_decimal(v)}" for c, v in media_por_clase.items())
        hallazgos.append(f"La magnitud promedio es parecida en todas las profundidades ({detalle}).")
    if resultado is not None:
        if resultado["p"] < 0.05:
            hallazgos.append(
                "Los terremotos y las explosiones nucleares **sí muestran** una diferencia real "
                "en su magnitud promedio dentro de la selección actual."
            )
        else:
            hallazgos.append(
                "Los terremotos y las explosiones nucleares tienen una magnitud promedio "
                "**que no se puede distinguir** con seguridad (la diferencia podría ser azar)."
            )
    for h in hallazgos:
        st.markdown(f"- {h}")

    st.subheader("¿Qué significa?")
    st.markdown(
        "- **El riesgo se concentra en zonas conocidas.** Los eventos fuertes no ocurren al azar: "
        "se repiten en las mismas regiones del planeta.\n"
        "- **La mayoría de los eventos son superficiales**, que en general son los que más se sienten "
        "y más daño pueden causar en la superficie.\n"
        "- **La magnitud por sí sola no revela el origen del evento.** Una explosión nuclear puede "
        "registrar una fuerza comparable a la de un terremoto, por lo que la fuerza no basta para "
        "distinguirlos.\n"
        "- **El aumento de registros en algunos años** puede deberse tanto a una mayor actividad como "
        "a mejores equipos de medición; no implica necesariamente que el planeta sea más peligroso."
    )

    st.subheader("¿Qué se recomendaría?")
    st.markdown(
        "1. **Priorizar la prevención** (normas de construcción, planes de emergencia, seguros) en "
        "las regiones donde el mapa muestra mayor concentración de eventos superficiales.\n"
        "2. **No usar solo la magnitud** para clasificar un evento: combinarla con la profundidad, la "
        "ubicación y otras señales al vigilar o reportar.\n"
        "3. **Actualizar los datos** con registros posteriores a 2016 para confirmar si las tendencias "
        "se mantienen.\n"
        "4. **Usar este tablero como herramienta de consulta**: los filtros permiten revisar rápidamente "
        "una región de interés, un periodo o un rango de fuerza específico."
    )
```

**Para ejecutarlo:**

```bash
pip install streamlit pandas numpy matplotlib seaborn scipy
streamlit run app.py
```

Pon `database.csv` en la misma carpeta que `app.py`.

**Cosas que conviene saber:**
- **Versión de seaborn:** el código necesita seaborn 0.13 o más reciente para el gráfico de violín y la caja comparativa.
- **Fechas:** la mayoría de las fechas vienen en formato mm/dd/aaaa, pero unas pocas vienen en otro formato (ISO). El código lee los dos para no perder esas filas al sacar el año.
- **Profundidades negativas:** hay unas pocas profundidades negativas, medidas sobre el nivel del mar. El código las cuenta como 0 km, así que quedan como «Superficial». Si prefieres excluirlas, quita el `.clip(lower=0)`.
- **La prueba t cambia con los filtros:** se recalcula cada vez que los mueves. El p = 0.119 de la Tarea 3 aparece aparte como referencia de los datos sin filtrar. Si dejas fuera los terremotos o las explosiones nucleares, la pestaña muestra un aviso en lugar de un resultado.
- **Conclusiones:** las cifras de la pestaña 4 se calculan con los datos filtrados. Las secciones «¿Qué significa?» y «¿Qué se recomendaría?» son texto fijo. Revisa si alguna frase, como la de que los eventos superficiales suelen causar más daño, necesita respaldo para tu entrega.

# T4-B — Respuesta textual de la IA (revisión del código)

Herramienta: Claude (Anthropic), en una conversación nueva, sin historial. Solo se le dio el `app.py` publicado (versión del 6 de diciembre de 2026, antes de aplicar estos cambios).
Fecha: 6 de diciembre de 2026.

## Prompt enviado

Revisa el siguiente código de Streamlit. Evalúa: 1. eficiencia del código y posibles optimizaciones. 2. experiencia del usuario: ¿los filtros son intuitivos y los gráficos son claros?. 3. claridad de la narrativa para audiencia no técnica. 4. buenas prácticas de Streamlit que no estoy aplicando.

[contenido de app.py]

## Respuesta (copiada sin cambios)

Tu dashboard está bien hecho. La estructura por pestañas es clara, los gráficos tienen títulos en forma de pregunta, cierras las figuras de matplotlib, avisas cuando los filtros no devuelven datos y dices explícitamente que "Hallazgos" no cambia con los filtros. Aun así hay varias cosas que mejorar, y algunas importan para una entrega académica.

---

## 1. Eficiencia y optimizaciones

**a) Cada cambio de filtro vuelve a dibujar todos los gráficos de todas las pestañas.**
`st.tabs` ejecuta el contenido de todas las pestañas aunque el usuario solo esté viendo una. Cada vez que se mueve un slider se generan unas 9 figuras de matplotlib. La más pesada es el scatter con unos 23.000 puntos de tamaño variable. Puedes resolverlo de varias formas:
- **Agrupar los filtros en un `st.form`**, para que la app solo se recalcule cuando el usuario pulse "Aplicar" y no con cada pequeño movimiento del slider. Es lo que más rendimiento da con menos esfuerzo.
- **Cachear los gráficos que no dependen de los filtros.** Los dos gráficos de "Hallazgos" usan el `df` completo y se redibujan en cada ejecución sin necesidad.
- Si quieres que solo se ejecute la sección visible, cambia `st.tabs` por un `st.segmented_control` o `st.radio` horizontal y ejecuta solo la sección elegida.

**b) `resumen_anual(df)` con `@st.cache_data`.** Streamlit tiene que hashear el DataFrame completo en cada ejecución para encontrar la entrada en caché. Además, la `lambda` dentro de `agg` es lenta. Como no depende de los filtros, es más simple calcularlo una sola vez dentro de `cargar_datos`:

```python
@st.cache_data
def cargar_datos():
    df = pd.read_csv(Path(__file__).parent / "database.csv")
    ...
    anual = df.groupby("Año").agg(total=("Magnitude", "size"))
    anual["grandes"] = (df["Magnitude"] >= 7).groupby(df["Año"]).sum()
    return df, anual
```

Si prefieres mantener la función separada, nombra el parámetro `_df` para que Streamlit no lo hashee.

**c) El CSV de descarga se genera en cada ejecución**, aunque nadie pulse el botón. Mételo en una función cacheada:

```python
@st.cache_data
def a_csv(tabla):
    return tabla.to_csv(index=False).encode("utf-8")
```

**d) Tipos de datos.** Convierte "Tipo de evento" a `category`. Así los `isin` son más rápidos y ocupa menos memoria. Ten en cuenta también que `df["Type"].map(TIPOS_ES)` deja `NaN` en cualquier tipo que no esté en el diccionario. Esas filas desaparecen sin aviso al filtrar.

**e) Hay números escritos a mano en el texto** que deberían calcularse a partir de los datos: 5.88, 5.85, 0.3 km, 71 km, "23 mil", "14 por año", "8 de cada 10", t = 1.568 y p = 0.119. Si cambias la limpieza de datos, el texto y los datos dejan de coincidir. Lo mismo ocurre con los límites de los sliders (5.5–9.1 y 1965–2016), que conviene sacar de `df["Magnitude"].min()/max()`.

**f) Matplotlib y concurrencia.** `plt.subplots` usa el estado global de pyplot, que no es seguro entre hilos. Streamlit atiende a cada usuario en un hilo distinto. La documentación de Streamlit recomienda crear las figuras con `matplotlib.figure.Figure()` directamente:

```python
from matplotlib.figure import Figure
fig = Figure(figsize=(6, 5)); ax = fig.subplots()
```

---

## 2. Experiencia de usuario: filtros y gráficos

**Filtros**
- Faltan un botón **"Restablecer filtros"** (con `st.session_state`) y un filtro geográfico, por ejemplo por región o hemisferio. Para una audiencia colombiana sería muy útil algo como "solo Sudamérica".
- Los términos no coinciden. En el filtro y en los gráficos dices "Superficial / Intermedio / Profundo", pero en Hallazgos dices "Poco profundos / Intermedios / Muy profundos". Usa un solo vocabulario.
- "Tipo de evento" muestra cuatro opciones, pero las explosiones y los estallidos de roca son muy pocos. Pon el número de eventos junto a cada opción, por ejemplo "Explosión nuclear (175)", para que el usuario entienda por qué casi no cambia nada al quitarlas.
- Los sliders tienen sentido; un `format` como `"%.1f"` en el de magnitud ayudaría a leerlo.

**Gráficos**
- **El "mapa" no es un mapa.** Es una dispersión de latitud y longitud sin costas ni países, y una persona no técnica no sabe dónde queda Colombia ahí. Es el gráfico que más ganaría con un cambio: usa `st.map`, `plotly.express.scatter_geo` o pydeck. Además la leyenda mezcla color y tamaño y queda recargada.
- **Doble eje Y (conteo + magnitud promedio):** este tipo de gráfico confunde incluso a públicos técnicos, porque el cruce de las líneas depende de la escala de cada eje. Mejor dos gráficos pequeños, uno encima del otro, con el mismo eje X.
- **Boxplot de profundidad:** la distribución es muy asimétrica y un público general no sabe leer un boxplot. Un histograma con la frase "la mayoría está entre 0 y 70 km" comunica más.
- **Gráfico de torta:** con tres categorías funciona, pero en Hallazgos usas barras para lo mismo. Elige uno de los dos para que se vean consistentes.
- **Tabla:** usa `st.column_config`, por ejemplo `NumberColumn(format="%.1f")` para la magnitud y `DateColumn` para la fecha. "Tipo de magnitud" (Mw, mb, Ms…) no se explica en ningún lado; explícalo o quita la columna.
- **Interactividad:** matplotlib genera imágenes estáticas. Con Plotly o Altair (`st.plotly_chart`, `st.altair_chart`) el usuario podría pasar el cursor por un punto y ver la fecha, el lugar y la magnitud. En un dashboard eso aporta mucho.

---

## 3. Narrativa para audiencia no técnica

La sección "Hallazgos" está muy bien planteada: qué analicé, qué encontré, qué significa y qué se recomienda. Algunos ajustes:

- **Error conceptual importante:** "Probabilidad de que sea casualidad (p)" es la mala interpretación más común del valor p, y un evaluador probablemente la marque. El p-valor es la probabilidad de observar una diferencia así *suponiendo que en realidad no hay diferencia*. Una versión sencilla y correcta: *"Si sismos y explosiones tuvieran en realidad la misma magnitud promedio, veríamos una diferencia como esta o mayor en un 12 % de los casos. Eso es bastante frecuente, así que no hay evidencia de una diferencia real."* Cambia también la etiqueta de la métrica, por ejemplo a "Valor p (evidencia de diferencia)".
- Usar `st.success` (verde) para "no hay diferencia" sugiere que ese es el resultado "bueno". Para un resultado neutral queda mejor `st.info`.
- **Orden de las pestañas:** la audiencia no técnica es la que más necesita "Hallazgos", y está al final. Ponla primero, por ejemplo como "Resumen", o abre la app con 2 o 3 frases clave antes de las pestañas.
- En "Exploración", la métrica "Desviación estándar de la magnitud" es jerga aunque tenga tooltip. "Sismo más fuerte" (magnitud máxima, con fecha) es más intuitiva y más llamativa.
- Usar `delta` en `st.metric` para mostrar "N eventos" pone una flecha gris que parece indicar un cambio. Pon ese dato en el `help` o en un `st.caption`.
- La relación entre magnitud y daño no es lineal, y eso no se dice en ningún lado. Una línea como "un sismo de magnitud 7 libera unas 32 veces más energía que uno de 6" ayuda mucho al público general.
- Detalles: al punto 4 de "¿Qué encontré?" le falta el punto final. Los separadores numéricos tampoco son consistentes: usas "." para miles y también "." para decimales (5.88). Elige la convención colombiana (1.234,56) o la anglosajona, pero no mezcles.
- El ejemplo de correlación y causalidad (estaciones de profundidad y de magnitud) es demasiado técnico para esta audiencia y no se relaciona con ningún gráfico. Usa un ejemplo más cotidiano o muéstralo con un gráfico.

---

## 4. Buenas prácticas de Streamlit que faltan

| Práctica | Para qué |
|---|---|
| `st.form` + `st.form_submit_button` en el sidebar | Evita recalcular con cada movimiento de los filtros |
| `st.session_state` + botón de reset | Restablecer filtros |
| `st.column_config` en `st.dataframe` | Formato de números y fechas, etiquetas |
| Figuras con `matplotlib.figure.Figure` (no `plt`) | Seguridad entre hilos con varios usuarios |
| Cachear figuras o resultados estáticos | Hallazgos y CSV no se recalculan |
| `@st.fragment` | Que un bloque se recalcule sin ejecutar toda la página |
| `width="stretch"` en vez de `use_container_width=True` | En versiones recientes de Streamlit `use_container_width` está marcado como obsoleto (revísalo según tu versión) |
| Manejo de errores al cargar el CSV (`try/except` + `st.error`) | Mensaje claro si falta `database.csv` |
| `show_spinner="Cargando datos..."` en `@st.cache_data` | Mensaje amigable en la primera carga |
| Estructurar en funciones (`sidebar()`, `tab_exploracion(dff)`, …) y un `main()` | Legibilidad y mantenimiento; el script es largo y todo está en el nivel superior |
| `page_icon` en `set_page_config` y tema en `.streamlit/config.toml` | Identidad visual consistente |
| `requirements.txt` con versiones fijas | Que funcione igual en Streamlit Community Cloud |

---

## Prioridades si tienes poco tiempo

1. Corregir la interpretación del valor p (es un error conceptual).
2. Cambiar el scatter por un mapa real (`st.map` o Plotly).
3. Poner los filtros en un `st.form` y cachear lo estático.
4. Calcular a partir de los datos las cifras que hoy están escritas en el texto.
5. Mover "Hallazgos" al inicio y unificar los términos de profundidad.

Si quieres, te reescribo alguna sección concreta, por ejemplo el mapa con Plotly o el sidebar con formulario y botón de reset.

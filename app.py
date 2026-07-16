"""Deteccion y clasificacion de objetos por tamano - Streamlit.

Interfaz "consola industrial": panel oscuro tipo HMI de planta, coherente
con el contexto del examen (Laboratorio de Automatizacion / metalmecanica).

Examen final: Laboratorio de Automatizacion.
Procesamiento Digital de Imagenes Aplicado a la Ingenieria Industrial.
Caso de uso de esta version: conteo de pernos (tabla conteo_pernos en Supabase).
"""

import numpy as np
import pandas as pd
import streamlit as st
from PIL import Image

import detection_ops as ops
import db

st.set_page_config(page_title="Detección de Objetos", page_icon="🎛️", layout="wide")

AMBER = "#FFB020"
GREEN = "#4ADE80"
ROSE = "#F43F5E"
SIZE_COLORS_RGB = {"corto": (74, 222, 128), "mediano": (255, 176, 32), "largo": (244, 63, 94)}
SIZE_HEX = {"corto": GREEN, "mediano": AMBER, "largo": ROSE}
TAG_LABEL = {"corto": "CORTO", "mediano": "MEDIANO", "largo": "LARGO"}

# ------------------------------------------------------------------
# Estilos - consola industrial
# ------------------------------------------------------------------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'JetBrains Mono', ui-monospace, monospace !important;
}

.stApp {
    background-color: #0A0D0F;
    background-image:
        linear-gradient(rgba(255, 176, 32, 0.045) 1px, transparent 1px),
        linear-gradient(90deg, rgba(255, 176, 32, 0.045) 1px, transparent 1px);
    background-size: 26px 26px;
}

.block-container { padding-top: 1.1rem !important; }

header[data-testid="stHeader"] { background: transparent; height: 2.2rem; }
header[data-testid="stHeader"] * { color: #D8DEE2; }

/* --- HUD top status bar --- */
.hud-bar {
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-size: 11px;
    letter-spacing: 0.1em;
    text-transform: uppercase;
    color: #6B7680;
    padding: 0 2px 0.9rem;
}
.hud-status { display: flex; align-items: center; gap: 6px; color: #4ADE80; }
.hud-dot {
    width: 6px; height: 6px; border-radius: 50%; background: #4ADE80;
    box-shadow: 0 0 0 2px rgba(74,222,128,0.25);
    animation: pulse 1.8s ease-in-out infinite;
}
@media (prefers-reduced-motion: reduce) { .hud-dot { animation: none; } }
@keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.35; } }

/* --- Panel con esquinas tipo retícula --- */
.console-frame {
    position: relative;
    border: 1px solid #262E34;
    background: rgba(255, 176, 32, 0.02);
    padding: 1.5rem 1.75rem;
    margin-bottom: 1.4rem;
}
.console-frame::before, .console-frame::after,
.console-frame .br-bl, .console-frame .br-br {
    content: ""; position: absolute; width: 14px; height: 14px; border: 2px solid #FFB020;
}
.console-frame::before { top: -1px; left: -1px; border-right: none; border-bottom: none; }
.console-frame::after { top: -1px; right: -1px; border-left: none; border-bottom: none; }
.console-frame .br-bl { bottom: -1px; left: -1px; border-right: none; border-top: none; }
.console-frame .br-br { bottom: -1px; right: -1px; border-left: none; border-top: none; }

.console-title {
    color: #FFB020;
    font-size: 20px;
    font-weight: 700;
    letter-spacing: 0.03em;
    text-transform: uppercase;
    margin: 0 0 0.2rem;
}
.console-sub {
    color: #6B7680;
    font-size: 11px;
    text-transform: uppercase;
    letter-spacing: 0.07em;
    margin: 0;
}

.section-label {
    font-size: 11px;
    letter-spacing: 0.14em;
    text-transform: uppercase;
    color: #6B7680;
    display: flex;
    align-items: center;
    gap: 10px;
    margin: 0 0 0.9rem;
}
.section-label::after { content: ""; flex: 1; height: 1px; background: #262E34; }

/* --- Modulos KPI --- */
.mod {
    border: 1px solid #262E34;
    background: rgba(255, 176, 32, 0.025);
    padding: 0.85rem 1rem;
}
.mod .num { font-size: 26px; font-weight: 700; line-height: 1; }
.mod .lbl { font-size: 9px; color: #6B7680; text-transform: uppercase; letter-spacing: 0.08em; margin-top: 6px; }

/* --- Medidor segmentado --- */
.meter { display: flex; height: 30px; border: 1px solid #262E34; margin-bottom: 1rem; }
.meter .seg {
    display: flex; align-items: center; justify-content: center;
    font-size: 10px; letter-spacing: 0.08em; text-transform: uppercase;
}

/* --- Tags de categoria --- */
.ctag { font-size: 11px; letter-spacing: 0.05em; font-weight: 600; }

/* --- Pie de panel --- */
.console-foot {
    display: flex; justify-content: space-between; align-items: center;
    margin-top: 1.2rem; padding-top: 0.9rem; border-top: 1px solid #262E34;
    font-size: 10px; color: #6B7680; text-transform: uppercase; letter-spacing: 0.05em;
}

/* --- Botones y controles nativos --- */
.stButton > button {
    font-family: 'JetBrains Mono', monospace !important;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    font-size: 12px !important;
    border: 1.5px solid #FFB020 !important;
    background: transparent !important;
    color: #FFB020 !important;
    border-radius: 0 !important;
}
.stButton > button:hover { background: rgba(255,176,32,0.12) !important; }
.stButton > button[kind="primary"] { background: #FFB020 !important; color: #0A0D0F !important; }
.stButton > button[kind="primary"]:hover { background: #E29E1C !important; }

[data-testid="stFileUploaderDropzone"] {
    background: rgba(255,176,32,0.02) !important;
    border: 1px dashed #384048 !important;
    border-radius: 0 !important;
}

div[data-testid="stVerticalBlockBorderWrapper"] {
    border-radius: 0 !important;
    border-color: #262E34 !important;
}
[data-testid="stDataFrame"] { border: 1px solid #262E34; }
[data-testid="stMetricValue"] { color: #FFB020 !important; }

/* --- Reestilizar widgets nativos: nada de checkbox/slider "de fabrica" --- */
[data-baseweb="checkbox"] > span:first-child {
    border-radius: 0 !important;
    box-shadow: inset 0 0 0 1.5px #384048 !important;
    background: transparent !important;
}
[data-baseweb="checkbox"]:has(input:checked) > span:first-child {
    box-shadow: inset 0 0 0 1.5px #FFB020 !important;
    background: rgba(255,176,32,0.16) !important;
}
[data-baseweb="checkbox"]:has(input:checked) > span:first-child svg { fill: #FFB020 !important; }

[data-baseweb="slider"] > div > div:nth-child(2) {
    border-radius: 0 !important;
    height: 3px !important;
    background: #262E34 !important;
}
[data-baseweb="slider"] [role="slider"] {
    border-radius: 0 !important;
    width: 5px !important;
    height: 22px !important;
    background: #FFB020 !important;
    border: none !important;
    box-shadow: none !important;
}
[data-baseweb="slider"] [data-testid="stTickBarMin"],
[data-baseweb="slider"] [data-testid="stTickBarMax"] {
    font-family: 'JetBrains Mono', monospace !important;
    color: #6B7680 !important;
}
[data-testid="stSliderThumbValue"] {
    font-family: 'JetBrains Mono', monospace !important;
    color: #FFB020 !important;
}

[data-testid="stExpander"] {
    border-radius: 0 !important;
    border-color: #262E34 !important;
    background: rgba(255,176,32,0.015) !important;
}
[data-testid="stExpander"] summary {
    font-family: 'JetBrains Mono', monospace !important;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    font-size: 12px;
}

[data-testid="stTooltipIcon"], [data-testid="stTooltipHoverTarget"] {
    color: #6B7680 !important;
}

/* --- Pestanas del panel de control --- */
[data-baseweb="tab-list"] {
    gap: 4px !important;
    border-bottom: 1px solid #262E34 !important;
}
[data-baseweb="tab"] {
    font-family: 'JetBrains Mono', monospace !important;
    text-transform: uppercase;
    letter-spacing: 0.07em;
    font-size: 12px !important;
    color: #6B7680 !important;
    background: transparent !important;
    border-radius: 0 !important;
    padding: 10px 16px !important;
}
[data-baseweb="tab"][aria-selected="true"] { color: #FFB020 !important; }
[data-baseweb="tab-highlight"] { background-color: #FFB020 !important; height: 2px !important; }
[data-baseweb="tab-border"] { background-color: #262E34 !important; }
[data-testid="stTabContent"] { padding-top: 1.1rem; }
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="hud-bar">
  <span>SISTEMA DE VISIÓN ARTIFICIAL · NODO 01</span>
  <span class="hud-status"><span class="hud-dot"></span>ONLINE</span>
</div>
""", unsafe_allow_html=True)

st.markdown("""
<div class="console-frame">
  <span class="br-bl"></span><span class="br-br"></span>
  <div class="console-title">Detección y Clasificación de Objetos por Tamaño</div>
  <div class="console-sub">Procesamiento digital de imágenes · Laboratorio de Automatización</div>
</div>
""", unsafe_allow_html=True)


def frame_open(title=None):
    html = '<div class="console-frame"><span class="br-bl"></span><span class="br-br"></span>'
    if title:
        html += f'<div class="section-label">{title}</div>'
    st.markdown(html, unsafe_allow_html=True)


def frame_close():
    st.markdown('</div>', unsafe_allow_html=True)


def mod_html(value, label):
    return f'<div class="mod"><div class="num">{value}</div><div class="lbl">{label}</div></div>'


# ------------------------------------------------------------------
# Panel de control: pestanas en vez de barra lateral
# ------------------------------------------------------------------
frame_open("PANEL DE CONTROL")
tab_proc, tab_clas, tab_calib = st.tabs(["PROCESAMIENTO", "CLASIFICACIÓN", "CALIBRACIÓN"])

with tab_proc:
    col_a, col_b = st.columns(2)
    with col_a:
        threshold = st.slider("Umbral de binarización", 0, 255, 128)
        invert = st.checkbox(
            "Fondo claro / objetos oscuros", value=True,
            help="Actívalo si el fondo de la imagen es más claro que los objetos "
                 "(caso típico de fotos sobre fondo blanco).",
        )
    with col_b:
        with st.expander("AJUSTES AVANZADOS", expanded=True):
            min_area = st.number_input(
                "Área mínima (px²)", min_value=1, value=80,
                help="Descarta ruido o manchas pequeñas que no son objetos reales.",
            )
            closing_size = st.slider(
                "Cierre morfológico (px)", min_value=1, max_value=25, value=9,
                help="Une fragmentos cercanos que en realidad son un mismo objeto "
                     "pero la binarización separó (por ejemplo, la rosca de un "
                     "perno, o cualquier textura/patrón interno del objeto). "
                     "Ponlo en 1 para desactivarlo si el objeto que buscas es "
                     "de contorno liso y no lo necesita. Si un mismo objeto "
                     "sigue apareciendo partido en varios pedazos, sube este "
                     "número; si objetos distintos que están muy cerca se están "
                     "fusionando en uno solo, bájalo.",
            )

with tab_clas:
    st.caption(
        "El sistema calcula solo los cortes de tamaño donde hay un salto real "
        "entre longitudes, para no separar en categorías distintas a objetos "
        "casi idénticos. Actívalo solo si necesitas fijar tú los límites en "
        "píxeles (por ejemplo, para igualar un criterio de la planta)."
    )
    manual_thresholds = st.checkbox(
        "Fijar límites de longitud a mano", value=False,
        help="Reemplaza el cálculo automático por dos valores en píxeles que "
             "tú defines: el máximo para 'corto' y el máximo para 'mediano'.",
    )
    manual_placeholder = st.container()

with tab_calib:
    st.caption(
        "Por defecto todas las medidas se muestran en píxeles, la unidad "
        "nativa de la imagen. Si conoces la escala real de la foto (cuántos "
        "píxeles equivalen a 1 cm), la app agrega una columna con la "
        "longitud convertida."
    )
    calibrate = st.checkbox(
        "Mostrar longitud también en centímetros", value=False,
        help="Requiere saber cuántos píxeles de la imagen equivalen a 1 cm real "
             "(por ejemplo, midiendo en la foto un objeto de tamaño conocido).",
    )
    px_per_cm = None
    if calibrate:
        px_per_cm = st.number_input(
            "Píxeles por centímetro", min_value=1.0, value=50.0, step=1.0,
            help="Cuántos píxeles de la imagen equivalen a 1 cm real.",
        )

frame_close()

# ------------------------------------------------------------------
# Carga de imagen
# ------------------------------------------------------------------
frame_open("01 · Entrada")
uploaded = st.file_uploader(
    "Cargar imagen con los objetos a detectar (imagen01.jpg, imagen02.jpg, …)",
    type=["jpg", "jpeg", "png", "bmp"],
)
frame_close()

if uploaded is None:
    st.info("⬆ Carga una imagen para comenzar el procesamiento.")
    st.stop()

image = Image.open(uploaded).convert("RGB")
array = np.array(image)

# ------------------------------------------------------------------
# Procesamiento: grises -> umbral -> deteccion -> clasificacion
# ------------------------------------------------------------------
gray_rgb = ops.to_grayscale_rgb(array)
mask = ops.apply_threshold(array, threshold, invert=invert)
binary_rgb = ops.threshold_to_rgb(mask)

mask_for_detection = ops.close_gaps(mask, kernel_size=closing_size)
labeled, objects = ops.detect_objects(mask_for_detection, min_area=min_area)

auto_short, auto_medium = ops.auto_length_thresholds(objects)
if manual_thresholds:
    with manual_placeholder:
        col_s, col_m = st.columns(2)
        short_max = col_s.number_input("Máximo 'corto' (px)", value=int(auto_short), min_value=0)
        medium_max = col_m.number_input("Máximo 'mediano' (px)", value=int(auto_medium), min_value=0)
else:
    short_max, medium_max = auto_short, auto_medium

objects = ops.classify_by_length(objects, short_max, medium_max)
annotated = ops.draw_bounding_boxes(array, objects, size_colors=SIZE_COLORS_RGB)
counts = ops.count_by_size(objects)

# ------------------------------------------------------------------
# Paso 1: las 4 vistas del procesamiento
# ------------------------------------------------------------------
frame_open("02 · Procesamiento digital de la imagen")
c1, c2, c3, c4 = st.columns(4)
c1.image(array, caption="ORIGINAL", use_container_width=True)
c2.image(gray_rgb, caption="ESCALA DE GRISES", use_container_width=True)
c3.image(binary_rgb, caption="UMBRALIZADA", use_container_width=True)
c4.image(annotated, caption=f"OBJETOS DETECTADOS ({len(objects)})", use_container_width=True)
st.caption(
    f'<span class="ctag" style="color:{GREEN}">■ CORTO</span>&nbsp;&nbsp;'
    f'<span class="ctag" style="color:{AMBER}">■ MEDIANO</span>&nbsp;&nbsp;'
    f'<span class="ctag" style="color:{ROSE}">■ LARGO</span>',
    unsafe_allow_html=True,
)
frame_close()

# ------------------------------------------------------------------
# Paso 2: detalle de cada objeto detectado
# ------------------------------------------------------------------
frame_open("03 · Registro de detección")
if not objects:
    st.warning(
        "No se detectó ningún objeto con los parámetros actuales. Ajusta el "
        "umbral, el modo de inversión o el área mínima en la barra lateral."
    )
else:
    rows = []
    for o in objects:
        row = {
            "ID": o["id"],
            "ÁREA (PX²)": o["area"],
            "ANCHO": o["width"],
            "ALTO": o["height"],
            "LONGITUD": o["length_px"],
            "CATEGORÍA": TAG_LABEL[o["tamano"]],
        }
        if px_per_cm:
            row["LONGITUD (CM)"] = ops.px_to_cm(o["length_px"], px_per_cm)
        rows.append(row)
    df_objects = pd.DataFrame(rows)
    max_area = max(o["area"] for o in objects)
    st.dataframe(
        df_objects,
        use_container_width=True,
        hide_index=True,
        column_config={
            "ÁREA (PX²)": st.column_config.ProgressColumn(
                "ÁREA (PX²)", min_value=0, max_value=int(max_area * 1.05), format="%d",
            ),
        },
    )
frame_close()

# ------------------------------------------------------------------
# Paso 3: clasificacion / medidor segmentado
# ------------------------------------------------------------------
frame_open("04 · Clasificación por tamaño")
if objects:
    total = len(objects)
    p_corto = counts["corto"] / total * 100
    p_mediano = counts["mediano"] / total * 100
    p_largo = counts["largo"] / total * 100

    meter_html = '<div class="meter">'
    for key, pct in (("corto", p_corto), ("mediano", p_mediano), ("largo", p_largo)):
        if pct > 0:
            bg = f"rgba({','.join(str(v) for v in SIZE_COLORS_RGB[key])},0.16)"
            border = "1px solid #262E34"
            meter_html += (
                f'<div class="seg" style="flex:{pct};background:{bg};color:{SIZE_HEX[key]};'
                f'border-left:{border};border-right:{border};">{TAG_LABEL[key]} {counts[key]}</div>'
            )
    meter_html += "</div>"
    st.markdown(meter_html, unsafe_allow_html=True)

    m1, m2, m3, m4 = st.columns(4)
    m1.markdown(mod_html(total, "TOTAL"), unsafe_allow_html=True)
    m2.markdown(mod_html(counts["corto"], "CORTO"), unsafe_allow_html=True)
    m3.markdown(mod_html(counts["mediano"], "MEDIANO"), unsafe_allow_html=True)
    m4.markdown(mod_html(counts["largo"], "LARGO"), unsafe_allow_html=True)
else:
    st.info("Sin objetos detectados todavía.")
frame_close()

# ------------------------------------------------------------------
# Paso 4: guardar en Supabase
# ------------------------------------------------------------------
frame_open("05 · Registro en base de datos")
if st.button("💾 REGISTRAR LOTE EN SUPABASE", type="primary", disabled=not objects):
    try:
        db.save_counts(imagen=uploaded.name, counts=counts)
        st.success(f"Resultados de «{uploaded.name}» guardados correctamente en Supabase.")
    except Exception as e:
        st.error(f"No se pudo guardar en Supabase: {e}")

with st.expander("📜 HISTORIAL DE REGISTROS"):
    st.caption(
        "Cada fila es un tamaño dentro de una imagen procesada. Por ejemplo, "
        "«imagen03.jpg · mediano · cantidad = 5» significa que en imagen03.jpg "
        "se detectaron 5 objetos medianos."
    )
    if st.button("Actualizar historial"):
        try:
            st.session_state["history"] = db.fetch_all_counts()
        except Exception as e:
            st.error(f"No se pudo leer el historial: {e}")

    history = st.session_state.get("history")
    if history:
        st.dataframe(pd.DataFrame(history), use_container_width=True, hide_index=True)

        options = {
            f"#{h['id']} · {h['imagen']} · {h['tamaño']} · cantidad={h['cantidad']}": h["id"]
            for h in history
        }
        to_delete = st.multiselect("Seleccionar registros a borrar", list(options.keys()))
        if st.button("🗑 Borrar seleccionados", disabled=not to_delete):
            ids = [options[label] for label in to_delete]
            try:
                db.delete_records(ids)
                st.session_state["history"] = db.fetch_all_counts()
                st.success(f"{len(ids)} registro(s) eliminado(s).")
                st.rerun()
            except Exception as e:
                st.error(f"No se pudo borrar: {e}")
    elif history is not None:
        st.info("Todavía no hay registros guardados.")

st.markdown(
    '<div class="console-foot"><span>tabla · conteo_pernos</span>'
    '<span>visión artificial · laboratorio de automatización</span></div>',
    unsafe_allow_html=True,
)
frame_close()

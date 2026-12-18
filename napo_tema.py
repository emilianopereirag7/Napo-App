"""Tema de Lepo: claro (por defecto) u oscuro, con un botón en la cabecera.

- El modo oscuro es napo_estilos.css tal cual. El claro suma napo_estilos_claro.css encima.
- La elección se guarda en una cookie («napo_tema», un año) y en la sesión, así no se pierde al recargar.
- Los gráficos, el reproductor y TradingView preguntan `colores()` para dibujarse en el tema correcto.
"""
from __future__ import annotations

from pathlib import Path

import streamlit as st

COOKIE_TEMA = "napo_tema"
TEMAS = ("claro", "oscuro")
POR_DEFECTO = "claro"
_CSS_CLARO = Path(__file__).with_name("napo_estilos_claro.css")

_COLORES = {
    "claro": {"fondo": "#FFFFFF", "fondo_grafico": "rgba(0,0,0,0)", "tarjeta": "#F4F6FF", "texto": "#0B1030", "texto2": "#5B6488", "borde": "#DCE3FF",
              "grilla": "rgba(91, 100, 136, 0.15)", "jugador": "linear-gradient(160deg,#FFFFFF 0%,#EEF1FF 100%)",
              "tradingview": "light", "barra_tv": "FFFFFF"},
    "oscuro": {"fondo": "#0B1120", "fondo_grafico": "#0B1120", "tarjeta": "#161F2E", "texto": "#F1F5F9", "texto2": "#94A3B8", "borde": "#1F2A3C",
               "grilla": "rgba(31, 42, 60, 0.6)", "jugador": "linear-gradient(160deg,#1B2535 0%,#0E1420 100%)",
               "tradingview": "dark", "barra_tv": "0B1220"},
}


def tema() -> str:
    """Tema de esta visita: lo elegido en la sesión, si no la cookie, si no el claro."""
    ss = st.session_state
    if ss.get("tema") not in TEMAS:
        try:
            guardado = str(st.context.cookies.get(COOKIE_TEMA, ""))
        except Exception:
            guardado = ""
        ss["tema"] = guardado if guardado in TEMAS else POR_DEFECTO
    return ss["tema"]


COOKIE_LETRA = "napo_letra"
# «Letra más grande» (accesibilidad): agranda todo el contenido, no solo el texto, así nada queda desarmado.
_CSS_LETRA = """
[data-testid="stMainBlockContainer"] { zoom: 1.2; }
.st-key-navprincipal { zoom: 0.8334; }  /* el menú queda de su tamaño (si no, en celular la barra de abajo no entra) */
[data-testid="stPlotlyChart"] { zoom: 0.8334; }  /* Plotly mide el ancho sin el zoom y se pasaba ~50 px del borde (18/12) */
.st-key-tema_toggle .st-key-btn_letra button { background: #4058F2 !important; color: #FFFFFF !important; border-color: #4058F2 !important; }
.st-key-tema_toggle .st-key-btn_letra button p { color: #FFFFFF !important; }
"""


def letra_grande() -> bool:
    ss = st.session_state
    if "letra_grande" not in ss:
        try:
            ss["letra_grande"] = str(st.context.cookies.get(COOKIE_LETRA, "")) == "1"
        except Exception:
            ss["letra_grande"] = False
    return bool(ss["letra_grande"])


def _cb_letra():
    st.session_state["letra_grande"] = not letra_grande()
    st.session_state["_letra_cambiada"] = True


def colores() -> dict:
    return _COLORES[tema()]


def aplicar():
    """Suma la capa clara (si corresponde). Va después de cargar_estilos()."""
    if tema() == "claro" and _CSS_CLARO.exists():
        from napo_estilos import css_de
        st.markdown(f"<style>{css_de(_CSS_CLARO)}</style>", unsafe_allow_html=True)
    if letra_grande():
        st.markdown(f"<style>{_CSS_LETRA}</style>", unsafe_allow_html=True)


def _cb_cambiar():
    st.session_state["tema"] = "oscuro" if tema() == "claro" else "claro"
    st.session_state["_tema_cambiado"] = True


def selector():
    """Botón chico arriba a la derecha: ☀️/🌙."""
    claro = tema() == "claro"
    grande = letra_grande()
    with st.container(key="tema_toggle", horizontal=True, horizontal_alignment="right", gap="small"):
        with st.container(key="btn_letra", width="content"):
            st.button("A+" if not grande else "A−", key="btn_letra_b", on_click=_cb_letra,
                      help="Letra más grande (agranda todo el sitio)" if not grande else "Volver al tamaño normal")
        st.button("🌙" if claro else "☀️", key="btn_tema", on_click=_cb_cambiar,
                  help="Pasar a modo oscuro" if claro else "Pasar a modo claro")


def cookie_js() -> str:
    """JavaScript para guardar la elección (lo ejecuta el marco oculto de ajustes)."""
    js = ""
    if st.session_state.pop("_tema_cambiado", False):
        js += f"document.cookie='{COOKIE_TEMA}={tema()}; max-age=31536000; path=/; SameSite=Lax';"
    if st.session_state.pop("_letra_cambiada", False):
        js += f"document.cookie='{COOKIE_LETRA}={'1' if letra_grande() else '0'}; max-age=31536000; path=/; SameSite=Lax';"
    return js

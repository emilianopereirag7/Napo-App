"""Carga de los estilos globales (napo_estilos.css) con los colores de config.py."""

import re
from functools import lru_cache
from pathlib import Path

import streamlit as st

from napo_config import PALETA_CSS

_CSS_PATH = Path(__file__).with_name("napo_estilos.css")


def compactar_css(css: str) -> str:
    """Saca comentarios y espacios de más (el CSS viaja en cada toque: ~25 KB menos). Deja /*VARIABLES*/."""
    css = re.sub(r"/\*(?!VARIABLES\*/).*?\*/", "", css, flags=re.S)
    return re.sub(r"\s+", " ", css).strip()


@lru_cache(maxsize=8)
def _leer_compacto(ruta: str, _cambio: float) -> str:
    return compactar_css(Path(ruta).read_text(encoding="utf-8"))


def css_de(ruta: Path) -> str:
    """El archivo CSS compactado, leído una sola vez (se vuelve a leer si el archivo cambia)."""
    return _leer_compacto(str(ruta), ruta.stat().st_mtime)


# En celular, el menú principal pasa a una barra fija abajo, como en una app (ícono arriba, nombre abajo).
# Si algún día no se ve bien, se apaga cargando NAV_INFERIOR = "0" en los Secrets (no hace falta tocar el código).
CSS_NAV_INFERIOR = """
@media (max-width: 640px) {
    [data-testid="stLayoutWrapper"]:has(> .st-key-navprincipal) {
        position: fixed !important; top: auto !important; bottom: 0 !important; left: 0 !important; right: 0 !important;
        z-index: 999 !important; margin: 0 !important; width: 100% !important;
    }
    [data-testid="stLayoutWrapper"]:has(> .st-key-navprincipal) {
        padding: 0 8px calc(8px + env(safe-area-inset-bottom, 0px)) 8px !important; background: transparent !important;
        pointer-events: none;
    }
    .st-key-navprincipal {  /* barra flotante, redondeada y con fondo esmerilado */
        position: relative !important; top: auto !important; margin: 0 !important; border-radius: 26px !important;
        border: 1px solid var(--border) !important; pointer-events: auto;
        padding: 5px 4px !important; backdrop-filter: blur(18px) saturate(1.4); -webkit-backdrop-filter: blur(18px) saturate(1.4);
        box-shadow: 0 12px 34px rgba(11, 16, 48, 0.22) !important;
    }
    .st-key-navprincipal [data-testid="stButtonGroup"] {
        gap: 0 !important; justify-content: flex-start; overflow-x: auto !important; width: 100% !important;
    }
    .st-key-navprincipal [data-testid="stButtonGroup"] > div { gap: 0 !important; width: 100% !important; }
    .st-key-navprincipal [data-testid="stButtonGroup"] button {
        flex: 1 0 auto !important; min-width: 42px !important; min-height: 52px !important;
        padding: 4px 3px !important; border-radius: 20px !important;
    }
    .st-key-navprincipal [data-testid="stButtonGroup"] button span:has(> span > :is([data-testid="stIconEmoji"], [data-testid="stIconMaterial"])) {
        display: flex !important; flex-direction: column !important; align-items: center !important; gap: 3px !important;
    }
    .st-key-navprincipal [data-testid="stButtonGroup"] :is([data-testid="stIconEmoji"], [data-testid="stIconMaterial"]) { font-size: 19px !important; line-height: 1 !important; margin: 0 !important; }
    .st-key-navprincipal [data-testid="stButtonGroup"] button p {
        font-size: 10px !important; line-height: 1.2 !important; letter-spacing: -0.2px !important;
        white-space: nowrap !important; text-align: center; margin: 0 !important;
    }
    [data-testid="stMainBlockContainer"], .block-container { padding-bottom: 110px !important; }
}
@media (max-width: 375px) {
    .st-key-navprincipal [data-testid="stButtonGroup"] button { min-width: 40px !important; padding: 4px 2px !important; }
    .st-key-navprincipal [data-testid="stButtonGroup"] button p { font-size: 9px !important; letter-spacing: -0.3px !important; }
    .st-key-navprincipal [data-testid="stButtonGroup"] :is([data-testid="stIconEmoji"], [data-testid="stIconMaterial"]) { font-size: 17px !important; }
}
"""


def cargar_estilos(nav_inferior: bool = True):
    """Inyecta el CSS de Lepo. Las variables de color salen de PALETA_CSS."""
    css = css_de(_CSS_PATH)
    if nav_inferior:
        css += compactar_css(CSS_NAV_INFERIOR)
    variables = ":root {" + " ".join(f"{k}: {v};" for k, v in PALETA_CSS.items()) + "}"
    st.markdown(f"<style>{css.replace('/*VARIABLES*/', variables)}</style>", unsafe_allow_html=True)

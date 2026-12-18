"""Marcos HTML propios (reproductor, ajustes del navegador, TradingView, posteos de X).

Streamlit avisa que `st.components.v1.html` se va a eliminar y propone `st.iframe`. Mientras exista se sigue usando
(es lo que está probado); si una versión nueva lo saca, `marco_html` pasa solo a `st.iframe`, que también acepta HTML
y deja al marco tocar la página (mismo origen). Con la variable de entorno `LEPO_MARCO_IFRAME=1` se fuerza `st.iframe`
para probarlo.
"""
from __future__ import annotations

import os

import streamlit as st


def _html_viejo():
    if os.environ.get("LEPO_MARCO_IFRAME") == "1":
        return None
    try:
        import streamlit.components.v1 as components
        return getattr(components, "html", None)
    except Exception:
        return None


def marco_html(contenido: str, alto: int, desplazar: bool = False, titulo: str | None = None):
    """Dibuja `contenido` (HTML con JS) en un marco de `alto` px. `titulo` = nombre del marco para lectores de pantalla
    (solo lo usa `st.iframe`; los marcos propios igual se titulan solos con `window.frameElement.title`)."""
    viejo = _html_viejo()
    if viejo is not None:
        return viejo(contenido, height=alto, scrolling=desplazar)
    if hasattr(st, "iframe"):
        return st.iframe(contenido, height=max(1, int(alto)), alt=titulo)  # st.iframe no acepta alto 0
    return None

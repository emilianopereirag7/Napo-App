"""Pantalla de bienvenida de Lepo: aparece solo en la primera visita de cada navegador.

- Se saltea si la persona ya la vio (cookie «napo_bienvenida»), si entra por un link directo (?s=, ?n=, ?r=, ?mis=)
  o si es el operador (La Cocina). Así nunca tapa un link compartido.
- Muestra un dato real del día (dólar MEP o, si no hay, riesgo país); si no hay datos, no inventa: muestra la marca.
- «Escuchá el mercado de hoy» la cierra y hace sonar el resumen en Inicio; «Entrar sin escuchar» solo la cierra.
"""
from __future__ import annotations

import html

import streamlit as st

from napo_componentes import LOGO_SVG
from napo_formatos import fmt_numero

COOKIE = "napo_bienvenida"
_PARAMETROS_DIRECTOS = ("s", "n", "r", "mis", "cocina", "dia")


def corresponde() -> bool:
    """True si hay que mostrar la bienvenida en esta carga."""
    ss = st.session_state
    if "_bienvenida" not in ss:
        try:
            ya_vista = st.context.cookies.get(COOKIE) == "1"
        except Exception:
            ya_vista = False
        try:
            directo = any(p in st.query_params for p in _PARAMETROS_DIRECTOS)
        except Exception:
            directo = False
        ss["_bienvenida"] = not (ya_vista or directo or ss.get("cocina_ok"))
    return bool(ss["_bienvenida"])


def _cb_empezar(escuchar: bool = False):
    st.session_state["_bienvenida"] = False
    st.session_state["_bienvenida_vista"] = True  # para guardar la cookie en esta carga
    st.session_state["seccion"] = "Inicio"
    try:
        from napo_eventos import registrar
        registrar("bienvenida", "escuchar" if escuchar else "entrar")
    except Exception:
        pass
    if escuchar:  # 14/12: casi nadie llegaba al audio; desde la bienvenida, un toque y ya suena en Inicio
        st.session_state["portada_audio_pedido"] = True
        try:
            from napo_eventos import registrar
            registrar("audio", "resumen del día (bienvenida)")
        except Exception:
            pass


def cookie_js() -> str:
    if not st.session_state.pop("_bienvenida_vista", False):
        return ""
    return f"document.cookie='{COOKIE}=1; max-age=31536000; path=/; SameSite=Lax';"


def _dato_del_dia(dolares, riesgo_pais) -> tuple[str, str, str] | None:
    """(etiqueta, valor, pie) con un dato real; None si no hay ninguno."""
    mep = (dolares or {}).get("bolsa") or {}
    if mep.get("venta") is not None:
        return "Dólar MEP hoy", f"$ {fmt_numero(mep['venta'], 0)}", "🎧 Escuchá cómo cerró el mercado"
    if riesgo_pais and riesgo_pais.get("valor") is not None:
        return "Riesgo país hoy", f"{int(round(riesgo_pais['valor']))} pb", "🎧 Escuchá cómo cerró el mercado"
    return None


def bienvenida_html(dolares, riesgo_pais) -> str:
    dato = _dato_del_dia(dolares, riesgo_pais)
    tarjeta = ""
    if dato:
        etiqueta, valor, pie = (html.escape(x) for x in dato)
        tarjeta = (f'<div class="napo-bv-dato"><small>{etiqueta}</small><b>{valor}</b><span>{pie}</span></div>')
    chips = "".join(f'<span class="napo-bv-chip c{i}">{html.escape(t)}</span>' for i, t in enumerate(
        ("✓ Noticias verificadas", "♿ Pensado para todas las personas", "📌 Tus activos, sin registrarte")))
    return (
        '<section class="napo-bv" aria-label="Bienvenida a Lepo">'
        f'<div class="napo-bv-marca">{LOGO_SVG}<span>Lepo</span></div>'
        f'<div class="napo-bv-escena">{tarjeta}<div class="napo-bv-chips">{chips}</div></div>'
        '<div class="napo-bv-t" role="heading" aria-level="1">El mercado,<br><em>para escuchar.</em></div>'
        '<p class="napo-bv-p">Noticias con fuente, el dólar y tus activos, contados en audio en castellano rioplatense. '
        'Gratis y sin registrarte.</p>'
        '<p class="napo-bv-firma">Por Leli y Pole.</p>'
        '</section>'
    )


def mostrar(dolares, riesgo_pais):
    """Dibuja la bienvenida. Quien la llama corta la página después (st.stop)."""
    with st.container(key="bienvenida"):
        st.markdown(bienvenida_html(dolares, riesgo_pais), unsafe_allow_html=True)
        from napo_resumen import texto_boton_escuchar
        st.button(texto_boton_escuchar(), key="bv_escuchar", on_click=_cb_empezar, args=(True,),
                  type="primary", width="stretch")
        st.button("Entrar sin escuchar", key="bv_empezar", on_click=_cb_empezar, width="stretch")
        st.markdown('<p class="napo-bv-legal">Contenido informativo. No es una recomendación de inversión.</p>',
                    unsafe_allow_html=True)

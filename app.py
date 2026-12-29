"""
Lepo — El mercado, para escuchar
-------------------------------
Punto de entrada. Ejecutar con:  streamlit run app.py

La lógica está repartida en los archivos napo_*.py (todos en la misma carpeta, sin subcarpetas):
  napo_config.py      colores, activos, URLs y constantes
  napo_contenido.py   textos y contenido editorial
  napo_secretos.py    lectura segura de los Secrets
  napo_formatos.py    formato argentino de números y fechas
  napo_datos.py       DolarApi, ArgentinaDatos y Yahoo Finance
  napo_basedatos.py   acceso a Supabase
  napo_reportes.py    reportes, lectura del prompt maestro y voz
  napo_shorts.py      noticias en Shorts de YouTube
  napo_seguimiento.py lista informativa de activos seguidos
  napo_eventos.py     medición de uso anónima
  napo_graficos.py    gráficos Plotly
  napo_componentes.py piezas de interfaz (tarjetas, marquesina, encabezado)
  napo_paginas.py     panel cambiario y solapas
  napo_cocina.py      back-office con clave (se abre con ?cocina=1)
  napo_estilos.css    estilos globales
"""

import sys as _sys
from pathlib import Path

import streamlit as st

# 24/12: Streamlit Cloud, al publicar, vuelve a correr app.py pero deja en memoria las versiones viejas de los napo_*.py
# (los cambios de las noticias no se veían y un import nuevo dio ImportError). Si algún napo_*.py cambió desde la
# última carga de este proceso, se olvidan todos y se vuelven a importar de cero.
_aqui = Path(__file__).parent
_firma = tuple(sorted((f.name, f.stat().st_mtime) for f in _aqui.glob("napo_*.py")))
if getattr(_sys, "_lepo_firma", None) not in (None, _firma):
    for _m in [m for m in list(_sys.modules) if m.startswith("napo_")]:
        _sys.modules.pop(_m, None)
_sys._lepo_firma = _firma

import napo_iconos  # 23/12: íconos de línea en vez de emojis en todo el sitio

napo_iconos.activar()

import napo_bienvenida
import napo_tema

from napo_cocina import acceso_cocina, panel_operador
from napo_componentes import banner_demo, encabezado, marquesina, pie_de_pagina
from napo_datos import cargar_precios, obtener_dolares, obtener_riesgo_pais
from napo_estilos import cargar_estilos
from napo_actualidad import tab_actualidad
from napo_eventos import ajustes_del_navegador, registrar, registrar_cambio, registrar_visita
from napo_paginas import (
    bloque_buscador, guardar_lista_en_link, inicializar_seguimiento, tab_academia, tab_ayuda, tab_explorador, tab_feedback, tab_inicio, tab_noticias, tab_ranking, tab_reportes, tab_seguimiento,
)
from napo_reportes import listar_reportes
from napo_secretos import secreto
from napo_shorts import listar_shorts

try:
    _BASE_DIR = Path(__file__).resolve().parent
except NameError:
    _BASE_DIR = Path(".")
_FAVICON = _BASE_DIR / "favicon.png"

st.set_page_config(
    page_title="Lepo | El mercado, para escuchar",
    page_icon=str(_FAVICON) if _FAVICON.exists() else "🧭",
    layout="wide",
    initial_sidebar_state="collapsed",
)

cargar_estilos(nav_inferior=secreto("NAV_INFERIOR", "1") != "0")
napo_tema.aplicar()  # modo claro (por defecto) u oscuro
registrar_visita()
aviso = st.session_state.pop("_toast", None)  # mensajes breves de los botones (por ejemplo, "Agregamos YPF")
if aviso:
    st.toast(aviso)

# Datos (cada fuente se guarda unos minutos para no saturar las APIs)
dolares = obtener_dolares()
riesgo_pais = obtener_riesgo_pais()
precios = cargar_precios()
reportes = listar_reportes()
shorts = listar_shorts()

# Primera visita: pantalla de bienvenida. APAGADA el 24/12 (pedido de Emiliano: «que entre directo al portal, sin
# ninguna fase previa»). Para volver a prenderla: Secret BIENVENIDA = "1".
if secreto("BIENVENIDA", "0") == "1" and napo_bienvenida.corresponde():
    napo_bienvenida.mostrar(dolares, riesgo_pais)
    ajustes_del_navegador()
    st.stop()

# Modo app (lepofinanzas.com.ar/app) y lista de «Mis activos», antes de la cabecera: el link del logo a Inicio y los
# demás links internos llevan la lista y el modo app (dentro de la app, el iPhone no guarda cookies).
if str(st.query_params.get("utm_source", "")) == "app":  # abierto desde el ícono de Lepo (lepofinanzas.com.ar/app)
    st.session_state["_en_app"] = True
if str(st.query_params.get("ck", "")) == "1":  # ya aceptó el aviso de cookies dentro de la app
    st.session_state["_cookies_ok"] = True
inicializar_seguimiento()

# Página
st.markdown('<div class="napo-progreso" aria-hidden="true"></div>', unsafe_allow_html=True)  # barra de lectura
marquesina(dolares, riesgo_pais, precios)
with st.container(key="cabecera"):  # logo y fecha a la izquierda; botón claro/oscuro a la derecha
    col_cab, col_tema = st.columns([10, 2], vertical_alignment="center")
    with col_cab:
        encabezado()
    with col_tema:
        napo_tema.selector()
acceso_cocina()
panel_operador()

url_feedback = secreto("FEEDBACK_URL")
mostrar_extras = secreto("MOSTRAR_EXTRAS", "0") == "1"  # Academia y Noticias en Shorts: ocultas hasta que tengan contenido
SECCIONES = ["Inicio", "Actualidad", "Explorador", "Mercado", "Mis activos", "Reportes en audio", "Ayuda"]
if mostrar_extras:
    SECCIONES += ["Noticias en Shorts", "Academia Lepo"]
if url_feedback:
    SECCIONES.append("Tu opinión")


# Links directos a una sección, para compartir en redes: lepofinanzas.streamlit.app/?s=mercado
ENLACES = {
    "inicio": ("Inicio", None), "actualidad": ("Actualidad", None), "noticias": ("Actualidad", None), "explorador": ("Explorador", None),
    "mercado": ("Mercado", None), "indice": ("Mercado", None), "mis-activos": ("Mis activos", None), "reportes": ("Reportes en audio", None),
    "ayuda": ("Ayuda", None), "faq": ("Ayuda", "Preguntas frecuentes"), "glosario": ("Ayuda", "Glosario"), "metodologia": ("Ayuda", "Cómo trabajamos"),
    "nosotros": ("Ayuda", "Quiénes somos"), "legal": ("Ayuda", "Aviso legal"), "privacidad": ("Ayuda", "Privacidad"), "prensa": ("Ayuda", "Prensa"), "app": ("Ayuda", "📲 Instalar"), "instalar": ("Ayuda", "📲 Instalar"),
}
seccion_inicial = "Inicio"
if "_enlace_leido" not in st.session_state:  # solo al entrar: después manda el menú
    st.session_state["_enlace_leido"] = True
    origen = str(st.query_params.get("utm_source", "") or st.query_params.get("ref", "")).strip().lower()[:30]
    pedido = str(st.query_params.get("s", "")).strip().lower()
    noticia = str(st.query_params.get("n", "")).strip()[:40]
    reporte = str(st.query_params.get("r", "")).strip()[:12]
    activo = str(st.query_params.get("a", "")).strip().upper()[:12]
    from napo_config import ACTIVOS as _ACTIVOS
    if activo in _ACTIVOS:  # link a la ficha de un activo (tocar un activo en cualquier parte de Lepo)
        pedido = pedido or "explorador"
        st.session_state["exp_tipo"] = "Todos"
        st.session_state["exp_ticker_Todos"] = activo
    indice = str(st.query_params.get("i", "")).strip()[:12]
    if indice:  # link a la página de un índice (tocar un índice en Mercado)
        pedido = pedido or "indice"
        st.session_state["_indice_pedido"] = indice
    if noticia:  # link a una noticia puntual (botón «Compartir»)
        pedido = pedido or "actualidad"
        st.session_state["_noticia_destacada"] = noticia
    elif reporte.isdigit():  # link a un reporte puntual
        pedido = pedido or "reportes"
        st.session_state["_reporte_destacado"] = int(reporte)
    _red = {"tiktok": "TikTok", "tt": "TikTok", "instagram": "Instagram", "ig": "Instagram", "youtube": "YouTube",
            "yt": "YouTube", "linkedin": "LinkedIn"}.get(origen)
    if _red:  # 28/12: quien llega desde una red ve una bienvenida corta arriba de Inicio
        st.session_state["_vino_de_redes"] = _red
    if (origen or pedido) and origen != "lepo":  # de dónde llega la gente (los links internos, ref=lepo, no cuentan) (por ejemplo, ?s=mercado&utm_source=instagram)
        que = ("noticia compartida" if noticia else "reporte compartido" if reporte.isdigit()
               else "resumen de un día" if "dia" in st.query_params else (pedido or "inicio"))
        registrar("entrada", f"{origen or 'directo'} → {que}")
    destino = ENLACES.get(pedido)
    if destino and destino[0] in SECCIONES:
        seccion_inicial = destino[0]
        if destino[1]:
            st.session_state["_ayuda_inicial"] = destino[1]
    for clave in ("s", "n", "r", "a", "i", "ref", "ck", "utm_source", "utm_medium", "utm_campaign", "utm_content"):  # ya se usaron: el link queda limpio
        if clave in st.query_params:
            del st.query_params[clave]


# Cómo se ve cada sección en el menú (el valor interno no cambia). El espacio duro de «Mis activos» la mantiene
# en una línea cuando en el celular el menú pasa abajo, con el ícono arriba del nombre.
ETIQUETAS_MENU = {
    "Inicio": "🏠 Inicio", "Actualidad": "📰 Noticias", "Explorador": "🔎 Explorador", "Mercado": "📊 Mercado",
    "Mis activos": "⭐ Mis\u00a0activos", "Reportes en audio": "🎧 Reportes", "Ayuda": "💬 Ayuda",
    "Noticias en Shorts": "▶️ Shorts", "Academia Lepo": "🎓 Academia", "Tu opinión": "✍️ Opinión",
}
# 23/12 (UX, pedido de Emiliano: «más simple, sin tantas solapas»): el menú muestra 5 secciones. El Explorador (la
# ficha de cada activo) se abre al buscar o tocar un activo, y Reportes quedó adentro de cada noticia (su audio): las
# dos siguen andando por link (?s=explorador, ?a=, ?s=reportes, ?r=) aunque no estén en el menú.
MENU = [x for x in SECCIONES if x not in ("Explorador", "Reportes en audio")]
if "seccion" not in st.session_state or st.session_state.get("seccion") not in SECCIONES:
    st.session_state["seccion"] = seccion_inicial


def _cb_menu():
    """Tocar el menú cambia la sección; si se toca la que ya está marcada (st.pills la desmarca), queda la misma."""
    elegida = st.session_state.get("menu_nav")
    st.session_state["seccion"] = elegida or st.session_state.get("_ultima_seccion", "Inicio")


# Menú principal propio (no usa st.tabs): se ve igual en cualquier versión de Streamlit y solo ejecuta la sección elegida.
st.session_state["menu_nav"] = st.session_state["seccion"] if st.session_state["seccion"] in MENU else None
with st.container(key="navprincipal"):
    if hasattr(st, "pills"):
        st.pills("Menú", MENU, key="menu_nav", label_visibility="collapsed", on_change=_cb_menu,
                 format_func=lambda x: ETIQUETAS_MENU.get(x, x))
    else:
        st.radio("Menú", MENU, key="menu_nav", horizontal=True, label_visibility="collapsed", on_change=_cb_menu)
    caja_buscador = st.container()  # 24/12 (pedido de Emiliano): el buscador va en el mismo bloque que el menú
seccion = st.session_state["seccion"]
seccion = seccion if seccion in SECCIONES else "Inicio"
if st.session_state.get("_ultima_seccion") not in (None, seccion):  # cambió de sección: la página vuelve arriba
    st.session_state.pop("_dia_pedido", None)  # el resumen de un día (?dia=) se olvida al cambiar de sección
    st.session_state["_subir_arriba"] = st.session_state.get("_subir_n", 0) + 1
    st.session_state["_subir_n"] = st.session_state["_subir_arriba"]
st.session_state["_ultima_seccion"] = seccion
st.session_state["_titulo_sub"] = ""  # la página puntual (noticia, solapa de Ayuda) la pone cada sección al dibujarse
registrar_cambio("seccion", seccion, "_seccion_medida")  # cuenta los cambios de sección, no la de entrada

inicializar_seguimiento()
# 24/12 (pedido de Emiliano, «como Infobae o Clarín»): arriba, en una sola fila, las secciones del portal (en Inicio)
# y un buscador chico al costado; abajo, directo, la noticia más importante.
if seccion == "Inicio":
    with st.container(key="barra_top"):
        from napo_actualidad import barra_secciones_portada
        barra_secciones_portada()
bloque_buscador(precios, reportes, dolares, caja=caja_buscador)
from napo_paginas import aviso_cookies
aviso_cookies()
if seccion == "Inicio":
    tab_inicio(precios, reportes, shorts, dolares, riesgo_pais)
elif seccion == "Actualidad":
    tab_actualidad(st.session_state.get("activos_seguidos", []))
elif seccion == "Explorador":
    tab_explorador(precios, reportes, dolares)
elif seccion == "Mercado":
    tab_ranking(precios)
elif seccion == "Mis activos":
    tab_seguimiento(precios, reportes, dolares)
elif seccion == "Reportes en audio":
    tab_reportes(reportes)
elif seccion == "Ayuda":
    tab_ayuda(url_feedback)
elif seccion == "Noticias en Shorts":
    tab_noticias(shorts)
elif seccion == "Academia Lepo":
    tab_academia()
elif seccion == "Tu opinión":
    tab_feedback(url_feedback)

banner_demo()  # el aviso de versión beta va abajo de todo, antes del pie
pie_de_pagina()


def _cb_subir():
    st.session_state["_subir_arriba"] = st.session_state.get("_subir_n", 0) + 1
    st.session_state["_subir_n"] = st.session_state["_subir_arriba"]


with st.container(key="btn_arriba"):  # botón flotante para volver arriba (abajo a la derecha)
    st.button("↑", key="volver_arriba", on_click=_cb_subir, help="Volver arriba")
guardar_lista_en_link()
ajustes_del_navegador()

try:  # noticias programadas en La Cocina: se publican con la primera visita después de su hora
    from napo_actualidad_admin import revisar_programadas_en_segundo_plano
    revisar_programadas_en_segundo_plano()
except Exception:
    pass

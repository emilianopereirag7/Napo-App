"""Contenido de cada sección de la página: panel cambiario y las solapas."""

import html

import pandas as pd
import streamlit as st
from streamlit import components

from napo_seguimiento import a_csv, desde_csv, limpiar_lista, lista_vacia, resumir_activos
from napo_componentes import (
    avatar_html, boton_link_html, carrusel_shorts_html, estado_vacio, grafico_tradingview, kpi_grid, resumen_seguimiento_html, tabla_mercado_html, tarjeta_activo_html, lista_activos_html,
    movers_html, hero_html, mosaico_calor_html, reporte_html, reproductor_audio, section_title, shorts_html, titulo_app,
)
from napo_config import ACTIVOS, DOLARES_PANEL, KLEIN_BLUE, RANGOS
from napo_contenido import DISCLAIMER_CARTERA, DISCLAIMER_REPORTES, GLOSARIO, LINKS_OFICIALES
from napo_datos import cargar_historial, recortar_rango, resumen_serie, serie_activo
from napo_eventos import registrar, registrar_cambio, registrar_una_vez
from napo_formatos import fmt_fecha_corta, fmt_numero, fmt_pct, fmt_pesos, fmt_var, parse_iso
from napo_actualidad import render_actualidad_de_activos, render_ultimas_noticias
from napo_graficos import grafico_heatmap, grafico_precio, leyenda_heatmap_html
from napo_reportes import guion_audio, obtener_audio, reportes_configurados
from napo_shorts import url_video

FILTROS_TIPO = ["Todos", "Acciones", "CEDEARs"]


def _titulo_pagina(titulo: str, bajada: str = ""):
    st.markdown(
        f'<div class="napo-pagina-titulo"><h2>{html.escape(titulo)}</h2>'
        + (f"<p>{html.escape(bajada)}</p>" if bajada else "") + "</div>",
        unsafe_allow_html=True,
    )


def _coincide_tipo(tipo: str, filtro: str) -> bool:
    return filtro == "Todos" or (filtro == "Acciones" and tipo == "Acción") or (filtro == "CEDEARs" and tipo == "CEDEAR")


def panel_cambiario(dolares, riesgo_pais):
    """Tarjetas de dólares y riesgo país."""
    section_title("Panel Cambiario", "💵")

    if dolares is None and riesgo_pais is None:
        estado_vacio("Cotizaciones no disponibles", "No pudimos traer las cotizaciones en este momento. Probá recargar la página en unos minutos.", "💵")

    items_cambio = []
    for etiqueta, casa in DOLARES_PANEL:
        cot = (dolares or {}).get(casa)
        if cot and cot.get("venta") is not None:
            sub = f"Compra {fmt_pesos(cot['compra'])}" if cot.get("compra") is not None else None
            items_cambio.append(dict(label=etiqueta, value=fmt_pesos(cot["venta"]), sub=sub))
        else:
            items_cambio.append(dict(label=etiqueta, value="—", sub="Sin datos por ahora"))
    if riesgo_pais:
        items_cambio.append(dict(label="Riesgo País", value=f"{int(round(riesgo_pais['valor']))} pb",
                                 sub=f"Dato del {fmt_fecha_corta(riesgo_pais['fecha'])}"))
    else:
        items_cambio.append(dict(label="Riesgo País", value="—", sub="Sin datos por ahora"))
    if not (dolares is None and riesgo_pais is None):
        kpi_grid(items_cambio)

    horas = [parse_iso(c.get("fechaActualizacion")) for c in (dolares or {}).values()]
    horas = [h for h in horas if h is not None]
    actualizado = max(horas).strftime("%d/%m %H:%M") if horas else "s/d"
    st.caption(
        f"Cotizaciones de venta · Fuentes: DolarApi y ArgentinaDatos · "
        f"Última actualización de dólares: {actualizado} (hora Argentina)"
    )


def _marcar_audio(clave: str, reporte_id=None, ticker: str = ""):
    st.session_state[clave] = True
    registrar("audio", f"{ticker} #{reporte_id}")


def _mostrar_mas(cantidad: int):
    st.session_state["reportes_visibles"] = cantidad + 5


def render_reportes(lista, prefijo: str):
    """Dibuja reportes con su botón de audio. El audio se baja recién cuando alguien lo pide."""
    for rep in lista:
        st.markdown(reporte_html(rep), unsafe_allow_html=True)
        if not rep.get("tiene_audio"):
            continue
        clave = f"audio_{prefijo}_{rep['id']}"
        if st.session_state.get(clave):
            audio = obtener_audio(rep["id"])
            if audio:
                reproductor_audio(audio, str(rep.get("ticker", "")), str(rep.get("titular", "")), rep.get("impacto"))
                with st.expander("📄 Ver el texto que se lee en el audio", expanded=False):
                    st.write(guion_audio(rep))
            else:
                st.caption("No pudimos cargar el audio de este reporte. Probá de nuevo en unos minutos.")
        else:
            st.button("🎧 Escuchar este reporte", key=f"btn_{clave}", on_click=_marcar_audio, args=(clave, rep["id"], rep["ticker"]))


def tab_explorador(precios, reportes):
    """Solapa 1: radar de activos con ficha técnica y gráfico."""
    _titulo_pagina("Explorador de activos", "Elegí una empresa o ETF para ver su cotización, su gráfico y los reportes publicados.")

    col_tipo, col_search, _ = st.columns([2, 3, 1])
    with col_tipo:
        tipo_sel = st.radio("Mostrar", FILTROS_TIPO, horizontal=True, key="exp_tipo")
    opciones = [t for t, a in ACTIVOS.items() if _coincide_tipo(a["tipo"], tipo_sel)]
    with col_search:
        ticker_sel = st.selectbox(
            "Buscar activo", opciones, key=f"exp_ticker_{tipo_sel}",  # un selector por filtro: no saltan entre sí
            index=opciones.index("YPF") if "YPF" in opciones else 0,
            format_func=lambda t: f"{t} · {ACTIVOS[t]['nombre']}",
        )
    if st.session_state.get("_ult_tipo") != tipo_sel:  # cambió el filtro: el activo mostrado cambia solo, no cuenta
        st.session_state["_ult_tipo"] = tipo_sel
        st.session_state["_ult_ticker"] = ticker_sel
    else:
        registrar_cambio("ticker", ticker_sel, "_ult_ticker")

    info = ACTIVOS[ticker_sel]
    link_oficial = LINKS_OFICIALES.get(ticker_sel)
    df_activo = serie_activo(cargar_historial(info["yahoo"]), info["yahoo"])
    if df_activo.empty:  # si falla el historial anual, el mes de cotizaciones alcanza para los números
        df_activo = serie_activo(precios, info["yahoo"])
    resumen = resumen_serie(df_activo)

    with st.container(border=True):
        top_a, top_b = st.columns([3, 1])
        with top_a:
            st.markdown(
                f'<div class="napo-ficha-titulo">{avatar_html(ticker_sel, 52)}<div><h3>{html.escape(info["nombre"])}</h3>'
                f'<span>{html.escape(ticker_sel)} · {html.escape(info["sector"])} · {html.escape(info["tipo"])}</span></div></div>',
                unsafe_allow_html=True,
            )
        with top_b:
            if link_oficial:
                url_oficial, etiqueta_oficial = link_oficial
                st.markdown(
                    f'<div style="text-align:right; padding-top:6px;">'
                    f'<a class="napo-ir-link" href="{url_oficial}" target="_blank" rel="noopener noreferrer">'
                    f"{etiqueta_oficial} ↗</a></div>",
                    unsafe_allow_html=True,
                )

        if resumen is None:
            estado_vacio("Sin precios por ahora", "No pudimos traer los precios de este activo. Probá recargar en unos minutos.", "📉")
        else:
            kpi_grid([
                dict(label="Último precio (ARS)", value=fmt_pesos(resumen["ultimo"])),
                dict(label="Variación diaria", value=fmt_pct(resumen["var"]),
                     delta="vs. cierre anterior", positive=resumen["var"] >= 0),
                dict(label="Volumen", value=fmt_numero(resumen["volumen"], 0), sub="último día operado"),
                dict(label="Rango 1 año" if len(df_activo) > 150 else "Rango del último mes",
                     value=f"{fmt_numero(resumen['min_1a'], 0)}–{fmt_numero(resumen['max_1a'], 0)}",
                     sub="mín–máx de cierres"),
            ])

            st.markdown("<br>", unsafe_allow_html=True)
            grafico_tradingview(info["yahoo"])
            st.caption(
                "Gráfico interactivo de TradingView (indicadores, dibujo y zoom). Los datos de acciones argentinas "
                "pueden tener demora. NAPO no es parte de TradingView ni recomienda operar."
            )

        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown("**🎯 Último reporte táctico**")
        propios = [r for r in (reportes or []) if r.get("ticker") == ticker_sel]
        if propios:
            render_reportes(propios[:1], "exp")
        else:
            st.caption("Todavía no hay reportes de este activo.")


def _filas_mercado(precios, tipo_sel: str = "Todos") -> pd.DataFrame:
    """Una fila por activo con precio, variación, volumen, amplitud y monto operado del último día."""
    filas = []
    for tk, datos_tk in ACTIVOS.items():
        if not _coincide_tipo(datos_tk["tipo"], tipo_sel):
            continue
        r = resumen_serie(serie_activo(precios, datos_tk["yahoo"]))
        if r:
            filas.append({
                "Ticker": tk,
                "Activo": datos_tk["nombre"],
                "Tipo": datos_tk["tipo"],
                "Sector": datos_tk.get("sector") or "Otros",
                "Último": round(r["ultimo"], 2),
                "Variación (%)": round(r["var"], 2),
                "Volumen": int(r["volumen"]),
                "Amplitud (%)": round(r["amplitud"], 2),
                "Monto (M $)": round(r["volumen"] * r["ultimo"] / 1e6),
            })
    return pd.DataFrame(filas)


def _lista_ranking(df: pd.DataFrame, columna: str, ascendente: bool, derecha, con_variacion: bool = True) -> str:
    top = df.sort_values(columna, ascending=ascendente).head(5)
    return lista_activos_html([
        dict(ticker=r["Ticker"], nombre=r["Activo"], detalle=f"{r['Ticker']} · {r['Tipo']}", derecha=derecha(r),
             var=r["Variación (%)"] if con_variacion else None)
        for _, r in top.iterrows()
    ])


def tab_ranking(precios):
    """Solapa 2: heatmap y rankings del día."""
    _titulo_pagina("Mercado hoy", "Cómo se mueven las acciones y CEDEARs, agrupados por sector.")
    tipo_sel = st.radio("Mostrar", FILTROS_TIPO, horizontal=True, key="rank_tipo")

    df_rend = _filas_mercado(precios, tipo_sel)
    if df_rend.empty:
        estado_vacio("Mercado sin datos por ahora", "No pudimos traer los precios del mercado. Probá recargar en unos minutos.", "📉")
        return
    df_rend = df_rend.sort_values("Variación (%)", ascending=False).reset_index(drop=True)

    vista, tamano_sel = st.columns([1, 1])
    with vista:
        modo = st.radio("Vista", ["Mosaico", "Proporcional"], horizontal=True, key="rank_vista")
    with tamano_sel:
        tamano_txt = st.radio("Tamaño de las celdas", ["Monto operado", "Igual tamaño"], horizontal=True, key="rank_tamano")
    tamano = "monto" if tamano_txt == "Monto operado" else "igual"
    st.markdown(leyenda_heatmap_html(), unsafe_allow_html=True)
    if modo == "Mosaico":
        st.markdown(mosaico_calor_html(df_rend, tamano), unsafe_allow_html=True)
    else:
        try:
            st.plotly_chart(grafico_heatmap(df_rend, tamano), config={"displayModeBar": False})
        except Exception:
            st.markdown(mosaico_calor_html(df_rend, tamano), unsafe_allow_html=True)
    st.caption("Variación diaria vs. cierre anterior · Agrupado por sector · "
               + ("Los casilleros más grandes son los de mayor monto operado del día (no la capitalización) · "
                  if tamano == "monto" else "Todos los casilleros tienen el mismo tamaño · ")
               + "Fuente: Yahoo Finance, con posible demora.")

    precio = lambda r: fmt_pesos(r["Último"])
    col1, col2 = st.columns(2)
    with col1:
        section_title("Top Ganadores", "🟢")
        st.markdown(_lista_ranking(df_rend, "Variación (%)", False, precio), unsafe_allow_html=True)
    with col2:
        section_title("Top Perdedores", "🔴")
        st.markdown(_lista_ranking(df_rend, "Variación (%)", True, precio), unsafe_allow_html=True)
    col3, col4 = st.columns(2)
    with col3:
        section_title("Más Operados del Día", "💰")
        st.markdown(_lista_ranking(df_rend, "Monto (M $)", False, lambda r: f"$ {fmt_numero(r['Monto (M $)'], 0)} M"),
                    unsafe_allow_html=True)
    with col4:
        section_title("Mayor Amplitud del Día", "⚡")
        st.markdown(_lista_ranking(df_rend, "Amplitud (%)", False, lambda r: f"rango {fmt_pct(r['Amplitud (%)'])}",
                                   con_variacion=False), unsafe_allow_html=True)

    with st.expander("Ver tabla completa del mercado", expanded=False):
        st.markdown(tabla_mercado_html(df_rend), unsafe_allow_html=True)


def _vaciar_seguimiento():
    ss = st.session_state
    ss["seguimiento_base"] = lista_vacia()
    ss["seguimiento_v"] = ss.get("seguimiento_v", 0) + 1
    ss["activos_seguidos"] = []


def _inicializar_seguimiento():
    """Inicializa la lista y migra automáticamente el estado antiguo de Mi cartera."""
    ss = st.session_state
    if "seguimiento_base" not in ss:
        legado = ss.get("cartera_base", ss.get("cartera"))
        migrada, avisos = limpiar_lista(legado, list(ACTIVOS))
        ss["seguimiento_base"] = migrada
        if avisos:
            ss["seguimiento_avisos"] = avisos
    ss.setdefault("seguimiento_v", 0)
    ss.setdefault("activos_seguidos", ss["seguimiento_base"]["ticker"].tolist())


def _cb_agregar_activo(prefijo: str):
    """Agrega un ticker a la lista de seguimiento, sin cantidades ni costos."""
    ss = st.session_state
    _inicializar_seguimiento()
    ticker = ss.get(f"{prefijo}_nuevo_ticker")
    actuales = ss["seguimiento_base"]["ticker"].tolist()
    if ticker not in ACTIVOS:
        ss["_toast"] = "⚠️ Elegí un activo válido."
        return
    if ticker in actuales:
        ss["_toast"] = f"ℹ️ Ya estás siguiendo {ticker}."
        return
    nueva = pd.DataFrame([{ "ticker": ticker }])
    combinada, _ = limpiar_lista(pd.concat([ss["seguimiento_base"], nueva], ignore_index=True), list(ACTIVOS))
    ss["seguimiento_base"] = combinada
    ss["seguimiento_v"] += 1
    ss["activos_seguidos"] = combinada["ticker"].tolist()
    ss["_toast"] = f"✅ Agregamos {ticker} a tus activos."


def _form_agregar(prefijo: str):
    """Formulario sencillo para seguir un activo desde Inicio o Mis activos."""
    validos = list(ACTIVOS.keys())
    with st.form(f"{prefijo}_form", clear_on_submit=True):
        ticker = st.selectbox(
            "Activo para seguir", validos, key=f"{prefijo}_nuevo_ticker",
            format_func=lambda t: f"{t} · {ACTIVOS[t]['nombre']} ({ACTIVOS[t]['tipo']})",
        )
        st.form_submit_button("➕ Seguir activo", on_click=_cb_agregar_activo, args=(prefijo,))


def _tabla_seguimiento(filas):
    """Tabla informativa: cotizaciones locales y variaciones, sin datos patrimoniales."""
    def ars(valor):
        return fmt_pesos(valor) if valor is not None else "—"

    def usd(valor):
        return f"US$ {fmt_numero(valor, 2)}" if valor is not None else "—"

    def variacion(valor):
        return fmt_var(valor) if valor is not None else "—"

    registros = []
    for fila in filas:
        fecha = fila["fecha"].strftime("%d/%m/%Y") if fila["fecha"] is not None else "Sin datos"
        registros.append({
            "Activo": f"{fila['ticker']} · {fila['nombre']}",
            "Tipo": fila["tipo"],
            "Precio ARS": ars(fila["precio_ars"]),
            "USD CCL est.": usd(fila["precio_usd_ccl"]),
            "Día ARS": variacion(fila["var_dia"]),
            "Semana ARS": variacion(fila["var_semana"]),
            "Mes ARS": variacion(fila["var_mes"]),
            "Datos al": fecha,
        })
    return pd.DataFrame(registros)


def tab_seguimiento(precios, reportes, dolares=None):
    """Mis activos: tu lista de seguimiento como tarjetas con logo, cotización y variaciones, más noticias y reportes."""
    ss = st.session_state
    _inicializar_seguimiento()
    validos = list(ACTIVOS.keys())

    cab, accion = st.columns([3, 1])
    with cab:
        st.markdown(
            '<div class="napo-pagina-titulo"><h2>Mis activos</h2>'
            "<p>Seguí las empresas, acciones, CEDEARs y ETF que te interesan. No hace falta informar cuántas unidades tenés ni cuánto pagaste.</p></div>",
            unsafe_allow_html=True,
        )
    with accion:
        with st.popover("➕ Seguir un activo", use_container_width=True):
            _form_agregar("seguimiento")

    zona_activos = st.container()
    zona_noticias = st.container()

    # --- administración de la lista (al final de la página)
    base = ss["seguimiento_base"]
    with st.expander("✏️ Administrar mi lista (quitar, importar o descargar)", expanded=False):
        archivo = st.file_uploader("Importar una lista guardada (CSV)", type=["csv"], key="seguimiento_archivo")
        if archivo is not None:
            firma = (archivo.name, archivo.size)
            if ss.get("seguimiento_firma") != firma:
                ss["seguimiento_firma"] = firma
                tabla, avisos = desde_csv(archivo.getvalue(), validos)
                ss["seguimiento_base"] = tabla
                ss["seguimiento_v"] += 1
                ss["seguimiento_avisos"] = avisos
                ss["activos_seguidos"] = tabla["ticker"].tolist()
        else:
            ss["seguimiento_firma"] = None

        for aviso in ss.pop("seguimiento_avisos", []):
            st.warning(aviso)

        base = ss["seguimiento_base"]
        if len(base):
            st.markdown("**Activos que seguís** · podés cambiar símbolos o quitar filas")
            editada = st.data_editor(
                base, num_rows="dynamic", hide_index=True,
                key=f"seguimiento_editor_{ss['seguimiento_v']}",
                column_config={
                    "ticker": st.column_config.SelectboxColumn(
                        "Activo", options=validos, required=True,
                        help="La lista sirve para personalizar noticias y resúmenes; no representa posiciones ni cantidades.",
                    ),
                },
                disabled=[],
            )
        else:
            editada = base

        vigente, avisos = limpiar_lista(editada, validos)
        for aviso in avisos:
            st.warning(aviso)
        ss["seguimiento_base"] = vigente.copy()
        ss["activos_seguidos"] = vigente["ticker"].tolist()

        if not vigente.empty:
            col_desc, col_vaciar, _ = st.columns([2, 1, 2])
            with col_desc:
                st.download_button(
                    "⬇️ Descargar mis activos (CSV)", data=a_csv(vigente).encode("utf-8-sig"),
                    file_name="mis_activos_napo.csv", mime="text/csv", key="seguimiento_descargar",
                )
            with col_vaciar:
                st.button("Vaciar lista", key="seguimiento_vaciar", on_click=_vaciar_seguimiento)

    # --- tarjetas, noticias y reportes (se dibujan arriba del administrador)
    with zona_activos:
        if vigente.empty:
            estado_vacio(
                "Todavía no seguís activos",
                "Tocá «Seguir un activo» para armar tu lista y ver sus cotizaciones, noticias y reportes en un solo lugar.",
                "📌",
            )
        else:
            registrar_una_vez("cartera", "", "_seguimiento_evento")
            filas = resumir_activos(vigente["ticker"].tolist(), precios, ACTIVOS, dolares)
            st.markdown(resumen_seguimiento_html(filas), unsafe_allow_html=True)
            st.markdown(
                '<div class="napo-activos-grid">' + "".join(tarjeta_activo_html(f) for f in filas) + "</div>",
                unsafe_allow_html=True,
            )
            st.caption(
                "Precios locales en ARS: Yahoo Finance (último dato diario disponible, puede tener demora). "
                "USD CCL est. = precio en ARS dividido por el dólar CCL vendedor informado por DolarApi; "
                "es una equivalencia indicativa, no una cotización independiente. "
                "Las variaciones diaria, semanal y mensual corresponden al precio local en ARS."
            )

    with zona_noticias:
        if not vigente.empty:
            st.markdown(titulo_app("Actualidad de tus activos"), unsafe_allow_html=True)
            render_actualidad_de_activos(vigente["ticker"].tolist(), con_titulo=False)
            propios = [r for r in (reportes or []) if r.get("ticker") in set(vigente["ticker"])]
            if propios:
                st.markdown(titulo_app("Reportes de tus activos"), unsafe_allow_html=True)
                render_reportes(propios[:5], "seg")
            else:
                st.caption("Todavía no hay reportes publicados para los activos que seguís.")
        st.caption(DISCLAIMER_CARTERA)


def tab_cartera(precios, reportes, dolares=None):
    return tab_seguimiento(precios, reportes, dolares)

def tab_noticias(shorts):
    """Solapa 5: las 5 noticias del momento, en Shorts de YouTube de fuentes confiables."""
    section_title("Las 5 noticias del momento, en Shorts", "🎬")
    if shorts is None:
        if reportes_configurados():
            estado_vacio("Noticias no disponibles", "No pudimos cargar las noticias ahora. Probá recargar en unos minutos.", "🎬")
        else:
            estado_vacio("Próximamente", "Estamos eligiendo las primeras noticias.", "🎬")
        return
    if not shorts:
        estado_vacio("Todavía no hay noticias", "Cargamos los primeros Shorts muy pronto.", "🎬")
        return

    st.markdown(shorts_html(shorts[:5]), unsafe_allow_html=True)
    st.caption("Videos de YouTube de medios de confianza, elegidos por el equipo de NAPO. "
               "Tocá una tarjeta para verla en YouTube.")
    visibles = {f"{s['titulo']} — {s['canal']}": s for s in shorts[:5]}
    elegido = st.selectbox("Reproducir acá mismo", ["— Elegí un video —"] + list(visibles), key="short_sel")
    if elegido in visibles:
        corto = visibles[elegido]
        registrar_una_vez("short", corto["video_id"], f"_short_ev_{corto['video_id']}")
        st.video(url_video(corto["video_id"]))
        st.caption("Si el reproductor no carga, abrilo en YouTube desde la tarjeta de arriba.")
    st.caption(DISCLAIMER_REPORTES)


def tab_reportes(reportes):
    """Solapa 3: reportes tácticos con audio."""
    _titulo_pagina("Reportes en audio", "Análisis breves con su fuente, para leer o escuchar en menos de dos minutos.")
    if reportes is None:
        if reportes_configurados():
            estado_vacio("Reportes no disponibles", "No pudimos cargar los reportes ahora. Probá recargar en unos minutos.", "📰")
        else:
            estado_vacio("Próximamente", "Estamos preparando los primeros reportes.", "📰")
        return
    if not reportes:
        estado_vacio("Todavía no hay reportes", "Publicamos los primeros muy pronto.", "📰")
        return

    tickers = ["Todos"] + sorted({r["ticker"] for r in reportes})
    col_filtro, _ = st.columns([1, 2])
    with col_filtro:
        filtro = st.selectbox("Filtrar por activo", tickers, key="filtro_reportes")
    visibles = [r for r in reportes if filtro == "Todos" or r["ticker"] == filtro]
    cantidad = st.session_state.get("reportes_visibles", 5)

    render_reportes(visibles[:cantidad], "tab")
    if len(visibles) > cantidad:
        st.button("Mostrar más reportes", key="mas_reportes", on_click=_mostrar_mas, args=(cantidad,))
    st.caption(DISCLAIMER_REPORTES)


def tab_academia():
    """Solapa 4: glosario."""
    section_title("Academia NAPO · Glosario Táctico", "🎓")

    glosario = GLOSARIO

    for termino, definicion in glosario.items():
        with st.expander(f"📘 {termino}"):
            st.write(definicion)


def tab_feedback(url: str):
    """Solapa 5: link al formulario de opinión (solo si hay FEEDBACK_URL configurado)."""
    section_title("Ayudanos a mejorar NAPO", "💬")
    boton = boton_link_html("Dejar mi opinión ↗", url)
    st.markdown(
        '<div class="napo-card"><div class="napo-card-label">Versión de prueba</div>'
        '<div style="color:var(--text); font-size:15px; line-height:1.5;">Contanos qué te sirvió, qué te sobra y '
        f'qué te falta. Lleva dos minutos y nos ayuda a decidir qué construir.</div>{boton}</div>',
        unsafe_allow_html=True,
    )


def tab_inicio(precios, reportes, shorts, dolares, riesgo_pais):
    """Solapa de inicio: portada con propuesta de valor y dos columnas (noticias a la izquierda, mercado a la derecha)."""
    _contenido_inicio(precios, reportes, shorts, dolares, riesgo_pais)


def _bloque_activos_inicio(precios, dolares, mercado, tickers_seguidos):
    """Activos seguidos (o, si no hay, lo más operado del día)."""
    if tickers_seguidos:
        st.markdown(titulo_app("Tus activos"), unsafe_allow_html=True)
        resumen = resumir_activos(tickers_seguidos[:5], precios, ACTIVOS, dolares)
        filas_activos = []
        for r in resumen:
            precio = fmt_pesos(r["precio_ars"]) if r["precio_ars"] is not None else "Sin cotización"
            equivalencia = (
                f"USD CCL est. {fmt_numero(r['precio_usd_ccl'], 2)}"
                if r["precio_usd_ccl"] is not None else "USD CCL no disponible"
            )
            filas_activos.append(dict(
                ticker=r["ticker"], nombre=r["nombre"],
                detalle=f"{precio} · {equivalencia}",
                derecha=fmt_var(r["var_dia"]) if r["var_dia"] is not None else "—",
                var=r["var_dia"],
            ))
        st.markdown(lista_activos_html(filas_activos), unsafe_allow_html=True)
    elif not mercado.empty:
        st.markdown(titulo_app("Lo más operado del día"), unsafe_allow_html=True)
        st.markdown(_lista_ranking(mercado, "Monto (M $)", False, lambda r: fmt_pesos(r["Último"])), unsafe_allow_html=True)
    else:
        estado_vacio("Mercado sin datos por ahora", "No pudimos traer los precios del mercado. Probá recargar en unos minutos.", "📉")


def _contenido_inicio(precios, reportes, shorts, dolares, riesgo_pais):
    """Portada, atajos y dos columnas: lo verificado (izquierda) y el mercado del día (derecha)."""
    ss = st.session_state
    tickers_seguidos = ss.get("activos_seguidos", [])

    st.markdown(hero_html(), unsafe_allow_html=True)

    izq, der = st.columns([1.55, 1], gap="large")

    with izq:
        st.markdown(titulo_app("Última hora verificada"), unsafe_allow_html=True)
        render_ultimas_noticias(limite=3)

        if reportes:
            st.markdown(titulo_app("Reporte del día"), unsafe_allow_html=True)
            render_reportes(reportes[:1], "inicio")

        if shorts:
            st.markdown(titulo_app("Noticias en 1 minuto"), unsafe_allow_html=True)
            st.markdown(carrusel_shorts_html(shorts[:5]), unsafe_allow_html=True)

    with der:
        panel_cambiario(dolares, riesgo_pais)

        mercado = _filas_mercado(precios)
        if not mercado.empty:
            liquidos = mercado.sort_values("Monto (M $)", ascending=False).head(25)  # lo más operado...
            movers = liquidos.reindex(liquidos["Variación (%)"].abs().sort_values(ascending=False, kind="mergesort").index).head(5)  # ...que más se mueve
            st.markdown(titulo_app("Lo que más se mueve hoy"), unsafe_allow_html=True)
            st.markdown(movers_html([(r["Ticker"], r["Activo"], r["Variación (%)"]) for _, r in movers.iterrows()]),
                        unsafe_allow_html=True)

        _bloque_activos_inicio(precios, dolares, mercado, tickers_seguidos)
        with st.popover("➕ Seguir un activo"):
            _form_agregar("inicio")

    st.caption(DISCLAIMER_CARTERA)

"""Contenido de cada sección de la página: panel cambiario y las solapas."""

import html
import re

import pandas as pd
import streamlit as st

from napo_secretos import secreto

from napo_seguimiento import (
    MAX_LISTAS, a_csv, desde_csv, distribucion, escribir_listas, leer_listas, limpiar_lista, nombre_lista,
)
from napo_seguimiento import lista_vacia, rendimiento_lista, resumir_activos
from napo_componentes import (href_activo, 
    aviso_legal_html, apoyo_html, redes_html, boton_ir, canal_retorno_html, datos_generales_html, ficha_cabecera_html, compartir_html, estadisticas_html, glosario_html, como_funciona_html, selector_pildoras, avatar_html, boton_link_html, carrusel_shorts_html, estado_vacio, ficha_activo_html, grafico_tradingview, kpi_grid, resumen_seguimiento_html, tabla_mercado_html, tarjeta_activo_html, lista_activos_html,
    movers_html, hero_html, leer_videos, videos_html, grilla_logos_html, indices_html, resultados_html, aprende_html, mosaico_calor_html, reporte_html, reproductor_audio, section_title, shorts_html, titulo_app,
)
from napo_config import ACTIVOS, DOLARES_PANEL, KLEIN_BLUE, RANGOS, TZ_ARG
from napo_contenido import (
    ESTADOS_EXPLICADOS, GLOSARIO_DOLARES, METODO_BLOQUES, METODO_PASOS, QUIENES_SOMOS, QUIENES_SOMOS_BETA,
)
from napo_contenido import APRENDE
from napo_contenido import DISCLAIMER_LARGO, FAQ, PASOS_COMO_FUNCIONA, PASOS_MIS_ACTIVOS, DISCLAIMER_CARTERA, DISCLAIMER_REPORTES, GLOSARIO, LINKS_OFICIALES
from napo_datos import tasas_billeteras, historial_riesgo_pais, historial_dolares, inflacion_mensual, tasas_plazo_fijo, cargar_historial, cargar_precios, estadisticas_activo, frescura_precios, recortar_rango, resumen_serie, serie_activo
from napo_eventos import registrar, registrar_cambio, registrar_una_vez
from napo_formatos import fmt_fecha_corta, fmt_numero, fmt_pct, fmt_pesos, fmt_var, parse_iso
from napo_actualidad import noticias_del_activo, noticias_del_sector, render_actualidad_de_activos, render_noticias_del_activo, render_ultimas_noticias, resumen_semanal
from napo_actualidad_datos import cargar_actualidad_publicada
import napo_buscador as buscador
from napo_calendario import agenda, dia_corto, resultados_proximos
from napo_resumen import armar_resumen, armar_resumen_activos, audio_resumen, precargar_audio, precargar_reportes, resumen_html
from napo_graficos import (
    grafico_comparacion, grafico_heatmap, grafico_precio, leyenda_heatmap_html, metricas_comparacion, rendimiento_acumulado,
)
from napo_reportes import obtener_audio, reportes_configurados
from napo_shorts import url_video

FILTROS_TIPO = ["Todos", "Acciones", "CEDEARs"]


def _titulo_pagina(titulo: str, bajada: str = ""):
    st.markdown(
        f'<div class="napo-pagina-titulo"><div class="napo-pt" role="heading" aria-level="1">{html.escape(titulo)}</div>'
        + (f"<p>{html.escape(bajada)}</p>" if bajada else "") + "</div>",
        unsafe_allow_html=True,
    )


def _coincide_tipo(tipo: str, filtro: str) -> bool:
    return filtro == "Todos" or (filtro == "Acciones" and tipo == "Acción") or (filtro == "CEDEARs" and tipo == "CEDEAR")


def panel_cambiario(dolares, riesgo_pais, titulo: str = "Panel cambiario"):
    """Tarjetas de dólares y riesgo país."""
    section_title(titulo, "💵")

    if dolares is None and riesgo_pais is None:
        estado_vacio("Las cotizaciones se nos escaparon un ratito", "No pudimos traerlas en este momento. Probá recargar la página en unos minutos.", "💵")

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
        filas = "".join(
            f'<div role="listitem" class="napo-dol-fila{" riesgo" if it["label"] == "Riesgo País" else ""}"><small>{html.escape(it["label"])}</small>'
            f'<b>{html.escape(it["value"])}</b>' + (f'<span>{html.escape(it["sub"])}</span>' if it.get("sub") else "") + '</div>'
            for it in items_cambio)
        st.markdown(f'<div class="napo-dol" role="list" aria-label="Dólares y riesgo país">{filas}</div>', unsafe_allow_html=True)

    horas = [parse_iso(c.get("fechaActualizacion")) for c in (dolares or {}).values()]
    horas = [h for h in horas if h is not None]
    actualizado = max(horas).strftime("%d/%m %H:%M") if horas else "s/d"
    st.caption(
        f"Cotizaciones de venta · Fuentes: DolarApi y ArgentinaDatos · "
        f"Última actualización de dólares: {actualizado} (hora Argentina)"
    )
    st.markdown(glosario_html("¿Tantos dólares? Tranqui, acá te lo explicamos", GLOSARIO_DOLARES), unsafe_allow_html=True)


def _marcar_audio(clave: str, reporte_id=None, ticker: str = ""):
    st.session_state[clave] = True
    registrar("audio", f"{ticker} #{reporte_id}")


def _mostrar_mas(cantidad: int):
    st.session_state["reportes_visibles"] = cantidad + 5


def _precio_para_reporte(ticker: str) -> dict | None:
    """Último mes de precios del activo, para el minigráfico de la tarjeta (sin esperar descargas nuevas)."""
    info = ACTIVOS.get(ticker)
    if not info:
        return None
    df = serie_activo(cargar_precios(), info["yahoo"])
    r = resumen_serie(df)
    if r is None:
        return None
    return {"serie": df["Close"].tail(22).tolist(), "ultimo": r["ultimo"], "var": r["var"]}


def render_reportes(lista, prefijo: str):
    """Cada reporte en una tarjeta: título, bajada y minigráfico; el audio; el análisis desplegable; fuente y compartir."""
    precargar_reportes([r["id"] for r in lista if r.get("tiene_audio")])  # el audio de los primeros, ya traído
    for rep in lista:
        with st.container(key=f"repcaja_{prefijo}_{rep['id']}"):
            st.markdown(reporte_html(rep, "cabeza", _precio_para_reporte(str(rep.get("ticker", "")))), unsafe_allow_html=True)
            if rep.get("tiene_audio"):
                clave = f"audio_{prefijo}_{rep['id']}"
                if st.session_state.get(clave):
                    audio = obtener_audio(rep["id"])
                    if audio:
                        reproductor_audio(audio, str(rep.get("ticker", "")), "Escuchá este reporte", subtitulo="Reporte en audio", autoplay=True)
                    else:
                        st.caption("No pudimos cargar el audio de este reporte. Probá de nuevo en unos minutos.")
                else:
                    st.button("Escuchar este reporte · menos de 2 min", key=f"btn_{clave}", on_click=_marcar_audio,
                              args=(clave, rep["id"], rep["ticker"]))
            analisis = reporte_html(rep, "analisis")
            if analisis:
                st.markdown(analisis, unsafe_allow_html=True)
            st.markdown(reporte_html(rep, "fuente") + compartir_html(f"Reporte de Lepo: {rep.get('titular', '')}", f"r={rep['id']}"),
                        unsafe_allow_html=True)


_JS_BUSCAR_VOZ = """<script>
(function(){
  var doc = window.parent.document, win = window.parent;
  var Rec = win.SpeechRecognition || win.webkitSpeechRecognition;
  var caja = doc.querySelector('.st-key-buscador');
  if (!caja) return;
  var input = caja.querySelector('input');
  if (input && !input.getAttribute('aria-label')) input.setAttribute('aria-label', 'Buscar una empresa, un ticker o un tema');
  if (input) { input.setAttribute('type', 'search'); input.setAttribute('enterkeyhint', 'search'); }
  if (!Rec || caja.querySelector('.napo-mic')) return;
  var b = doc.createElement('button');
  b.type = 'button'; b.className = 'napo-mic'; b.setAttribute('aria-label', 'Buscar por voz');
  b.title = 'Buscar por voz';
  b.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 14a3 3 0 0 0 3-3V5a3 3 0 0 0-6 0v6a3 3 0 0 0 3 3zm5-3a5 5 0 0 1-10 0H5a7 7 0 0 0 6 6.92V21h2v-3.08A7 7 0 0 0 19 11h-2z"/></svg>';
  caja.appendChild(b);
  var escuchando = false, rec = null;
  function escribir(txt){
    var i = caja.querySelector('input'); if (!i) return;
    var set = Object.getOwnPropertyDescriptor(win.HTMLInputElement.prototype, 'value').set;
    set.call(i, txt); i.dispatchEvent(new win.Event('input', {bubbles: true}));
    i.focus();
    i.dispatchEvent(new win.KeyboardEvent('keydown', {key: 'Enter', code: 'Enter', keyCode: 13, which: 13, bubbles: true}));
  }
  b.addEventListener('click', function(){
    if (escuchando && rec) { rec.stop(); return; }
    rec = new Rec(); rec.lang = 'es-AR'; rec.interimResults = false; rec.maxAlternatives = 1;
    rec.onstart = function(){ escuchando = true; b.classList.add('on'); b.setAttribute('aria-label', 'Escuchando… tocá para cortar'); };
    rec.onend = function(){ escuchando = false; b.classList.remove('on'); b.setAttribute('aria-label', 'Buscar por voz'); };
    rec.onerror = rec.onend;
    rec.onresult = function(e){ var t = (e.results[0][0].transcript || '').replace(/[.¿?¡!]+$/, '').trim(); if (t) escribir(t); };
    try { rec.start(); } catch (err) {}
  });
})();
</script>"""


def _cb_busqueda():
    """23/12 (pedido de Emiliano): si se elige una empresa, se abre directo su página (cotización, gráfico, noticias y
    audios). Un tema o una palabra suelta siguen mostrando los resultados (noticias, reportes, activos que coinciden)."""
    eleccion = st.session_state.get("busqueda_global")
    if not eleccion:
        return
    tipo, valor = buscador.interpretar(eleccion)
    if tipo == "activo" and valor in ACTIVOS:
        registrar_cambio("busqueda", str(eleccion)[:60], "_busqueda_medida")
        st.session_state.update({"seccion": "Explorador", "exp_tipo": "Todos", "exp_ticker_Todos": valor,
                                 "busqueda_global": ""})


def _cb_cerrar_busqueda():
    st.session_state["busqueda_global"] = ""


def _cb_abrir_reporte(reporte_id: int):
    st.session_state["_reporte_destacado"] = reporte_id
    st.session_state["seccion"] = "Reportes en audio"
    st.session_state["busqueda_global"] = ""


def bloque_buscador(precios, reportes, dolares, caja=None):
    """Buscador general debajo del menú: empresas, temas, noticias y reportes."""
    # 23/12 (pedido de Emiliano: «una barra como la de YouTube, buscar y listo», y por voz): barra común, Enter para
    # buscar; el micrófono (Web Speech API, en el navegador) escribe lo que se dice y busca solo.
    with (caja or st.container()), st.container(key="buscador"):
        eleccion = st.text_input(
            "Buscar en Lepo", key="busqueda_global", on_change=_cb_busqueda, placeholder="Buscar",
            label_visibility="collapsed", help=None,
        )
        from napo_marco import marco_html
        marco_html(_JS_BUSCAR_VOZ, 0)
    if not eleccion:
        return
    registrar_cambio("busqueda", str(eleccion)[:60], "_busqueda_medida")
    tipo, valor = buscador.interpretar(eleccion)
    eventos = _eventos_publicados()
    with st.container(key="busqueda_res"):
        with st.container(key="bus_cab"):
            col_t, col_x = st.columns([5, 1])
        with col_t:
            nombre = ACTIVOS[valor]["nombre"] if tipo == "activo" else valor
            st.markdown(f'<div class="napo-bus-t">Resultados para «{html.escape(nombre)}»</div>', unsafe_allow_html=True)
        with col_x:
            with st.container(key="bus_cerrar"):
                st.button("✕ Cerrar", key="bus_cerrar_btn", on_click=_cb_cerrar_busqueda, width="stretch")

        hubo = False
        if tipo == "activo":
            hubo = True
            r = resumen_serie(serie_activo(precios, ACTIVOS[valor]["yahoo"]))
            st.markdown(lista_activos_html([dict(
                ticker=valor, nombre=ACTIVOS[valor]["nombre"], detalle=f"{valor} · {ACTIVOS[valor]['tipo']} · {ACTIVOS[valor]['sector']}",
                derecha=fmt_pesos(r["ultimo"]) if r else "Sin cotización", var=r["var"] if r else None)]), unsafe_allow_html=True)
            c1, c2 = st.columns(2)
            with c1:
                boton_ir("📊 Ver la ficha completa", "Explorador", "bus_ir_exp",
                         {"exp_tipo": "Todos", "exp_ticker_Todos": valor, "busqueda_global": ""}, ancho=True)
            with c2:
                if valor in st.session_state.get("activos_seguidos", []):
                    st.button(f"✓ Ya seguís {valor}", key="bus_seguido", disabled=True, width="stretch")
                else:
                    st.button(f"⭐ Seguir {valor}", key="bus_seguir", on_click=_cb_seguir, args=(valor,), type="primary",
                              width="stretch")
            noticias = buscador.noticias_que_coinciden(eventos, ticker=valor)
            reps = buscador.reportes_que_coinciden(reportes, ticker=valor)
        else:
            palabras = buscador.palabras_de(valor)
            if "dolar" in palabras and dolares:
                hubo = True
                datos = [(n, (dolares.get(c) or {}).get("venta")) for n, c in DOLARES_PANEL]
                st.markdown('<div class="napo-etiqueta">Dólar hoy (venta)</div>' + "".join(
                    buscador.fila_resultado_html("💵", n, fmt_pesos(v)) for n, v in datos if v is not None), unsafe_allow_html=True)
            coinciden = buscador.activos_que_coinciden(valor)
            if coinciden:
                hubo = True
                filas = []
                for t in coinciden:
                    r = resumen_serie(serie_activo(precios, ACTIVOS[t]["yahoo"]))
                    filas.append(dict(ticker=t, nombre=ACTIVOS[t]["nombre"], detalle=f"{t} · {ACTIVOS[t]['tipo']}",
                                      derecha=fmt_pesos(r["ultimo"]) if r else "—", var=r["var"] if r else None))
                st.markdown('<div class="napo-etiqueta">Empresas y activos</div>' + lista_activos_html(filas), unsafe_allow_html=True)
            noticias = buscador.noticias_que_coinciden(eventos, consulta=valor)
            reps = buscador.reportes_que_coinciden(reportes, consulta=valor)

        if noticias:
            hubo = True
            st.markdown('<div class="napo-etiqueta">Noticias verificadas</div>', unsafe_allow_html=True)
            render_noticias_del_activo("", noticias)
        if reps:
            hubo = True
            st.markdown('<div class="napo-etiqueta">Reportes en audio</div>', unsafe_allow_html=True)
            for rep in reps:
                st.button(f"🎧 {rep['ticker']} · {str(rep.get('titular', ''))[:90]}", key=f"bus_rep_{rep['id']}",
                          on_click=_cb_abrir_reporte, args=(rep["id"],), width="stretch")
        if not hubo:
            st.caption("No encontramos nada con esa búsqueda. Probá con el nombre de una empresa (por ejemplo, Galicia), "
                       "un ticker (YPF) o un tema (dólar, petróleo, bancos).")


def precio_nueva_york(ticker: str, info: dict, ultimo_ars: float, ccl_venta, serie_ny) -> dict | None:
    """{simbolo, precio, var, ratio, texto} del papel en Nueva York; None si no hay datos.

    El ratio se calcula con los precios reales (no se inventa): para un CEDEAR, cuántos CEDEARs equivalen a una acción;
    para un ADR, cuántas acciones locales hay en un ADR.
    """
    from napo_config import simbolo_nueva_york
    simbolo = simbolo_nueva_york(ticker)
    r = resumen_serie(serie_ny) if serie_ny is not None and not serie_ny.empty else None
    if not simbolo or not r:
        return None
    salida = {"simbolo": simbolo, "precio": r["ultimo"], "var": r["var"], "ratio": None, "texto": ""}
    if ccl_venta and ultimo_ars:
        bruto = r["ultimo"] * float(ccl_venta) / float(ultimo_ars)
        if 0.5 <= bruto <= 5000:
            ratio = round(bruto) if bruto >= 1.5 else round(bruto, 1)
            salida["ratio"] = ratio
            if info["tipo"] == "Acción":
                salida["texto"] = "1 ADR = 1 acción local" if ratio == 1 else f"1 ADR ≈ {fmt_numero(ratio, 0)} acciones locales"
            else:
                salida["texto"] = f"1 acción ≈ {fmt_numero(ratio, 0)} CEDEARs" if ratio >= 1.5 else "1 acción ≈ 1 CEDEAR"
    return salida


def _precio_nueva_york(ticker: str, info: dict, resumen: dict, ccl_venta) -> dict | None:
    from napo_config import simbolo_nueva_york
    simbolo = simbolo_nueva_york(ticker)
    if not simbolo:
        return None
    try:
        serie = serie_activo(cargar_historial(simbolo), simbolo)
    except Exception:
        return None
    datos = precio_nueva_york(ticker, info, resumen["ultimo"], ccl_venta, serie)
    if datos:
        datos["que"] = "ADR" if info["tipo"] == "Acción" else "Acción"
    return datos


def _aviso_estimados(tickers: list[str]):
    """Si algún precio que se muestra es estimado o viene de otra fuente (Yahoo no actualiza el CEDEAR), se dice claro."""
    import pandas as pd
    from napo_datos import FUENTE_HOY, ny_de, precio_estimado_desde
    for t in tickers:
        sim = ACTIVOS.get(t, {}).get("yahoo", "")
        desde = precio_estimado_desde(sim)
        vivo = FUENTE_HOY.get(sim) == "data912"
        partes = []
        if vivo:
            partes.append("el último precio es el de BYMA (vía Data912)")
        if desde is not None:
            cuando = f"desde el {desde:%d/%m}" if not pd.isna(desde) else "en este período"
            partes.append(f"los días que Yahoo Finance no trae ({cuando}) están **estimados** con la acción en Nueva York "
                          f"({ny_de(sim)}) × dólar CCL ÷ ratio, y pueden diferir un poco del precio en la bolsa")
        if partes:
            st.caption(f"≈ {t}: " + "; ".join(partes) + ".")


def momento_reporte(r: dict, horas: dict | None = None):
    """Cuándo pasó lo que cuenta el reporte: si es el de una noticia, la hora de esa noticia (publicarla tarde no lo
    hace «el último»); si no, cuándo se creó."""
    from datetime import datetime as _dt, timezone as _tz
    if horas is None:
        horas = _horas_de_noticias()
    from napo_reporte_noticia import _clave
    return horas.get(_clave(r.get("titular"))) or parse_iso(r.get("creado")) or _dt.min.replace(tzinfo=_tz.utc)


def _horas_de_noticias() -> dict:
    from napo_actualidad import momento
    from napo_reporte_noticia import _clave
    try:
        return {_clave(e.get("title")): momento(e) for e in _eventos_publicados() if e.get("title") and not e.get("is_demo")}
    except Exception:
        return {}


def ordenar_reportes(reportes: list[dict]) -> list[dict]:
    """Del más nuevo al más viejo según cuándo pasó (ver momento_reporte)."""
    horas = _horas_de_noticias()
    return sorted(reportes, key=lambda r: momento_reporte(r, horas), reverse=True)


def tab_explorador(precios, reportes, dolares=None):
    """Solapa 1: radar de activos con ficha técnica y gráfico."""
    # 24/12 (UX): la página es la de la empresa. Arriba, su nombre; elegir otra queda en un desplegable chico (casi
    # siempre se llega desde el buscador o tocando un activo).
    cabeza = st.container()
    elegir = st.expander("🔎 Ver otra empresa o ETF", expanded=False)
    col_tipo, col_search = elegir.columns([1.1, 1], gap="large")
    with col_tipo:
        tipo_sel = selector_pildoras("Mostrar", FILTROS_TIPO, "exp_tipo", "Todos")
    opciones = [t for t, a in ACTIVOS.items() if _coincide_tipo(a["tipo"], tipo_sel)]
    with col_search:
        st.markdown('<div class="napo-etiqueta">Buscar activo</div>', unsafe_allow_html=True)
        ticker_sel = st.selectbox(
            "Buscar activo", opciones, label_visibility="collapsed", key=f"exp_ticker_{tipo_sel}",  # un selector por filtro: no saltan entre sí
            index=opciones.index("YPF") if "YPF" in opciones else 0,
            format_func=lambda t: t if ACTIVOS[t]["nombre"] == t else f"{t} · {ACTIVOS[t]['nombre']}",
        )
    if st.session_state.get("_ult_tipo") != tipo_sel:  # cambió el filtro: el activo mostrado cambia solo, no cuenta
        st.session_state["_ult_tipo"] = tipo_sel
        st.session_state["_ult_ticker"] = ticker_sel
    else:
        registrar_cambio("ticker", ticker_sel, "_ult_ticker")

    info = ACTIVOS[ticker_sel]
    with cabeza:
        _titulo_pagina(info["nombre"], f"{ticker_sel} · {info['tipo']} · {info['sector']}")
    st.session_state["_titulo_sub"] = info["nombre"]
    link_oficial = LINKS_OFICIALES.get(ticker_sel)
    df_activo = serie_activo(cargar_historial(info["yahoo"]), info["yahoo"])
    if df_activo.empty:  # si falla el historial anual, el mes de cotizaciones alcanza para los números
        df_activo = serie_activo(precios, info["yahoo"])
    resumen = resumen_serie(df_activo)

    ccl_venta = ((dolares or {}).get("contadoconliqui") or {}).get("venta")
    if resumen is None:
        estado_vacio("Sin precios por ahora", "No pudimos traer los precios de este activo. Probá recargar en unos minutos.", "📉")
        ccl = None
    else:
        with st.container(key="exp_moneda"):
            monedas = ["ARS", "USD CCL"] if ccl_venta else ["ARS"]
            moneda = selector_pildoras("Ver precios en", monedas, "exp_moneda_sel", "ARS")
        ccl = float(ccl_venta) if moneda == "USD CCL" and ccl_venta else None
        exterior = _precio_nueva_york(ticker_sel, info, resumen, ccl_venta)
        st.markdown(ficha_cabecera_html(ticker_sel, info, resumen, ccl, link_oficial, exterior, ccl_venta), unsafe_allow_html=True)
    _aviso_estimados([ticker_sel])
    fecha_res = resultados_proximos([ticker_sel], dias=120).get(ticker_sel)
    if fecha_res:
        st.markdown(f'<div class="napo-tip">📅 <b>Próxima presentación de resultados: {html.escape(dia_corto(fecha_res))}</b> '
                    '(fecha estimada por Yahoo Finance, puede cambiar).</div>', unsafe_allow_html=True)
    with st.container(key="exp_acciones"):
        col_seguir, col_noticias, col_compartir = st.columns([1, 1, 1])
        with col_seguir:
            en_seg = ticker_sel in st.session_state.get("listas", {}).get(EN_SEGUIMIENTO, [])
            if ticker_sel in st.session_state.get("activos_seguidos", []):
                donde = "👀 En seguimiento" if en_seg else "💼 Mis activos"
                with st.popover(f"✓ {donde}", width="stretch"):
                    st.caption(f"{ticker_sel} está en «{donde[2:]}».")
                    otro, destino = (("💼 Pasar a Mis activos", MIS_ACTIVOS) if en_seg
                                     else ("👀 Pasar a En seguimiento", EN_SEGUIMIENTO))
                    st.button(otro, key="exp_mover", on_click=_cb_seguir, args=(ticker_sel, destino), width="stretch")
                    st.button("Dejar de seguir", key="exp_dejar", on_click=_cb_dejar_de_seguir, args=(ticker_sel,),
                              width="stretch")
            else:  # 24/12: un toque y queda en Mis activos (antes había que elegir la lista en un menú)
                st.button(f"⭐ Seguir {ticker_sel}", key="exp_seguir", on_click=_cb_seguir, args=(ticker_sel, MIS_ACTIVOS),
                          type="primary", width="stretch",
                          help="Lo sumás a Mis activos: cómo le va cada día, sus noticias y un audio. Después lo podés pasar a «En seguimiento».")
        with col_noticias:
            boton_ir(f"🗞️ Noticias de {ticker_sel}", "Actualidad", "exp_ir_noticias",
                     {"actualidad_activo_publicado": ticker_sel}, ancho=True)
        with col_compartir:  # la ficha, lista para mandar (lleva el precio del momento y el link a la ficha)
            with st.popover("↗ Compartir esta ficha", width="stretch"):
                nombre_ficha = info["nombre"] if info["nombre"].upper() == ticker_sel else f"{info['nombre']} ({ticker_sel})"
                texto = f"{nombre_ficha} en Lepo"
                if resumen is not None:
                    try:
                        texto = (f"{nombre_ficha}: {fmt_pesos(float(resumen['ultimo']))}, "
                                 f"{'sube' if float(resumen['var']) >= 0 else 'baja'} {fmt_numero(abs(float(resumen['var'])), 2)}% "
                                 f"{_cuando_rueda()}")
                    except Exception:
                        pass
                st.caption("Mandá la ficha con el precio y la historia del activo.")
                st.markdown(compartir_html(texto, f"s=explorador&a={ticker_sel}"), unsafe_allow_html=True)
                if resumen is not None:
                    try:
                        from datetime import datetime as _dt

                        from napo_imagen import _cb_imagen, imagen_ficha
                        cierres = df_activo["Close"].dropna()

                        def _var_dias(dias):
                            previo = cierres[cierres.index <= cierres.index.max() - pd.Timedelta(days=dias)]
                            return (float(cierres.iloc[-1]) / float(previo.iloc[-1]) - 1) * 100 if len(previo) else None
                        variaciones = [("Hoy" if not _es_finde() else "Últ. rueda", float(resumen["var"]))]
                        variaciones += [(n, v) for n, v in (("Mes", _var_dias(30)), ("Año", _var_dias(365))) if v is not None]
                        from napo_componentes import al_tocar
                        nombre_img, precio_img, serie_img = info["nombre"], float(resumen["ultimo"]), list(cierres.iloc[-260:])
                        detalle_img, ticker_img = f"{info['tipo']} · {info['sector']}", ticker_sel
                        png = al_tocar(lambda: imagen_ficha(ticker_img, nombre_img, precio_img, variaciones, serie_img,
                                                            _dt.now(TZ_ARG), detalle_img))
                        st.download_button("📸 Imagen para historias", png, file_name=f"lepo-{ticker_sel}.png", mime="image/png",
                                           key="img_ficha", on_click=_cb_imagen, args=("ficha",), width="stretch")
                    except Exception:
                        pass
    noticias = noticias_del_activo(ticker_sel)
    del_sector = noticias_del_sector(ticker_sel)
    if noticias:
        st.markdown(titulo_app(f"Últimas noticias de {ticker_sel}"), unsafe_allow_html=True)
        render_noticias_del_activo(ticker_sel, noticias)
    elif not del_sector:
        st.markdown(titulo_app(f"Últimas noticias de {ticker_sel}"), unsafe_allow_html=True)
        st.caption(f"Todavía no publicamos noticias verificadas de {ticker_sel}. Cuando salga una, aparece acá "
                   "(y si lo seguís, también en «Mis activos»).")
    if del_sector:
        sector = ACTIVOS[ticker_sel]["sector"]
        st.markdown(titulo_app(f"Del sector {sector}"), unsafe_allow_html=True)
        st.caption(f"Noticias de {sector.lower()} que no nombran a {ticker_sel}, pero pueden alcanzarla.")
        render_noticias_del_activo(ticker_sel, del_sector)
    if resumen is not None:
        with st.container(key="exp_solapas"):
            solapa = selector_pildoras("Ver", ["Datos generales", "Rendimiento", "Gráfico"], "exp_solapa", "Datos generales")
        if solapa == "Datos generales":
            st.markdown(datos_generales_html(df_activo, ccl), unsafe_allow_html=True)
            if ccl:
                st.caption(f"Precios en dólares: equivalencia con el dólar CCL de hoy ($ {fmt_numero(ccl, 2)}). "
                           "No es una cotización en dólares independiente.")
            st.markdown(estadisticas_html(estadisticas_activo(df_activo), len(df_activo) > 150, con_hoy=False), unsafe_allow_html=True)
        elif solapa == "Rendimiento":
            _bloque_vs_dolar(ticker_sel, df_activo)
            _bloque_comparar(ticker_sel, info, df_activo)
        else:
            grafico_tradingview(info["yahoo"])
            st.caption(
                "Gráfico interactivo de TradingView (indicadores, dibujo y zoom). Los datos de acciones argentinas "
                "pueden tener demora. Lepo no es parte de TradingView ni recomienda operar."
            )

    st.markdown(titulo_app("🎧 El último reporte, para escuchar"), unsafe_allow_html=True)
    propios = [r for r in (reportes or []) if r.get("ticker") == ticker_sel]
    if propios:
        render_reportes(propios[:1], "exp")
    else:
        st.caption(f"Todavía no hay reportes de {ticker_sel}. Si lo seguís, los vas a ver en «Mis activos» apenas se publiquen.")


REFERENCIAS = {"Merval (en pesos)": "^MERV", "S&P 500 (en dólares)": "^GSPC"}


def _tabla_comparacion_html(metricas: list[dict], periodo: str) -> str:
    """Tabla de rendimiento debajo del gráfico (en celular se desliza de costado; el nombre queda fijo)."""
    def pct(v, color=False):
        if v is None:
            return '<span class="napo-nd">s/d</span>'
        texto = f"{v:+.1f}%".replace(".", ",")
        clase = ("napo-up" if v >= 0 else "napo-down") if color else ""
        return f'<span class="{clase}">{texto}</span>'

    filas = "".join(
        f'<tr><td class="nom"><i style="background:{m["color"]}"></i>{html.escape(m["nombre"])}</td>'
        f'<td>{pct(m["rendimiento"], True)}</td><td>{pct(m["mejor"])}</td><td>{pct(m["peor"])}</td>'
        f'<td>{"s/d" if m["volatilidad"] is None else fmt_numero(m["volatilidad"], 1) + "%"}</td><td>{pct(m["caida_max"])}</td></tr>'
        for m in metricas
    )
    return (
        '<div class="napo-cmp-wrap" role="region" aria-label="Tabla de rendimiento comparado" tabindex="0">'
        '<table class="napo-cmp-tabla"><caption class="napo-sr">Rendimiento comparado</caption><thead><tr>'
        f'<th>Activo</th><th>Rendimiento {html.escape(periodo)}</th><th>Mejor momento</th><th>Peor momento</th>'
        '<th>Volatilidad anual</th><th>Caída máxima</th></tr></thead>'
        f'<tbody>{filas}</tbody></table></div>'
    )
PERIODOS_COMPARAR = {"1M": 31, "3M": 92, "6M": 183, "1A": 366}


def _cara_a_cara(a: str, b: str, df_a: pd.DataFrame, df_b: pd.DataFrame, rend: pd.DataFrame, periodo: str):
    """Dos empresas lado a lado: precio, variación del día y del período, sector y su última noticia."""
    from napo_actualidad import href_noticia

    def tarjeta(t, df):
        info, r = ACTIVOS[t], resumen_serie(df)
        if not r:
            return ""
        per = float(rend[t].dropna().iloc[-1]) if t in rend and not rend[t].dropna().empty else None
        nota = (noticias_del_activo(t, 1) or [None])[0]
        nota_html = (f'<a class="napo-cc-nota" href="{href_noticia(nota["id"])}" target="_self">📰 '
                     f'{html.escape(str(nota.get("home_title") or nota.get("title", "")))}</a>'
                     if nota and nota.get("id") else '<span class="napo-cc-nota vacia">Sin noticias publicadas</span>')
        def pct(v):
            return f'<b class="{"napo-up" if v >= 0 else "napo-down"}">{"▲" if v >= 0 else "▼"} {fmt_var(abs(v)).lstrip("+")}</b>'
        return (f'<div class="napo-cc"><a class="napo-cc-cab" href="{href_activo(t)}" target="_self">{avatar_html(t, 40)}'
                f'<div><b>{html.escape(t)}</b><span>{html.escape(info["nombre"])}</span></div></a>'
                f'<div class="napo-cc-precio">{fmt_pesos(r["ultimo"])}</div>'
                f'<div class="napo-cc-fila"><span>Último día</span>{pct(r["var"])}</div>'
                + (f'<div class="napo-cc-fila"><span>En {html.escape(periodo)}</span>{pct(per)}</div>' if per is not None else "")
                + f'<div class="napo-cc-fila"><span>Sector</span><b>{html.escape(info.get("sector", ""))}</b></div>{nota_html}</div>')
    caras = tarjeta(a, df_a) + tarjeta(b, df_b)
    if caras:
        st.markdown(f'<div class="napo-pag-t">Cara a cara</div><div class="napo-cc-grid">{caras}</div>', unsafe_allow_html=True)


PERIODOS_VS_DOLAR = {"Último mes": 31, "Últimos 3 meses": 92, "Último año": 366}


def rendimiento_vs_dolar(precio: pd.Series, dolar: pd.Series, dias: int) -> dict | None:
    """Rendimiento del activo en pesos, suba del dólar y rendimiento medido en dólares, en los últimos `dias`.
    None si el historial no cubre el período."""
    precio, dolar = precio.dropna(), dolar.dropna()
    if precio.empty or dolar.empty:
        return None
    precio = precio.copy()
    precio.index = pd.to_datetime(precio.index).tz_localize(None) if getattr(precio.index, "tz", None) else pd.to_datetime(precio.index)
    fin = precio.index.max()
    inicio = fin - pd.Timedelta(days=dias)
    if precio.index.min() > inicio + pd.Timedelta(days=5) or dolar.index.min() > inicio + pd.Timedelta(days=5):
        return None
    p0, p1 = float(precio[precio.index >= inicio].iloc[0]), float(precio.iloc[-1])
    d_hasta = dolar[dolar.index <= fin]
    d_desde = dolar[dolar.index <= inicio]
    if d_hasta.empty or d_desde.empty or not p0:
        return None
    d0, d1 = float(d_desde.iloc[-1]), float(d_hasta.iloc[-1])
    en_pesos, sube_dolar = (p1 / p0 - 1) * 100, (d1 / d0 - 1) * 100
    return {"pesos": en_pesos, "dolar": sube_dolar, "en_dolares": ((1 + en_pesos / 100) / (1 + sube_dolar / 100) - 1) * 100}


def _bloque_vs_dolar(ticker: str, df_activo: pd.DataFrame):
    """«¿Y medido en dólares?»: el rendimiento en pesos contra la suba del dólar CCL en 1 mes, 3 meses y 1 año."""
    dolares = historial_dolares()
    if dolares.empty or "CCL" not in dolares or df_activo.empty:
        return
    filas = [(n, rendimiento_vs_dolar(df_activo["Close"], dolares["CCL"], d)) for n, d in PERIODOS_VS_DOLAR.items()]
    filas = [(n, r) for n, r in filas if r]
    if not filas:
        return
    clase = lambda v: "sube" if v >= 0 else "baja"
    celdas = "".join(
        f'<div class="napo-conv-c" role="listitem"><small>{html.escape(n)}</small>'
        f'<b class="{clase(r["en_dolares"])}">{fmt_var(r["en_dolares"])}</b><span>medido en dólares CCL</span>'
        f'<span>En pesos: <em class="{clase(r["pesos"])}">{fmt_var(r["pesos"])}</em> · Dólar CCL: {fmt_var(r["dolar"])}</span></div>'
        for n, r in filas)
    with st.container(key="vs_dolar"):
        st.markdown(titulo_app(f"💵 ¿Y medido en dólares? {ticker} contra el dólar CCL"), unsafe_allow_html=True)
        st.markdown(f'<div class="napo-conv" role="list">{celdas}</div>', unsafe_allow_html=True)
        st.caption("Si el precio en pesos subió más que el dólar, medido en dólares subió; si subió menos, bajó. "
                   "Precio de cierre (Yahoo Finance) y dólar CCL de venta (ArgentinaDatos). Rendimientos pasados, no una recomendación.")


def _bloque_comparar(ticker: str, info: dict, df_activo: pd.DataFrame):
    """Rendimiento del activo contra el Merval, el S&P 500 u otro activo, en el mismo gráfico (todos desde 0%)."""
    st.markdown(titulo_app("¿Cuál rindió más? Comparalos"), unsafe_allow_html=True)
    col_ref, col_otro, col_per = st.columns([1.3, 1.2, 1.1])
    with col_ref:
        st.markdown('<div class="napo-etiqueta">Contra</div>', unsafe_allow_html=True)
        refs = st.pills("Contra", list(REFERENCIAS), selection_mode="multi", default=["Merval (en pesos)"],
                        key="cmp_refs", label_visibility="collapsed") if hasattr(st, "pills") else ["Merval (en pesos)"]
    with col_otro:
        st.markdown('<div class="napo-etiqueta">Otro activo (opcional)</div>', unsafe_allow_html=True)
        opciones = ["Ninguno"] + [t for t in ACTIVOS if t != ticker]
        otro = st.selectbox("Otro activo", opciones, key=f"cmp_otro_{ticker}", label_visibility="collapsed",
                            format_func=lambda t: t if t == "Ninguno" or ACTIVOS[t]["nombre"] == t else f"{t} · {ACTIVOS[t]['nombre']}")
    with col_per:
        periodo = selector_pildoras("Período", list(PERIODOS_COMPARAR), "cmp_periodo", "3M")

    series = {ticker: df_activo["Close"]}
    for nombre in (refs or [])[:2]:
        df_ref = serie_activo(cargar_historial(REFERENCIAS[nombre]), REFERENCIAS[nombre])
        if not df_ref.empty:
            series[nombre.split(" (")[0]] = df_ref["Close"]
    if otro != "Ninguno":
        df_otro = serie_activo(cargar_historial(ACTIVOS[otro]["yahoo"]), ACTIVOS[otro]["yahoo"])
        if not df_otro.empty:
            series[otro] = df_otro["Close"]
    series = dict(list(series.items())[:3])  # como mucho tres líneas: se leen bien en el celular
    corte = df_activo.index.max() - pd.Timedelta(days=PERIODOS_COMPARAR[periodo])
    rend = rendimiento_acumulado({n: s[s.index >= corte] for n, s in series.items()})
    if rend.empty or rend.shape[1] < 2:
        st.caption("No hay datos suficientes para comparar en este período. Probá con otro período o con otra referencia.")
        return
    from napo_componentes import descripcion_grafico
    descripcion_grafico(f"rendimiento acumulado de {', '.join(map(str, rend.columns))} en el período elegido. "
                        "Los números están en la tabla de abajo.")
    st.plotly_chart(grafico_comparacion(rend), width="stretch", theme=None,  # colores propios (claro/oscuro)
                    config={"displayModeBar": False, "scrollZoom": False})
    st.markdown(_tabla_comparacion_html(metricas_comparacion(rend), periodo), unsafe_allow_html=True)
    if otro != "Ninguno" and otro in rend.columns:
        _cara_a_cara(ticker, otro, df_activo, df_otro, rend, periodo)
    st.caption(
        "Cuánto subió o bajó cada uno desde el primer día del período (todos arrancan en 0%). "
        "El activo y el Merval están en pesos y el S&P 500 en dólares: con inflación y devaluación, lo que cotiza "
        "en pesos suele subir más en pesos. Es historia, no anticipa lo que va a pasar."
    )


def _filas_mercado(precios, tipo_sel: str = "Todos") -> pd.DataFrame:
    """Una fila por activo con precio, variación, volumen, amplitud y monto operado del último día."""
    filas = []
    for tk, datos_tk in ACTIVOS.items():
        if not _coincide_tipo(datos_tk["tipo"], tipo_sel):
            continue
        serie = serie_activo(precios, datos_tk["yahoo"])
        r = resumen_serie(serie)
        if r:
            cierres = serie["Close"] if not serie.empty else []
            var_semana = (float(cierres.iloc[-1]) / float(cierres.iloc[-6]) - 1) * 100 if len(cierres) >= 6 else r["var"]
            filas.append({
                "Var semana (%)": round(var_semana, 2),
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


def _lista_ranking(df: pd.DataFrame, columna: str, ascendente: bool, derecha, con_variacion: bool = True,
                   cantidad: int = 5) -> str:
    top = df.sort_values(columna, ascending=ascendente).head(cantidad)
    return lista_activos_html([
        dict(ticker=r["Ticker"], nombre=r["Activo"], detalle=f"{r['Ticker']} · {r['Tipo']}", derecha=derecha(r),
             var=r["Variación (%)"] if con_variacion else None)
        for _, r in top.iterrows()
    ])


PERIODOS_DOLAR = {"1 mes": 31, "3 meses": 92, "6 meses": 183, "1 año": 366}


def variacion_dolares(df, dias: int) -> list[dict]:
    """Para cada dólar: valor al inicio del período, último valor y variación %. Más la brecha con el oficial."""
    import pandas as pd
    if df is None or df.empty:
        return []
    tramo = df[df.index >= df.index.max() - pd.Timedelta(days=dias)]
    filas = []
    for nombre in tramo.columns:
        serie = tramo[nombre].dropna()
        if len(serie) < 2 or not serie.iloc[0]:
            continue
        ultimo = float(serie.iloc[-1])
        fila = {"nombre": nombre, "desde": float(serie.iloc[0]), "hasta": ultimo,
                "var": (ultimo / float(serie.iloc[0]) - 1) * 100, "fecha_desde": serie.index[0]}
        oficial = tramo["Oficial"].dropna() if "Oficial" in tramo else None
        if nombre != "Oficial" and oficial is not None and len(oficial) and float(oficial.iloc[-1]):
            fila["brecha"] = (ultimo / float(oficial.iloc[-1]) - 1) * 100
        filas.append(fila)
    return filas


def dolar_vs_inflacion(inflacion, dolares, meses: int = 12) -> dict | None:
    """Inflación acumulada de los últimos `meses` meses con dato y variación de cada dólar en esos mismos meses
    (último día con dato de cada mes). None si falta algo."""
    import pandas as pd
    if inflacion is None or len(inflacion) < meses or dolares is None or dolares.empty:
        return None
    tramo = inflacion.iloc[-meses:]
    acumulada = (float((1 + tramo / 100).prod()) - 1) * 100
    inicio, fin = tramo.index[0] - 1, tramo.index[-1]  # fin del mes anterior al primero → fin del último
    por_mes = dolares.groupby(dolares.index.to_period("M")).last()
    if inicio not in por_mes.index or fin not in por_mes.index:
        return None
    variaciones = {}
    for nombre in por_mes.columns:
        a, b = por_mes.loc[inicio, nombre], por_mes.loc[fin, nombre]
        if pd.notna(a) and pd.notna(b) and a:
            variaciones[nombre] = (float(b) / float(a) - 1) * 100
    if not variaciones:
        return None
    return {"inflacion": acumulada, "dolares": variaciones, "desde": tramo.index[0], "hasta": fin}


_MESES_CORTOS = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]


def _bloque_dolar_vs_inflacion():
    """«📊 Dólar vs. inflación»: barras con la inflación de 12 meses y la suba de cada dólar en el mismo período."""
    datos = dolar_vs_inflacion(inflacion_mensual(), historial_dolares())
    if not datos:
        return
    filas = [("Inflación", datos["inflacion"], "inf")] + [(f"Dólar {n}", v, "dol") for n, v in datos["dolares"].items()]
    tope = max(abs(v) for _, v, _ in filas) or 1
    barras = "".join(
        f'<div class="napo-vs-f {clase}"><span>{html.escape(n)}</span>'
        f'<div class="napo-vs-b"><i style="width:{max(2, abs(v) / tope * 100):.0f}%"></i></div><b>{f"{v:+.1f}%".replace(".", ",")}</b></div>'
        for n, v, clase in filas)
    d, h = datos["desde"], datos["hasta"]
    periodo = f"{_MESES_CORTOS[d.month - 1]} {d.year} a {_MESES_CORTOS[h.month - 1]} {h.year}"
    with st.container(key="dol_vs_inf"):
        st.markdown(titulo_app("📊 Dólar vs. inflación"), unsafe_allow_html=True)
        st.markdown(f'<div class="napo-vs"><div class="napo-vs-t">Últimos 12 meses con dato de inflación ({periodo})</div>{barras}</div>',
                    unsafe_allow_html=True)
        st.caption("Si un dólar subió menos que la inflación, en pesos se «abarató» frente a los precios; si subió más, se encareció. "
                   "Inflación: INDEC (vía ArgentinaDatos), acumulada mes a mes. Dólares: cotización de venta al cierre de cada mes. "
                   "Comparación informativa, no es una recomendación.")


_SIGLAS_BANCO = {"BBVA", "ICBC", "HSBC", "CMF", "BICA", "BNA", "CABA", "BIND", "VOII"}
_MINUSCULAS_BANCO = {"de", "la", "del", "y", "el", "los", "las"}


def nombre_banco(texto: str) -> str:
    """«BANCO DE LA NACION ARGENTINA» → «Banco de la Nacion Argentina» (siglas en mayúsculas, sin «S.A.»)."""
    texto = str(texto).upper().replace("INDUSTRIAL AND COMMERCIAL BANK OF CHINA (ARGENTINA)", "ICBC")
    sobran = {"S.A.", "S.A.U.", "SA", "SAU", "S.A", "LIMITADO", "COOPERATIVO", "LTDA.", "LTDA"}
    partes = [p for p in texto.split() if p not in sobran]
    palabras = []
    for i, p in enumerate(partes):
        if p.upper() in _SIGLAS_BANCO:
            palabras.append(p.upper())
        elif i and p.lower() in _MINUSCULAS_BANCO:
            palabras.append(p.lower())
        else:
            palabras.append(p.capitalize())
    acentos = {"Nacion": "Nación", "Cordoba": "Córdoba", "Credito": "Crédito", "Compania": "Compañía"}
    return " ".join(acentos.get(p, p) for p in palabras)


def interes_plazo_fijo(monto: float, tna: float, dias: int) -> float:
    """Interés simple de un plazo fijo tradicional: monto × TNA × días / 365 (sin impuestos)."""
    return monto * tna / 100 * dias / 365


BANCOS_CONOCIDOS = ("NACION ARGENTINA", "PROVINCIA DE BUENOS AIRES", "GALICIA", "SANTANDER", "BBVA", "MACRO", "ICBC",
                    "INDUSTRIAL AND COMMERCIAL", "CIUDAD DE BUENOS AIRES", "CREDICOOP", "PATAGONIA", "SUPERVIELLE",
                    "HIPOTECARIO", "BRUBANK", "COMAFI", "PROVINCIA DE CORDOBA", "HSBC", "NARANJA", "REBA")


def es_banco_conocido(entidad: str) -> bool:
    from napo_datos import _sin_acentos
    texto = _sin_acentos(entidad).upper()
    return any(b in texto for b in BANCOS_CONOCIDOS)


def _bloque_plazo_fijo():
    """«🏦 Plazo fijo y billeteras»: tasas de bancos conocidos (BCRA), billeteras virtuales (fondos de dinero, CNV)
    o todos los bancos, y cuánto da cada uno. Sin recomendar."""
    tasas = tasas_plazo_fijo()
    billeteras = tasas_billeteras()
    if not tasas and not billeteras:
        return
    with st.container(key="plazo_fijo"):
        st.markdown(titulo_app("🏦 Plazo fijo y billeteras"), unsafe_allow_html=True)
        vistas = [v for v, hay in (("🏦 Bancos conocidos", tasas), ("📱 Billeteras", billeteras), ("Todos los bancos", tasas)) if hay]
        vista = selector_pildoras("Ver", vistas, "pf_vista", vistas[0])
        c1, c2 = st.columns([1.2, 1], vertical_alignment="bottom")
        with c1:
            monto = st.number_input("Si ponés (en pesos)", min_value=0.0, value=1000000.0, step=100000.0, format="%.0f",
                                    key="pf_monto")
        with c2:
            dias = int(selector_pildoras("Plazo", ["30 días", "60 días", "90 días"], "pf_dias", "30 días").split()[0])
        monto = float(monto or 0)
        if vista == "📱 Billeteras":
            filas_datos = [(f["nombre"], f"Fondo: {f['fondo']}", f["tna"]) for f in billeteras]
            encabezado = "Billetera"
        else:
            elegidas = [t for t in tasas if vista == "Todos los bancos" or es_banco_conocido(t["entidad"])] or tasas
            filas_datos = [(nombre_banco(t["entidad"]), "", t["tna"]) for t in elegidas[:12 if vista == "Todos los bancos" else 10]]
            encabezado = "Banco"
        filas = "".join(
            f'<div class="napo-pf-f" role="listitem"><span class="n">{html.escape(n)}'
            + (f'<small>{html.escape(sub)}</small>' if sub else "") + '</span>'
            f'<span class="t">{fmt_numero(tna, 1)}% TNA</span>'
            f'<b>+{fmt_pesos(interes_plazo_fijo(monto, tna, dias))}</b></div>'
            for n, sub, tna in filas_datos)
        st.markdown(f'<div class="napo-pf">'
                    f'<div class="napo-pf-h" aria-hidden="true"><span>{encabezado}</span><span>Tasa</span><span>Ganás en {dias} días</span></div>'
                    f'<div role="list" aria-label="Tasas por entidad: tasa anual y cuánto ganás en {dias} días">{filas}</div></div>',
                    unsafe_allow_html=True)
        inflacion = inflacion_mensual()
        if filas_datos and len(inflacion):
            mes = inflacion.index[-1]
            mensual = max(t for _, _, t in filas_datos) * 30 / 365
            st.markdown(f'<div class="napo-tip">📏 La tasa más alta de esta lista equivale a <b>{fmt_numero(mensual, 2)}% por mes</b>; '
                        f'la última inflación mensual ({_MESES_CORTOS[mes.month - 1]} {mes.year}) fue '
                        f'<b>{fmt_numero(float(inflacion.iloc[-1]), 1)}%</b>.</div>', unsafe_allow_html=True)
        if vista == "📱 Billeteras":
            st.caption("Las billeteras invierten tu saldo en un fondo común de dinero: el rendimiento no es fijo, cambia día a día. "
                       "La tasa se estima con el valor de la cuotaparte de los dos últimos días con dato (CNV vía ArgentinaDatos). "
                       "Solo aparecen las billeteras cuyo fondo figura en esos datos. Información, no una recomendación.")
        else:
            st.caption("Plazo fijo tradicional en pesos, tasa para clientes. TNA = tasa nominal anual. Interés simple, antes de impuestos; "
                       "cada banco puede pedir montos mínimos o condiciones. Fuente: BCRA (vía ArgentinaDatos). "
                       "Información, no una recomendación.")


def _bloque_historial_dolar():
    """«💵 Cómo se movió el dólar»: gráfico (ArgentinaDatos) + cuánto subió cada uno y la brecha con el oficial."""
    df = historial_dolares()
    if df.empty:
        return
    from napo_graficos import grafico_dolares
    with st.container(key="hist_dolar"):
        st.markdown(titulo_app("💵 Cómo se movió el dólar"), unsafe_allow_html=True)
        periodo = selector_pildoras("Período", list(PERIODOS_DOLAR), "hist_dolar_per", "3 meses")
        dias = PERIODOS_DOLAR.get(periodo, 92)
        import pandas as pd
        tramo = df[df.index >= df.index.max() - pd.Timedelta(days=dias)]
        from napo_componentes import descripcion_grafico
        descripcion_grafico(f"precio de venta del dólar oficial, MEP, contado con liquidación y blue en el período elegido ({periodo}). "
                            "La variación de cada uno está en las tarjetas de abajo.")
        st.plotly_chart(grafico_dolares(tramo), width="stretch", theme=None, config={"displayModeBar": False})
        filas = variacion_dolares(df, dias)
        if filas:
            celdas = "".join(
                f'<div class="napo-conv-c" role="listitem"><small>Dólar {html.escape(f["nombre"])}</small>'
                f'<b>{fmt_pesos(f["hasta"])}</b>'
                f'<span class="{"sube" if f["var"] >= 0 else "baja"}">{fmt_var(f["var"])} en {html.escape(periodo)}</span>'
                + (f'<span>Brecha con el oficial: {fmt_numero(f["brecha"], 1)}%</span>' if "brecha" in f else "")
                + '</div>' for f in filas)
            st.markdown(f'<div class="napo-conv" role="list" aria-label="Variación de cada dólar">{celdas}</div>',
                        unsafe_allow_html=True)
        st.caption(f"Cotización de venta de cada día · Último dato: {df.index.max():%d/%m/%Y} · "
                   "La brecha es cuánto más caro está cada dólar que el oficial · Fuente: ArgentinaDatos.")


def conteo_termometro(variaciones) -> tuple[int, int, int]:
    """(suben, bajan, sin cambios): «sin cambios» = se movió menos de 0,05%."""
    vals = [float(v) for v in variaciones if v == v]
    suben = sum(1 for v in vals if v >= 0.05)
    bajan = sum(1 for v in vals if v <= -0.05)
    return suben, bajan, len(vals) - suben - bajan


def termometro_html(df, semana: bool = False) -> str:
    """«🌡️ Termómetro»: cuántas acciones y CEDEARs suben, bajan o quedan igual (de lo que se ve en el mapa)."""
    col = "Var semana (%)" if semana else "Variación (%)"
    if df is None or df.empty or col not in df:
        return ""
    suben, bajan, igual = conteo_termometro(df[col].tolist())
    total = suben + bajan + igual
    if not total:
        return ""
    pct = lambda n: n / total * 100
    cuando = "en la semana" if semana else _cuando_rueda()
    clima = ("Mayoría de subas" if suben > bajan * 1.5 else "Mayoría de bajas" if bajan > suben * 1.5 else "Día mixto")
    return (f'<div class="napo-termo" role="img" aria-label="{suben} suben, {bajan} bajan y {igual} sin cambios {cuando}">'
            f'<div class="napo-termo-t"><b>🌡️ {clima}</b><span>{total} activos {cuando}</span></div>'
            f'<div class="napo-termo-b"><i class="s" style="width:{pct(suben):.1f}%"></i><i class="i" style="width:{pct(igual):.1f}%"></i>'
            f'<i class="b" style="width:{pct(bajan):.1f}%"></i></div>'
            f'<div class="napo-termo-l"><span class="s">▲ Suben {suben}</span><span class="i">Sin cambios {igual}</span>'
            f'<span class="b">▼ Bajan {bajan}</span></div></div>')


def _cb_cerrar_indice():
    st.session_state.pop("_indice_pedido", None)


def pagina_indice(simbolo: str) -> bool:
    """Página propia de un índice (24/12): valor, variación del día, mes y año, gráfico de un año. True si se mostró."""
    from napo_config import INDICES_EXTRA, INDICES_MARQUESINA
    datos = next((x for x in INDICES_MARQUESINA + INDICES_EXTRA if x[1] == simbolo), None)
    if not datos:
        return False
    nombre, _, prefijo, decimales = datos
    from napo_componentes import pill_html
    st.button("← Volver a Mercado", key="ix_volver", on_click=_cb_cerrar_indice)
    st.session_state["_titulo_sub"] = nombre
    df = serie_activo(cargar_historial(simbolo), simbolo)
    if df is None or df.empty or len(df) < 2:
        _titulo_pagina(nombre, "")
        estado_vacio("Todavía no tenemos el historial de este índice",
                     "La fuente no lo está dando ahora. Probá en un rato o mirá los otros índices.", "📉")
        return True
    r = resumen_serie(df)
    ultimo = df["Close"].iloc[-1]

    def desde(dias):
        previo = df[df.index <= df.index.max() - pd.Timedelta(days=dias)]
        return (ultimo / previo["Close"].iloc[-1] - 1) * 100 if not previo.empty else None

    _titulo_pagina(nombre, "Historial del último año, con datos de Yahoo Finance (pueden tener demora).")
    filas = [("Hoy", r["var"] if r else None), ("Último mes", desde(30)), ("Últimos 3 meses", desde(91)),
             ("Último año", desde(365))]
    celdas = "".join(f'<div class="napo-ixp-c"><small>{html.escape(t)}</small>{pill_html(v) if v is not None else "—"}</div>'
                     for t, v in filas)
    st.markdown(f'<div class="napo-ixp"><b class="napo-ixp-v">{html.escape(prefijo)}{fmt_numero(ultimo, decimales)}</b>'
                f'<div class="napo-ixp-fila">{celdas}</div></div>', unsafe_allow_html=True)
    rango = selector_pildoras("Período", list(RANGOS), "ix_rango", "1A")
    tramo = recortar_rango(df, rango or "1A")
    from napo_componentes import descripcion_grafico
    descripcion_grafico(f"Gráfico de {nombre} en el período elegido. Las variaciones están escritas arriba.")
    st.plotly_chart(grafico_precio(tramo, "Línea"), theme=None, width="stretch", config={"displayModeBar": False})
    st.caption("Lepo informa, no recomienda. Rendimientos pasados no aseguran rendimientos futuros.")
    return True


def tab_ranking(precios):
    """Solapa 2: heatmap y rankings del día."""
    if st.session_state.get("_indice_pedido") and pagina_indice(st.session_state["_indice_pedido"]):
        return
    _titulo_pagina("Mercado hoy", "Cómo se mueven las acciones y CEDEARs, agrupados por sector.")
    indices = indices_html(precios)
    if indices:
        st.markdown(titulo_app("Cómo vienen los índices hoy"), unsafe_allow_html=True)
        st.markdown(indices, unsafe_allow_html=True)
        st.caption("Valor y variación del día · línea: último mes · Fuente: Yahoo Finance, con posible demora.")
    tipo_sel = selector_pildoras("Mostrar", FILTROS_TIPO, "rank_tipo", "Todos")

    df_rend = _filas_mercado(precios, tipo_sel)
    if df_rend.empty:
        estado_vacio("Mercado sin datos por ahora", "No pudimos traer los precios del mercado. Probá recargar en unos minutos.", "📉")
        _bloques_pesos_y_dolar()
        return
    df_rend = df_rend.sort_values("Variación (%)", ascending=False).reset_index(drop=True)

    st.markdown(f'<div class="napo-frescura">{_frescura_html(precios)}</div>', unsafe_allow_html=True)
    st.markdown(termometro_html(df_rend, semana=_es_finde() and "Var semana (%)" in df_rend), unsafe_allow_html=True)
    st.markdown(leyenda_heatmap_html(), unsafe_allow_html=True)
    with st.container(key="rank_vista"):
        vista = selector_pildoras("Ordenar el mapa", ["📈 Por variación", "💰 Por monto operado"], "rank_mapa", "📈 Por variación")
    por_monto = vista == "💰 Por monto operado"
    st.markdown(mosaico_calor_html(df_rend, "monto" if por_monto else "variacion"), unsafe_allow_html=True)
    st.caption("Variación diaria vs. cierre anterior · Agrupado por sector · "
               + ("Los casilleros más grandes son los de mayor monto operado del día (no la capitalización)"
                  if por_monto else "Dentro de cada sector, de la que más sube a la que más baja; más grande = se movió más")
               + " · Fuente: Yahoo Finance, con posible demora.")

    precio = lambda r: fmt_pesos(r["Último"])
    semana = _es_finde() and "Var semana (%)" in df_rend
    df_top = df_rend.assign(**{"Variación (%)": df_rend["Var semana (%)"]}) if semana else df_rend  # el finde: la semana
    cuando = "en la semana" if semana else "hoy"
    TOPS = {
        "📈 Suben más": (f"Las que más subieron {cuando}" + (" (últimas 5 ruedas)." if semana else "."),
                        lambda: _lista_ranking(df_top, "Variación (%)", False, precio, cantidad=10)),
        "📉 Bajan más": (f"Las que más bajaron {cuando}" + (" (últimas 5 ruedas)." if semana else "."),
                        lambda: _lista_ranking(df_top, "Variación (%)", True, precio, cantidad=10)),
        "💰 Más operadas": ("Las que movieron más plata en la última rueda (precio por volumen).",
                           lambda: _lista_ranking(df_rend, "Monto (M $)", False, lambda r: f"$ {fmt_numero(r['Monto (M $)'], 0)} M",
                                                 cantidad=10)),
        "↕ Más movimiento": ("Diferencia entre el precio más alto y el más bajo de la rueda, en %. No indica si cerró arriba o abajo.",
                            lambda: _lista_ranking(df_rend, "Amplitud (%)", False, lambda r: f"↕ {fmt_pct(r['Amplitud (%)'])}",
                                                   con_variacion=False, cantidad=10)),
    }
    st.markdown(titulo_app("Lo que más se movió en la semana" if semana else "Los que más se movieron hoy"), unsafe_allow_html=True)
    with st.container(key="rank_tops"):
        top = selector_pildoras("Ver", list(TOPS), "rank_top", "📈 Suben más")
    explicacion, armar = TOPS.get(top, TOPS["📈 Suben más"])
    st.caption(explicacion)
    st.markdown(armar(), unsafe_allow_html=True)
    st.caption("Las 10 primeras · tocá cualquiera para ver su ficha.")

    with st.expander("📋 Ver tabla completa del mercado", expanded=False):
        buscado = st.text_input("Buscar en la tabla", key="rank_buscar", placeholder="Empresa, ticker o sector: YPF, banco, Nvidia…")
        tabla = df_rend
        if buscado.strip():
            from napo_buscador import normalizar
            q = normalizar(buscado)
            tabla = df_rend[df_rend.apply(lambda r: q in normalizar(f"{r['Ticker']} {r.get('Activo', '')} "
                                                                       f"{ACTIVOS.get(r['Ticker'], {}).get('sector', '')}"), axis=1)]
        if tabla.empty:
            st.caption("No hay activos que coincidan con esa búsqueda. Probá con el ticker (YPF), el nombre (Galicia) o un sector (Energía).")
        else:
            st.caption(f"{len(tabla)} {'activo' if len(tabla) == 1 else 'activos'} · tocá uno para ver su ficha.")
            from napo_datos import obtener_dolares
            ccl_hoy = ((obtener_dolares() or {}).get("contadoconliqui") or {}).get("venta")
            st.markdown(tabla_mercado_html(tabla, ccl_hoy), unsafe_allow_html=True)
            if ccl_hoy:
                st.caption(f"US$ = precio en pesos dividido por el dólar CCL de hoy ($ {fmt_numero(float(ccl_hoy), 2)}, DolarApi): "
                           "una equivalencia de referencia.")
    _bloques_pesos_y_dolar()


def _bloques_pesos_y_dolar():
    """Abajo de las acciones (pedido de Emiliano): dólar, dólar vs. inflación, inflación, plazo fijo y riesgo país."""
    _bloque_historial_dolar()
    _bloque_dolar_vs_inflacion()
    _bloque_calculadora_inflacion()
    _bloque_plazo_fijo()
    _bloque_riesgo_pais()


def ajustar_por_inflacion(monto: float, inflacion, desde) -> tuple[float, float] | None:
    """(monto de hoy, inflación acumulada %) de `monto` pesos de fin del mes `desde` (Period) al último mes con dato."""
    if inflacion is None or not len(inflacion) or desde not in inflacion.index or desde >= inflacion.index[-1]:
        return None
    tramo = inflacion[inflacion.index > desde]
    factor = float((1 + tramo / 100).prod())
    return monto * factor, (factor - 1) * 100


def _bloque_calculadora_inflacion():
    """«🧮 ¿Cuánto valen hoy tus pesos de antes?» con la inflación del INDEC."""
    inflacion = inflacion_mensual()
    if len(inflacion) < 3:
        return
    meses = list(inflacion.index[:-1])[::-1][:60]  # hasta 5 años para atrás, del más nuevo al más viejo
    etiqueta = lambda m: f"{_MESES_CORTOS[m.month - 1]} {m.year}"
    ultimo = inflacion.index[-1]
    with st.container(key="calc_inflacion"):
        st.markdown(titulo_app("🧮 ¿Cuánto valen hoy tus pesos de antes?"), unsafe_allow_html=True)
        c1, c2 = st.columns(2)
        with c1:
            monto = st.number_input("Un precio o un monto en pesos", min_value=0.0, value=10000.0, step=1000.0, format="%.0f",
                                    key="ci_monto")
        with c2:
            desde = st.selectbox("De fines de…", meses, index=min(11, len(meses) - 1), format_func=etiqueta, key="ci_desde")
        r = ajustar_por_inflacion(float(monto or 0), inflacion, desde)
        if r:
            hoy, acumulada = r
            st.markdown(
                f'<div class="napo-ci"><div><small>En {html.escape(etiqueta(desde))}</small><b>{fmt_pesos(float(monto or 0))}</b></div>'
                f'<div class="napo-ci-flecha" aria-hidden="true">→</div>'
                f'<div><small>Equivale a ({html.escape(etiqueta(ultimo))})</small><b>{fmt_pesos(hoy)}</b></div>'
                f'<div class="napo-ci-inf"><small>Inflación acumulada</small><b>{fmt_var(acumulada)}</b></div></div>',
                unsafe_allow_html=True)
        st.caption("Lo que costaba ese monto, actualizado por inflación mes a mes hasta el último dato del INDEC "
                   "(vía ArgentinaDatos). Sirve para comparar precios o sueldos en el tiempo.")


def _bloque_riesgo_pais():
    """«📉 Riesgo país»: cómo se movió en el último año."""
    serie = historial_riesgo_pais()
    if len(serie) < 10:
        return
    from napo_graficos import grafico_riesgo_pais
    import pandas as pd
    with st.container(key="hist_riesgo"):
        st.markdown(titulo_app("📉 Cómo se movió el riesgo país"), unsafe_allow_html=True)
        periodo = selector_pildoras("Período", list(PERIODOS_DOLAR), "rp_per", "1 año")
        dias = PERIODOS_DOLAR.get(periodo, 366)
        tramo = serie[serie.index >= serie.index.max() - pd.Timedelta(days=dias)]
        if len(tramo) < 2:
            return
        ini, fin = float(tramo.iloc[0]), float(tramo.iloc[-1])
        dif = fin - ini
        st.markdown(f'<div class="napo-conv" role="list">'
                    f'<div class="napo-conv-c" role="listitem"><small>Hoy</small><b>{fmt_numero(fin, 0)} pb</b><span>Dato del {tramo.index[-1]:%d/%m/%Y}</span></div>'
                    f'<div class="napo-conv-c" role="listitem"><small>Hace {html.escape(periodo)}</small><b>{fmt_numero(ini, 0)} pb</b>'
                    f'<span class="{"baja" if dif > 0 else "sube"}">{"+" if dif > 0 else "−"}{fmt_numero(abs(dif), 0)} puntos</span></div>'
                    f'<div class="napo-conv-c" role="listitem"><small>Mínimo del período</small><b>{fmt_numero(float(tramo.min()), 0)} pb</b>'
                    f'<span>{tramo.idxmin():%d/%m/%Y}</span></div>'
                    f'<div class="napo-conv-c" role="listitem"><small>Máximo del período</small><b>{fmt_numero(float(tramo.max()), 0)} pb</b>'
                    f'<span>{tramo.idxmax():%d/%m/%Y}</span></div></div>', unsafe_allow_html=True)
        from napo_componentes import descripcion_grafico
        descripcion_grafico(f"riesgo país en el período elegido ({periodo}). El valor de hoy, el del comienzo, el mínimo "
                            "y el máximo están en las tarjetas de arriba.")
        st.plotly_chart(grafico_riesgo_pais(tramo), width="stretch", theme=None, config={"displayModeBar": False})
        st.caption("Puntos básicos: 100 puntos = 1% de tasa extra que el mercado le pide a la Argentina frente a los bonos de EE.UU. "
                   "Cuando baja, el mercado ve menos riesgo. Fuente: ArgentinaDatos.")


def _vaciar_seguimiento():
    ss = st.session_state
    ss["seguimiento_base"] = lista_vacia()
    ss["seguimiento_v"] = ss.get("seguimiento_v", 0) + 1
    ss["activos_seguidos"] = []


def _cookie(nombre: str) -> str:
    """Valor de una cookie del navegador (la lista de la visita anterior); vacío si no hay."""
    try:
        from urllib.parse import unquote
        return unquote(str(st.context.cookies.get(nombre) or ""))
    except Exception:
        return ""


def inicializar_seguimiento():
    """Inicializa la lista y migra automáticamente el estado antiguo de Mi cartera."""
    ss = st.session_state
    if "_ultima_visita" not in ss:  # para avisar qué hay de nuevo desde la vez anterior (cookie napo_ult, ISO)
        ss["_ultima_visita"] = _cookie("napo_ult")[:32]
    if "seguimiento_base" not in ss:
        legado = ss.get("cartera_base", ss.get("cartera"))
        if legado is None:  # la lista guardada en el link: ?mis=YPF,GGAL; si no hay, la de la última visita (cookie)
            del_link = [t for t in str(st.query_params.get("mis", "")).split(",") if t.strip()]
            if not del_link and "mis" not in st.query_params:
                del_link = [t for t in _cookie("napo_mis").split(",") if t.strip()]
            legado = del_link or None
        migrada, avisos = limpiar_lista(legado, list(ACTIVOS))
        ss["seguimiento_base"] = migrada
        if avisos:
            ss["seguimiento_avisos"] = avisos
    ss.setdefault("seguimiento_v", 0)
    ss.setdefault("activos_seguidos", ss["seguimiento_base"]["ticker"].tolist())
    if "listas" not in ss:  # listas con nombre guardadas en el link: ?listas=Energía:YPF,PAMP|Para mirar:NVDA
        try:
            ss["listas"] = leer_listas(st.query_params.get("listas", "") or _cookie("napo_listas"), ACTIVOS)
        except Exception:
            ss["listas"] = {}


POPULARES = ["YPF", "GGAL", "PAMP", "MELI", "AAPL", "NVDA", "SPY", "KO"]
# 24/12: para arrancar la lista de un toque, por grupo (agrupados por sector, no es una recomendación)
GRUPOS_RAPIDOS = [
    ("🏦 Bancos argentinos", ["GGAL", "BMA", "BBAR", "SUPV"]),
    ("⚡ Energía argentina", ["YPF", "PAMP", "VIST", "TGSU2"]),
    ("💻 Tecnología de EE. UU.", ["AAPL", "NVDA", "MSFT", "GOOGL"]),
    ("📊 Índices (ETF)", ["SPY", "QQQ", "EWZ"]),
]  # accesos rápidos (siempre visibles en Mis activos)


EN_SEGUIMIENTO = "En seguimiento"  # lista fija: activos que mirás pero no tenés
MIS_ACTIVOS = "Mis activos"  # vista fija: todo lo que seguís menos lo que está «En seguimiento»


def _destino_elegido() -> str:
    """A qué lista va lo que se agrega desde Mis activos (el selector al lado del buscador)."""
    return EN_SEGUIMIENTO if st.session_state.get("seg_destino") == "👀 En seguimiento" else MIS_ACTIVOS


def _cb_seguir(ticker: str, destino: str | None = None):
    """Suma un activo con un toque. destino=«En seguimiento» lo pone en esa lista; si no, va a «Mis activos»."""
    ss = st.session_state
    inicializar_seguimiento()
    actuales = ss["seguimiento_base"]["ticker"].tolist()
    if ticker in ACTIVOS and destino == EN_SEGUIMIENTO:
        seg = ss.setdefault("listas", {}).setdefault(EN_SEGUIMIENTO, [])
        if ticker not in seg:
            seg.append(ticker)
    elif ticker in ACTIVOS and destino == MIS_ACTIVOS and ticker in ss.get("listas", {}).get(EN_SEGUIMIENTO, []):
        ss["listas"][EN_SEGUIMIENTO].remove(ticker)  # pasa de «En seguimiento» a «Mis activos»
    if ticker not in ACTIVOS or ticker in actuales:
        if destino:
            ss["_toast"] = f"✅ {ticker} quedó en «{destino}»."
        return
    combinada, _ = limpiar_lista(actuales + [ticker], list(ACTIVOS))
    ss["seguimiento_base"] = combinada
    ss["seguimiento_v"] = ss.get("seguimiento_v", 0) + 1
    ss["activos_seguidos"] = combinada["ticker"].tolist()
    ss["_toast"] = f"✅ Agregaste {ticker} a «{destino or MIS_ACTIVOS}»."


def _cb_dejar_de_seguir(ticker: str):
    ss = st.session_state
    inicializar_seguimiento()
    quedan = [t for t in ss["seguimiento_base"]["ticker"].tolist() if t != ticker]
    combinada, _ = limpiar_lista(quedan, list(ACTIVOS))
    ss["seguimiento_base"] = combinada
    ss["seguimiento_v"] = ss.get("seguimiento_v", 0) + 1
    ss["activos_seguidos"] = combinada["ticker"].tolist()
    ss["_toast"] = f"Dejaste de seguir {ticker}."


def guardar_lista_en_link():
    """Deja la lista de «Mis activos» en el link (?mis=...), así sobrevive a recargas y favoritos.

    Se llama al final de cada corrida de app.py, cuando ya se aplicaron todos los cambios.
    No es un dato personal: es la misma lista que la persona ve en pantalla, y no sale de su navegador.
    """
    ss = st.session_state
    if "activos_seguidos" not in ss:
        return
    valor = ",".join(ss["activos_seguidos"])
    # las listas con nombre solo guardan activos que seguís (si dejaste de seguir uno, sale de sus listas)
    seguidos = set(ss["activos_seguidos"])
    ss["listas"] = {n: [t for t in ts if t in seguidos] for n, ts in ss.get("listas", {}).items()}
    ss["listas"] = {n: ts for n, ts in ss["listas"].items() if ts}
    listas = escribir_listas(ss["listas"])
    from datetime import datetime as _dt, timezone as _tz
    ss["_guardar_en_navegador"] = {"napo_mis": valor, "napo_listas": listas,  # también queda para la próxima visita
                                   "napo_ult": _dt.now(_tz.utc).isoformat(timespec="seconds")}
    if ss.get("_tip_app_visto"):
        ss["_guardar_en_navegador"]["napo_tip_app"] = "1"
    if ss.get("_cookies_ok"):
        ss["_guardar_en_navegador"]["napo_cookies"] = "1"
    if ss.get("_datos_ahora"):  # MEP, Merval y riesgo país de esta visita, para «Desde tu última visita»
        ss["_guardar_en_navegador"]["napo_datos"] = ss["_datos_ahora"]
    if ss.get("_juego", {}).get("fecha"):  # racha y aciertos de «La pregunta del día»
        ss["_guardar_en_navegador"]["napo_racha"] = escribir_juego(ss["_juego"])
    try:
        for clave, texto in (("mis", valor), ("listas", listas)):
            if texto and texto != st.query_params.get(clave, ""):
                st.query_params[clave] = texto
            elif not texto and clave in st.query_params:
                del st.query_params[clave]
    except Exception:
        pass  # si esta versión de Streamlit no deja tocar el link, la lista sigue andando durante la visita


def _cb_agregar_activo(prefijo: str):
    """Agrega un ticker a la lista de seguimiento, sin cantidades ni costos."""
    ss = st.session_state
    inicializar_seguimiento()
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


def _cb_agregar_desde_buscador(clave: str, con_destino: bool = False):
    ticker = st.session_state.get(clave)
    if ticker:
        _cb_seguir(ticker, _destino_elegido() if con_destino else None)
    st.session_state[clave] = None  # el buscador queda vacío, listo para el próximo


def _form_agregar(prefijo: str, con_destino: bool = False, etiqueta: str = "Buscá un activo para seguir"):
    """Buscador para seguir un activo: se escribe el nombre o el ticker y se agrega al elegirlo.
    Los activos que ya seguís no aparecen (no se puede seguir dos veces el mismo)."""
    seguidos = set(st.session_state.get("activos_seguidos", []))
    opciones = [t for t in ACTIVOS if t not in seguidos]
    clave = f"{prefijo}_nuevo_ticker"
    st.selectbox(
        etiqueta, opciones, index=None, key=clave, on_change=_cb_agregar_desde_buscador, args=(clave, con_destino),
        placeholder="Escribí una empresa o un ticker: Nvidia, YPF, Galicia…",
        format_func=lambda t: f"{t} · {ACTIVOS[t]['nombre']} ({ACTIVOS[t]['tipo']})",
    )


def _cb_seguir_grupo(tickers: list[str], nombre: str):
    for t in tickers:
        _cb_seguir(t)
    st.session_state["_toast"] = f"⭐ Listo: sumaste {', '.join(tickers)} a Mis activos."


def _accesos_rapidos(prefijo: str, con_destino: bool = False):
    """Activos populares con un toque. Los que ya seguís se muestran con ✓ y no se pueden volver a agregar."""
    seguidos = set(st.session_state.get("activos_seguidos", []))
    if not seguidos:  # lista vacía: también por grupo, de un toque
        st.markdown('<div class="napo-etiqueta">Arrancá con un grupo</div>', unsafe_allow_html=True)
        with st.container(key=f"{prefijo}_grupos", horizontal=True, gap="small"):
            for nombre, tickers in GRUPOS_RAPIDOS:
                validos = [t for t in tickers if t in ACTIVOS]
                st.button(nombre, key=f"{prefijo}_grupo_{validos[0]}", on_click=_cb_seguir_grupo, args=(validos, nombre),
                          help="Suma " + ", ".join(validos))
    st.markdown('<div class="napo-etiqueta">Los más seguidos</div>', unsafe_allow_html=True)
    with st.container(key=f"{prefijo}_populares"):
        cols = st.columns(len(POPULARES))
        for col, ticker in zip(cols, POPULARES):
            with col:
                ya = ticker in seguidos
                if ya:  # tocarlo de nuevo lo saca de la lista
                    st.button(f"✓ {ticker}", key=f"{prefijo}_popya_{ticker}", on_click=_cb_dejar_de_seguir, args=(ticker,),
                              help=f"Ya seguís {ACTIVOS[ticker]['nombre']}. Tocá para sacarlo de tu lista.", width="stretch")
                else:
                    st.button(f"+ {ticker}", key=f"{prefijo}_pop_{ticker}", on_click=_cb_seguir,
                              args=(ticker, _destino_elegido() if con_destino else None), help=ACTIVOS[ticker]["nombre"],
                              width="stretch")
    if prefijo == "seg" and seguidos:  # todo lo que seguís, con una ✕ para sacarlo
        st.markdown('<div class="napo-etiqueta">Tu lista · tocá ✕ para sacar un activo</div>', unsafe_allow_html=True)
        with st.container(key="seg_quitar"):
            orden = [t for t in st.session_state.get("activos_seguidos", []) if t in ACTIVOS]
            cols = st.columns(min(8, max(1, len(orden))))
            for i, ticker in enumerate(orden):
                with cols[i % len(cols)]:
                    st.button(f"{ticker}  ✕", key=f"seg_quitar_{ticker}", on_click=_cb_dejar_de_seguir, args=(ticker,),
                              help=f"Dejar de seguir {ACTIVOS[ticker]['nombre']}", width="stretch")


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


# Colores para la distribución: paleta categórica validada para daltonismo, sin verde ni rojo (en Lepo son suba y baja).
COLORES_DISTRIBUCION = ["#4058F2", "#E76624", "#00A888", "#D28E05", "#E24D8B", "#8B7CF0"]
COLOR_OTROS = "#94A3B8"
PERIODOS_LISTA = {"1M": 31, "3M": 92, "YTD": None, "12M": 366}


def _distribucion_html(titulo: str, partes: list) -> str:
    """Barra segmentada + lista con nombre, cantidad y % (el nombre nunca depende solo del color)."""
    if not partes:
        return ""
    colores = []
    for i, (nombre, _, _) in enumerate(partes):
        colores.append(COLOR_OTROS if nombre == "Otros" else COLORES_DISTRIBUCION[i % len(COLORES_DISTRIBUCION)])
    barra = "".join(f'<i style="width:{pct:.2f}%;background:{c}" title="{html.escape(n)} {pct:.0f}%"></i>'
                    for (n, _, pct), c in zip(partes, colores))
    filas = "".join(
        f'<div class="napo-dist-fila"><span class="napo-dist-n"><i style="background:{c}"></i>{html.escape(n)}</span>'
        f'<span class="napo-dist-c">{k} {"activo" if k == 1 else "activos"}</span><b>{fmt_numero(pct, 0)}%</b></div>'
        for (n, k, pct), c in zip(partes, colores)
    )
    return (f'<div class="napo-dist"><div class="napo-dc-t">{html.escape(titulo)}</div>'
            f'<div class="napo-dist-barra" role="img" aria-label="{html.escape(titulo)}">{barra}</div>{filas}</div>')


def en_dolares(precio: pd.Series, dolar: pd.Series) -> pd.Series:
    """Precio en pesos dividido por el dólar de ese día (o el último anterior con dato)."""
    precio = precio.dropna()
    if precio.empty or dolar is None or dolar.dropna().empty:
        return pd.Series(dtype=float)
    indice = pd.to_datetime(precio.index)
    if getattr(indice, "tz", None) is not None:
        indice = indice.tz_localize(None)
    dia = indice.normalize()
    cotiz = dolar.dropna().sort_index()
    cotiz.index = pd.to_datetime(cotiz.index).normalize()
    alineado = cotiz.reindex(cotiz.index.union(dia)).ffill().reindex(dia)
    salida = pd.Series(precio.values / alineado.values, index=precio.index)
    return salida.replace([float("inf")], float("nan")).dropna()


def _bloque_lista_en_numeros(tickers: list[str]):
    """«¿Cómo les fue a tus activos?»: cada activo con su propio rendimiento en el período (sin montos ni pesos).

    No se arma una «cartera»: cada persona tiene cantidades distintas. El promedio simple queda como dato aparte."""
    if len(tickers) < 2:
        return
    st.markdown(titulo_app("¿Cómo les fue a tus activos?"), unsafe_allow_html=True)
    col_per, col_mon, col_sel = st.columns([1, 1, 1.6], vertical_alignment="bottom")
    with col_per:
        periodo = selector_pildoras("Período", list(PERIODOS_LISTA), "lista_periodo", "3M")
    with col_mon:
        ccl = historial_dolares()
        monedas = ["En pesos", "En dólares CCL"] if not ccl.empty and "CCL" in ccl else ["En pesos"]
        moneda = selector_pildoras("Medido", monedas, "lista_moneda", "En pesos")
    with col_sel:
        elegidos = st.multiselect("Elegí qué activos ver", tickers[:15], default=tickers[:6], key="lista_elegidos",
                                  format_func=lambda t: f"{t} · {ACTIVOS[t]['nombre']}", placeholder="Elegí uno o más")
    if not elegidos:
        st.caption("Elegí al menos un activo para ver cómo le fue.")
        return
    series = {}
    for t in elegidos:
        df = serie_activo(cargar_historial(ACTIVOS[t]["yahoo"]), ACTIVOS[t]["yahoo"])
        if not df.empty:
            series[t] = df["Close"]
    if series:
        fin = max(s_.index.max() for s_ in series.values())
        dias = PERIODOS_LISTA[periodo]
        desde = pd.Timestamp(year=fin.year, month=1, day=1) if dias is None else fin - pd.Timedelta(days=dias)
        series = {t: s_[s_.index >= desde] for t, s_ in series.items()}
        if moneda == "En dólares CCL":
            series = {t: en_dolares(s_, ccl["CCL"]) for t, s_ in series.items()}
            series = {t: s_ for t, s_ in series.items() if len(s_) >= 2}
    base = rendimiento_lista(series)
    if base.empty:
        st.caption("No hay precios suficientes para este período. Probá con otro período"
                   + (" o pasá a «En pesos»." if moneda == "En dólares CCL" else "."))
        return
    activos = (base.drop(columns="Tu lista").iloc[-1] - 100).sort_values(ascending=False)
    textos_periodo = {"1M": "en el último mes", "3M": "en los últimos 3 meses", "YTD": "en lo que va del año",
                      "12M": "en los últimos 12 meses"}
    col_panel, col_graf = st.columns([1, 1.9], gap="large")
    with col_panel:
        tope = max(abs(float(activos.max())), abs(float(activos.min())), 1e-9)
        barras = "".join(
            f'<div class="napo-rk-fila"><span class="napo-rk-t">{html.escape(t)}</span>'
            f'<span class="napo-rk-barra"><i class="{"up" if v >= 0 else "down"}" style="width:{abs(v) / tope * 100:.0f}%"></i></span>'
            f'<b class="{"napo-up" if v >= 0 else "napo-down"}">{fmt_var(float(v))}</b></div>'
            for t, v in activos.items())
        promedio = float(base["Tu lista"].iloc[-1]) - 100
        st.markdown(
            '<div class="napo-lista-panel">'
            f'<small class="napo-lista-k">Cada activo {textos_periodo.get(periodo, "")}'
            f'{" · en dólares CCL" if moneda == "En dólares CCL" else ""}</small>'
            f'<small class="napo-lista-sub">Desde el {base.index[0].strftime("%d/%m/%Y")} · '
            f'{int((activos > 0).sum())} de {len(activos)} suben</small>'
            f'<div class="napo-rk">{barras}</div>'
            f'<div class="napo-lista-prom"><span>Promedio simple</span><b class="{"napo-up" if promedio >= 0 else "napo-down"}">'
            f'{fmt_var(promedio)}</b></div>'
            '<small class="napo-lista-sub">Como si tuvieras lo mismo en cada uno. Tu cartera real depende de cuánto '
            'tengas de cada activo.</small>'
            '</div>', unsafe_allow_html=True)
    with col_graf:
        serie = base[list(activos.index)] - 100  # una línea por activo, de la que mejor le fue a la que peor
        from napo_componentes import descripcion_grafico
        descripcion_grafico("una línea por cada activo de tu lista con cuánto subió o bajó en el período. "
                            "Los porcentajes están en la lista de al lado.")
        st.plotly_chart(grafico_comparacion(serie), width="stretch", theme=None,
                        config={"displayModeBar": False, "scrollZoom": False}, key="graf_lista")
    st.caption(("Rendimiento de cada activo medido en dólares CCL (precio en pesos dividido por el dólar CCL de cada día)"
                if moneda == "En dólares CCL" else "Rendimiento de cada activo en pesos")
               + ", en el período elegido. No usa montos ni cantidades.")
    try:  # la lista como imagen para historias (sin montos ni cantidades)
        from datetime import datetime as _dt

        from napo_imagen import _cb_imagen, imagen_lista
        nombres_periodo = {"1M": "Último mes", "3M": "Últimos 3 meses", "YTD": "En lo que va del año", "12M": "Últimos 12 meses"}
        from napo_componentes import al_tocar
        filas_img = [(t, float(v)) for t, v in activos.items()]
        aclaracion_img = f"{nombres_periodo.get(periodo, '')} · {'en dólares CCL' if moneda == 'En dólares CCL' else 'en pesos'}"
        png = al_tocar(lambda: imagen_lista("Así le fue a mi lista", filas_img, _dt.now(TZ_ARG), aclaracion_img))
        st.download_button("📸 Compartí cómo le fue a tu lista", png, file_name="lepo-mi-lista.png", mime="image/png",
                           key="img_lista", on_click=_cb_imagen, args=("lista",),
                           help="Imagen para historias con el rendimiento de cada activo. No muestra montos ni cantidades.")
    except Exception:
        pass
    col_s, col_t = st.columns(2, gap="large")
    with col_s:
        st.markdown(_distribucion_html("Por sector", distribucion(tickers, ACTIVOS, "sector")), unsafe_allow_html=True)
    with col_t:
        st.markdown(_distribucion_html("Por tipo de activo", distribucion(tickers, ACTIVOS, "tipo")), unsafe_allow_html=True)


def _cb_crear_lista():
    ss = st.session_state
    nombre = nombre_lista(ss.get("nl_nombre", ""))
    elegidos = [t for t in ss.get("nl_activos", []) if t in ACTIVOS]
    if not nombre or not elegidos:
        ss["_toast"] = "⚠️ Poné un nombre y elegí al menos un activo."
        return
    if nombre in ss.get("listas", {}) or nombre in ("Todos", MIS_ACTIVOS, EN_SEGUIMIENTO):
        ss["_toast"] = f"⚠️ Ya tenés una lista «{nombre}»."
        return
    if len(ss.get("listas", {})) >= MAX_LISTAS:
        ss["_toast"] = f"⚠️ Podés tener hasta {MAX_LISTAS} listas."
        return
    for t in elegidos:  # lo que se agrega a una lista, también se sigue
        _cb_seguir(t)
    ss.setdefault("listas", {})[nombre] = elegidos
    ss["lista_activa"] = nombre
    ss["nl_nombre"], ss["nl_activos"] = "", []
    ss["_toast"] = f"✅ Creaste la lista «{nombre}»."


def _cb_guardar_lista(nombre: str):
    ss = st.session_state
    elegidos = [t for t in ss.get(f"el_{nombre}", []) if t in ACTIVOS]
    if not elegidos and nombre != EN_SEGUIMIENTO:
        ss["_toast"] = "⚠️ La lista necesita al menos un activo (o borrala)."
        return
    for t in elegidos:
        _cb_seguir(t)
    ss["listas"][nombre] = elegidos
    ss["_toast"] = f"✅ Guardaste «{nombre}»."


def _cb_borrar_lista(nombre: str):
    ss = st.session_state
    ss.get("listas", {}).pop(nombre, None)
    ss["lista_activa"] = MIS_ACTIVOS
    ss["_toast"] = f"Borraste la lista «{nombre}». Los activos siguen en «Mis activos»."


def _mosaico_html(tickers: list[str]) -> str:
    celdas = "".join(f"<span>{avatar_html(t, 30)}</span>" for t in tickers[:4])
    celdas += "<span></span>" * (4 - min(4, len(tickers)))
    return f'<div class="napo-mosaico4">{celdas}</div>'


def _listas_html(listas: dict, todos: list[str]) -> str:
    tarjetas = [("Todos mis activos", todos)] + list(listas.items())
    return '<div class="napo-listas">' + "".join(
        f'<div class="napo-lista-card">{_mosaico_html(ts)}<div><b>{html.escape(n)}</b>'
        f'<span>{len(ts)} {"activo" if len(ts) == 1 else "activos"}</span></div></div>'
        for n, ts in tarjetas) + "</div>"


def _bloque_listas(todos: list[str]) -> list[str]:
    """Listas en una sola fila: 💼 Mis activos · 👀 En seguimiento · tus listas · ➕ Nueva lista.

    Devuelve los activos de la lista elegida. «Mis activos» = todo lo que seguís menos lo que está «En seguimiento».
    """
    ss = st.session_state
    listas = ss.get("listas", {})
    seg = [t for t in listas.get(EN_SEGUIMIENTO, []) if t in todos]
    propias = {n: [t for t in ts if t in todos] for n, ts in listas.items() if n != EN_SEGUIMIENTO}
    vistas = {MIS_ACTIVOS: [t for t in todos if t not in seg], EN_SEGUIMIENTO: seg, **propias}
    if ss.get("lista_activa") not in vistas:
        ss["lista_activa"] = MIS_ACTIVOS
    iconos = {MIS_ACTIVOS: "💼", EN_SEGUIMIENTO: "👀"}
    etiqueta = lambda n: f"{iconos.get(n, '📁')} {n} · {len(vistas.get(n, []))}"
    with st.container(key="listas_ctl"):
        col_ver, col_nueva = st.columns([5, 1.3], vertical_alignment="bottom")
        with col_ver:
            activa = selector_pildoras("Tus listas", list(vistas), "lista_activa", MIS_ACTIVOS, format_func=etiqueta) or MIS_ACTIVOS
        with col_nueva:
            with st.popover("➕ Nueva lista", width="stretch"):
                st.text_input("Nombre de la lista", key="nl_nombre", max_chars=30, placeholder="Energía, Largo plazo…")
                st.multiselect("Activos", list(ACTIVOS), key="nl_activos", default=None,
                               format_func=lambda t: t if ACTIVOS[t]["nombre"] == t else f"{t} · {ACTIVOS[t]['nombre']}",
                               placeholder="Elegí uno o más")
                st.button("Crear lista", key="nl_crear", on_click=_cb_crear_lista, type="primary", width="stretch")
    if activa != MIS_ACTIVOS:
        with st.expander(f"✏️ Editar «{activa}»", expanded=False):
            st.multiselect("Activos de la lista", list(ACTIVOS), default=vistas[activa], key=f"el_{activa}",
                           format_func=lambda t: t if ACTIVOS[t]["nombre"] == t else f"{t} · {ACTIVOS[t]['nombre']}")
            c1, c2 = st.columns(2)
            with c1:
                st.button("Guardar cambios", key=f"el_guardar_{activa}", on_click=_cb_guardar_lista, args=(activa,),
                          width="stretch")
            with c2:
                if activa != EN_SEGUIMIENTO:
                    st.button("🗑 Borrar lista", key=f"el_borrar_{activa}", on_click=_cb_borrar_lista, args=(activa,),
                              width="stretch")
    if not vistas[activa]:
        if activa == EN_SEGUIMIENTO:
            estado_vacio("Todavía no tenés activos en seguimiento",
                         "Elegí «👀 En seguimiento» al lado del buscador y agregá los que querés mirar sin tenerlos.", "👀")
        else:
            estado_vacio("Esta lista todavía está vacía", "Sumá activos con el buscador de arriba y arrancamos.", "💼")
    return vistas[activa]


def tab_seguimiento(precios, reportes, dolares=None):
    """Mis activos: tu lista de seguimiento como tarjetas con logo, cotización y variaciones, más noticias y reportes."""
    ss = st.session_state
    inicializar_seguimiento()
    validos = list(ACTIVOS.keys())

    st.markdown(
        '<div class="napo-pagina-titulo"><div class="napo-pt" role="heading" aria-level="1">Mis activos</div>'
        "<p>Seguí las empresas, acciones, CEDEARs y ETF que te interesan. No hace falta informar cuántas unidades tenés ni cuánto pagaste.</p></div>",
        unsafe_allow_html=True,
    )
    tiene_lista = bool(ss.get("activos_seguidos"))
    if tiene_lista:
        _aviso_activos(ss.get("activos_seguidos", []))
    else:  # lista vacía: primero, cómo se usa (en tres pasos)
        st.markdown(titulo_app("¿Cómo funciona Mis activos?"), unsafe_allow_html=True)
        st.markdown(como_funciona_html(PASOS_MIS_ACTIVOS), unsafe_allow_html=True)
    # 24/12 (UX): con la lista armada, primero tus activos; agregar más queda a un toque, en un desplegable
    caja_agregar = st.expander("➕ Agregar activos a tu lista", expanded=False) if tiene_lista else st.container()
    with caja_agregar, st.container(key="mis_barra"):
        if tiene_lista:
            st.caption("Tu lista queda guardada en este navegador y en el link de esta página: si compartís el link, "
                       "compartís la lista.")
        c_bus, c_dest = st.columns([3, 2], vertical_alignment="bottom")
        with c_bus:
            _form_agregar("seguimiento", con_destino=True, etiqueta="🔎 Buscá un activo para agregar")
        with c_dest:
            st.segmented_control("Agregar a", ["💼 Mis activos", "👀 En seguimiento"], default="💼 Mis activos",
                                 key="seg_destino")
        _accesos_rapidos("seg", con_destino=True)

    zona_activos = st.container()
    zona_noticias = st.container()

    # la lista se edita con los botones de arriba (agregar, ✓ y ✕); ya no hay administrador aparte
    vigente, avisos = limpiar_lista(ss["seguimiento_base"], validos)
    for aviso in avisos + ss.pop("seguimiento_avisos", []):
        st.warning(aviso)
    ss["seguimiento_base"] = vigente.copy()
    ss["activos_seguidos"] = vigente["ticker"].tolist()

    # --- tarjetas, noticias y reportes (se dibujan arriba del administrador)
    with zona_activos:
        if vigente.empty:
            estado_vacio(
                "Arrancá por una",
                "Tocá «+ YPF» o cualquiera de las más seguidas de arriba: al toque vas a ver su cotización, sus noticias y "
                "su audio acá.",
                "👆",
            )
        else:
            registrar_una_vez("cartera", "", "_seguimiento_evento")
            vista = _bloque_listas(vigente["ticker"].tolist())
            _bloque_resumen_mis_activos(vista, precios)
            filas = resumir_activos(vista, precios, ACTIVOS, dolares)
            st.markdown(resumen_seguimiento_html(filas), unsafe_allow_html=True)
            st.markdown(
                '<div class="napo-activos-grid">' + "".join(tarjeta_activo_html(f) for f in filas) + "</div>",
                unsafe_allow_html=True,
            )
            _aviso_estimados(vista)
            st.caption(
                "Precios locales en ARS: Yahoo Finance (último dato diario disponible, puede tener demora). "
                "USD CCL est. = precio en ARS dividido por el dólar CCL vendedor informado por DolarApi; "
                "es una equivalencia indicativa, no una cotización independiente. "
                "Las variaciones diaria, semanal y mensual corresponden al precio local en ARS."
            )
            _bloque_lista_en_numeros(vista)

    with zona_noticias:
        if not vigente.empty:
            st.markdown(titulo_app("Lo que pasó con tus activos"), unsafe_allow_html=True)
            render_actualidad_de_activos(vigente["ticker"].tolist(), con_titulo=False)
            propios = [r for r in (reportes or []) if r.get("ticker") in set(vigente["ticker"])]
            if propios:
                st.markdown(titulo_app("Reportes de tus activos, para escuchar"), unsafe_allow_html=True)
                render_reportes(propios[:5], "seg")
            else:
                st.caption("Todavía no hay reportes publicados para los activos que seguís. Mientras tanto, en «🎧 Reportes» están todos los del día.")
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
    st.caption("Videos de YouTube de medios de confianza, elegidos por el equipo de Lepo. "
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
    st.markdown(canal_retorno_html("compacto"), unsafe_allow_html=True)
    if reportes is None:
        if reportes_configurados():
            estado_vacio("Reportes no disponibles", "No pudimos cargar los reportes ahora. Probá recargar en unos minutos.", "📰")
        else:
            estado_vacio("Próximamente", "Estamos preparando los primeros reportes.", "📰")
        return
    if not reportes:
        estado_vacio("Todavía no hay reportes", "Los primeros salen muy pronto. ¡Volvé en un rato!", "📰")
        return

    compartido = st.session_state.get("_reporte_destacado")
    if compartido:
        rep = next((r for r in reportes if r.get("id") == compartido), None)
        with st.container(key="reporte_compartido"):
            st.markdown('<div class="napo-compartida-t">📨 Te compartieron este reporte</div>', unsafe_allow_html=True)
            if rep:
                render_reportes([rep], "compartido")
            else:
                st.caption("Ese reporte ya no está disponible. Abajo tenés todos los demás.")
            st.button("Ver todos los reportes", key="cerrar_rep_compartido",
                      on_click=lambda: st.session_state.pop("_reporte_destacado", None))

    from napo_reporte_noticia import TEMAS, nombre_tema
    seguidos = set(st.session_state.get("activos_seguidos", []))
    temas = {
        "Todos": lambda r: True,
        "🇦🇷 Economía argentina": lambda r: r["ticker"] == "ARG" or ACTIVOS.get(r["ticker"], {}).get("tipo") == "Acción",
        "🌎 Internacional": lambda r: r["ticker"] == "GLOBAL" or ACTIVOS.get(r["ticker"], {}).get("tipo") in ("CEDEAR", "ETF"),
        "⭐ Mis activos": lambda r: r["ticker"] in seguidos,
    }
    with st.container(key="rep_temas"):
        tema = selector_pildoras("Ver", list(temas), "rep_tema", "Todos")
    tickers = ["Todos"] + sorted({r["ticker"] for r in reportes if r["ticker"] not in TEMAS})
    col_filtro, _ = st.columns([1, 2])
    with col_filtro:
        st.markdown('<div class="napo-etiqueta">Filtrar por activo</div>', unsafe_allow_html=True)
        filtro = st.selectbox("Filtrar por activo", tickers, key="filtro_reportes", label_visibility="collapsed",
                              format_func=lambda t: t if t == "Todos" else f"{t} · {ACTIVOS.get(t, {}).get('nombre', nombre_tema(t) or t)}")
    elegir = temas.get(tema, temas["Todos"])
    visibles = [r for r in reportes if elegir(r) and (filtro == "Todos" or r["ticker"] == filtro)]
    if not visibles:
        estado_vacio("Sin reportes para esta selección",
                     "Seguí activos en «Mis activos» o elegí otro tema." if tema == "⭐ Mis activos" else "Probá con otro tema o activo.", "🎧")
        return
    cantidad = st.session_state.get("reportes_visibles", 5)

    # siempre del más nuevo al más viejo, y separados por día (como Actualidad)
    from datetime import datetime as _dt, timezone as _tz
    visibles = ordenar_reportes(visibles)
    _creado = momento_reporte
    hoy = _dt.now(TZ_ARG).date()
    de_hoy = [r for r in visibles if parse_iso(r.get("creado")) and parse_iso(r.get("creado")).astimezone(TZ_ARG).date() == hoy]
    anteriores = [r for r in visibles if r not in de_hoy]
    from napo_actualidad import motivo_cierre
    from napo_calendario import es_feriado_nacional
    cerrado = _dt.now(TZ_ARG).weekday() >= 5 or es_feriado_nacional(hoy)  # fin de semana o feriado nacional
    if not de_hoy and cerrado and anteriores:
        # fin de semana: en vez de «Hoy» vacío, los reportes del último día con reportes («Del viernes 4/12»)
        ultimo = parse_iso(anteriores[0].get("creado"))
        ultimo = ultimo.astimezone(TZ_ARG).date() if ultimo else None
        if ultimo and (hoy - ultimo).days <= 3:
            de_hoy = [r for r in anteriores if parse_iso(r.get("creado")) and parse_iso(r.get("creado")).astimezone(TZ_ARG).date() == ultimo]
            anteriores = [r for r in anteriores if r not in de_hoy]
            dias = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
            from datetime import datetime as _dt
            from napo_calendario import vuelve_la_rueda
            st.caption(f"🗓️ {motivo_cierre()}: los mercados están cerrados y vuelven a operar {vuelve_la_rueda(_dt.now(TZ_ARG).date())}. "
                       "Estos son los reportes del último día hábil.")
            st.markdown(f'<div class="napo-dia-t">Del {dias[ultimo.weekday()]} {ultimo.day}/{ultimo.month} '
                        f'<span>{len(de_hoy)} {"reporte" if len(de_hoy) == 1 else "reportes"}</span></div>', unsafe_allow_html=True)
            render_reportes(de_hoy, "hoy")
    if de_hoy and not (cerrado and parse_iso(de_hoy[0].get("creado")).astimezone(TZ_ARG).date() != hoy):
        st.markdown(f'<div class="napo-dia-t">Hoy <span>{len(de_hoy)} {"reporte" if len(de_hoy) == 1 else "reportes"}</span></div>',
                    unsafe_allow_html=True)
        render_reportes(de_hoy, "hoy")
    elif not de_hoy:
        st.markdown('<div class="napo-dia-t">Hoy</div>', unsafe_allow_html=True)
        st.caption("Todavía no hay reportes de hoy. Cada noticia que se publica suma su reporte en audio.")
    if anteriores:
        st.markdown('<div class="napo-dia-t anteriores">Días anteriores</div>', unsafe_allow_html=True)
        render_reportes(anteriores[:cantidad], "tab")
        if len(anteriores) > cantidad:
            st.button("Mostrar más reportes", key="mas_reportes", on_click=_mostrar_mas, args=(cantidad,))
    st.caption(DISCLAIMER_REPORTES)


def tab_academia():
    """Solapa 4: glosario."""
    section_title("Academia Lepo · Glosario", "🎓")

    glosario = GLOSARIO

    for termino, definicion in glosario.items():
        with st.expander(f"📘 {termino}"):
            st.write(definicion)


def tab_feedback(url: str):
    """Solapa 5: link al formulario de opinión (solo si hay FEEDBACK_URL configurado)."""
    section_title("Ayudanos a mejorar Lepo", "💬")
    boton = boton_link_html("Dejar mi opinión ↗", url)
    st.markdown(
        '<div class="napo-card"><div class="napo-card-label">Versión de prueba</div>'
        '<div style="color:var(--text); font-size:15px; line-height:1.5;">Contanos qué te sirvió, qué te sobra y '
        f'qué te falta. Lleva dos minutos y nos ayuda a decidir qué construir.</div>{boton}</div>',
        unsafe_allow_html=True,
    )


def tab_inicio(precios, reportes, shorts, dolares, riesgo_pais):
    """Solapa de inicio: portada con propuesta de valor y dos columnas (noticias a la izquierda, mercado a la derecha)."""
    if "dia" in st.query_params:  # link fijo de un día: se recuerda en la sesión (al cambiar de sección se olvida)
        st.session_state["_dia_pedido"] = str(st.query_params.get("dia", ""))[:10]
        try:
            del st.query_params["dia"]
        except Exception:
            pass
    if st.session_state.get("_dia_pedido") and _pagina_dia(st.session_state["_dia_pedido"]):
        return
    _contenido_inicio(precios, reportes, shorts, dolares, riesgo_pais)


DESTACADOS = ["📈 Suben", "📉 Bajan", "💰 Volumen"]


def _bloque_destacados(mercado, precios, semanal: bool = False):
    """«Destacados de hoy»: grilla de logos con solapas (entre las más operadas, para que no aparezcan rarezas).
    semanal=True (sábado y domingo): la variación de las últimas 5 ruedas."""
    col = "Var semana (%)" if semanal and "Var semana (%)" in mercado else "Variación (%)"
    cuando = "esta semana" if col != "Variación (%)" else "hoy"
    st.markdown(titulo_app(f"Lo que más se movió {cuando}"), unsafe_allow_html=True)
    st.markdown(f'<div class="napo-frescura">{_frescura_html(precios)}</div>', unsafe_allow_html=True)
    with st.container(key="ini_dest"):
        vista = selector_pildoras("Ver", DESTACADOS, "ini_destacados", DESTACADOS[0])
    liquidos = mercado.sort_values("Monto (M $)", ascending=False).head(40)
    if vista == "📉 Bajan":
        filas = liquidos.sort_values(col).head(8)
        texto = f"Las que más bajaron {cuando}, entre las 40 más operadas."
    elif vista == "💰 Volumen":
        filas = liquidos.head(8)
        texto = "Las que movieron más plata en la última rueda."
    else:
        filas = liquidos.sort_values(col, ascending=False).head(8)
        texto = f"Las que más subieron {cuando}, entre las 40 más operadas."
    st.markdown(grilla_logos_html([(r["Ticker"], r[col]) for _, r in filas.iterrows()]), unsafe_allow_html=True)
    st.caption(texto + " Tocá una para ver su ficha.")


def _frescura_html(precios) -> str:
    texto = frescura_precios(precios)
    clase = "napo-vivo off" if texto.startswith("Cierre") else "napo-vivo"
    return f'<span class="{clase}"></span>{html.escape(texto)}'


def _bloque_activos_inicio(precios, dolares, mercado, tickers_seguidos):
    """Activos seguidos (o, si no hay, lo más operado del día)."""
    if tickers_seguidos:
        from datetime import datetime as _dt
        finde = _dt.now(TZ_ARG).weekday() >= 5 and not mercado.empty and "Var semana (%)" in mercado
        semana = dict(zip(mercado["Ticker"], mercado["Var semana (%)"])) if finde else {}
        st.markdown(titulo_app("⭐ Tus activos en la semana" if finde else "⭐ Tus activos hoy"), unsafe_allow_html=True)
        resumen = resumir_activos(tickers_seguidos[:12], precios, ACTIVOS, dolares)
        st.markdown(movers_html([
            (r["ticker"], fmt_pesos(r["precio_ars"]) if r["precio_ars"] is not None else "Sin cotización",
             semana.get(r["ticker"], r["var_dia"]))
            for r in resumen]), unsafe_allow_html=True)
        detalle = "variación de las últimas 5 ruedas" if finde else "tocá un activo para ver su ficha"
        st.markdown(f'<div class="napo-frescura">{_frescura_html(precios)} · {detalle}</div>', unsafe_allow_html=True)
        return
    if not mercado.empty:
        with st.container(key="ini_operado"):  # en celular se oculta: ya está en «Volumen» de lo que más se movió
            st.markdown(titulo_app("Lo que más se operó hoy"), unsafe_allow_html=True)
            st.markdown(_lista_ranking(mercado, "Monto (M $)", False, lambda r: fmt_pesos(r["Último"])), unsafe_allow_html=True)
    else:
        estado_vacio("Mercado sin datos por ahora", "No pudimos traer los precios del mercado. Probá recargar en unos minutos.", "📉")


def _agenda_html(items: list[dict]) -> str:
    filas = "".join(
        f'<div class="napo-agenda-fila {i["tipo"]}"><div class="napo-agenda-dia">{html.escape(dia_corto(i["fecha"]))}</div>'
        f'<div><b>{html.escape(i["titulo"])}</b><span>{html.escape(i["detalle"])}</span></div></div>'
        for i in items
    )
    return f'<div class="napo-agenda">{filas}</div>'


def _bloque_agenda(tickers_seguidos: list[str]):
    """«Próximos días»: feriados y presentaciones de resultados. Si todavía no hay datos, no se muestra."""
    items = agenda(tickers_seguidos)
    if not items:
        return
    resultados = [i for i in items if i["tipo"] == "resultados" and i["ticker"]]
    feriados = [i for i in items if i not in resultados]
    if resultados:
        st.markdown(titulo_app("Se vienen balances"), unsafe_allow_html=True)
        st.markdown(resultados_html(resultados), unsafe_allow_html=True)
    if feriados:
        hay_eventos = any(i["tipo"] == "evento" for i in feriados)
        st.markdown(titulo_app("Próximos días" if hay_eventos else "Próximos feriados"), unsafe_allow_html=True)
        st.markdown(_agenda_html(feriados), unsafe_allow_html=True)
    st.caption("Feriados: ArgentinaDatos. Fechas clave: cargadas por Lepo. Resultados: fechas estimadas por Yahoo Finance, pueden cambiar.")


def _cb_pedir_audio(clave: str, detalle: str):
    st.session_state[clave] = True
    registrar("audio", detalle)


def _tarjeta_resumen(resumen: dict, key: str, titulo: str, boton: str, titulo_audio: str, subtitulo_audio: str,
                     fuentes: str | None = None, fecha=None):
    """Tarjeta de resumen (texto con datos reales) con su audio a pedido. Se usa en Inicio y en Mis activos."""
    if not resumen["frases"]:
        return
    pedido = f"{key}_audio_pedido"
    precargar_audio(resumen["voz"])  # se prepara en segundo plano: al tocar ▶ ya está
    with st.container(key=key):
        extra = {"fuentes": fuentes} if fuentes else {}
        if fecha:  # un día archivado: no es «Actualizado ahora»
            extra["bajada"] = "Así lo contamos ese día, con los datos de ese momento"
        st.markdown(resumen_html(resumen["frases"], titulo, **extra), unsafe_allow_html=True)
        if st.session_state.get(pedido):
            with st.spinner("Preparando la voz…"):
                audio = audio_resumen(resumen["voz"])
            if audio:
                reproductor_audio(audio, "HOY", titulo_audio, subtitulo=subtitulo_audio, autoplay=True)
            else:
                st.caption("No pudimos generar la voz ahora. El resumen está escrito arriba; probá el audio en unos minutos.")
        else:
            st.button(boton, key=f"{key}_escuchar", on_click=_cb_pedir_audio, args=(pedido, subtitulo_audio.lower()),
                      type="primary", width="stretch")
        if key in ("resumen_dia", "resumen_hist"):  # el resumen, listo para mandar a un grupo o subir a historias
            from datetime import datetime as _dt

            from napo_imagen import botones_compartir_resumen
            cuando = _dt.combine(fecha, _dt.min.time()) if fecha else _dt.now(TZ_ARG)
            botones_compartir_resumen(titulo.replace("🎧 ", ""), resumen["frases"], key, cuando,
                                      consulta=f"dia={cuando.date().isoformat()}")


def noticias_nuevas_de(tickers: list[str], eventos: list[dict], desde: str = "") -> list[dict]:
    """Noticias publicadas sobre los activos que seguís: las posteriores a tu última visita (`desde`, ISO);
    si no hay visita anterior, las del día vigente. Las más recientes primero."""
    from napo_actualidad import dia_de_la_noticia, dia_vigente
    seguidos = {t.upper() for t in tickers}
    propias = [e for e in eventos if not e.get("is_demo") and seguidos & {str(x).upper() for x in e.get("related_tickers", [])}]
    if desde:
        nuevas = [e for e in propias if str(e.get("updated_at") or e.get("created_at") or "") > desde]
    else:
        dia, _, _ = dia_vigente(eventos) if eventos else (None, "", True)
        nuevas = [e for e in propias if dia_de_la_noticia(e) == dia]
    return sorted(nuevas, key=lambda e: str(e.get("updated_at") or ""), reverse=True)


def _aviso_activos(tickers: list[str], dentro: bool = False):
    """«🔔 2 noticias nuevas sobre tus activos»: con link a la página de cada una."""
    if not tickers:
        return
    from napo_actualidad import href_noticia
    desde = st.session_state.get("_ultima_visita", "")
    nuevas = noticias_nuevas_de(tickers, _eventos_publicados(), desde)
    if not nuevas:
        return
    seguidos = {t.upper() for t in tickers}
    filas = "".join(
        f'<li><b>{html.escape(", ".join(sorted(seguidos & {str(x).upper() for x in e.get("related_tickers", [])})[:3]))}</b> · '
        f'<a href="{href_noticia(e["id"])}" target="_self">{html.escape(str(e.get("home_title") or e.get("title", "")))}</a></li>'
        for e in nuevas[:3])
    cuando = "desde tu última visita" if desde else "hoy"
    n = len(nuevas)
    st.markdown(f'<div class="napo-aviso-activos{" dentro" if dentro else ""}" role="status"><div class="napo-aviso-t">🔔 {n} '
                f'{"noticia nueva" if n == 1 else "noticias nuevas"} sobre tus activos {cuando}</div><ul>{filas}</ul></div>',
                unsafe_allow_html=True)


def _eventos_publicados() -> list[dict]:
    publicadas = cargar_actualidad_publicada()
    return publicadas.get("events", []) if publicadas.get("status") == "ok" else []


def _bloque_resumen_dia(precios, dolares, riesgo_pais):
    """«El mercado hoy, en un minuto»: texto con datos reales y, a pedido, el audio. Se archiva para su link fijo."""
    from datetime import datetime as _dt

    import napo_resumenes
    resumen = armar_resumen(precios, dolares, riesgo_pais, _eventos_publicados())
    from napo_resumen import mercado_cerrado_hoy
    # 18/12: sábado, domingo o feriado los datos son de la última rueda: el título no dice «hoy»
    titulo = "🎧 Así cerró el mercado, en un minuto" if mercado_cerrado_hoy() else "🎧 El mercado hoy, en un minuto"
    _tarjeta_resumen(resumen, "resumen_dia", titulo, "Escuchar el resumen · 1 minuto",
                     "Escuchá el resumen del día", "Resumen del día")
    ahora = _dt.now(TZ_ARG)
    if resumen["frases"]:
        napo_resumenes.guardar_en_segundo_plano(ahora, "El mercado hoy, en un minuto", resumen["frases"], resumen["voz"])
    anterior = napo_resumenes.vecino(ahora.date())
    if anterior:
        st.markdown(f'<a class="napo-dia-link" href="?dia={anterior.isoformat()}&ref=lepo" target="_self">'
                    f'📅 Ver el resumen del {fecha_corta(anterior)}</a>', unsafe_allow_html=True)


_DIAS_ES = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
_MESES_ES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre",
             "diciembre"]


def fecha_corta(d) -> str:
    """«viernes 4/12»."""
    return f"{_DIAS_ES[d.weekday()]} {d.day}/{d.month}"


def _pagina_dia(pedido: str) -> bool:
    """`?dia=AAAA-MM-DD`: el resumen guardado de ese día, con audio, compartir y días vecinos. True si se mostró."""
    import napo_resumenes
    dia = napo_resumenes.fecha_valida(pedido)
    if not dia:
        st.session_state.pop("_dia_pedido", None)
        return False
    guardado = napo_resumenes.leer(dia)
    if not guardado or not guardado["frases"]:
        st.info(f"Todavía no tenemos guardado el resumen del {fecha_corta(dia)}. Te dejamos lo de hoy.")
        st.session_state.pop("_dia_pedido", None)
        return False
    titulo = f"El mercado el {_DIAS_ES[dia.weekday()]} {dia.day} de {_MESES_ES[dia.month - 1]}"
    resumen = {"frases": guardado["frases"], "voz": guardado["voz"] or " ".join(t for _, t in guardado["frases"])}
    _tarjeta_resumen(resumen, "resumen_hist", f"🎧 {titulo}", "Escuchar ese día · 1 minuto",
                     titulo, "Resumen del día", fecha=dia)
    antes, despues = napo_resumenes.vecino(dia), napo_resumenes.vecino(dia, antes=False)
    links = []
    if antes:
        links.append(f'<a class="napo-dia-link" href="?dia={antes.isoformat()}&ref=lepo" target="_self">← {fecha_corta(antes)}</a>')
    links.append('<a class="napo-dia-link" href="?s=inicio&ref=lepo" target="_self">Ir a lo de hoy</a>')
    if despues:
        links.append(f'<a class="napo-dia-link" href="?dia={despues.isoformat()}&ref=lepo" target="_self">{fecha_corta(despues)} →</a>')
    st.markdown(f'<div class="napo-dia-nav">{"".join(links)}</div>', unsafe_allow_html=True)
    return True


CASAS_CONVERSOR = [("Oficial", "oficial"), ("MEP", "bolsa"), ("CCL", "contadoconliqui"), ("Blue", "blue"), ("Tarjeta", "tarjeta")]


def convertir(monto: float, a_dolares: bool, dolares: dict | None) -> list[tuple[str, float, float]]:
    """[(casa, cotización usada, resultado)]. Para comprar dólares se usa la venta; para venderlos, la compra.
    El dólar tarjeta no tiene compra (no se pueden vender dólares a ese precio): solo aparece al pasar pesos a dólares."""
    filas = []
    for nombre, casa in CASAS_CONVERSOR:
        if casa == "tarjeta" and not a_dolares:
            continue
        cot = (dolares or {}).get(casa) or {}
        precio = cot.get("venta") if a_dolares else cot.get("compra")
        try:
            precio = float(precio)
        except (TypeError, ValueError):
            continue
        if precio <= 0:
            continue
        filas.append((nombre, precio, monto / precio if a_dolares else monto * precio))
    return filas


def _conversor_dolares(dolares):
    """«💱 ¿Cuánto es en dólares?»: cuenta de referencia con las cotizaciones del momento (sin consejos)."""
    if not dolares:
        return
    with st.container(key="conversor"):
        st.markdown(titulo_app("💱 ¿Cuánto es en dólares?"), unsafe_allow_html=True)
        c1, c2 = st.columns([1, 1.3], vertical_alignment="bottom")
        with c1:
            sentido = selector_pildoras("Quiero pasar", ["Pesos → dólares", "Dólares → pesos"], "conv_sentido", "Pesos → dólares")
        a_dolares = sentido != "Dólares → pesos"
        with c2:
            monto = st.number_input("Pesos que tenés" if a_dolares else "Dólares que tenés", min_value=0.0,
                                    value=100000.0 if a_dolares else 100.0, step=10000.0 if a_dolares else 50.0,
                                    format="%.0f", key=f"conv_monto_{int(a_dolares)}")
        filas = convertir(float(monto or 0), a_dolares, dolares)
        if not filas:
            st.caption("No tenemos cotizaciones en este momento. Probá de nuevo en unos minutos: las fuentes se actualizan solas.")
            return
        celdas = "".join(
            f'<div class="napo-conv-c" role="listitem"><small>Dólar {html.escape(n)}</small>'
            f'<b>{"US$ " + fmt_numero(r, 2) if a_dolares else fmt_pesos(r)}</b>'
            f'<span>a {fmt_pesos(p)}</span></div>' for n, p, r in filas)
        st.markdown(f'<div class="napo-conv" role="list" aria-label="Resultado en cada tipo de dólar">{celdas}</div>',
                    unsafe_allow_html=True)
        st.caption("Cuenta de referencia con la cotización de venta (para comprar dólares) o de compra (para venderlos). "
                   "Bancos y casas de cambio pueden cobrar distinto y pedir límites; el tarjeta ya incluye impuestos. "
                   "No es una recomendación.")


APORTES_EMPLEADO = 0.17  # jubilación 11% + PAMI 3% + obra social 3% (relación de dependencia)


def calcular_aguinaldo(mejor_sueldo: float, meses: int) -> dict:
    """Medio aguinaldo (SAC): la mitad del mejor sueldo bruto del semestre, proporcional a los meses trabajados (máx. 6).
    «En mano» descuenta solo los aportes del 17%: no incluye Ganancias ni otros descuentos."""
    meses = max(0, min(int(meses or 0), 6))
    bruto = max(float(mejor_sueldo or 0), 0.0) / 2 * meses / 6
    return {"bruto": bruto, "neto": bruto * (1 - APORTES_EMPLEADO)}


def temporada_aguinaldo(hoy=None) -> str | None:
    """«diciembre» del 25/11 al 23/12 y «junio» del 15/6 al 6/7 (cuando la gente lo busca: hasta que vence el pago más
    los 4 días hábiles); si no, None. 29/12, pedido de Emiliano: «ya pasó el aguinaldo, sacalo»."""
    from datetime import datetime as _dt
    hoy = hoy or _dt.now(TZ_ARG).date()
    if (hoy.month == 11 and hoy.day >= 25) or (hoy.month == 12 and hoy.day <= 23):
        return "diciembre"
    if (hoy.month == 6 and hoy.day >= 15) or (hoy.month == 7 and hoy.day <= 6):
        return "junio"
    return None


def _nombre_cierre_hoy() -> str:
    from datetime import datetime as _dt
    from napo_calendario import nombre_cierre
    return nombre_cierre(_dt.now(TZ_ARG).date())


def texto_vencimiento_aguinaldo(cuota: str, hoy=None) -> str:
    """Vencimiento de la cuota, en tiempo verbal correcto (22/12: el 22 todavía decía «vence el 18 de diciembre»)."""
    from datetime import date
    from datetime import datetime as _dt
    hoy = hoy or _dt.now(TZ_ARG).date()
    if cuota == "diciembre":
        limite, fecha, que = date(hoy.year, 12, 18), "18 de diciembre", "La segunda cuota"
    else:
        limite, fecha, que = date(hoy.year, 6, 30), "30 de junio", "La primera cuota"
    if hoy <= limite:
        return f"{que} vence el {fecha} (la ley da hasta 4 días hábiles más)."
    return f"{que} venció el {fecha}; la ley da hasta 4 días hábiles más para pagarla."


def _cb_cerrar_redes():
    st.session_state["_vino_de_redes"] = None


def _bienvenida_redes():
    """28/12: quien llega desde TikTok, Instagram o YouTube (link de la bio con ?utm_source=…) ve, una vez, qué es Lepo y
    por dónde empezar. Los videos de Emiliano empezaron a traer gente que no conoce el sitio."""
    red = st.session_state.get("_vino_de_redes")
    if not red:
        return
    with st.container(key="ini_redes"):
        st.markdown(f'<div class="napo-redes-hola"><b>👋 ¡Hola! Llegaste desde nuestro {html.escape(red)}.</b> '
                    "Lepo es gratis y no te pide registrarte: las noticias del mercado con su fuente, para leer o escuchar. "
                    "Empezá por acá:</div>", unsafe_allow_html=True)
        c1, c2, c3, c4 = st.columns([3, 3, 3, 2])
        with c1:
            boton_ir("📰 Las noticias de hoy", "Actualidad", "redes_noticias", ancho=True)
        with c2:
            boton_ir("⭐ Seguí tus empresas", "Mis activos", "redes_mis", ancho=True)
        with c3:
            boton_ir("💵 Dólar y acciones", "Mercado", "redes_mercado", ancho=True)
        with c4:
            st.button("Entendido", key="redes_cerrar", on_click=_cb_cerrar_redes, width="stretch")
    st.session_state["_vino_de_redes"] = None  # se ve una sola vez: al tocar cualquier cosa ya no aparece


def balance_html(anio: int, items: list, frase: str, hasta: str) -> str:
    """Tarjetas de «El año en números»: número grande, etiqueta y de dónde a dónde. Verde/rojo solo para variación."""
    tarjetas = []
    for etiqueta, numero, detalle, sube in items:
        clase = " sube" if sube is True else " baja" if sube is False else ""
        tarjetas.append(f'<div class="napo-bal-t"><div class="napo-bal-e">{html.escape(etiqueta)}</div>'
                        f'<div class="napo-bal-n{clase}">{html.escape(numero)}</div>'
                        f'<div class="napo-bal-d">{html.escape(detalle)}</div></div>')
    pie = f'<p class="napo-bal-f">{html.escape(frase)}</p>' if frase else ""
    return (f'<div class="napo-bal" role="region" aria-label="El {anio} en números">'
            f'<div class="napo-bal-g">{"".join(tarjetas)}</div>{pie}'
            f'<div class="napo-bal-c">Datos hasta el {html.escape(hasta)}, contra el cierre de {anio - 1}. Fuentes: INDEC y '
            'ArgentinaDatos (dólares y riesgo país), Yahoo Finance (índices). Lepo informa, no recomienda.</div></div>')


def _balance_del_anio():
    """«📊 El 2026 en números» (28/12): balance del año con datos reales, del 15/12 al 15/1. Se busca en segundo plano:
    mientras no están los datos, la sección no aparece (nunca hace esperar ni inventa)."""
    from napo_componentes import compartir_resumen_html
    from napo_wrapped import balance_en_fondo, frase_balance, items_balance, temporada_balance
    anio = temporada_balance()
    if not anio:
        return
    datos = balance_en_fondo(anio)
    items = items_balance(datos) if datos else []
    if len(items) < 3:
        return
    frase = frase_balance(datos)
    with st.container(key="ini_balance"):
        st.markdown(titulo_app(f"📊 El {anio} en números"), unsafe_allow_html=True)
        st.markdown(balance_html(anio, items, frase, datos.get("hasta", "")), unsafe_allow_html=True)
        frases = [("", f"{e}: {n} ({d})") for e, n, d, _ in items] + ([("", frase)] if frase else [])
        st.markdown(compartir_resumen_html(f"El {anio} en números, con Lepo", frases), unsafe_allow_html=True)


def _calculadora_aguinaldo(dolares):
    """«💰 ¿Cuánto cobrás de aguinaldo?»: cuenta de referencia, solo en temporada (pedido de Emiliano, 14/12)."""
    cuota = temporada_aguinaldo()
    if not cuota:
        return
    with st.container(key="aguinaldo"):
        st.markdown(titulo_app("💰 ¿Cuánto cobrás de aguinaldo?"), unsafe_allow_html=True)
        c1, c2 = st.columns([1.4, 1], vertical_alignment="bottom")
        with c1:
            sueldo = st.number_input("Tu mejor sueldo bruto del semestre", min_value=0.0, value=1000000.0, step=50000.0,
                                     format="%.0f", key="sac_sueldo")
        with c2:
            meses = st.selectbox("Meses trabajados en el semestre", [6, 5, 4, 3, 2, 1], key="sac_meses")
        r = calcular_aguinaldo(sueldo, meses)
        mep = next((p for n, p, _ in convertir(1, True, dolares) if n == "MEP"), None) if dolares else None
        celdas = [("Aguinaldo bruto", "$ " + fmt_numero(r["bruto"], 0), "la mitad del mejor sueldo"),
                  ("En mano, aprox.", "$ " + fmt_numero(r["neto"], 0), "descontando el 17% de aportes")]
        if mep:
            celdas.append(("En dólares MEP", "US$ " + fmt_numero(r["neto"] / mep, 0), f"a {fmt_pesos(mep)}"))
        st.markdown('<div class="napo-conv" role="list" aria-label="Tu aguinaldo">' + "".join(
            f'<div class="napo-conv-c" role="listitem"><small>{t}</small><b>{v}</b><span>{html.escape(n)}</span></div>'
            for t, v, n in celdas) + "</div>", unsafe_allow_html=True)
        cuando = texto_vencimiento_aguinaldo(cuota)
        st.caption(f"{cuando} Para empleados en relación de dependencia. Cuenta de referencia: no incluye Ganancias ni "
                   "otros descuentos de tu recibo. No es una recomendación.")


def _cuando_rueda() -> str:
    return "en la última rueda" if _es_finde() else "hoy"


def _es_finde() -> bool:
    from datetime import datetime as _dt
    return _dt.now(TZ_ARG).weekday() >= 5


def _bloque_resumen_mis_activos(tickers: list[str], precios):
    """«Tus activos hoy»: el mismo formato, con la lista de la persona."""
    from napo_datos import obtener_dolares, obtener_riesgo_pais
    try:
        dolares, riesgo = obtener_dolares(), obtener_riesgo_pais()
    except Exception:
        dolares, riesgo = None, None
    _tarjeta_resumen(armar_resumen_activos(tickers, precios, _eventos_publicados(), dolares=dolares, riesgo_pais=riesgo,
                                           semanal=_es_finde()),
                     "resumen_mis",
                     "🎧 Tus activos, al cierre de la semana" if _es_finde() else "🎧 Tus activos hoy", "Escuchar tus activos · 30 segundos",
                     "Escuchá tus activos de hoy", "Tus activos",
                     fuentes="Fuentes: Yahoo Finance, DolarApi, ArgentinaDatos y noticias publicadas en Lepo.")


def datos_para_comparar(precios, dolares, riesgo_pais) -> dict:
    """Los tres números que se comparan con la visita anterior: dólar MEP, Merval y riesgo país (los que haya)."""
    datos = {}
    mep = ((dolares or {}).get("bolsa") or {}).get("venta")
    if mep:
        datos["mep"] = float(mep)
    try:
        merval = resumen_serie(serie_activo(precios, "^MERV"))
        if merval and merval.get("ultimo"):
            datos["merval"] = float(merval["ultimo"])
    except Exception:
        pass
    if riesgo_pais and riesgo_pais.get("valor"):
        datos["rp"] = float(riesgo_pais["valor"])
    return datos


def leer_datos_previos(texto: str) -> dict:
    """Cookie `napo_datos` = «mep|merval|rp|fecha ISO» (valores públicos de la última visita, nada personal)."""
    partes = (str(texto or "").split("|") + ["", "", "", ""])[:4]
    salida = {}
    for clave, valor in zip(("mep", "merval", "rp"), partes[:3]):
        try:
            if valor:
                salida[clave] = float(valor)
        except ValueError:
            pass
    salida["cuando"] = partes[3][:32]
    return salida


def escribir_datos(datos: dict, cuando: str) -> str:
    return "|".join(f"{datos[k]:.2f}" if k in datos else "" for k in ("mep", "merval", "rp")) + f"|{cuando}"


def frases_desde_ultima_visita(antes: dict, ahora: dict) -> list[str]:
    """Cómo cambiaron el MEP, el Merval y el riesgo país desde la visita anterior (solo si se movieron)."""
    frases = []
    if antes.get("mep") and ahora.get("mep") and abs(ahora["mep"] / antes["mep"] - 1) >= 0.001:
        v = (ahora["mep"] / antes["mep"] - 1) * 100
        frases.append(f"el dólar MEP pasó de {fmt_pesos(antes['mep'])} a {fmt_pesos(ahora['mep'])} ({fmt_var(v)})")
    if antes.get("merval") and ahora.get("merval") and abs(ahora["merval"] / antes["merval"] - 1) >= 0.001:
        frases.append(f"el Merval {fmt_var((ahora['merval'] / antes['merval'] - 1) * 100)}")
    if antes.get("rp") and ahora.get("rp") and round(ahora["rp"]) != round(antes["rp"]):
        d = round(ahora["rp"] - antes["rp"])
        frases.append(f"el riesgo país {'subió' if d > 0 else 'bajó'} {abs(d)} puntos (hoy {round(ahora['rp'])})")
    return frases


def _desde_tu_ultima_visita(precios, dolares, riesgo_pais):
    """«👋 Desde tu última visita…»: a quien vuelve, qué cambió (dólar, Merval, riesgo país y noticias nuevas)."""
    from datetime import datetime as _dt, timezone as _tz
    ss = st.session_state
    if "_datos_previos" not in ss:
        ss["_datos_previos"] = leer_datos_previos(_cookie("napo_datos"))
    ahora = datos_para_comparar(precios, dolares, riesgo_pais)
    if ahora:
        ss["_datos_ahora"] = escribir_datos(ahora, _dt.now(_tz.utc).isoformat(timespec="seconds"))
    antes = ss["_datos_previos"]
    try:
        hace = _dt.now(_tz.utc) - _dt.fromisoformat(antes.get("cuando", ""))
    except ValueError:
        return
    if hace.total_seconds() < 3 * 3600:  # menos de 3 horas: no hay mucho para contar
        return
    frases = frases_desde_ultima_visita(antes, ahora)
    nuevas = [e for e in _eventos_publicados() if not e.get("is_demo")
              and str(e.get("updated_at") or e.get("created_at") or "") > antes.get("cuando", "")]
    if nuevas:
        frases.append(f"{len(nuevas)} {'noticia nueva' if len(nuevas) == 1 else 'noticias nuevas'} en Actualidad")
    if not frases:
        return
    dias = hace.days
    cuando = "ayer" if dias == 1 else (f"hace {dias} días" if dias > 1 else f"hace {int(hace.total_seconds() // 3600)} horas")
    texto = frases[0][:1].upper() + frases[0][1:] + "".join(
        (" y " if i == len(frases) - 1 else ", ") + f for i, f in enumerate(frases[1:], start=1)) + "."
    st.markdown(f'<div class="napo-desde" role="status"><b>👋 Desde tu última visita ({cuando})</b><span>{html.escape(texto)}</span></div>',
                unsafe_allow_html=True)


def _claves_del_dia(precios, dolares, riesgo_pais):
    """«⚡ Lo que tenés que saber hoy»: tres datos cortos (noticia principal, dólar MEP, bolsa). Solo datos reales."""
    from napo_actualidad import dia_de_la_noticia, dia_vigente, href_noticia, noticias_de_la_semana, ordenar_por_importancia
    eventos = [e for e in _eventos_publicados() if not e.get("is_demo")] or _eventos_publicados()
    claves = []
    semana = noticias_de_la_semana(eventos, maximo=1)
    if semana:
        principal = semana[0]
    else:
        dia, _, _ = dia_vigente(eventos) if eventos else (None, "", True)
        del_dia = [e for e in eventos if dia_de_la_noticia(e) == dia]
        principal = (ordenar_por_importancia(del_dia) or [None])[0]
    if principal:
        titulo = html.escape(str(principal.get("home_title") or principal.get("title", "")))
        link = f'<a href="{href_noticia(principal["id"])}" target="_self">{titulo}</a>' if principal.get("id") else titulo
        claves.append(("📰", "La noticia", link))
    mep = (dolares or {}).get("bolsa") or {}
    if mep.get("venta") is not None:
        claves.append(("💵", "Dólar MEP", f"{fmt_pesos(mep['venta'])} para la venta"))
    elif riesgo_pais and riesgo_pais.get("valor") is not None:
        claves.append(("📉", "Riesgo país", f"{int(round(riesgo_pais['valor']))} puntos"))
    bolsa = next((t for k, t in armar_resumen(precios, dolares, riesgo_pais, [])["frases"] if k == "Bolsa"), "")
    if _es_finde():  # el fin de semana, cómo les fue a los índices en toda la semana (5 ruedas)
        from napo_resumen import _var_semana
        partes = []
        for nombre, sim in (("el Merval", "^MERV"), ("el S&P 500", "^GSPC"), ("el Nasdaq", "^IXIC")):
            v = _var_semana(serie_activo(precios, sim))
            if v is not None:
                partes.append(f"{nombre} {'subió' if v >= 0 else 'bajó'} {fmt_var(abs(v)).lstrip('+')}")
        if partes:
            bolsa = "En la semana, " + (partes[0] if len(partes) == 1 else ", ".join(partes[:-1]) + " y " + partes[-1]) + "."
    from napo_resumen import mercado_cerrado_hoy
    feriado = not _es_finde() and mercado_cerrado_hoy()  # 18/12: feriado de semana, datos de la última rueda
    if bolsa:
        if not feriado:  # el feriado se deja «En la última rueda (fecha)»: no son datos de hoy
            bolsa = re.sub(r"^En la última rueda(?: \([^)]*\))?, ", "", bolsa)
        claves.append(("📈", "La bolsa", html.escape(bolsa[:1].upper() + bolsa[1:])))
    if len(claves) < 2:
        return
    titulo = ("⚡ Lo que tenés que saber de la semana" if _es_finde()
              else f"⚡ Lo que tenés que saber · hoy es {_nombre_cierre_hoy()}" if feriado else "⚡ Lo que tenés que saber hoy")
    items = "".join(f'<div class="napo-clave"><span class="napo-clave-ic">{ic}</span><div><small>{html.escape(et)}</small>'
                    f'<p>{tx}</p></div></div>' for ic, et, tx in claves)
    st.markdown(f'<div class="napo-claves" role="region" aria-label="{titulo[2:]}"><div class="napo-claves-t">{titulo}</div>'
                f'<div class="napo-claves-g">{items}</div></div>', unsafe_allow_html=True)


# Secciones de Inicio que el operador puede ordenar u ocultar desde el mismo Inicio (con la sesión de La Cocina)
SECCIONES_INICIO = [
    ("claves", "⚡ Lo que tenés que saber hoy"),
    ("como", "¿Primera vez por acá? Así funciona Lepo"),
    ("resumen", "🎧 El mercado hoy / La semana"),
    ("mis", "⭐ Tus activos (si seguís alguno)"),
    ("video", "▶️ Video de presentación (si está cargado)"),
    ("noticias", "📰 Lo más importante"),
    ("apoyo", "💙 Bancá a Lepo"),
    ("mercado", "💵 Dólares y lo que más se movió"),
    ("conversor", "💱 Conversor de dólares"),
    ("balance", "📊 El año en números (del 15/12 al 15/1)"),
    ("aguinaldo", "💰 Calculadora de aguinaldo (junio y diciembre)"),
    ("reporte", "🎧 El último reporte"),
    ("agenda", "🗓️ Próximos días y canal"),
    ("shorts", "Las noticias, en 1 minuto"),
    ("aprende", "🎓 Lo básico, sin vueltas"),
    ("pregunta", "🧠 La pregunta del día"),
    ("videos", "▶️ Videos para aprender"),
]
_IDS_INICIO = [k for k, _ in SECCIONES_INICIO]
_CLAVE_AJUSTE = "__INICIO__"  # se guarda como una fila especial de cocina_borradores (no hace falta tabla nueva)


def orden_inicio(guardado: dict | None) -> tuple[list[str], set[str]]:
    """(orden, ocultas) a partir de lo guardado: secciones nuevas al final, desconocidas afuera."""
    orden = [k for k in (guardado or {}).get("orden", []) if k in _IDS_INICIO]
    for i, k in enumerate(_IDS_INICIO):  # secciones nuevas: justo después de la que va antes por defecto
        if k not in orden:
            previa = next((p for p in reversed(_IDS_INICIO[:i]) if p in orden), None)
            orden.insert(orden.index(previa) + 1 if previa else 0, k)
    ocultas = {k for k in (guardado or {}).get("ocultas", []) if k in _IDS_INICIO}
    return orden, ocultas


@st.cache_data(ttl=60, show_spinner=False)
def _ajuste_inicio() -> dict:
    try:
        import napo_borradores as nb
        ok, filas = nb._pedir("GET", params={"select": "id,datos", "ticker": f"eq.{_CLAVE_AJUSTE}", "limit": "1"})
        if ok and filas:
            return {"id": filas[0].get("id"), **(filas[0].get("datos") or {})}
    except Exception:
        pass
    return {}


def _guardar_ajuste_inicio(orden: list[str], ocultas: set[str]):
    import napo_borradores as nb
    actual = _ajuste_inicio()
    ok, res = nb.guardar({"orden": orden, "ocultas": sorted(ocultas)}, _CLAVE_AJUSTE, "Orden de Inicio (ajuste)", actual.get("id"))
    _ajuste_inicio.clear()
    st.session_state["_toast"] = "✅ Inicio actualizado para todos." if ok else f"⚠️ No se pudo guardar: {str(res)[:120]}"


def _cb_mover_inicio(clave: str, paso: int):
    orden, ocultas = orden_inicio(_ajuste_inicio())
    i = orden.index(clave)
    j = max(0, min(len(orden) - 1, i + paso))
    orden[i], orden[j] = orden[j], orden[i]
    _guardar_ajuste_inicio(orden, ocultas)


def _cb_mostrar_inicio(clave: str):
    orden, ocultas = orden_inicio(_ajuste_inicio())
    ocultas.symmetric_difference_update({clave})
    _guardar_ajuste_inicio(orden, ocultas)


def _cb_restablecer_inicio():
    _guardar_ajuste_inicio(list(_IDS_INICIO), set())


def _editor_inicio(orden: list[str], ocultas: set[str]):
    """Solo con la sesión de La Cocina: subir, bajar, mostrar u ocultar cada sección de Inicio (para todos)."""
    nombres = dict(SECCIONES_INICIO)
    with st.expander("🧩 Ordenar las secciones de Inicio (solo vos lo ves)"):
        st.caption("Los cambios se guardan al tocar y se ven para todos en menos de un minuto.")
        for n, clave in enumerate(orden):
            c_nom, c_sub, c_baj, c_ver = st.columns([5, 1, 1, 1.4], vertical_alignment="center")
            visible = clave not in ocultas
            c_nom.markdown(f"{'' if visible else '~~'}{n + 1}. {nombres[clave]}{'' if visible else '~~ · oculta'}")
            c_sub.button("⬆️", key=f"ini_sub_{clave}", on_click=_cb_mover_inicio, args=(clave, -1), disabled=n == 0,
                         help="Subir")
            c_baj.button("⬇️", key=f"ini_baj_{clave}", on_click=_cb_mover_inicio, args=(clave, 1),
                         disabled=n == len(orden) - 1, help="Bajar")
            c_ver.button("Ocultar" if visible else "Mostrar", key=f"ini_ver_{clave}", on_click=_cb_mostrar_inicio, args=(clave,))
        st.button("↺ Volver al orden original", key="ini_reset", on_click=_cb_restablecer_inicio)


def _cb_cookies_ok():
    st.session_state["_cookies_ok"] = True


def aviso_cookies():
    """Aviso corto de cookies hasta que la persona toca «Entendido» (cookie `napo_cookies`)."""
    if st.session_state.get("_cookies_ok") or _cookie("napo_cookies") or st.session_state.get("cocina_ok"):
        return
    with st.container(key="aviso_cookies"):
        c1, c2 = st.columns([5, 1], vertical_alignment="center")
        c1.markdown('<div class="napo-cookies">🍪 Usamos cookies propias y anónimas, sin datos personales. <a href="?s=privacidad&ref=lepo" target="_self">Más info</a></div>',
                    unsafe_allow_html=True)
        c2.button("Entendido", key="cookies_ok", on_click=_cb_cookies_ok, width="stretch")


def instalar_app_html() -> str:
    """Ayuda › «📲 Instalar»: cómo tener Lepo como app en Android, iPhone y compu (link ?s=app)."""
    from napo_contenido import INSTALAR_APP, INSTALAR_APP_NOTA
    e = html.escape
    bloques = "".join(
        f'<div class="napo-priv-b"><b>{e(disp)}</b><ol class="napo-inst">' + "".join(f"<li>{e(p)}</li>" for p in pasos)
        + "</ol></div>" for disp, pasos in INSTALAR_APP)
    return (f'<div class="napo-priv"><div class="napo-seccion-t">📲 Tené Lepo como una app</div>'
            f'<p class="napo-inst-nota">{e(INSTALAR_APP_NOTA)}</p>{boton_descargar_app_html("La forma más rápida:")}'
            f'<p class="napo-inst-nota">O a mano, paso a paso:</p>{bloques}</div>')


URL_APP = "https://lepofinanzas.com.ar/app?instalar=1"


def boton_descargar_app_html(texto: str = "Tené Lepo en tu celular, con un toque") -> str:
    """Franja con el botón «📲 Descargá la app»: abre lepofinanzas.com.ar/app, que en Android/compu muestra el «Instalar» del
    navegador y en iPhone los dos pasos con una flecha al botón Compartir (Apple no deja instalar con un botón)."""
    return (f'<div class="napo-dl"><span class="napo-dl-t">{html.escape(texto)}</span>'
            f'<a class="napo-dl-btn" href="{URL_APP}" target="_top" rel="noopener">📲 Descargá la app</a></div>')


def tip_app_html() -> str:
    """Cómo tener Lepo como una app en el celular (sin tienda ni descargas)."""
    return ('<div class="napo-tip-app"><div class="tt">📲 Tené Lepo a un toque, como una app</div>'
            f'<div class="tx">Abrí <a href="{URL_APP}" target="_top" rel="noopener">lepofinanzas.com.ar/app</a> y después:<br>'
            '<b>Android (Chrome):</b> «Instalar» o menú ⋮ → «Agregar a la pantalla principal».<br>'
            '<b>iPhone (Safari):</b> botón Compartir → «Agregar a inicio» (así queda el ícono de Lepo).<br>'
            'Así abrís el resumen del día sin buscar el link. No se descarga nada. '
            '<a href="?s=app&ref=lepo" target="_self">Ver cómo, paso a paso →</a></div></div>')


def _cb_tip_app_listo():
    st.session_state["_tip_app_visto"] = True


def _boton_escuchar_portada(precios, dolares, riesgo_pais):
    """El botón de verdad debajo de la portada (14/12: el ▶ del dibujo no hacía nada y casi nadie escuchaba audio):
    un toque y suena el resumen del día ahí mismo."""
    resumen = armar_resumen(precios, dolares, riesgo_pais, _eventos_publicados())
    if not resumen["frases"]:
        return
    pedido = "portada_audio_pedido"
    with st.container(key="hero_cta"):
        if st.session_state.get(pedido):
            with st.spinner("Preparando la voz…"):
                audio = audio_resumen(resumen["voz"])
            if audio:
                from napo_resumen import mercado_cerrado_hoy
                cerrado = mercado_cerrado_hoy()  # 18/12: sin rueda hoy, no decir «hoy»
                reproductor_audio(audio, "CIERRE" if cerrado else "HOY",
                                  "Así cerró el mercado, en un minuto" if cerrado else "El mercado hoy, en un minuto",
                                  subtitulo="Última rueda" if cerrado else "Resumen del día", autoplay=True)
                # 17/12, retención: después del resumen, a dónde seguir (sin recargar la página)
                st.markdown('<div class="napo-etiqueta">¿Y ahora?</div>', unsafe_allow_html=True)
                with st.container(key="hero_sigue"):
                    c1, c2, c3 = st.columns(3)
                    with c1:
                        boton_ir("📰 Las noticias de hoy", "Actualidad", "sigue_noticias", ancho=True)
                    with c2:
                        boton_ir("⭐ Seguí tus empresas", "Mis activos", "sigue_mis", ancho=True)
                    with c3:
                        boton_ir("💵 Dólar y acciones", "Mercado", "sigue_mercado", ancho=True)
            else:
                st.caption("No pudimos generar la voz ahora. El resumen está escrito más abajo; probá el audio en unos minutos.")
        else:
            from napo_resumen import texto_boton_escuchar
            st.button(texto_boton_escuchar(), key="portada_escuchar", type="primary",
                      on_click=_cb_pedir_audio, args=(pedido, "resumen del día (portada)"), width="stretch")


def _contenido_inicio(precios, reportes, shorts, dolares, riesgo_pais):
    """Portada fija y, abajo, las secciones en el orden que eligió el operador (por defecto, SECCIONES_INICIO)."""
    ss = st.session_state
    tickers_seguidos = ss.get("activos_seguidos", [])
    from datetime import datetime as _dt
    es_finde = _dt.now(TZ_ARG).weekday() >= 5
    mercado = _filas_mercado(precios)

    # 24/12 (pedido de Emiliano: «que entres y veas la noticia más importante, como un portal»): la portada grande
    # («El mercado, para escuchar») se fue; arriba de todo van las noticias, después el mercado en un minuto, y
    # «Así funciona Lepo» queda al final.
    orden, ocultas = orden_inicio(_ajuste_inicio())
    # 24/12: «Mis activos» casi no se usaba: la invitación (o tus activos) va justo después de las noticias
    orden = ["noticias", "mis"] + [k for k in orden if k not in ("noticias", "mis", "como", "apoyo")] + ["apoyo", "como"]
    # 29/12 (pedido de Emiliano: «los videos arriba de todo quedan raros»): arriba la noticia principal y las 2 chicas,
    # y enseguida la tira de videos (fijo); se miran adentro de Lepo.
    orden = ["noticias", "shorts"] + [k for k in orden if k not in ("noticias", "shorts")]
    if ss.get("cocina_ok"):
        _editor_inicio(orden, ocultas)

    def claves():
        _desde_tu_ultima_visita(precios, dolares, riesgo_pais)
        _claves_del_dia(precios, dolares, riesgo_pais)  # para quien entra unos segundos: lo esencial

    def como():
        st.markdown(titulo_app("¿Primera vez por acá? Así funciona Lepo"), unsafe_allow_html=True)
        st.markdown(como_funciona_html(PASOS_COMO_FUNCIONA), unsafe_allow_html=True)

    def resumen():
        # sábado y domingo: el resumen de la semana reemplaza al del día (si no hubo noticias en la semana, queda el del día)
        if not (es_finde and resumen_semanal(lugar="ini", compacto=True)):
            _bloque_resumen_dia(precios, dolares, riesgo_pais)

    def mis():
        if tickers_seguidos:  # sus activos y sus noticias nuevas, en una sola caja
            with st.container(key="inicio_mis"):
                _bloque_activos_inicio(precios, dolares, mercado, tickers_seguidos)
                _aviso_activos(tickers_seguidos, dentro=True)
        else:  # todavía no sigue nada: invitación con un toque (casi nadie descubría Mis activos)
            with st.container(key="inicio_mis_invita"):
                st.markdown(titulo_app("⭐ Armá tu lista en 10 segundos"), unsafe_allow_html=True)
                st.markdown('<div class="napo-tip"><b>Tocá las empresas que te interesan</b> y Lepo te arma tu propio resumen: '
                            'cómo les fue hoy, sus noticias y un audio de 30 segundos. Sin registrarte, sin mail y sin cargar '
                            'montos: queda guardado en tu celular.</div>', unsafe_allow_html=True)
                _accesos_rapidos("ini")
                boton_ir("Ver cómo funciona Mis activos →", "Mis activos", key="ini_ir_mis")

    def video():
        url = secreto("VIDEO_URL")  # opcional: video de presentación cargado en los Secrets
        if url:
            from napo_componentes import video_presentacion_html
            html_video = video_presentacion_html(url)
            with st.expander("▶️ Mirá cómo funciona Lepo (30 segundos)", expanded=False):
                if html_video:
                    st.markdown(html_video, unsafe_allow_html=True)
                else:
                    st.video(url)

    def noticias():
        st.markdown(titulo_app("📰 Lo más importante de la semana" if es_finde else "📰 Lo más importante de hoy"),
                    unsafe_allow_html=True)
        render_ultimas_noticias(limite=5)

    def apoyo():
        st.markdown(apoyo_html(), unsafe_allow_html=True)

    def mercado_bloque():
        col_dolar, col_dest = st.container(key="ini_fila_par").columns(2, gap="large")  # las dos cajas del mismo alto
        with col_dolar:
            panel_cambiario(dolares, riesgo_pais, "Así cerró la semana" if es_finde else "Panel cambiario")
        with col_dest:
            if not mercado.empty:
                _bloque_destacados(mercado, precios, semanal=es_finde)
            with st.popover("➕ Seguir un activo", width="stretch"):
                _form_agregar("inicio")

    def conversor():
        _conversor_dolares(dolares)

    def aguinaldo():
        _calculadora_aguinaldo(dolares)

    def balance():
        _balance_del_anio()

    def reporte():
        if reportes:
            st.markdown(titulo_app("🎧 El último reporte, para escuchar"), unsafe_allow_html=True)
            render_reportes(ordenar_reportes(reportes)[:1], "inicio")

    def agenda():
        _bloque_agenda(tickers_seguidos)
        st.markdown(canal_retorno_html(), unsafe_allow_html=True)

    def shorts_bloque():
        if shorts:
            st.markdown(titulo_app("▶️ En video: las noticias, en 1 minuto"), unsafe_allow_html=True)
            st.markdown(carrusel_shorts_html(shorts[:5]), unsafe_allow_html=True)

    def aprende():
        st.markdown(titulo_app("🎓 Lo básico, sin vueltas: aprendé en un minuto"), unsafe_allow_html=True)
        st.markdown(aprende_html(APRENDE), unsafe_allow_html=True)

    def videos_bloque():
        videos = leer_videos(secreto("VIDEOS_APRENDER"))  # Secret: «Título | link de YouTube | canal», un renglón por video
        if videos:
            st.markdown(titulo_app("▶️ Videos para aprender"), unsafe_allow_html=True)
            st.markdown(videos_html(videos), unsafe_allow_html=True)
            st.caption("Videos de creadores de contenido, elegidos por Lepo. Se miran acá mismo.")

    def tip_app():  # «📲 Descargá la app» para todos (dic-2026: antes solo a quien volvía y no se encontraba)
        if ss.get("_en_app") or _cookie("napo_tip_app") or ss.get("_tip_app_visto"):
            return
        with st.container(key="tip_app"):
            c1, c2 = st.columns([5, 1], vertical_alignment="center")
            c1.markdown(boton_descargar_app_html(), unsafe_allow_html=True)
            c2.button("Ya la tengo", key="tip_app_listo", on_click=_cb_tip_app_listo, width="stretch")

    bloques = {"claves": claves, "como": como, "resumen": resumen, "mis": mis, "video": video, "noticias": noticias,
               "apoyo": apoyo, "mercado": mercado_bloque, "conversor": conversor, "balance": balance, "aguinaldo": aguinaldo, "reporte": reporte, "agenda": agenda, "shorts": shorts_bloque,
               "aprende": aprende, "pregunta": _pregunta_del_dia, "videos": videos_bloque}
    _bienvenida_redes()
    for clave in orden:
        if clave not in ocultas:
            bloques[clave]()
            if clave == "mis":  # 24/12: «Descargá la app» va después de las noticias y de tu lista (arriba tapaba la principal)
                tip_app()
    st.caption(DISCLAIMER_CARTERA)


def pregunta_de_hoy(hoy=None) -> tuple[int, tuple]:
    """(número, pregunta) del día: rota sola, la misma para todos durante el día."""
    from datetime import datetime as _dt

    from napo_contenido import PREGUNTAS_DEL_DIA
    hoy = hoy or _dt.now(TZ_ARG).date()
    n = hoy.toordinal() % len(PREGUNTAS_DEL_DIA)
    return n, PREGUNTAS_DEL_DIA[n]


MEDALLAS_RACHA = [(3, "🔥", "En racha", "3 días seguidos"), (7, "🏅", "Una semana", "7 días seguidos"),
                  (15, "🥈", "Constancia", "15 días seguidos"), (30, "🏆", "Un mes entero", "30 días seguidos")]
MEDALLAS_ACIERTOS = [(5, "🌱", "Primeros pasos", "5 aciertos"), (15, "🎓", "Aprendiz", "15 aciertos"),
                     (40, "📘", "Conocedor", "40 aciertos"), (100, "🧠", "Experto", "100 aciertos")]


def leer_juego(texto: str) -> dict:
    """Cookie `napo_racha` = «fecha|racha|aciertos|respondidas|elegida» (sin datos personales)."""
    partes = (str(texto or "").split("|") + [""] * 5)[:5]
    try:
        return {"fecha": partes[0][:10], "racha": int(partes[1] or 0), "bien": int(partes[2] or 0),
                "total": int(partes[3] or 0), "elegida": int(partes[4]) if partes[4] != "" else None}
    except ValueError:
        return {"fecha": "", "racha": 0, "bien": 0, "total": 0, "elegida": None}


def escribir_juego(j: dict) -> str:
    return f'{j["fecha"]}|{j["racha"]}|{j["bien"]}|{j["total"]}|{"" if j["elegida"] is None else j["elegida"]}'


def sumar_respuesta(j: dict, hoy, elegida: int, correcta: bool) -> dict:
    """Actualiza racha y aciertos con la respuesta de hoy (si ya respondió hoy, no cambia nada)."""
    from datetime import timedelta
    if j["fecha"] == hoy.isoformat():
        return j
    seguida = j["fecha"] == (hoy - timedelta(days=1)).isoformat()
    return {"fecha": hoy.isoformat(), "racha": j["racha"] + 1 if seguida else 1, "bien": j["bien"] + int(correcta),
            "total": j["total"] + 1, "elegida": elegida}


def medallas_de(j: dict) -> list[tuple[str, str, str, bool]]:
    """[(emoji, nombre, cómo se gana, ganada)] de racha (la mejor alcanzada hoy) y de aciertos."""
    return ([(e, n, c, j["racha"] >= k) for k, e, n, c in MEDALLAS_RACHA]
            + [(e, n, c, j["bien"] >= k) for k, e, n, c in MEDALLAS_ACIERTOS])


def _juego_actual() -> dict:
    ss = st.session_state
    if "_juego" not in ss:
        ss["_juego"] = leer_juego(_cookie("napo_racha"))
    j = dict(ss["_juego"])
    from datetime import datetime as _dt, timedelta
    hoy = _dt.now(TZ_ARG).date()
    if j["fecha"] and j["fecha"] < (hoy - timedelta(days=1)).isoformat():
        j["racha"] = 0  # se cortó la racha (se muestra en 0 hasta que responda hoy)
    return j


def _cb_responder(n: int, i: int, correcta: bool):
    from datetime import datetime as _dt
    ss = st.session_state
    ss[f"_preg_{n}"] = i
    ss["_juego"] = sumar_respuesta(leer_juego(_cookie("napo_racha")) if "_juego" not in ss else ss["_juego"],
                                   _dt.now(TZ_ARG).date(), i, correcta)
    try:
        from napo_eventos import registrar
        registrar("pregunta", f"{n}:{'bien' if correcta else 'mal'}")
    except Exception:
        pass


def _cb_practica():
    import random
    from napo_contenido import PREGUNTAS_DEL_DIA
    n_hoy, _ = pregunta_de_hoy()
    ss = st.session_state
    ss["_practica"] = random.choice([k for k in range(len(PREGUNTAS_DEL_DIA)) if k not in (n_hoy, ss.get("_practica"))])
    ss.pop("_practica_elegida", None)


def _cb_practica_responder(i: int, correcta: bool):
    ss = st.session_state
    ss["_practica_elegida"] = i
    ss["_practica_bien"] = ss.get("_practica_bien", 0) + int(correcta)
    ss["_practica_total"] = ss.get("_practica_total", 0) + 1


def _resultado_html(opciones, correcta, elegida, explicacion, titulo_bien="¡Bien! 🎉") -> str:
    bien = elegida == correcta
    filas = "".join(
        f'<div class="napo-preg-op {"ok" if i == correcta else ("mal" if i == elegida else "")}">'
        f'{"✓ " if i == correcta else ("✕ " if i == elegida else "")}{html.escape(op)}</div>'
        for i, op in enumerate(opciones))
    return (f'<div class="napo-preg-r {"ok" if bien else "mal"}"><b>{titulo_bien if bien else "Casi. La respuesta es la marcada en verde."}</b>'
            f'{filas}<p>{html.escape(explicacion)}</p></div>')


def compartir_racha_html(j: dict) -> str:
    """«Desafiá a alguien» por WhatsApp: la racha + el link a Inicio (para que el juego traiga gente)."""
    from urllib.parse import quote

    from napo_componentes import ICONO_WHATSAPP, url_app
    enlace = f"{url_app()}/?s=inicio&utm_source=whatsapp&utm_campaign=pregunta"
    racha = j.get("racha", 0)
    texto = (f"Llevo 🔥 {racha} {'día' if racha == 1 else 'días'} seguidos respondiendo la pregunta del día de Lepo "
             f"({j.get('bien', 0)} aciertos). ¿Te animás? 🧠 {enlace}") if racha > 1 else \
            f"Respondí la pregunta del día de Lepo 🧠 Son preguntas cortas de finanzas, una por día. ¿Te animás? {enlace}"
    return (f'<a class="napo-wa-resumen napo-reto" href="https://wa.me/?text={html.escape(quote(texto), quote=True)}" '
            f'target="_blank" rel="noopener noreferrer"><span>{ICONO_WHATSAPP}</span>Desafiá a alguien por WhatsApp<span class="napo-sr"> (se abre en otra pestaña)</span></a>')


def _marcador_html(j: dict) -> str:
    gan = [m for m in medallas_de(j) if m[3]]
    prox = next((m for m in medallas_de(j) if not m[3]), None)
    medallas = "".join(f'<span class="napo-med" title="{html.escape(c)}">{e} {html.escape(n)}</span>' for e, n, c, _ in gan)
    return (f'<div class="napo-marcador"><div class="napo-mc"><small>Racha</small><b>🔥 {j["racha"]} {"día" if j["racha"] == 1 else "días"}</b></div>'
            f'<div class="napo-mc"><small>Aciertos</small><b>✅ {j["bien"]} de {j["total"]}</b></div>'
            f'<div class="napo-mc med"><small>Medallas</small><div>{medallas or "<span class=napo-med-vacia>Todavía ninguna</span>"}</div>'
            + (f'<span class="napo-prox">Próxima: {prox[0]} {html.escape(prox[1])} ({html.escape(prox[2])})</span>' if prox else "")
            + '</div></div>')


def _pregunta_del_dia():
    """«🧠 La pregunta del día» con juego: racha de días, aciertos y medallas (guardados solo en este navegador,
    cookie `napo_racha`), más preguntas de práctica que no cuentan para la racha. Educativo, sin consejos."""
    from datetime import datetime as _dt
    from napo_contenido import PREGUNTAS_DEL_DIA
    ss = st.session_state
    n, (pregunta, opciones, correcta, explicacion) = pregunta_de_hoy()
    j = _juego_actual()
    hoy = _dt.now(TZ_ARG).date().isoformat()
    elegida = ss.get(f"_preg_{n}", j["elegida"] if j["fecha"] == hoy else None)
    with st.container(key="preg_dia"):
        st.markdown(titulo_app("🧠 La pregunta del día"), unsafe_allow_html=True)
        st.markdown(_marcador_html(j), unsafe_allow_html=True)
        st.markdown(f'<div class="napo-preg-q">{html.escape(pregunta)}</div>', unsafe_allow_html=True)
        if elegida is None:
            cols = st.columns(len(opciones))
            for i, (col, op) in enumerate(zip(cols, opciones)):
                with col:
                    st.button(op, key=f"preg_{n}_{i}", on_click=_cb_responder, args=(n, i, i == correcta), width="stretch")
            st.caption("Respondé todos los días para sumar racha 🔥. Tu progreso queda guardado solo en este navegador.")
            return
        st.markdown(_resultado_html(opciones, correcta, elegida, explicacion), unsafe_allow_html=True)
        st.markdown(compartir_racha_html(j), unsafe_allow_html=True)
        # práctica: otras preguntas, sin límite y sin tocar la racha
        p = ss.get("_practica")
        if p is None:
            st.button("🎯 Practicá con otra pregunta", key="preg_practica", on_click=_cb_practica, width="stretch")
            st.caption("Mañana hay una pregunta nueva para tu racha.")
            return
        pq, pops, pok, pexp = PREGUNTAS_DEL_DIA[p]
        st.markdown(f'<div class="napo-preg-q practica"><span>🎯 Práctica</span>{html.escape(pq)}</div>', unsafe_allow_html=True)
        pel = ss.get("_practica_elegida")
        if pel is None:
            cols = st.columns(len(pops))
            for i, (col, op) in enumerate(zip(cols, pops)):
                with col:
                    st.button(op, key=f"prac_{p}_{i}", on_click=_cb_practica_responder, args=(i, i == pok), width="stretch")
        else:
            st.markdown(_resultado_html(pops, pok, pel, pexp), unsafe_allow_html=True)
            st.button("🎯 Otra más", key="preg_practica_otra", on_click=_cb_practica, width="stretch")
            st.caption(f"Práctica de hoy: {ss.get('_practica_bien', 0)} de {ss.get('_practica_total', 0)} bien. "
                       "La práctica no suma a la racha.")


def terminos_glosario() -> list[tuple[str, str]]:
    """Todos los términos que Lepo explica (glosario, aprendé, dólares, indicadores y noticias), sin repetir, de la A a la Z."""
    from napo_contenido import APRENDE, GLOSARIO, GLOSARIO_DOLARES, GLOSARIO_GUIA, GLOSARIO_INDICADORES, TERMINOS_NOTICIAS
    from napo_buscador import normalizar
    todos = ([(t, d) for _, t, d in APRENDE] + list(GLOSARIO.items()) + list(GLOSARIO_DOLARES) + list(GLOSARIO_INDICADORES)
             + [(n, d) for n, _, d in TERMINOS_NOTICIAS] + list(GLOSARIO_GUIA))
    vistos, salida = set(), []
    for t, d in todos:
        clave = normalizar(re.sub(r"\s*\(.*?\)", "", t))
        if clave not in vistos:
            vistos.add(clave); salida.append((t, d))
    return sorted(salida, key=lambda x: normalizar(x[0]))


def _glosario_completo():
    """Ayuda › Glosario: buscador de términos, todos explicados simple."""
    from napo_buscador import normalizar
    st.caption("Todos los términos que usamos en Lepo, explicados simple. Informativo: no son consejos de inversión.")
    q = st.text_input("Buscar un término", placeholder="Por ejemplo: MEP, riesgo país, CEDEAR…", key="glosario_q",
                      label_visibility="collapsed")
    terminos = terminos_glosario()
    if q.strip():
        n = normalizar(q)
        terminos = [(t, d) for t, d in terminos if n in normalizar(t) or n in normalizar(d)]
    if not terminos:
        estado_vacio("No encontramos ese término", "Probá con otra palabra. Si te falta alguno, avisanos y lo sumamos.", "📘")
        return
    st.markdown('<div class="napo-glosario-pag">' + "".join(
        f'<div class="napo-glo-item"><b>{html.escape(t)}</b><p>{html.escape(d)}</p></div>' for t, d in terminos) + "</div>",
        unsafe_allow_html=True)


SOLAPAS_AYUDA = ["Cómo trabajamos", "Glosario", "Preguntas frecuentes", "Quiénes somos", "Aviso legal", "Privacidad", "Prensa", "📲 Instalar"]


CONTACTO_PRENSA = "lepofinanzas@gmail.com"  # mail público de Lepo (dic-2026); el Secret PRENSA_CONTACTO lo reemplaza


def prensa_datos() -> list[tuple[str, str]]:
    """Cifras para notas de prensa, contadas desde la configuración (no se desactualizan)."""
    from collections import Counter
    from napo_contenido import PREGUNTAS_DEL_DIA
    tipos = Counter(v.get("tipo") for v in ACTIVOS.values())
    return [
        (str(tipos.get("Acción", 0)), "acciones argentinas"),
        (str(tipos.get("CEDEAR", 0)), "CEDEARs"),
        ("Gratis", "sin registro ni datos personales"),
        (str(len(PREGUNTAS_DEL_DIA)), "preguntas para aprender jugando"),
    ]


@st.cache_data(show_spinner=False)
def _logo_prensa() -> bytes:
    from napo_imagen import logo_png
    return logo_png(1024)


def _ayuda_prensa():
    from napo_contenido import PRENSA_AUTOR, PRENSA_ORIGEN, PRENSA_RESUMEN
    e = html.escape
    datos = "".join(f'<div class="napo-prensa-dato" role="listitem"><b>{e(n)}</b><span>{e(t)}</span></div>' for n, t in prensa_datos())
    st.markdown(
        f'<div class="napo-prensa"><div class="napo-seccion-t">Prensa</div>'
        f'<p class="napo-prensa-lead">{e(PRENSA_RESUMEN)}</p>'
        f'<div class="napo-prensa-datos" role="list">{datos}</div>'
        f'<p>{e(PRENSA_ORIGEN)}</p><p>{e(PRENSA_AUTOR)}</p></div>',
        unsafe_allow_html=True,
    )
    c1, c2 = st.columns(2)
    with c1:
        st.download_button("⬇️ Descargar el logo (PNG)", data=_logo_prensa(), file_name="lepo_logo.png", mime="image/png",
                           key="prensa_logo", width="stretch",
                           on_click=registrar, args=("prensa_logo",))
    with c2:
        texto = f"{PRENSA_RESUMEN}\n\n{PRENSA_ORIGEN}\n\n{PRENSA_AUTOR}\n\nlepofinanzas.com.ar"
        st.download_button("📄 Descargar el texto", data=texto.encode("utf-8"), file_name="lepo_prensa.txt",
                           mime="text/plain", key="prensa_txt", width="stretch")
    contacto = secreto("PRENSA_CONTACTO", CONTACTO_PRENSA).strip()
    if contacto:
        href = contacto if contacto.startswith(("https://", "mailto:")) else (f"mailto:{contacto}" if "@" in contacto else "")
        if href:
            st.markdown(boton_link_html(f"✉️ Escribinos: {contacto.removeprefix('mailto:')}", href), unsafe_allow_html=True)
    st.markdown(redes_html("tarjeta"), unsafe_allow_html=True)


def _html_metodologia() -> str:
    e = html.escape
    pasos = "".join(
        f'<div class="napo-metodo-paso"><span class="napo-metodo-n">{e(n)}</span><b>{e(t)}</b><p>{e(d)}</p></div>'
        for n, t, d in METODO_PASOS
    )
    estados = "".join(
        f'<div class="napo-estado-fila"><span class="napo-chip {e(c)}">{e(nombre)}</span><span>{e(desc)}</span></div>'
        for c, nombre, desc in ESTADOS_EXPLICADOS
    )
    bloques = "".join(
        f'<div class="napo-metodo-bloque"><div class="napo-metodo-ic">{e(ic)}</div><div><b>{e(t)}</b><p>{e(d)}</p></div></div>'
        for ic, t, d in METODO_BLOQUES
    )
    return (
        f'<div class="napo-seccion-t">Nuestro método, en cuatro pasos</div><div class="napo-metodo-pasos">{pasos}</div>'
        f'<div class="napo-seccion-t">Qué significa cada estado</div><div class="napo-estados">{estados}</div>'
        f'<div class="napo-metodo-bloques">{bloques}</div>'
        f'{_html_fuentes_aprobadas()}'
    )


def _html_fuentes_aprobadas() -> str:
    """Las únicas fuentes de donde sacamos noticias (napo_fuentes.py)."""
    from napo_fuentes import por_categoria
    e = html.escape
    grupos = "".join(
        f'<div class="napo-fuentes-grupo"><b>{e(titulo)}</b><p>{e(" · ".join(nombres))}</p></div>'
        for titulo, nombres in por_categoria()
    )
    return (
        '<div class="napo-seccion-t">De dónde sacamos las noticias</div>'
        '<p class="napo-fuentes-intro">Solo usamos fuentes oficiales, agencias de noticias y medios de renombre. '
        'Si una noticia no aparece en ninguna de estas fuentes, no la publicamos.</p>'
        f'<div class="napo-fuentes">{grupos}</div>'
    )


def tab_ayuda(url_feedback: str = ""):
    """Metodología, preguntas frecuentes, quiénes somos y aviso legal."""
    _titulo_pagina("Ayuda", "Cómo trabajamos, qué es Lepo y qué tener en cuenta antes de usar la información.")
    solapa = selector_pildoras("Ver", SOLAPAS_AYUDA, "ayuda_solapa", st.session_state.pop("_ayuda_inicial", SOLAPAS_AYUDA[0]))
    st.session_state["_titulo_sub"] = str(solapa or "").replace("📲", "").strip()  # pestaña: «Glosario · Ayuda · Lepo»
    if solapa == "Cómo trabajamos":
        st.markdown(_html_metodologia(), unsafe_allow_html=True)
    elif solapa == "Glosario":
        _glosario_completo()
    elif solapa == "Preguntas frecuentes":
        for i, (pregunta, respuesta) in enumerate(FAQ):
            with st.expander(pregunta, expanded=(i == 0)):
                st.write(respuesta)
    elif solapa == "Quiénes somos":
        st.markdown(
            f'<div class="napo-quienes"><div class="napo-seccion-t">Quiénes somos</div><p>{html.escape(QUIENES_SOMOS)}</p>'
            f'<p class="napo-quienes-beta">{html.escape(QUIENES_SOMOS_BETA)}</p></div>',
            unsafe_allow_html=True,
        )
        st.markdown(redes_html("tarjeta"), unsafe_allow_html=True)
        _mail = secreto("PRENSA_CONTACTO", CONTACTO_PRENSA).strip().removeprefix("mailto:")
        if "@" in _mail:
            st.markdown(boton_link_html(f"✉️ Escribinos: {_mail}", f"mailto:{_mail}"), unsafe_allow_html=True)
        st.markdown(canal_retorno_html(), unsafe_allow_html=True)
        st.markdown(apoyo_html(), unsafe_allow_html=True)
        if url_feedback:
            st.markdown(boton_link_html("💬 Contanos qué mejorarías ↗", url_feedback), unsafe_allow_html=True)
    elif solapa == "Privacidad":
        from napo_contenido import PRIVACIDAD
        bloques = "".join(f'<div class="napo-priv-b"><b>{html.escape(t)}</b><p>{html.escape(x)}</p></div>' for t, x in PRIVACIDAD)
        st.markdown(f'<div class="napo-priv"><div class="napo-seccion-t">Privacidad y cookies</div>{bloques}</div>',
                    unsafe_allow_html=True)
    elif solapa == "Prensa":
        _ayuda_prensa()
    elif solapa == "📲 Instalar":
        st.markdown(instalar_app_html(), unsafe_allow_html=True)
    else:
        st.markdown(aviso_legal_html(DISCLAIMER_LARGO), unsafe_allow_html=True)

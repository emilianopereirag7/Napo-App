"""«El mercado hoy, en un minuto»: resumen del día armado SOLO con datos reales, para leer o escuchar.

Cada frase sale de una fuente que la app ya consulta (Yahoo Finance, DolarApi, ArgentinaDatos y las
noticias publicadas). Si un dato no está, esa frase no se dice: nunca se completa con cifras inventadas.
El texto describe; no interpreta ni recomienda.
"""
from __future__ import annotations

import html
from datetime import datetime

import streamlit as st

from napo_config import ACTIVOS, TZ_ARG
from napo_datos import resumen_serie, serie_activo
from napo_formatos import fmt_numero
from napo_reportes import generar_audio
from napo_voz import nombre_hablado, preparar_para_voz

_DOLARES = [("oficial", "el oficial"), ("bolsa", "el MEP"), ("contadoconliqui", "el contado con liquidación"), ("blue", "el blue")]


def _pct(valor: float) -> str:
    return fmt_numero(abs(valor), 1) + "%"


def _mueve(valor: float) -> str:
    if abs(valor) < 0.05:
        return "queda prácticamente sin cambios"
    return ("sube " if valor > 0 else "baja ") + _pct(valor)


def _dia(fecha) -> str:
    try:
        return fecha.strftime("%d/%m")
    except Exception:
        return ""


def _nombre(ticker: str) -> str:
    return nombre_hablado(ACTIVOS.get(ticker, {}).get("nombre", ticker))


def armar_resumen(precios, dolares, riesgo_pais, eventos: list[dict] | None) -> dict:
    """Devuelve {"frases": [(titulo, texto)], "voz": str}. Lista vacía si no hay ningún dato.

    Con los mismos datos arma dos textos: el de pantalla (corto, con cifras) y el de la voz
    (frases cortas, transiciones habladas y nombres de empresas en lugar de tickers).
    """
    frases: list[tuple[str, str]] = []
    voz: list[str] = []

    # Bolsa (último dato diario disponible)
    merval = resumen_serie(serie_activo(precios, "^MERV"))
    sp = resumen_serie(serie_activo(precios, "^GSPC"))
    if merval or sp:
        fecha = _dia((merval or sp)["fecha"])
        partes = ([f"el Merval {_mueve(merval['var'])} en pesos"] if merval else []) + ([f"el S&P 500 {_mueve(sp['var'])}"] if sp else [])
        frases.append(("Bolsa", f"En la última rueda{f' ({fecha})' if fecha else ''}, " + " y ".join(partes) + "."))
        hablado = "Arrancamos con la bolsa."
        if merval:
            hablado += f" En la última rueda, el Merval {_mueve(merval['var'])} en pesos."
        if sp:
            hablado += f" En Wall Street, el S&P 500 {_mueve(sp['var'])}."
        voz.append(hablado)

    # Dólares
    cotizaciones = [(nombre, (dolares or {}).get(casa, {}).get("venta")) for casa, nombre in _DOLARES]
    cotizaciones = [(n, v) for n, v in cotizaciones if v is not None]
    if cotizaciones:
        partes = [f"{n}, a $\u00a0{fmt_numero(v, 0)}" for n, v in cotizaciones]  # «$» y número sin cortarse
        texto = partes[0] if len(partes) == 1 else "; ".join(partes[:-1]) + "; y " + partes[-1]
        frases.append(("Dólar", f"Para la venta, {texto}."))
        primero, *resto = cotizaciones
        hablado = f"Vamos al dólar. {primero[0][:1].upper() + primero[0][1:]} se vende a {fmt_numero(primero[1], 0)} pesos."
        for i, (n, v) in enumerate(resto):
            conector = "Y " if i == len(resto) - 1 and len(resto) > 1 else ""
            hablado += f" {conector}{n if conector else n[:1].upper() + n[1:]}, a {fmt_numero(v, 0)}."
        voz.append(hablado)

    # Riesgo país
    if riesgo_pais and riesgo_pais.get("valor") is not None:
        valor = int(round(riesgo_pais["valor"]))
        frases.append(("Riesgo país", f"Está en {valor} puntos básicos."))
        voz.append(f"El riesgo país está en {valor} puntos básicos.")

    # Lo que más se movió entre las más operadas
    filas = []
    for ticker, datos in ACTIVOS.items():
        r = resumen_serie(serie_activo(precios, datos["yahoo"]))
        if r and r["ultimo"]:
            filas.append((ticker, r["var"], r["volumen"] * r["ultimo"]))
    if len(filas) >= 5:
        operadas = sorted(filas, key=lambda f: f[2], reverse=True)[:15]
        sube = max(operadas, key=lambda f: f[1])
        baja = min(operadas, key=lambda f: f[1])
        pantalla, hablado = [], []
        if sube[1] > 0:
            pantalla.append(f"subió más {_nombre(sube[0])} ({sube[0]}), {_pct(sube[1])}")
            hablado.append(f"la que más subió fue {_nombre(sube[0])}, un {_pct(sube[1])}.")
        if baja[1] < 0:
            pantalla.append(f"bajó más {_nombre(baja[0])} ({baja[0]}), {_pct(baja[1])}")
            hablado.append(f"La que más bajó fue {_nombre(baja[0])}, un {_pct(baja[1])}.")
        if pantalla:
            frases.append(("Lo que más se movió", "Entre las 15 más operadas, " + "; y ".join(pantalla) + "."))
            hablado[0] = hablado[0][:1].lower() + hablado[0][1:]
            voz.append("Entre las acciones y cedears más operados, " + " ".join(hablado))

    # Última noticia verificada: solo si es de hoy (una de ayer no se presenta como novedad)
    if eventos:
        from napo_actualidad import DIAS_SEMANA, _parse_fecha, dia_de_la_noticia, dia_vigente

        dia, _, es_hoy = dia_vigente(eventos)
        de_hoy = sorted((e for e in eventos if dia_de_la_noticia(e) == dia and e.get("title")),
                        key=lambda e: _parse_fecha(e.get("updated_at")), reverse=True)
        if de_hoy:
            titulo = str(de_hoy[0].get("title", "")).strip().rstrip(".")
            cuando = "Hoy" if es_hoy else f"El {DIAS_SEMANA[dia.weekday()]}"
            cuantas = f"{cuando} {'hubo' if not es_hoy else 'hay'} {len(de_hoy)} {'noticia' if len(de_hoy) == 1 else 'noticias'}. "
            frases.append(("Última noticia", f"{cuantas}«{titulo}»."))
            voz.append(f"Y en las noticias verificadas {'de hoy' if es_hoy else 'del ' + DIAS_SEMANA[dia.weekday()]}, "
                       f"lo último es: {titulo}.")

    texto_voz = ""
    if frases:
        texto_voz = preparar_para_voz(
            "Hola. Este es el mercado de hoy, en un minuto. " + " ".join(voz)
            + " Esto fue Lepo."  # la aclaración de demora y de que no es recomendación queda escrita en la tarjeta
        )
    return {"frases": frases, "voz": texto_voz}


def armar_resumen_activos(tickers: list[str], precios, eventos: list[dict] | None, maximo_voz: int = 6,
                          dolares: dict | None = None, riesgo_pais: dict | None = None) -> dict:
    """«Tus activos hoy»: cómo le fue a cada activo seguido en la última rueda y si hay noticias nuevas.

    Igual que el resumen del día: solo datos reales; un activo sin precio no se menciona.
    """
    filas = []
    for ticker in tickers:
        datos = ACTIVOS.get(ticker)
        r = resumen_serie(serie_activo(precios, datos["yahoo"])) if datos else None
        if r:
            filas.append((ticker, datos["nombre"], r["var"], r["ultimo"], r["fecha"]))
    if not filas:
        return {"frases": [], "voz": ""}
    filas.sort(key=lambda f: abs(f[2]), reverse=True)
    suben = sum(1 for f in filas if f[2] >= 0.05)
    bajan = sum(1 for f in filas if f[2] <= -0.05)
    fecha = _dia(filas[0][4])

    def balance(n_total):
        partes = []
        if suben:
            partes.append(f"{suben} {'subió' if suben == 1 else 'subieron'}")
        if bajan:
            partes.append(f"{bajan} {'bajó' if bajan == 1 else 'bajaron'}")
        quietos = n_total - suben - bajan
        if quietos:
            partes.append(f"{quietos} {'quedó' if quietos == 1 else 'quedaron'} casi sin cambios")
        return ", ".join(partes[:-1]) + (" y " if len(partes) > 1 else "") + partes[-1]

    total = len(filas)
    tus = "tu único activo con precio" if total == 1 else f"tus {total} activos con precio"
    frases = [("Balance", f"En la última rueda{f' ({fecha})' if fecha else ''}, de {tus}, {balance(total)}.")]
    for ticker, nombre, var, ultimo, _ in filas[:8]:
        frases.append((ticker, f"{nombre_hablado(nombre)} {_mueve(var)} · $\u00a0{fmt_numero(ultimo, 2)}"))
    voz = [f"De tus {total} activos, {balance(total)}."] if total > 1 else []
    for ticker, nombre, var, _, _ in filas[:maximo_voz]:
        voz.append(f"{nombre_hablado(nombre)} {_mueve(var)}.")
    if total > maximo_voz:
        voz.append(f"Y tenés {total - maximo_voz} más en la lista.")

    # contexto: cómo les fue a los índices (así hay reporte aunque no haya noticias de tus activos)
    contexto_pantalla, contexto_voz = [], []
    for nombre, simbolo in (("Merval", "^MERV"), ("S&P 500", "^GSPC"), ("Nasdaq", "^IXIC")):
        r = resumen_serie(serie_activo(precios, simbolo))
        if r:
            contexto_pantalla.append(f"{nombre} {_mueve(r['var'])}")
            contexto_voz.append(f"el {nombre} {_mueve(r['var'])}")
    mep = (dolares or {}).get("bolsa") or {}
    if mep.get("venta") is not None:
        contexto_pantalla.append(f"dólar MEP $\u00a0{fmt_numero(mep['venta'], 0)}")
        contexto_voz.append(f"el dólar MEP a {fmt_numero(mep['venta'], 0)} pesos")
    if riesgo_pais and riesgo_pais.get("valor") is not None:
        contexto_pantalla.append(f"riesgo país {int(round(riesgo_pais['valor']))} pb")
        contexto_voz.append(f"el riesgo país en {int(round(riesgo_pais['valor']))} puntos")
    if contexto_pantalla:
        frases.append(("Contexto", "; ".join(contexto_pantalla) + "."))
        voz.append("Para tener contexto: " + ", ".join(contexto_voz[:-1]) + (" y " if len(contexto_voz) > 1 else "")
                   + contexto_voz[-1] + ".")

    # noticias publicadas de hoy que nombran a tus activos
    if eventos:
        from napo_actualidad import dia_de_la_noticia, dia_vigente
        dia, _, _ = dia_vigente(eventos)
        seguidos = {t.upper() for t in tickers}
        propias = [e for e in eventos if dia_de_la_noticia(e) == dia and seguidos & {str(t).upper() for t in e.get("related_tickers", [])}]
        if propias:
            ultima = max(propias, key=lambda e: str(e.get("updated_at") or ""))
            titulo = str(ultima.get("title", "")).strip().rstrip(".")
            frases.append(("Noticias", f"{len(propias)} de hoy sobre tus activos. La última: «{titulo}»."))
            voz.append(f"Sobre tus activos, la última noticia de hoy es: {titulo}.")

    texto_voz = preparar_para_voz(
        "Hola. Estos son tus activos hoy. " + " ".join(voz)
        + " Esto fue Lepo."
    )
    return {"frases": frases, "voz": texto_voz}


@st.cache_data(ttl=1800, max_entries=12, show_spinner=False)
def _audio_guardado(texto: str) -> bytes:
    """Genera la voz una vez por texto y la guarda media hora (todas las visitas comparten el mismo audio)."""
    audio, aviso = generar_audio(texto)
    if not audio:
        raise RuntimeError(aviso or "sin audio")  # un error no se guarda: la próxima visita lo vuelve a intentar
    return audio


def audio_resumen(texto: str):
    try:
        return _audio_guardado(texto)
    except Exception:
        return None


def resumen_html(frases: list[tuple[str, str]], titulo: str = "🎧 El mercado hoy, en un minuto",
                 fuentes: str = "Fuentes: Yahoo Finance, DolarApi, ArgentinaDatos y noticias publicadas en Lepo.") -> str:
    filas = "".join(
        f'<div class="napo-resumen-fila"><span>{html.escape(t)}</span><p>{html.escape(x)}</p></div>' for t, x in frases
    )
    ahora = datetime.now(TZ_ARG).strftime("%H:%M")
    return (
        f'<div class="napo-resumen-cab"><div class="napo-resumen-t">{html.escape(titulo)}</div>'
        f'<div class="napo-resumen-h">Actualizado {ahora} hs · se arma solo con datos reales</div></div>'
        f'<div class="napo-resumen-cuerpo">{filas}</div>'
        f'<div class="napo-resumen-n">{html.escape(fuentes)} '
        'Datos con posible demora. Describe lo que pasó; no es una recomendación.</div>'
    )

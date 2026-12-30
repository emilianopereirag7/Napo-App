"""«El mercado hoy, en un minuto»: resumen del día armado SOLO con datos reales, para leer o escuchar.

Cada frase sale de una fuente que la app ya consulta (Yahoo Finance, DolarApi, ArgentinaDatos y las
noticias publicadas). Si un dato no está, esa frase no se dice: nunca se completa con cifras inventadas.
El texto describe; no interpreta ni recomienda.
"""
from __future__ import annotations

import html
from datetime import datetime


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


def mercado_cerrado_hoy(ahora: datetime | None = None) -> bool:
    """Sábado, domingo o feriado nacional (hora Argentina)."""
    ahora = (ahora or datetime.now(TZ_ARG)).astimezone(TZ_ARG)
    if ahora.weekday() >= 5:
        return True
    try:
        from napo_calendario import es_feriado_nacional
        return es_feriado_nacional(ahora.date())
    except Exception:
        return False


def texto_boton_escuchar(ahora: datetime | None = None) -> str:
    """Botón de la portada y de la bienvenida: los días sin rueda no promete «el mercado de hoy» (18/12)."""
    return ("Escuchá cómo cerró el mercado · 1 minuto" if mercado_cerrado_hoy(ahora)
            else "Escuchá el mercado de hoy · 1 minuto")


def _saludo_resumen(ahora: datetime | None = None) -> str:
    """18/12: un sábado, domingo o feriado el audio decía «el mercado de hoy» con datos del último día hábil."""
    ahora = (ahora or datetime.now(TZ_ARG)).astimezone(TZ_ARG)
    if not mercado_cerrado_hoy(ahora):
        return "Hola. Este es el mercado de hoy, en un minuto. "
    from napo_calendario import nombre_cierre, vuelve_la_rueda
    motivo = "fin de semana" if ahora.weekday() >= 5 else nombre_cierre(ahora.date())
    return (f"Hola. Es {motivo} y los mercados están cerrados: vuelven a operar {vuelve_la_rueda(ahora.date(), voz=True)}. "
            "Así quedó todo en la última rueda, en un minuto. ")


def armar_resumen(precios, dolares, riesgo_pais, eventos: list[dict] | None) -> dict:
    """Devuelve {"frases": [(titulo, texto)], "voz": str}. Lista vacía si no hay ningún dato.

    Con los mismos datos arma dos textos: el de pantalla (corto, con cifras) y el de la voz
    (frases cortas, transiciones habladas y nombres de empresas en lugar de tickers).
    """
    frases: list[tuple[str, str]] = []
    voz: list[str] = []

    # Bolsa (último dato diario disponible): los tres índices que más mira la gente
    indices = [(n, resumen_serie(serie_activo(precios, sim))) for n, sim in (("el Merval", "^MERV"), ("el S&P 500", "^GSPC"),
                                                                             ("el Nasdaq", "^IXIC"))]
    indices = [(n, r) for n, r in indices if r]
    if indices:
        fecha = _dia(indices[0][1]["fecha"])
        partes = [f"{n} {_mueve(r['var'])}" + (" en pesos" if "Merval" in n else "") for n, r in indices]
        texto = partes[0] if len(partes) == 1 else ", ".join(partes[:-1]) + " y " + partes[-1]
        frases.append(("Bolsa", f"En la última rueda{f' ({fecha})' if fecha else ''}, {texto}."))
        voz.append("Arrancamos con la bolsa. En la última rueda, " + texto + ".")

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

    # El riesgo país se muestra en el panel de cotizaciones (no en el resumen)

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
                        key=lambda e: _parse_fecha(e.get("sort_at") or e.get("updated_at")), reverse=True)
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
            _saludo_resumen() + " ".join(voz)
            + " Esto fue Lepo."  # la aclaración de demora y de que no es recomendación queda escrita en la tarjeta
        )
    return {"frases": frases, "voz": texto_voz}


def _var_semana(serie):
    """Variación de las últimas 5 ruedas (cierre de hoy contra el de 5 ruedas atrás); None si no hay datos."""
    try:
        c = serie["Close"].dropna()
        return (float(c.iloc[-1]) / float(c.iloc[-6]) - 1) * 100 if len(c) >= 6 else None
    except Exception:
        return None


def armar_resumen_activos(tickers: list[str], precios, eventos: list[dict] | None, maximo_voz: int = 6,
                          dolares: dict | None = None, riesgo_pais: dict | None = None, semanal: bool = False) -> dict:
    """«Tus activos hoy»: cómo le fue a cada activo seguido en la última rueda y si hay noticias nuevas.

    Igual que el resumen del día: solo datos reales; un activo sin precio no se menciona.
    """
    filas = []
    for ticker in tickers:
        datos = ACTIVOS.get(ticker)
        serie = serie_activo(precios, datos["yahoo"]) if datos else None
        r = resumen_serie(serie) if datos else None
        if r:
            var = _var_semana(serie) if semanal else None  # fin de semana: cómo les fue en la semana
            filas.append((ticker, datos["nombre"], r["var"] if var is None else var, r["ultimo"], r["fecha"]))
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
    cuando = (f"En la semana{f' (hasta el {fecha})' if fecha else ''}" if semanal
              else f"En la última rueda{f' ({fecha})' if fecha else ''}")
    frases = [("Balance", f"{cuando}, de {tus}, {balance(total)}.")]
    for ticker, nombre, var, ultimo, _ in filas[:8]:
        frases.append((ticker, f"{nombre_hablado(nombre)} {_mueve(var)} · $\u00a0{fmt_numero(ultimo, 2)}"))
    if total > 1 and suben == total:
        voz = [f"{'En la semana subieron' if semanal else 'Subieron'} los {total}."]
    elif total > 1 and bajan == total:
        voz = [f"{'En la semana bajaron' if semanal else 'Bajaron'} los {total}."]
    else:
        voz = [f"{'En la semana, de' if semanal else 'De'} tus {total} activos, {balance(total)}."] if total > 1 else []
    for ticker, nombre, var, _, _ in filas[:maximo_voz]:  # «en la semana» ya se dijo arriba: no se repite en cada uno
        voz.append(f"{nombre_hablado(nombre)} {_mueve(var)}.")
    if total > maximo_voz:
        voz.append(f"Y tenés {total - maximo_voz} más en la lista.")

    # contexto: cómo les fue a los índices (así hay reporte aunque no haya noticias de tus activos)
    contexto_pantalla, contexto_voz = [], []
    for nombre, simbolo in (("Merval", "^MERV"), ("S&P 500", "^GSPC"), ("Nasdaq", "^IXIC")):
        serie_ix = serie_activo(precios, simbolo)
        r = resumen_serie(serie_ix)
        if r:
            # 18/12: el fin de semana el contexto también es de la semana (antes decía la variación del viernes)
            var_ix = (_var_semana(serie_ix) if semanal else None)
            var_ix = r["var"] if var_ix is None else var_ix
            contexto_pantalla.append(f"{nombre} {_mueve(var_ix)}")
            contexto_voz.append(f"el {nombre} {_mueve(var_ix)}")
    mep = (dolares or {}).get("bolsa") or {}
    if mep.get("venta") is not None:
        contexto_pantalla.append(f"dólar MEP $\u00a0{fmt_numero(mep['venta'], 0)}")
        contexto_voz.append(f"el dólar MEP a {fmt_numero(mep['venta'], 0)} pesos")
    if riesgo_pais and riesgo_pais.get("valor") is not None:
        contexto_pantalla.append(f"riesgo país {int(round(riesgo_pais['valor']))} pb")
        contexto_voz.append(f"el riesgo país en {int(round(riesgo_pais['valor']))} puntos")
    if contexto_pantalla:
        frases.append(("Contexto" + (" de la semana" if semanal else ""), "; ".join(contexto_pantalla) + "."))
        voz.append(("Para tener contexto, en la semana: " if semanal else "Para tener contexto: ") + ", ".join(contexto_voz[:-1]) + (" y " if len(contexto_voz) > 1 else "")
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
        ("Hola. Es fin de semana: así les fue a tus activos en la semana. " if semanal else "Hola. Estos son tus activos hoy. ")
        + " ".join(voz)
        + " Esto fue Lepo."
    )
    return {"frases": frases, "voz": texto_voz}


# ---------------------------------------------------------------- audios precargados
# La voz tarda varios segundos en generarse. Para que al tocar ▶ arranque enseguida, los audios se preparan en
# segundo plano apenas alguien abre la página, y quedan guardados en memoria para todas las visitas (media hora).
# Si alguien toca ▶ mientras se está preparando, espera a ese mismo trabajo (no se genera dos veces).
import hashlib
import threading
import time
from concurrent.futures import ThreadPoolExecutor

DURACION_AUDIO = 1800  # segundos que se guarda cada audio
MAX_AUDIOS = 40
_POOL = ThreadPoolExecutor(max_workers=2, thread_name_prefix="lepo-voz")
_AUDIOS: dict[str, tuple[float, bytes]] = {}
_EN_CURSO: dict = {}
_CANDADO = threading.Lock()


def _clave_audio(texto: str) -> str:
    return hashlib.sha1(str(texto).encode("utf-8")).hexdigest()


def _generar_y_guardar(clave: str, texto: str):
    try:
        audio, _ = generar_audio(texto)
        if audio:
            with _CANDADO:
                _AUDIOS[clave] = (time.time(), audio)
                if len(_AUDIOS) > MAX_AUDIOS:  # se van los más viejos
                    for k, _v in sorted(_AUDIOS.items(), key=lambda kv: kv[1][0])[:len(_AUDIOS) - MAX_AUDIOS]:
                        _AUDIOS.pop(k, None)
        return audio
    finally:
        with _CANDADO:
            _EN_CURSO.pop(clave, None)


def _guardado(clave: str):
    item = _AUDIOS.get(clave)
    if item and time.time() - item[0] < DURACION_AUDIO:
        return item[1]
    return None


def precargar_audio(texto: str):
    """Pide preparar la voz de este texto en segundo plano (si no está lista ni en preparación). No espera."""
    if not texto:
        return
    clave = _clave_audio(texto)
    with _CANDADO:
        if _guardado(clave) is not None or clave in _EN_CURSO:
            return
        _EN_CURSO[clave] = _POOL.submit(_generar_y_guardar, clave, texto)


def audio_listo(texto: str) -> bool:
    return bool(texto) and _guardado(_clave_audio(texto)) is not None


def audio_resumen(texto: str):
    """El audio de este texto: el ya preparado, el que se está preparando (lo espera) o uno nuevo. None si falla."""
    if not texto:
        return None
    clave = _clave_audio(texto)
    listo = _guardado(clave)
    if listo is not None:
        return listo
    with _CANDADO:
        futuro = _EN_CURSO.get(clave)
        if futuro is None:
            futuro = _EN_CURSO[clave] = _POOL.submit(_generar_y_guardar, clave, texto)
    try:
        return futuro.result(timeout=90)
    except Exception:
        return None


def precargar_reportes(ids: list) -> None:
    """Trae en segundo plano el audio guardado de los primeros reportes (así el ▶ no espera a la base).

    Lo guarda `obtener_audio` (una hora, para todas las visitas); acá solo se evita pedirlo dos veces a la vez."""
    from napo_reportes import obtener_audio

    def _traer(rid, clave):
        try:
            obtener_audio(rid)
        except Exception:
            pass
        finally:
            with _CANDADO:
                _EN_CURSO.pop(clave, None)

    for rid in ids[:4]:
        clave = f"rep:{rid}"
        with _CANDADO:
            if clave in _EN_CURSO:
                continue
            _EN_CURSO[clave] = _POOL.submit(_traer, rid, clave)


def resumen_html(frases: list[tuple[str, str]], titulo: str = "🎧 El mercado hoy, en un minuto",
                 fuentes: str = "Fuentes: Yahoo Finance, DolarApi, ArgentinaDatos y noticias publicadas en Lepo.",
                 bajada: str | None = None) -> str:
    filas = "".join(
        f'<div class="napo-resumen-fila"><span>{html.escape(t)}</span><p>{html.escape(x)}</p></div>' for t, x in frases
    )
    ahora = datetime.now(TZ_ARG).strftime("%H:%M")
    bajada = bajada or f"Actualizado {ahora} hs · se arma solo con datos reales"
    return (
        f'<div class="napo-resumen-cab"><div class="napo-resumen-t">{html.escape(titulo)}</div>'
        f'<div class="napo-resumen-h">{html.escape(bajada)}</div></div>'
        f'<div class="napo-resumen-cuerpo">{filas}</div>'
        f'<div class="napo-resumen-n">{html.escape(fuentes)} '
        'Datos con posible demora. Describe lo que pasó; no es una recomendación.</div>'
    )

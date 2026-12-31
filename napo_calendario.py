"""Calendario del mercado: feriados nacionales y próximas presentaciones de resultados.

- Feriados: API pública de ArgentinaDatos (`/v1/feriados/<año>`).
- Resultados: fecha estimada que informa Yahoo Finance para empresas de EE.UU. (las de los CEDEARs).

Nada de esto hace esperar a la página: se busca en segundo plano y se muestra cuando está listo.
Si una fuente no responde o cambia su formato, esa parte no aparece (nunca se completa con fechas inventadas).
"""
from __future__ import annotations

import threading
import time
from datetime import date, datetime, timedelta

import requests
import streamlit as st

from napo_config import ACTIVOS, HTTP_TIMEOUT, TZ_ARG

FERIADOS_URL = "https://api.argentinadatos.com/v1/feriados/{anio}"
FRESCURA = 12 * 3600  # se actualiza cada 12 horas
ESPERA_TRAS_FALLO = 15 * 60
# Empresas grandes que se miran siempre (además de las que sigue cada persona)
EMPRESAS_DESTACADAS = ["AAPL", "MSFT", "NVDA", "AMZN", "GOOGL", "META", "TSLA", "MELI"]
_DIAS = ["lun", "mar", "mié", "jue", "vie", "sáb", "dom"]
_TIPOS_FERIADO = {"inamovible": "Feriado nacional", "trasladable": "Feriado nacional", "puente": "Feriado puente",
                  "no_laborable": "Día no laborable", "no laborable": "Día no laborable"}


def hoy() -> date:
    return datetime.now(TZ_ARG).date()


# ---------------------------------------------------------------- lectura de las fuentes (sin Streamlit)

def _a_fecha(valor) -> date | None:
    if isinstance(valor, datetime):
        return valor.date()
    if isinstance(valor, date):
        return valor
    try:
        return datetime.fromisoformat(str(valor)[:10]).date()
    except (TypeError, ValueError):
        return None


def leer_feriados(datos) -> list[dict]:
    """Convierte la respuesta de ArgentinaDatos en [{fecha, nombre, tipo}]. Tolera nombres de campo alternativos."""
    salida = []
    for item in datos if isinstance(datos, list) else []:
        if not isinstance(item, dict):
            continue
        fecha = _a_fecha(item.get("fecha") or item.get("date"))
        nombre = str(item.get("nombre") or item.get("motivo") or item.get("name") or "").strip()
        if fecha and nombre:
            tipo = str(item.get("tipo") or "").strip().lower()
            salida.append({"fecha": fecha, "nombre": nombre, "tipo": _TIPOS_FERIADO.get(tipo, "Feriado")})
    return sorted(salida, key=lambda f: f["fecha"])


def bajar_feriados(anios: list[int]) -> list[dict]:
    feriados = []
    for anio in anios:
        resp = requests.get(FERIADOS_URL.format(anio=anio), timeout=HTTP_TIMEOUT)
        resp.raise_for_status()
        feriados += leer_feriados(resp.json())
    return feriados


def leer_fecha_resultados(calendario) -> date | None:
    """Saca la fecha de resultados de lo que devuelve yfinance (dict en versiones nuevas, tabla en las viejas)."""
    try:
        if isinstance(calendario, dict):
            valor = calendario.get("Earnings Date")
        else:  # DataFrame de versiones viejas: fila «Earnings Date»
            valor = calendario.loc["Earnings Date"].iloc[0] if "Earnings Date" in getattr(calendario, "index", []) else None
    except Exception:
        return None
    if isinstance(valor, (list, tuple)):
        fechas = [f for f in (_a_fecha(v) for v in valor) if f]
        return min(fechas) if fechas else None
    return _a_fecha(valor) if valor is not None else None


def bajar_resultados(tickers: list[str]) -> dict[str, date]:
    """{ticker: fecha estimada de resultados} para empresas de EE.UU. (en paralelo, de a 6)."""
    from concurrent.futures import ThreadPoolExecutor

    import yfinance as yf

    def uno(ticker):
        try:
            return ticker, leer_fecha_resultados(yf.Ticker(ticker).calendar)
        except Exception:
            return ticker, None

    con_resultados = [t for t in tickers if ACTIVOS.get(t, {}).get("tipo") == "CEDEAR" and ACTIVOS[t].get("sector") != "ETF"]
    if not con_resultados:
        return {}
    with ThreadPoolExecutor(max_workers=min(6, len(con_resultados))) as ejecutor:
        return {t: f for t, f in ejecutor.map(uno, con_resultados) if f}


# ---------------------------------------------------------------- almacén en segundo plano

@st.cache_resource(show_spinner=False)
def _almacen() -> dict:
    return {"feriados": None, "feriados_ts": 0.0, "resultados": {}, "resultados_ts": {}, "fallo_ts": 0.0,
            "en_curso": set(), "candado": threading.Lock()}


def _en_segundo_plano(clave: str, tarea):
    almacen = _almacen()
    with almacen["candado"]:
        if clave in almacen["en_curso"]:
            return
        almacen["en_curso"].add(clave)

    def correr():
        try:
            tarea(almacen)
        except Exception:
            almacen["fallo_ts"] = time.time()
        finally:
            almacen["en_curso"].discard(clave)

    threading.Thread(target=correr, daemon=True).start()


def feriados_proximos(dias: int = 60) -> list[dict]:
    """Feriados de los próximos días. La primera vez devuelve [] y los busca en segundo plano."""
    almacen = _almacen()
    ahora = time.time()
    if (almacen["feriados"] is None or ahora - almacen["feriados_ts"] > FRESCURA) and ahora - almacen["fallo_ts"] > ESPERA_TRAS_FALLO:
        def tarea(a):
            a["feriados"], a["feriados_ts"] = bajar_feriados([hoy().year, hoy().year + 1]), time.time()
        _en_segundo_plano("feriados", tarea)
    desde, hasta = hoy(), hoy() + timedelta(days=dias)
    return [f for f in (almacen["feriados"] or []) if desde <= f["fecha"] <= hasta]


def es_feriado_nacional(dia: date) -> bool:
    """True si ese día es feriado nacional (mercado cerrado). Los «puente» y «no laborable» no cuentan: suele haber
    rueda (pasó el 7/12/2026). Sin datos todavía (se buscan en segundo plano), devuelve False."""
    from napo_config import DIAS_SIN_RUEDA
    if dia.isoformat() in DIAS_SIN_RUEDA:  # 23/12: no laborables sin rueda cargados a mano (24/12, 31/12…)
        return True
    feriados_proximos(1)  # dispara la búsqueda si hace falta
    return any(f["fecha"] == dia and f["tipo"] == "Feriado nacional" for f in (_almacen()["feriados"] or []))


_MESES = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre")
_DIAS_LARGOS = ("lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo")


def proxima_rueda(dia: date) -> date:
    """30/12: el próximo día con rueda después de `dia` (saltea fin de semana, feriados y DIAS_SIN_RUEDA)."""
    d = dia + timedelta(days=1)
    for _ in range(15):
        if d.weekday() < 5 and not es_feriado_nacional(d):
            return d
        d += timedelta(days=1)
    return d


def vuelve_la_rueda(dia: date, voz: bool = False) -> str:
    """«el lunes 4/1» (o «el lunes 4 de enero» para la voz): cuándo vuelven a operar los mercados."""
    p = proxima_rueda(dia)
    if p == dia + timedelta(days=1):
        cuando = "mañana"
    else:
        cuando = f"el {_DIAS_LARGOS[p.weekday()]} " + (f"{p.day} de {_MESES[p.month - 1]}" if voz else f"{p.day}/{p.month}")
    return cuando


def nombre_cierre(dia: date) -> str:
    """«feriado» o «día no laborable», para los avisos de mercado cerrado de un día de semana."""
    from napo_config import DIAS_NO_LABORABLES
    return "día no laborable" if dia.isoformat() in DIAS_NO_LABORABLES else "feriado"


def resultados_proximos(tickers: list[str], dias: int = 60) -> dict[str, date]:
    """Próximas fechas de resultados de esos tickers. Lo que falta se busca en segundo plano."""
    almacen = _almacen()
    ahora = time.time()
    faltan = [t for t in dict.fromkeys(tickers) if ahora - almacen["resultados_ts"].get(t, 0) > FRESCURA]
    if faltan and ahora - almacen["fallo_ts"] > ESPERA_TRAS_FALLO:
        def tarea(a):
            encontrados = bajar_resultados(faltan)
            momento = time.time()
            for t in faltan:
                a["resultados_ts"][t] = momento
                if t in encontrados:
                    a["resultados"][t] = encontrados[t]
        _en_segundo_plano("resultados:" + ",".join(sorted(faltan)), tarea)
    desde, hasta = hoy(), hoy() + timedelta(days=dias)
    return {t: f for t, f in almacen["resultados"].items() if t in tickers and desde <= f <= hasta}


# ---------------------------------------------------------------- armado para mostrar

def dia_corto(f: date) -> str:
    return f"{_DIAS[f.weekday()]} {f.strftime('%d/%m')}"


def agenda(tickers_seguidos: list[str], dias: int = 45, maximo: int = 7) -> list[dict]:
    """Lista ordenada de lo que viene: [{fecha, titulo, detalle, tipo («feriado» | «resultados»), ticker}]."""
    items = [{"fecha": f["fecha"], "titulo": f["nombre"], "detalle": f["tipo"], "tipo": "feriado", "ticker": ""}
             for f in feriados_proximos(dias)]
    # 29/12: días sin rueda cargados a mano que no son feriado nacional (31/12/2026: BYMA no opera)
    from napo_config import DIAS_SIN_RUEDA
    ya = {i["fecha"] for i in items}
    for txt in sorted(DIAS_SIN_RUEDA):
        f = date.fromisoformat(txt)
        if hoy() <= f <= hoy() + timedelta(days=dias) and f not in ya and f.weekday() < 5:
            items.append({"fecha": f, "titulo": "La Bolsa porteña no opera",
                          "detalle": nombre_cierre(f).capitalize() + " · sin rueda en BYMA", "tipo": "feriado", "ticker": ""})
    from napo_config import EVENTOS_MERCADO
    for txt, titulo, detalle in EVENTOS_MERCADO:
        f = date.fromisoformat(txt)
        if hoy() <= f <= hoy() + timedelta(days=dias):
            items.append({"fecha": f, "titulo": titulo, "detalle": detalle, "tipo": "evento", "ticker": ""})
    tickers = list(dict.fromkeys(list(tickers_seguidos) + EMPRESAS_DESTACADAS))
    for ticker, fecha in resultados_proximos(tickers, dias).items():
        seguido = ticker in tickers_seguidos
        items.append({"fecha": fecha, "titulo": f"{ACTIVOS[ticker]['nombre']} presenta resultados",
                      "detalle": "Seguís este activo · fecha estimada" if seguido else "Fecha estimada",
                      "tipo": "resultados", "ticker": ticker})
    items.sort(key=lambda i: (i["fecha"], i["tipo"] == "resultados", i["ticker"] not in tickers_seguidos))
    return items[:maximo]

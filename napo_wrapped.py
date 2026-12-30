"""Wrapped del año (La Cocina › Para redes, pedido de Emiliano 14/12): el año del mercado en placas de carrusel.

Todo sale de datos reales que se bajan al tocar el botón (ArgentinaDatos, Yahoo Finance) y de las noticias publicadas
en Lepo. Si un dato no se consigue, esa placa no se arma (nunca se inventa). El operador revisa los números antes de
publicar. Informativo: no califica ni recomienda.
"""
from __future__ import annotations

from datetime import datetime

import pandas as pd

from napo_config import ACTIVOS, TZ_ARG

_MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
          "noviembre", "diciembre"]
INDICES = [("Merval", "^MERV"), ("S&P 500", "^GSPC"), ("Nasdaq", "^IXIC"), ("Dow Jones", "^DJI"), ("Bovespa (Brasil)", "^BVSP")]
MATERIAS = [("Oro", "GC=F"), ("Petróleo WTI", "CL=F"), ("Bitcoin", "BTC-USD")]
LIMITE_PLAUSIBLE = 400.0
SALTO_ROTO = 45.0  # % en UN día: más que esto (sin ajustar un split o una consolidación) = serie rota, afuera del ranking  # % en el año: más que esto en una acción se toma como dato roto y se deja afuera


def serie_rota(serie: pd.Series, anio: int) -> bool:
    """True si en el año hay un salto de un día mayor a SALTO_ROTO (típico de un cambio de acciones que Yahoo no ajustó:
    Mirgor daba −93,6% en el Wrapped del 15/12)."""
    s = pd.Series(serie).dropna()
    if s.empty:
        return False
    s.index = pd.to_datetime(s.index)
    if getattr(s.index, "tz", None) is not None:
        s.index = s.index.tz_localize(None)
    cambios = s[s.index >= pd.Timestamp(anio - 1, 12, 15)].pct_change().abs().dropna() * 100
    return bool((cambios > SALTO_ROTO).any())


def var_anual(serie: pd.Series, anio: int) -> tuple[float, float, float] | None:
    """(cierre del año anterior, último valor, variación %) o None si no hay datos del año. Base = último dato del
    año anterior, como el «Año hasta la fecha» de TradingView (15/12: con el primer cierre del año daba distinto)."""
    s = pd.Series(serie).dropna()
    if s.empty:
        return None
    s.index = pd.to_datetime(s.index)
    if getattr(s.index, "tz", None) is not None:
        s.index = s.index.tz_localize(None)
    del_anio = s[s.index >= pd.Timestamp(anio, 1, 1)]
    if len(del_anio) < 2:
        return None
    # como «Año hasta la fecha» de TradingView: contra el último cierre del año anterior (si no hay, el primero del año)
    antes = s[s.index < pd.Timestamp(anio, 1, 1)]
    inicio = float(antes.iloc[-1]) if not antes.empty else float(del_anio.iloc[0])
    fin = float(del_anio.iloc[-1])
    if inicio <= 0:
        return None
    return inicio, fin, (fin / inicio - 1) * 100


def inflacion_acumulada(mensual: pd.Series, anio: int) -> tuple[float, str, str] | None:
    """(inflación acumulada %, primer mes, último mes con dato) del año, encadenando los meses del INDEC."""
    s = pd.Series(mensual).dropna()
    if s.empty:
        return None
    # inflacion_mensual devuelve meses como PeriodIndex («2026-11»): to_datetime no los acepta (22/12: así se caía en silencio)
    s.index = s.index.to_timestamp() if isinstance(s.index, pd.PeriodIndex) else pd.to_datetime(s.index)
    meses = s[s.index.year == anio].sort_index()
    if meses.empty:
        return None
    acumulado = 1.0
    for v in meses:
        acumulado *= 1 + float(v) / 100
    return (acumulado - 1) * 100, _MESES[meses.index[0].month - 1], _MESES[meses.index[-1].month - 1]


def ranking(variaciones: dict[str, float], n: int = 3) -> tuple[list, list]:
    """(las n que más subieron, las n que más bajaron), sin datos rotos."""
    validas = sorted(((t, v) for t, v in variaciones.items() if v is not None and abs(v) <= LIMITE_PLAUSIBLE),
                     key=lambda x: x[1], reverse=True)
    return validas[:n], list(reversed(validas[-n:])) if len(validas) > n else []


def rankear(datos: dict, sacar: list[str] | None = None) -> dict:
    """Arma los rankings sin los tickers que el operador sacó (por ejemplo, un dato que no cierra)."""
    sacar = set(sacar or [])
    sin = lambda d: {t: v for t, v in (d or {}).items() if t not in sacar}  # noqa: E731
    datos["suben"], datos["bajan"] = ranking(sin(datos.get("var_acciones")))
    datos["ced_suben"], datos["ced_bajan"] = ranking(sin(datos.get("var_cedears")))
    return datos


def _pct(v: float) -> str:
    signo = "+" if v > 0 else ""
    return f"{signo}{v:,.1f}%".replace(",", "X").replace(".", ",").replace("X", ".")


def _pesos(v: float) -> str:
    return "$ " + f"{v:,.0f}".replace(",", ".")


def calcular(anio: int | None = None, progreso=None) -> dict:
    """Baja los datos del año. Cada parte queda en None si su fuente falla."""
    from napo_actualidad_datos import cargar_actualidad_publicada
    from napo_datos import _serie_simple, cargar_historial, historial_dolares, historial_riesgo_pais, inflacion_mensual, ny_de
    hoy = datetime.now(TZ_ARG)
    anio = anio or hoy.year
    datos: dict = {"anio": anio, "hasta": hoy.strftime("%d/%m"), "base": f"cierre del 31/12/{anio - 1}"}
    try:
        dol = historial_dolares(dias=420)
        datos["dolares"] = {c: var_anual(dol[c], anio) for c in ("Oficial", "MEP", "CCL", "Blue") if c in dol}
    except Exception:
        datos["dolares"] = {}
    try:
        datos["inflacion"] = inflacion_acumulada(inflacion_mensual(), anio)
    except Exception:
        datos["inflacion"] = None
    if not datos["inflacion"]:
        datos.setdefault("faltan", []).append("inflación (INDEC)")
    try:
        datos["riesgo"] = var_anual(historial_riesgo_pais(dias=420), anio)
    except Exception:
        datos["riesgo"] = None

    datos["fallas"] = []

    datos["rotos"] = []

    def cierre(simbolo, revisar: bool = False):
        """Variación del año de un símbolo. Yahoo a veces corta si se le piden muchos seguidos: reintenta 2 veces."""
        import time

        from napo_datos import _descargar_historial
        for intento in range(3):
            try:
                h = _descargar_historial(simbolo) if intento else cargar_historial(simbolo)
                s = _serie_simple(h, simbolo) if h is not None and isinstance(h.columns, pd.MultiIndex) else h
                if s is not None and not s.empty and "Close" in s:
                    if revisar and serie_rota(s["Close"], anio):
                        datos["rotos"].append(simbolo)
                        return None
                    return var_anual(s["Close"], anio)
            except Exception:
                pass
            time.sleep(1.5 * (intento + 1))
        datos["fallas"].append(simbolo)
        return None

    datos["indices"] = {}
    for nombre, simbolo in INDICES + MATERIAS:
        try:
            datos["indices"][nombre] = cierre(simbolo)
        except Exception:
            datos["indices"][nombre] = None
    locales = {t: a["yahoo"] for t, a in ACTIVOS.items() if a.get("tipo") == "Acción"}
    # CEDEARs (pedido de Emiliano): la acción en Nueva York, en dólares, sin ETF
    cedears = {t: ny_de(a["yahoo"]) for t, a in ACTIVOS.items()
               if a.get("tipo") == "CEDEAR" and not a.get("nombre", "").startswith("ETF")}
    total = len(locales) + len(cedears)

    def variaciones_de(grupo: dict, rotulo: str, desde: int) -> dict:
        salida = {}
        for i, (ticker, simbolo) in enumerate(grupo.items()):
            if progreso:
                progreso((desde + i) / max(total, 1), f"{rotulo}: {ticker}")
            try:
                r = cierre(simbolo, revisar=True) if simbolo else None
                salida[ticker] = r[2] if r else None
            except Exception:
                salida[ticker] = None
        return salida

    datos["var_acciones"] = variaciones_de(locales, "Acciones argentinas", 0)
    datos["var_cedears"] = variaciones_de(cedears, "CEDEARs en Nueva York", len(locales))
    rankear(datos)
    try:
        pub = cargar_actualidad_publicada(500)
        datos["noticias"] = len(pub.get("events", [])) if pub.get("status") == "ok" else None
    except Exception:
        datos["noticias"] = None
    return datos


def _con_manuales(datos: dict) -> dict:
    """Suma los datos que el operador cargó a mano (inflación, Merval) si no se pudieron bajar."""
    d = dict(datos)
    if not d.get("inflacion") and d.get("inflacion_manual"):
        d["inflacion"] = d["inflacion_manual"]
    if d.get("merval_manual") is not None:  # el dato a mano manda (por ejemplo, el YTD de TradingView)
        resto = {k: v for k, v in (d.get("indices") or {}).items() if k != "Merval"}
        d["indices"] = {"Merval": (None, None, float(d["merval_manual"])), **resto}
    return d


def resumen_texto(datos: dict) -> list[str]:
    """Los números en renglones, para revisarlos antes de armar las placas."""
    datos = _con_manuales(datos)
    filas = []
    for casa, r in (datos.get("dolares") or {}).items():
        if r:
            filas.append(f"Dólar {casa}: {_pesos(r[0])} → {_pesos(r[1])} ({_pct(r[2])})")
    if datos.get("inflacion"):
        v, desde, hasta = datos["inflacion"]
        filas.append(f"Inflación acumulada {desde}–{hasta}: {_pct(v).lstrip('+')}")
    if datos.get("riesgo"):
        a, b, _ = datos["riesgo"]
        filas.append(f"Riesgo país: {a:,.0f} → {b:,.0f} puntos".replace(",", "."))
    for nombre, r in (datos.get("indices") or {}).items():
        if r:
            filas.append(f"{nombre}: {_pct(r[2])}")
    filas += [f"Sube: {ACTIVOS[t]['nombre']} {_pct(v)}" for t, v in datos.get("suben", [])]
    filas += [f"Baja: {ACTIVOS[t]['nombre']} {_pct(v)}" for t, v in datos.get("bajan", [])]
    filas += [f"CEDEAR sube (US$, Nueva York): {ACTIVOS[t]['nombre']} {_pct(v)}" for t, v in datos.get("ced_suben", [])]
    filas += [f"CEDEAR baja (US$, Nueva York): {ACTIVOS[t]['nombre']} {_pct(v)}" for t, v in datos.get("ced_bajan", [])]
    if datos.get("noticias") is not None:
        filas.append(f"Noticias publicadas en Lepo: {datos['noticias']}")
    if datos.get("rotos"):
        filas.append("🧹 Afuera por datos raros (un salto imposible de un día): " + ", ".join(datos["rotos"]))
    faltan = [f for f in datos.get("faltan", []) if not (f.startswith("inflación") and datos.get("inflacion"))]
    faltan += list(datos.get("fallas", []))
    if faltan:
        filas.append("⚠️ No se pudo bajar (esa placa no sale o queda incompleta): " + ", ".join(faltan))
    return filas


def placas(datos: dict) -> list[tuple[str, bytes]]:
    """[(archivo, PNG)]: portada, una placa por dato conseguido y cierre. Sin datos, sin placa."""
    from napo_imagen import imagen_carrusel, imagen_dato
    datos = _con_manuales(datos)
    anio, hasta = datos["anio"], datos["hasta"]
    piezas = []  # (etiqueta, número, renglones, sube)
    dol = {k: v for k, v in (datos.get("dolares") or {}).items() if v}
    if dol:
        base = "Oficial" if "Oficial" in dol else next(iter(dol))
        otros = [f"{c}: {_pesos(r[0])} → {_pesos(r[1])} ({_pct(r[2])})" for c, r in dol.items()]
        piezas.append((f"Cuánto subió el dólar {base.lower()} en {anio}", _pct(dol[base][2]), otros, None))
    if datos.get("inflacion"):
        v, desde, hasta_mes = datos["inflacion"]
        piezas.append((f"La inflación acumulada de {anio}", _pct(v).lstrip("+"),
                       [f"De {desde} a {hasta_mes}, según el INDEC."], None))
    if datos.get("riesgo"):
        a, b, v = datos["riesgo"]
        piezas.append((f"El riesgo país en {anio}", f"{b:,.0f}".replace(",", ".") + " pb",
                       [f"Cerró {anio - 1} en {a:,.0f} puntos.".replace(",", "."), f"Variación: {_pct(v)}."], None))
    todos = {k: v for k, v in (datos.get("indices") or {}).items() if v}
    idx = {k: v for k, v in todos.items() if k in dict(INDICES)}
    if idx:
        base = "Merval" if "Merval" in idx else next(iter(idx))
        nota = "El Merval, en pesos; el resto, en su moneda." if "Merval" in idx else "Cada índice, en su moneda."
        piezas.append((f"Los índices en {anio}", f"{base} {_pct(idx[base][2])}",
                       [f"{k}: {_pct(r[2])}" for k, r in idx.items() if k != base] + [nota], idx[base][2] > 0))
    mat = {k: v for k, v in todos.items() if k in dict(MATERIAS)}
    if mat:
        base = next(iter(mat))
        piezas.append((f"Oro, petróleo y bitcoin en {anio}", f"{base} {_pct(mat[base][2])}",
                       [f"{k}: {_pct(r[2])}" for k, r in mat.items() if k != base] + ["En dólares."], mat[base][2] > 0))
    if datos.get("ced_suben"):
        t, v = datos["ced_suben"][0]
        piezas.append(("Los CEDEARs que más subieron", f"{ACTIVOS[t]['nombre']} {_pct(v)}",
                       [f"{i}. {ACTIVOS[x]['nombre']}: {_pct(y)}" for i, (x, y) in enumerate(datos["ced_suben"], 1)]
                       + ["La acción en Nueva York, en dólares."], True))
    if datos.get("ced_bajan"):
        t, v = datos["ced_bajan"][0]
        piezas.append(("Los CEDEARs que más bajaron", f"{ACTIVOS[t]['nombre']} {_pct(v)}",
                       [f"{i}. {ACTIVOS[x]['nombre']}: {_pct(y)}" for i, (x, y) in enumerate(datos["ced_bajan"], 1)]
                       + ["La acción en Nueva York, en dólares."], False))
    if datos.get("suben"):
        t, v = datos["suben"][0]
        piezas.append(("Las acciones argentinas que más subieron", f"{ACTIVOS[t]['nombre']} {_pct(v)}",
                       [f"{i}. {ACTIVOS[x]['nombre']}: {_pct(y)}" for i, (x, y) in enumerate(datos["suben"], 1)]
                       + ["En pesos, en lo que va del año."], True))
    if datos.get("bajan"):
        t, v = datos["bajan"][0]
        piezas.append(("Las que más bajaron", f"{ACTIVOS[t]['nombre']} {_pct(v)}",
                       [f"{i}. {ACTIVOS[x]['nombre']}: {_pct(y)}" for i, (x, y) in enumerate(datos["bajan"], 1)]
                       + ["En pesos, en lo que va del año."], False))
    if datos.get("noticias"):
        piezas.append(("Y en diciembre nació Lepo", f"{datos['noticias']} noticias",
                       ["Verificadas, con su fuente y para escuchar en audio."], None))
    total = len(piezas) + 2
    salida = [("01_portada.png", imagen_carrusel(f"El {anio} del mercado, en números",
                                                f"Lo que pasó en el año (datos al {hasta})", 1, total, "portada"))]
    for i, (et, num, lineas, sube) in enumerate(piezas, start=2):
        salida.append((f"{i:02d}_dato.png", imagen_dato(et, num, lineas, i, total, sube)))
    salida.append((f"{total:02d}_cierre.png", imagen_carrusel("Todo el mercado, para escuchar en un minuto", "", total,
                                                          total, "cierre")))
    return salida


def _chart_yahoo(simbolo: str) -> pd.Series | None:
    """Cierres diarios de los últimos 2 años, directo de la API de gráficos de Yahoo (sin yfinance, que pide más servidores)."""
    import requests
    from urllib.parse import quote
    try:
        r = requests.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{quote(simbolo)}?range=2y&interval=1d",
                         headers={"User-Agent": "Mozilla/5.0"}, timeout=20)
        res = r.json()["chart"]["result"][0]
        cierres = res["indicators"]["quote"][0]["close"]
        fechas = pd.to_datetime(res["timestamp"], unit="s", utc=True).tz_convert("America/Argentina/Buenos_Aires").normalize()
        s = pd.Series(cierres, index=fechas.tz_localize(None), dtype="float64").dropna()
        return s[~s.index.duplicated(keep="last")] if not s.empty else None
    except Exception:
        return None


def calcular_cierre(anio: int | None = None) -> dict:
    """Versión liviana para el video de fin de año (22/12): dólares, inflación y riesgo país de ArgentinaDatos, y Merval,
    S&P 500 y Nasdaq de la API de gráficos de Yahoo. Sin rankings de acciones (son cientos de descargas)."""
    from napo_datos import historial_dolares, historial_riesgo_pais, inflacion_mensual
    hoy = datetime.now(TZ_ARG)
    anio = anio or hoy.year
    datos: dict = {"anio": anio, "hasta": hoy.strftime("%d/%m"), "base": f"cierre del 31/12/{anio - 1}"}
    try:
        dol = historial_dolares(dias=420)
        datos["dolares"] = {c: var_anual(dol[c], anio) for c in ("Oficial", "MEP", "CCL", "Blue") if c in dol}
    except Exception:
        datos["dolares"] = {}
    try:
        datos["inflacion"] = inflacion_acumulada(inflacion_mensual(), anio)
    except Exception:
        datos["inflacion"] = None
    try:
        datos["riesgo"] = var_anual(historial_riesgo_pais(dias=420), anio)
    except Exception:
        datos["riesgo"] = None
    datos["indices"] = {}
    for nombre, simbolo in INDICES[:3]:
        s = _chart_yahoo(simbolo)
        datos["indices"][nombre] = var_anual(s, anio) if s is not None else None
    return datos


# ---------------------------------------------------------------- «El año en números» en Inicio (28/12)
import threading as _threading
import time as _time

_BALANCE = {"datos": None, "anio": None, "ts": 0.0, "fallo_ts": 0.0, "corriendo": False, "candado": _threading.Lock()}
FRESCURA_BALANCE = 6 * 3600


def temporada_balance(hoy=None) -> int | None:
    """Año del balance que se muestra en Inicio: del 15/12 al 31/12 el año en curso; del 1/1 al 15/1, el que terminó."""
    hoy = hoy or datetime.now(TZ_ARG).date()
    if hoy.month == 12 and hoy.day >= 15:
        return hoy.year
    if hoy.month == 1 and hoy.day <= 15:
        return hoy.year - 1
    return None


def balance_en_fondo(anio: int) -> dict | None:
    """Los datos del año (versión liviana, `calcular_cierre`), buscados en segundo plano: nunca hace esperar.
    La primera vez devuelve None y la sección no aparece hasta que estén."""
    b = _BALANCE
    ahora = _time.time()
    vencido = b["anio"] != anio or ahora - b["ts"] > FRESCURA_BALANCE
    if vencido and ahora - b["fallo_ts"] > 600:
        with b["candado"]:
            if not b["corriendo"]:
                b["corriendo"] = True

                def correr():
                    try:
                        d = calcular_cierre(anio)
                        if d.get("dolares") or d.get("inflacion") or d.get("riesgo"):
                            b["datos"], b["anio"], b["ts"] = d, anio, _time.time()
                        else:
                            b["fallo_ts"] = _time.time()
                    except Exception:
                        b["fallo_ts"] = _time.time()
                    finally:
                        b["corriendo"] = False
                _threading.Thread(target=correr, daemon=True).start()
    return b["datos"] if b["anio"] == anio else None


def items_balance(datos: dict) -> list[tuple[str, str, str, bool | None]]:
    """(etiqueta, número grande, detalle, sube) para las tarjetas. Solo datos reales: lo que falta no aparece."""
    items = []
    if datos.get("inflacion"):
        v, desde, hasta = datos["inflacion"]
        items.append(("Inflación", _pct(v).lstrip("+"), f"Acumulada de {desde} a {hasta} (INDEC)", None))
    for casa in ("Oficial", "MEP", "Blue"):
        r = (datos.get("dolares") or {}).get(casa)
        if r:
            items.append((f"Dólar {casa.lower() if casa != 'MEP' else casa}", _pct(r[2]),
                          f"De {_pesos(r[0])} a {_pesos(r[1])}", r[2] > 0))
    if datos.get("riesgo"):
        a, b, _ = datos["riesgo"]
        items.append(("Riesgo país", f"{b:,.0f}".replace(",", "."), f"Cerró {(datos.get('anio') or datetime.now(TZ_ARG).year) - 1} en {a:,.0f} puntos".replace(",", "."), None))
    for nombre, r in (datos.get("indices") or {}).items():
        if r:
            items.append((nombre, _pct(r[2]), "En el año, en su moneda", r[2] > 0))
    return items


def frase_balance(datos: dict) -> str:
    """Una comparación simple entre la inflación y el dólar oficial (informativa, sin calificar)."""
    inf, of = datos.get("inflacion"), (datos.get("dolares") or {}).get("Oficial")
    if not inf or not of or of[2] <= 0:
        return ""
    veces = inf[0] / of[2]
    if veces >= 1.5:
        return (f"Los precios subieron {_pct(inf[0]).lstrip('+')} y el dólar oficial, {_pct(of[2]).lstrip('+')}: "
                f"en el año, la inflación fue unas {f'{veces:.1f}'.replace('.', ',')} veces la suba del dólar.")
    return f"Los precios subieron {_pct(inf[0]).lstrip('+')} y el dólar oficial, {_pct(of[2]).lstrip('+')}."


if __name__ == "__main__":  # python napo_wrapped.py <carpeta>: placas JPG del cierre del año + resumen.txt
    import io
    import os
    import sys

    from PIL import Image
    carpeta = sys.argv[1]
    os.makedirs(carpeta, exist_ok=True)
    d = calcular_cierre()
    with open(os.path.join(carpeta, "resumen.txt"), "w") as f:
        f.write("\n".join(resumen_texto(d)) + "\n")
    for nombre, png in placas(d):
        Image.open(io.BytesIO(png)).convert("RGB").save(os.path.join(carpeta, nombre.replace(".png", ".jpg")), quality=90)
    print("\n".join(resumen_texto(d)))

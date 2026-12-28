"""Obtención de datos de mercado: DolarApi, ArgentinaDatos y Yahoo Finance."""

import time

import pandas as pd
import requests
import streamlit as st
import yfinance as yf

from napo_config import DOLARAPI_URL, HTTP_TIMEOUT, RANGOS, RIESGO_PAIS_URL, SIMBOLOS_ALTERNATIVOS, SIMBOLOS_ESTIMABLES, SIMBOLOS_TODOS, RATIOS_CEDEAR, DATA912_URL, TZ_ARG, ACTIVOS


@st.cache_data(ttl=120, show_spinner=False)
def obtener_dolares():
    """Devuelve {casa: cotización} desde DolarApi, o None si la fuente falla."""
    try:
        resp = requests.get(DOLARAPI_URL, timeout=HTTP_TIMEOUT)
        resp.raise_for_status()
        return corregir_dolares_rotos({item["casa"]: item for item in resp.json()})
    except Exception:
        return None


def cotizacion_rota(item: dict | None) -> bool:
    """26/12: DolarApi dio el MEP a $ 1.597 compra / $ 1.928,80 venta un sábado (20% de diferencia, imposible en el
    MEP o el CCL, donde compra y venta van casi pegadas). Más de 8% entre compra y venta = dato roto."""
    try:
        compra, venta = float(item.get("compra")), float(item.get("venta"))
        return compra > 0 and venta > 0 and abs(venta / compra - 1) > 0.08
    except (TypeError, ValueError, AttributeError):
        return False


def corregir_dolares_rotos(dolares: dict, ultimo_cierre=None) -> dict:
    """Si el MEP o el CCL vienen rotos, usa el último cierre de ArgentinaDatos (compra y venta) y lo marca
    (`corregido`). Si tampoco hay cierre, la casa se saca: mejor no mostrar el dato que mostrar uno falso."""
    for casa in ("bolsa", "contadoconliqui"):
        item = dolares.get(casa)
        if not cotizacion_rota(item):
            continue
        try:
            cierre = ultimo_cierre(casa) if ultimo_cierre else _ultimo_cierre_ad(casa)
        except Exception:
            cierre = None
        if cierre and not cotizacion_rota(cierre):
            dolares[casa] = {**item, "compra": cierre["compra"], "venta": cierre["venta"],
                             "fechaActualizacion": cierre.get("fecha") or item.get("fechaActualizacion"), "corregido": True}
        else:
            dolares.pop(casa, None)
    return dolares


def _ultimo_cierre_ad(casa: str) -> dict | None:
    r = requests.get(f"https://api.argentinadatos.com/v1/cotizaciones/dolares/{casa}", timeout=HTTP_TIMEOUT)
    r.raise_for_status()
    validos = [x for x in r.json() if not cotizacion_rota(x)]  # el 24 y 25/12 ArgentinaDatos también traía el dato roto
    return validos[-1] if validos else None


@st.cache_data(ttl=300, show_spinner=False)
def obtener_riesgo_pais():
    """Devuelve {valor, fecha} del último riesgo país, o None si la fuente falla."""
    try:
        resp = requests.get(RIESGO_PAIS_URL, timeout=HTTP_TIMEOUT)
        resp.raise_for_status()
        dato = resp.json()
        return {"valor": float(dato["valor"]), "fecha": str(dato["fecha"])}
    except Exception:
        return None


HISTORIAL_DOLAR_URL = "https://api.argentinadatos.com/v1/cotizaciones/dolares/{casa}"
CASAS_HISTORIAL = [("Oficial", "oficial"), ("MEP", "bolsa"), ("CCL", "contadoconliqui"), ("Blue", "blue")]


@st.cache_data(ttl=3600, show_spinner=False)
def historial_dolares(dias: int = 800) -> pd.DataFrame:
    """Cotización de venta de cada dólar por día (ArgentinaDatos), últimos `dias`. Vacío si la fuente falla.
    Columnas: Oficial, MEP, CCL, Blue (las que haya); índice: fecha."""
    from concurrent.futures import ThreadPoolExecutor

    def bajar(casa):
        try:
            resp = requests.get(HISTORIAL_DOLAR_URL.format(casa=casa), timeout=HTTP_TIMEOUT)
            resp.raise_for_status()
            datos = pd.DataFrame([x for x in resp.json() if not cotizacion_rota(x)])  # sin días rotos (24-25/12)
            datos["fecha"] = pd.to_datetime(datos["fecha"], errors="coerce")
            datos["venta"] = pd.to_numeric(datos["venta"], errors="coerce")
            return datos.dropna(subset=["fecha", "venta"]).groupby("fecha")["venta"].last().sort_index()
        except Exception:
            return None

    with ThreadPoolExecutor(max_workers=4) as hilos:  # las 4 casas a la vez (antes, una detrás de otra)
        bajadas = list(hilos.map(bajar, [casa for _, casa in CASAS_HISTORIAL]))
    series = {nombre: serie for (nombre, _), serie in zip(CASAS_HISTORIAL, bajadas) if serie is not None and len(serie) >= 2}
    if not series:
        return pd.DataFrame()
    df = pd.DataFrame(series).sort_index()
    desde = df.index.max() - pd.Timedelta(days=dias)
    return df[df.index >= desde].ffill()


INFLACION_URL = "https://api.argentinadatos.com/v1/finanzas/indices/inflacion"


@st.cache_data(ttl=6 * 3600, show_spinner=False)
def inflacion_mensual() -> pd.Series:
    """Inflación mensual del INDEC en % (ArgentinaDatos), índice = fin de cada mes. Vacía si la fuente falla."""
    try:
        resp = requests.get(INFLACION_URL, timeout=HTTP_TIMEOUT)
        resp.raise_for_status()
        datos = pd.DataFrame(resp.json())
        datos["fecha"] = pd.to_datetime(datos["fecha"], errors="coerce")
        datos["valor"] = pd.to_numeric(datos["valor"], errors="coerce")
        datos = datos.dropna(subset=["fecha", "valor"])
        return datos.groupby(datos["fecha"].dt.to_period("M"))["valor"].last().sort_index()
    except Exception:
        return pd.Series(dtype=float)


PLAZO_FIJO_URL = "https://api.argentinadatos.com/v1/finanzas/tasas/plazoFijo"


def _tna(valor):
    try:
        v = float(valor)
    except (TypeError, ValueError):
        return None
    if v <= 0:
        return None
    return round(v * 100, 4) if v < 1.5 else v  # la fuente la da como fracción (0,29); por las dudas acepta también 29


@st.cache_data(ttl=3 * 3600, show_spinner=False)
def tasas_plazo_fijo() -> list[dict]:
    """[{entidad, tna (en %), tna_no_clientes, enlace}] ordenado de mayor a menor TNA para clientes. Vacío si falla."""
    try:
        resp = requests.get(PLAZO_FIJO_URL, timeout=HTTP_TIMEOUT)
        resp.raise_for_status()
        filas = []
        for item in resp.json():
            tna = _tna(item.get("tnaClientes"))
            if tna is None:
                continue
            filas.append({"entidad": str(item.get("entidad") or "").strip(), "tna": tna,
                          "tna_no_clientes": _tna(item.get("tnaNoClientes")), "enlace": str(item.get("enlace") or "")})
        return sorted(filas, key=lambda f: f["tna"], reverse=True)
    except Exception:
        return []


RIESGO_PAIS_HIST_URL = "https://api.argentinadatos.com/v1/finanzas/indices/riesgo-pais"


@st.cache_data(ttl=3 * 3600, show_spinner=False)
def historial_riesgo_pais(dias: int = 800) -> pd.Series:
    """Riesgo país diario en puntos básicos (ArgentinaDatos), últimos `dias`. Vacía si la fuente falla."""
    try:
        resp = requests.get(RIESGO_PAIS_HIST_URL, timeout=HTTP_TIMEOUT)
        resp.raise_for_status()
        datos = pd.DataFrame(resp.json())
        datos["fecha"] = pd.to_datetime(datos["fecha"], errors="coerce")
        datos["valor"] = pd.to_numeric(datos["valor"], errors="coerce")
        serie = datos.dropna(subset=["fecha", "valor"]).groupby("fecha")["valor"].last().sort_index()
        return serie[serie.index >= serie.index.max() - pd.Timedelta(days=dias)]
    except Exception:
        return pd.Series(dtype=float)


FCI_DINERO_URL = "https://api.argentinadatos.com/v1/finanzas/fci/mercadoDinero/{cual}"
# Billeteras que invierten el saldo en un fondo común de dinero: (nombre, palabras que tiene que tener el nombre del fondo)
BILLETERAS_FCI = [
    ("Mercado Pago", ("mercado fondo",)),
    ("Ualá", ("ualintec",)),
    ("Personal Pay", ("personal pay",)),
    ("Naranja X", ("naranja",)),
    ("Prex", ("prex",)),
    ("Cocos", ("cocos",)),
    ("Lemon", ("lemon",)),
    ("Fiwind", ("fiwind",)),
]


def _sin_acentos(texto: str) -> str:
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", str(texto).lower()) if unicodedata.category(c) != "Mn")


def rendimiento_billeteras(ultimo: list, penultimo: list) -> list[dict]:
    """TNA aproximada de cada billetera a partir del valor de la cuotaparte de su fondo en los dos últimos días.
    [{nombre, fondo, tna}] de mayor a menor. Solo las que aparecen en los datos (si no está el fondo, no se muestra)."""
    from datetime import date
    previos = {str(f.get("fondo")): f for f in penultimo or [] if f.get("fondo")}
    filas = []
    for nombre, claves in BILLETERAS_FCI:
        candidatos = [f for f in ultimo or [] if f.get("fondo") and all(k in _sin_acentos(f["fondo"]) for k in claves)]
        candidatos.sort(key=lambda f: ("clase a" not in _sin_acentos(f["fondo"]), str(f["fondo"])))  # primero la clase A
        for f in candidatos:
            p = previos.get(str(f["fondo"]))
            try:
                v1, v0 = float(f["vcp"]), float(p["vcp"])
                dias = (date.fromisoformat(str(f["fecha"])[:10]) - date.fromisoformat(str(p["fecha"])[:10])).days
            except (TypeError, ValueError, KeyError):
                continue
            if v0 <= 0 or dias <= 0:
                continue
            tna = (v1 / v0 - 1) * 365 / dias * 100
            if 0 < tna < 200:  # descarta saltos raros de un día
                filas.append({"nombre": nombre, "fondo": str(f["fondo"]), "tna": tna})
                break
    return sorted(filas, key=lambda f: f["tna"], reverse=True)


@st.cache_data(ttl=3 * 3600, show_spinner=False)
def tasas_billeteras() -> list[dict]:
    """Rendimiento de billeteras virtuales (fondos de dinero, CNV vía ArgentinaDatos). Vacío si la fuente falla."""
    from concurrent.futures import ThreadPoolExecutor

    def bajar(cual):
        resp = requests.get(FCI_DINERO_URL.format(cual=cual), timeout=HTTP_TIMEOUT)
        resp.raise_for_status()
        return resp.json()
    try:
        with ThreadPoolExecutor(max_workers=2) as hilos:
            datos = list(hilos.map(bajar, ("ultimo", "penultimo")))
        return rendimiento_billeteras(*datos)
    except Exception:
        return []


TAMANO_LOTE = 40  # símbolos por descarga: si Yahoo rechaza un lote, los demás igual se cargan
FRESCURA_PRECIOS = 600  # segundos: pasado este tiempo, los precios se actualizan en segundo plano
ESPERA_TRAS_FALLO = 60  # segundos sin reintentar después de que Yahoo no respondió


def _grafico_yahoo(simbolo: str, rango: str = "1mo", sesion=None) -> pd.DataFrame | None:
    """Cotizaciones diarias de UN símbolo, directo de la API de gráficos de Yahoo (23/12: 115 símbolos en ~2 s, contra
    ~70 s con yf.download, que además pide cookies a otros servidores). Precios ajustados como `auto_adjust=True`
    (OHLC × cierre ajustado ÷ cierre). None si falla."""
    from urllib.parse import quote
    try:
        r = (sesion or requests).get(f"https://query1.finance.yahoo.com/v8/finance/chart/{quote(simbolo)}"
                                     f"?range={rango}&interval=1d", headers={"User-Agent": "Mozilla/5.0"},
                                     timeout=HTTP_TIMEOUT)
        if r.status_code != 200:
            return None
        res = r.json()["chart"]["result"][0]
        q = res["indicators"]["quote"][0]
        tiempos = res.get("timestamp") or []
        if not tiempos:
            return None
        df = pd.DataFrame({k.capitalize(): q.get(k) for k in ("open", "high", "low", "close", "volume")},
                          index=pd.to_datetime(tiempos, unit="s"))
        ajuste = ((res["indicators"].get("adjclose") or [{}])[0] or {}).get("adjclose")
        if ajuste and len(ajuste) == len(df):
            factor = pd.Series(ajuste, index=df.index, dtype="float64") / df["Close"].astype("float64")
            factor = factor.where(factor.notna() & (factor > 0), 1.0)
            for c in ("Open", "High", "Low", "Close"):
                df[c] = df[c].astype("float64") * factor
        desfase = int(res.get("meta", {}).get("gmtoffset") or 0)
        df.index = (df.index + pd.Timedelta(seconds=desfase)).normalize()
        df = df[~df.index.duplicated(keep="last")].dropna(subset=["Close"])
        df.index.name = "Date"
        return df if not df.empty else None
    except Exception:
        return None


def _bajar_lote_rapido(lote) -> pd.DataFrame | None:
    """El lote entero por la API de gráficos, 8 a la vez. Mismo formato que yf.download(group_by="ticker")."""
    from concurrent.futures import ThreadPoolExecutor
    sesion = requests.Session()
    with ThreadPoolExecutor(max_workers=8) as ejecutor:
        series = dict(zip(lote, ejecutor.map(lambda s_: _grafico_yahoo(s_, sesion=sesion), lote)))
    series = {s_: df for s_, df in series.items() if df is not None}
    if not series:
        return None
    return pd.concat(series, axis=1).sort_index()


def _bajar_lote(lote):
    rapido = _bajar_lote_rapido(lote)
    # si vino la mitad o más, los que faltan son símbolos sin datos en Yahoo (yf.download tampoco los trae y tarda)
    if rapido is not None and len(rapido.columns.get_level_values(0).unique()) >= max(1, len(lote) // 2):
        return rapido
    return _bajar_lote_yf(lote)  # si la API de gráficos no anda, el camino de siempre


def _bajar_lote_yf(lote):
    try:
        datos = yf.download(lote, period="1mo", interval="1d", group_by="ticker", auto_adjust=True,
                            progress=False, threads=True)
    except Exception:
        return None  # ese lote falló: seguimos con los demás
    return datos if datos is not None and not datos.empty else None


def _descargar_precios():
    """Un mes de cotizaciones diarias de todos los símbolos, en lotes que se bajan en paralelo."""
    from concurrent.futures import ThreadPoolExecutor

    lotes = [SIMBOLOS_TODOS[i:i + TAMANO_LOTE] for i in range(0, len(SIMBOLOS_TODOS), TAMANO_LOTE)]
    with ThreadPoolExecutor(max_workers=min(4, len(lotes))) as ejecutor:  # 4 a la vez, no más: Yahoo limita
        partes = [p for p in ejecutor.map(_bajar_lote, lotes) if p is not None]
    if not partes:
        raise ValueError("Yahoo Finance no devolvió datos")
    datos = pd.concat(partes, axis=1) if len(partes) > 1 else partes[0]
    # 23/12: Bitcoin y otros que cotizan en hora UTC traen después de las 21 una fila de «mañana» y el sitio decía
    # «Cierre del jue 24/12» el miércoles 23 a la noche. Nada con fecha posterior a hoy en Argentina.
    try:
        datos = datos[pd.to_datetime(datos.index).normalize() <= pd.Timestamp(hoy_argentina())]
    except Exception:
        pass
    return _sumar_nueva_york(datos)


def _sumar_nueva_york(datos):
    """CEDEARs que Yahoo trae incompletos: se baja también su acción en Nueva York (una descarga chica), así la tabla, el
    mapa y la semana tienen el mes entero estimado y no solo el día de Data912."""
    try:
        pobres = [s_ for s_ in sorted(_CEDEARS | set(_ACCIONES)) if serie_pobre(_serie_simple(datos, s_))]
        faltan = [ny_de(s_) for s_ in pobres if ny_de(s_) and _serie_simple(datos, ny_de(s_)).empty][:40]
        if not faltan:
            return datos
        extra = _bajar_lote(faltan)
        if extra is None or extra.empty:
            return datos
        if not isinstance(extra.columns, pd.MultiIndex):  # un solo símbolo: columnas simples
            extra.columns = pd.MultiIndex.from_product([faltan[:1], extra.columns])
        return pd.concat([datos, extra], axis=1)
    except Exception:
        return datos


@st.cache_resource(show_spinner=False)
def _almacen_precios() -> dict:
    """Últimos precios buenos, compartidos por todas las visitas mientras la app está despierta."""
    import threading

    return {"datos": None, "ts": 0.0, "fallo_ts": 0.0, "actualizando": False, "candado": threading.Lock()}


def _actualizar_almacen(almacen: dict):
    try:
        datos = _descargar_precios()
        almacen["datos"], almacen["ts"] = datos, time.time()
    except Exception:
        almacen["fallo_ts"] = time.time()
    finally:
        almacen["actualizando"] = False


def frescura_precios(precios=None) -> str:
    """Texto corto que dice de cuándo son los precios: «Actualizado 12:40 · demora de hasta 20 min» o, si la
    última rueda no es de hoy (fin de semana, feriado o antes de la apertura), «Cierre del vie 04/12»."""
    from datetime import datetime, timedelta, timezone

    tz = timezone(timedelta(hours=-3))
    ts = _almacen_precios().get("ts") or 0
    ultima = None
    try:
        if precios is not None and len(precios.index):
            # la última rueda hábil (Bitcoin cotiza el fin de semana y agrega filas de sábado y domingo)
            fechas = [pd.Timestamp(x).date() for x in precios.index]
            habiles = [f for f in fechas if f.weekday() < 5]
            ultima = (habiles or fechas)[-1]
    except Exception:
        ultima = None
    hoy = datetime.now(tz).date()
    if hoy.weekday() >= 5 and ultima == hoy:  # nunca «Actualizado» un sábado o domingo
        ultima = None
    if ultima and ultima != hoy:
        dias = ("lun", "mar", "mié", "jue", "vie", "sáb", "dom")
        return f"Cierre del {dias[ultima.weekday()]} {ultima:%d/%m}"
    if ts:
        return f"Actualizado {datetime.fromtimestamp(ts, tz):%H:%M} · precios con hasta 20 min de demora"
    return "Precios con hasta 20 min de demora"


def cargar_precios():
    """Tabla de precios del mercado o None.

    Muestra al instante los últimos precios guardados y, si tienen más de 10 minutos, los actualiza en
    segundo plano (la próxima visita ya ve los nuevos). Solo la primera visita después de que la app
    se despierta espera la descarga. Si Yahoo falla, no se reintenta durante un minuto.
    """
    import threading

    almacen = _almacen_precios()
    ahora = time.time()
    guardados = almacen["datos"]
    if guardados is not None:
        vencidos = ahora - almacen["ts"] > FRESCURA_PRECIOS
        if vencidos and ahora - almacen["fallo_ts"] > ESPERA_TRAS_FALLO:
            with almacen["candado"]:
                if not almacen["actualizando"]:
                    almacen["actualizando"] = True
                    threading.Thread(target=_actualizar_almacen, args=(almacen,), daemon=True).start()
        return guardados
    if ahora - almacen["fallo_ts"] < ESPERA_TRAS_FALLO:
        return None
    with almacen["candado"]:  # si dos visitas llegan juntas, baja una sola vez
        if almacen["datos"] is None:
            with st.spinner("Trayendo precios del mercado…"):
                _actualizar_almacen(almacen)
    return almacen["datos"]


def antiguedad_precios() -> float | None:
    """Segundos desde la última descarga buena de precios (None si nunca se bajaron)."""
    almacen = _almacen_precios()
    return time.time() - almacen["ts"] if almacen["datos"] is not None else None


@st.cache_data(ttl=600, show_spinner="Trayendo el historial del activo…")
def _descargar_historial(simbolo: str):
    """Un año de cotizaciones diarias de UN símbolo. Lanza error si falla. Primero la API de gráficos (rápida); si no
    responde, yf.download."""
    rapido = _grafico_yahoo(simbolo, rango="1y")
    if rapido is not None and len(rapido) >= 2:
        return pd.concat({simbolo: rapido}, axis=1)
    datos = yf.download(
        [simbolo],
        period="1y",
        interval="1d",
        group_by="ticker",
        auto_adjust=True,
        progress=False,
    )
    if datos is None or datos.empty:
        raise ValueError("Yahoo Finance no devolvió datos")
    return datos


def cargar_historial(simbolo: str):
    """Historial de un año o None. Si el símbolo tiene respaldo (SIMBOLOS_ALTERNATIVOS), el más actualizado."""
    principal = _cargar_historial_simple(simbolo)
    if simbolo in SIMBOLOS_ESTIMABLES or es_cedear(simbolo):  # CEDEAR: si Yahoo trae poco, Data912 + Nueva York
        base = mas_fresca([_serie_simple(principal, simbolo)] + [_serie_simple(_cargar_historial_simple(a), a)
                                                                 for a in SIMBOLOS_ALTERNATIVOS.get(simbolo, [])])
        if not serie_pobre(base) and simbolo not in SIMBOLOS_ESTIMABLES:
            return base
        ext = ny_de(simbolo)
        exterior = _serie_simple(_cargar_historial_simple(ext), ext) if ext else pd.DataFrame()
        return _completar_estimado(simbolo, base, exterior)
    alternativos = SIMBOLOS_ALTERNATIVOS.get(simbolo, [])
    if not alternativos:
        return principal
    base = _serie_simple(principal, simbolo)
    if not base.empty and (pd.Timestamp.now() - base.index.max()).days <= 4:
        return principal  # el principal está al día: no hace falta buscar el respaldo
    opciones = [(principal, base)] + [(h, _serie_simple(h, alt)) for alt in alternativos
                                      for h in [_cargar_historial_simple(alt)]]
    elegida = mas_fresca([o[1] for o in opciones])
    return next((h for h, s_ in opciones if s_ is elegida), principal)


def _cargar_historial_simple(simbolo: str):
    """Historial de un año o None. Si falla, no reintenta ese símbolo durante 60 segundos."""
    clave = f"hist_fallo_{simbolo}"
    ahora = time.time()
    if ahora - st.session_state.get(clave, 0) < 60:
        return None
    try:
        return _descargar_historial(simbolo)
    except Exception:
        st.session_state[clave] = ahora
        return None


ESTIMADOS: dict = {}  # símbolo local -> fecha del último precio real (cuando se muestra un precio estimado)


def estimar_con_nueva_york(local: pd.DataFrame, exterior: pd.DataFrame, ccl: pd.Series,
                           ratio_fijo: float | None = None) -> pd.DataFrame:
    """Completa los días que le faltan al CEDEAR con la acción en Nueva York × CCL ÷ ratio. El ratio se calcula con la
    última rueda con precio real local (sigue al ratio verdadero); si no hay ninguna, usa `ratio_fijo`."""
    if exterior is None or exterior.empty or ccl is None or ccl.dropna().empty:
        return local
    local = local if local is not None else pd.DataFrame()
    cotiz = ccl.dropna().sort_index()
    cotiz.index = pd.to_datetime(cotiz.index).normalize()

    valores = cotiz.to_numpy(dtype=float)

    def ccl_en(dia):  # el último CCL hasta ese día (si no hay, el primero); búsqueda binaria
        pos = cotiz.index.searchsorted(pd.Timestamp(dia).normalize(), side="right") - 1
        return float(valores[pos]) if pos >= 0 else float(valores[0])
    if local.empty:
        if not ratio_fijo:
            return local
        ultimo, ratio = None, float(ratio_fijo)
        nuevos = exterior
    else:
        ultimo = local.index.max()
        nuevos = exterior[exterior.index > ultimo]
        ext_hasta = exterior[exterior.index <= ultimo]["Close"].dropna()
        if ext_hasta.empty or not float(local["Close"].iloc[-1]):
            ratio = float(ratio_fijo or 0)
        else:
            ratio = float(ext_hasta.iloc[-1]) * ccl_en(ultimo) / float(local["Close"].iloc[-1])
    if nuevos.empty or ratio <= 0:
        return local
    filas = []
    for dia, fila in nuevos.iterrows():
        f = ccl_en(dia) / ratio
        filas.append({"Open": fila["Open"] * f, "High": fila["High"] * f, "Low": fila["Low"] * f,
                      "Close": fila["Close"] * f, "Volume": 0.0, "_dia": dia})
    extra = pd.DataFrame(filas).set_index("_dia")
    extra.index.name = local.index.name if not local.empty else None
    extra = extra[["Open", "High", "Low", "Close", "Volume"]]
    return extra if local.empty else pd.concat([local, extra])


_DATA912: dict = {}  # url -> {"ts", "datos"}


def precio_data912(ticker: str, acciones: bool = False) -> dict | None:
    """Último precio en BYMA según Data912 ({"c", "pct_change", "v"…}): CEDEARs o, con `acciones`, acciones argentinas.
    None si no responde o no tiene el ticker (cada lista se guarda 5 min)."""
    from napo_config import DATA912_ACCIONES_URL, TICKERS_BYMA
    url = DATA912_ACCIONES_URL if acciones else DATA912_URL
    cache = _DATA912.setdefault(url, {"ts": 0.0, "datos": None})
    if time.time() - cache["ts"] > 300:
        cache["ts"] = time.time()
        try:
            r = requests.get(url, timeout=8)
            cache["datos"] = r.json() if r.status_code == 200 else None
        except Exception:
            cache["datos"] = None
    buscados = {ticker.upper(), *[t.upper() for t in TICKERS_BYMA.get(ticker.upper(), [])]}
    for fila in cache["datos"] or []:
        if isinstance(fila, dict) and str(fila.get("symbol", "")).upper() in buscados:
            try:
                if float(fila.get("c") or 0) > 0:
                    return fila
            except (TypeError, ValueError):
                return None
    return None


def _ccl_diario() -> pd.Series | None:
    """CCL de venta por día (ArgentinaDatos); si falla, el de hoy de DolarApi."""
    try:
        h = historial_dolares()
        if "CCL" in h and not h["CCL"].dropna().empty:
            return h["CCL"]
    except Exception:
        pass
    try:
        venta = ((obtener_dolares() or {}).get("contadoconliqui") or {}).get("venta")
        if venta:
            return pd.Series([float(venta)], index=[pd.Timestamp.now().normalize()])
    except Exception:
        pass
    return None


def hoy_argentina() -> pd.Timestamp:
    """Fecha de hoy en Argentina, sin hora (el servidor de Streamlit está en UTC: después de las 21 ya es «mañana»)."""
    from datetime import datetime
    return pd.Timestamp(datetime.now(TZ_ARG).date())


def dato_de_hoy_data912(fila: dict, ahora=None) -> bool:
    """True si el precio de Data912 es de una rueda de HOY: día hábil, desde las 11 y con operaciones.
    Antes de la apertura, el fin de semana o un feriado, Data912 repite el cierre anterior: no se anota como de hoy."""
    from datetime import datetime
    ahora = ahora or datetime.now(TZ_ARG)
    if ahora.weekday() >= 5 or ahora.hour < 11:
        return False
    try:
        from napo_calendario import es_feriado_nacional
        if es_feriado_nacional(ahora.date()):
            return False
    except Exception:
        pass
    try:
        return float(fila.get("v") or 0) > 0 or float(fila.get("q_op") or 0) > 0
    except (TypeError, ValueError):
        return False


FUENTE_HOY: dict = {}
_CEDEARS = {a["yahoo"] for a in ACTIVOS.values() if a.get("tipo") == "CEDEAR"}
_ACCIONES = {a["yahoo"]: t for t, a in ACTIVOS.items() if a.get("tipo") == "Acción"}  # símbolo de Yahoo -> ticker  # símbolo -> «data912» si el último precio vino de BYMA vía Data912


def es_cedear(simbolo: str) -> bool:
    """True para los activos locales con respaldo (Data912 y Nueva York): CEDEARs y acciones argentinas."""
    return simbolo in _CEDEARS or simbolo in _ACCIONES


def ny_de(simbolo: str) -> str:
    """Símbolo en Nueva York: la acción de un CEDEAR (META.BA → META) o el ADR de una acción (YPFD.BA → YPF; vacío si no tiene)."""
    if simbolo in _ACCIONES:
        from napo_config import ADR_NUEVA_YORK
        return ADR_NUEVA_YORK.get(_ACCIONES[simbolo], "")
    from napo_config import NUEVA_YORK_DE
    return SIMBOLOS_ESTIMABLES.get(simbolo) or NUEVA_YORK_DE.get(simbolo) or simbolo.removesuffix(".BA")


def serie_pobre(local: pd.DataFrame, hoy: pd.Timestamp | None = None) -> bool:
    """Yahoo trae muy poco de varios CEDEARs (a veces 1 día en el mes, o nada): con menos de 5 ruedas o con el último
    dato de hace más de 4 días, se completa con Data912 y Nueva York."""
    if local is None or local.empty or not isinstance(local.index, pd.DatetimeIndex):
        return True
    hoy = hoy if hoy is not None else hoy_argentina()
    return len(local) < 5 or (hoy - local.index.max().normalize()).days > 4


def ultima_rueda(ahora=None, vivo: dict | None = None) -> pd.Timestamp:
    """Fecha de la última rueda: hoy si el precio de Data912 es de hoy; si no, el último día hábil anterior."""
    from datetime import datetime, timedelta
    ahora = ahora or datetime.now(TZ_ARG)
    if vivo is not None and dato_de_hoy_data912(vivo, ahora):
        return pd.Timestamp(ahora.date())
    dia = ahora.date() - timedelta(days=1)
    for _ in range(10):
        feriado = False
        try:
            from napo_calendario import es_feriado_nacional
            feriado = es_feriado_nacional(dia)
        except Exception:
            pass
        if dia.weekday() < 5 and not feriado:
            break
        dia -= timedelta(days=1)
    return pd.Timestamp(dia)


def _ratio_cedear(simbolo, local, exterior, ccl_en, vivo):
    """Cuántos CEDEARs hacen una acción. 1) Data912 (precio de BYMA de la última rueda) contra el último cierre de Nueva
    York: es lo más confiable; 2) la última rueda con precio real en los dos mercados (Yahoo trae a veces datos sueltos y
    viejos: el 10/12 Disney mostraba +86% por calibrar con uno); 3) el ratio fijo de RATIOS_CEDEAR."""
    try:
        if vivo is not None and float(vivo["c"]) > 0:
            return float(exterior["Close"].dropna().iloc[-1]) * ccl_en(exterior.index.max()) / float(vivo["c"])
        if local is not None and not local.empty:
            comunes = local.index.normalize().intersection(exterior.index.normalize())
            if len(comunes):
                d = comunes.max()
                ext_c = float(exterior[exterior.index.normalize() == d]["Close"].iloc[-1])
                loc_c = float(local[local.index.normalize() == d]["Close"].iloc[-1])
                if loc_c > 0:
                    return ext_c * ccl_en(d) / loc_c
    except (ValueError, ZeroDivisionError, IndexError, KeyError, TypeError):
        pass
    return RATIOS_CEDEAR.get(simbolo)


def salto_sospechoso(serie: pd.DataFrame, limite: float = 0.2) -> bool:
    """True si el último día se movió más de 20%: en un CEDEAR o una acción grande casi siempre es un dato mezclado."""
    try:
        c = serie["Close"].dropna()
        return len(c) >= 2 and abs(float(c.iloc[-1]) / float(c.iloc[-2]) - 1) > limite
    except (KeyError, ValueError, ZeroDivisionError, TypeError):
        return False


def _completar_estimado(simbolo: str, local: pd.DataFrame, exterior: pd.DataFrame) -> pd.DataFrame:
    """Para CEDEARs que Yahoo trae incompletos: 1) los días que faltan salen de Nueva York × CCL ÷ ratio; 2) Data912 da
    el precio de la última rueda en BYMA (y su variación, si no hay Nueva York)."""
    local = local if isinstance(local, pd.DataFrame) else pd.DataFrame()
    exterior = exterior if isinstance(exterior, pd.DataFrame) else pd.DataFrame()
    if not local.empty and not isinstance(local.index, pd.DatetimeIndex):
        return local
    FUENTE_HOY.pop(simbolo, None)
    if not serie_pobre(local) and not salto_sospechoso(local) and not (
            simbolo in SIMBOLOS_ESTIMABLES and not exterior.empty
            and exterior.index.max() > local.index.max() + pd.Timedelta(days=2)):
        ESTIMADOS.pop(simbolo, None)
        return local  # Yahoo está bien: no se toca
    vivo = precio_data912(simbolo.split(".")[0], acciones=simbolo in _ACCIONES)
    completa = local
    if isinstance(exterior.index, pd.DatetimeIndex) and not exterior.empty:
        ccl = _ccl_diario()
        if ccl is not None and not ccl.dropna().empty:
            cotiz = ccl.dropna().sort_index()
            cotiz.index = pd.to_datetime(cotiz.index).normalize()

            valores = cotiz.to_numpy(dtype=float)

            def ccl_en(dia):
                # el último CCL hasta ese día (si no hay, el primero); búsqueda binaria: se llama miles de veces
                pos = cotiz.index.searchsorted(pd.Timestamp(dia).normalize(), side="right") - 1
                return float(valores[pos]) if pos >= 0 else float(valores[0])
            ratio = _ratio_cedear(simbolo, local, exterior, ccl_en, vivo)
            if ratio and ratio > 0:
                filas = {dia: {k: float(fila[k]) * ccl_en(dia) / ratio for k in ("Open", "High", "Low", "Close")}
                         for dia, fila in exterior.dropna(subset=["Close"]).iterrows()}
                est = pd.DataFrame.from_dict(filas, orient="index")
                est["Volume"] = 0.0
                if not local.empty:
                    # los días con precio real de Yahoo quedan, salvo los que se alejan más de 15% de la estimación de ese
                    # mismo día (datos sueltos con otra escala: mezclarlos daba saltos falsos)
                    ref = est["Close"].copy()
                    ref.index = ref.index.normalize()
                    ref = ref[~ref.index.duplicated(keep="last")]
                    dias = local.index.normalize()
                    # sin precio en Nueva York ese día (feriado allá), se compara con la estimación más cercana en el tiempo (22/12:
                    # Bank of America quedaba con días sueltos a $ 260 en los feriados de EE. UU.)
                    esperado = ref.sort_index().reindex(dias, method="nearest").to_numpy()
                    real = local["Close"].to_numpy(dtype=float)
                    import numpy as np
                    lejos = (~np.isnan(esperado)) & (np.abs(real / np.where(esperado == 0, np.nan, esperado) - 1) > 0.15)
                    buenos = local[~lejos]
                    est = est[~est.index.normalize().isin(buenos.index.normalize())]
                    completa = pd.concat([buenos, est]).sort_index()
                else:
                    completa = est.sort_index()
                completa.index.name = local.index.name if not local.empty else None
    if vivo is not None:
        rueda = ultima_rueda(vivo=vivo)
        c = float(vivo["c"])
        fila = pd.DataFrame([{"Open": c, "High": c, "Low": c, "Close": c, "Volume": float(vivo.get("v") or 0)}], index=[rueda])
        previas = completa[completa.index.normalize() < rueda] if not completa.empty else completa
        ant = ultima_rueda(ahora=pd.Timestamp(rueda).to_pydatetime().replace(hour=10, tzinfo=TZ_ARG))
        try:
            pct = float(vivo.get("pct_change"))
        except (TypeError, ValueError):
            pct = None
        if pct is not None and abs(pct) < 40:
            # la rueda anterior SIEMPRE sale de la variación del día que publica BYMA (vía Data912): así la variación que
            # se muestra es la real, aunque la historia venga de otra fuente
            previas = previas[previas.index.normalize() < ant] if not previas.empty else previas
        if previas.empty or previas.index.max().normalize() < ant:
            pct = pct if pct is not None and abs(pct) < 40 else 0.0
            p_ant = c / (1 + pct / 100)
            extra = pd.DataFrame([{"Open": p_ant, "High": p_ant, "Low": p_ant, "Close": p_ant, "Volume": 0.0}], index=[ant])
            extra.index.name = previas.index.name if not previas.empty else None
            previas = pd.concat([previas, extra]) if not previas.empty else extra
        fila.index.name = previas.index.name
        completa = pd.concat([previas, fila])
        FUENTE_HOY[simbolo] = "data912"
    if len(completa) and (local.empty or len(completa) > len(local) or completa.index.max() > local.index.max()):
        ESTIMADOS[simbolo] = local.index.max() if not local.empty else pd.NaT
    else:
        ESTIMADOS.pop(simbolo, None)
    return completa


def precio_estimado_desde(simbolo: str):
    """Si hay días estimados en lo que se muestra de ese símbolo, la fecha del último precio real (NaT si Yahoo no
    trajo ninguno); si no, None."""
    return ESTIMADOS.get(simbolo)


def mas_fresca(series: list) -> pd.DataFrame:
    """De varias series del mismo activo (símbolo principal y de respaldo), la que tiene el dato más nuevo.
    A igual fecha gana la primera (la del símbolo principal)."""
    validas = [s_ for s_ in series if s_ is not None and not s_.empty]
    if not validas:
        return pd.DataFrame()
    return max(validas, key=lambda s_: s_.index.max())  # max devuelve la primera entre las empatadas


# Memoria corta de serie_activo: en una misma carga de Inicio se pedía la misma serie unas 400 veces (resumen,
# portada, «Lo que tenés que saber», movimientos) y cada CEDEAR repetía la estimación con Nueva York × CCL. Se
# recuerda por descarga (la misma tabla de precios, comprobada con weakref para no confundir tablas) y por 60 s.
_MEMO_SERIES: dict = {}


def serie_activo(datos, simbolo) -> pd.DataFrame:
    """Extrae Open/High/Low/Close/Volume de un símbolo (vacío si no hay datos). Si tiene símbolos de respaldo
    (SIMBOLOS_ALTERNATIVOS) en la misma descarga, usa el que tenga el dato más nuevo."""
    import weakref
    clave = (id(datos), simbolo)
    guardada = _MEMO_SERIES.get(clave)
    if guardada and guardada[0]() is datos and time.time() - guardada[1] < 60:
        return guardada[2].copy()
    serie = _serie_activo(datos, simbolo)
    try:
        if len(_MEMO_SERIES) > 3000:
            _MEMO_SERIES.clear()
        _MEMO_SERIES[clave] = (weakref.ref(datos), time.time(), serie.copy())
    except TypeError:  # algo que no admite weakref: no se recuerda
        pass
    return serie


def _serie_activo(datos, simbolo) -> pd.DataFrame:
    principal = _serie_simple(datos, simbolo)
    if not isinstance(getattr(datos, "columns", None), pd.MultiIndex):
        return principal
    alternativos = SIMBOLOS_ALTERNATIVOS.get(simbolo, [])
    if alternativos:
        principal = mas_fresca([principal] + [_serie_simple(datos, alt) for alt in alternativos])
    if simbolo in SIMBOLOS_ESTIMABLES or es_cedear(simbolo):
        principal = _completar_estimado(simbolo, principal, _serie_simple(datos, ny_de(simbolo)))
    return principal


def _serie_simple(datos, simbolo) -> pd.DataFrame:
    if datos is None:
        return pd.DataFrame()
    campos = ["Open", "High", "Low", "Close", "Volume"]
    try:
        if isinstance(datos.columns, pd.MultiIndex):
            df = datos[simbolo][campos].copy()
        else:  # descarga de un solo símbolo con columnas simples
            df = datos[campos].copy()
    except Exception:
        return pd.DataFrame()
    df = df.dropna(subset=["Close"])
    if getattr(df.index, "tz", None) is not None:
        df.index = df.index.tz_localize(None)
    return df


def resumen_serie(df):
    """Último precio, variación diaria, volumen, amplitud del día y rango del año."""
    if df is None or len(df) < 2:
        return None
    ultimo = float(df["Close"].iloc[-1])
    previo = float(df["Close"].iloc[-2])
    fila = df.iloc[-1]
    var = (ultimo / previo - 1) * 100 if previo else 0.0
    amplitud = 0.0
    if ultimo and pd.notna(fila["High"]) and pd.notna(fila["Low"]):
        amplitud = (float(fila["High"]) - float(fila["Low"])) / ultimo * 100
    return {
        "ultimo": ultimo,
        "previo": previo,
        "var": var,
        "volumen": float(fila["Volume"]) if pd.notna(fila["Volume"]) else 0.0,
        "amplitud": amplitud,
        "fecha": df.index[-1],
        "min_1a": float(df["Close"].min()),
        "max_1a": float(df["Close"].max()),
    }


def recortar_rango(df: pd.DataFrame, rango: str) -> pd.DataFrame:
    corte = df.index.max() - pd.Timedelta(days=RANGOS[rango])
    return df[df.index >= corte]


def tickers_sin_datos(precios, activos: dict) -> list:
    """Tickers cuyo símbolo no devolvió datos en la última descarga (para corregir la lista)."""
    return [t for t, a in activos.items() if resumen_serie(serie_activo(precios, a["yahoo"])) is None]


def estadisticas_activo(df) -> dict:
    """Indicadores calculados sobre la serie diaria (Open/High/Low/Close/Volume). Lo que no se puede calcular queda en None."""
    if df is None or len(df) < 2:
        return {}
    cierre = df["Close"].astype(float)
    n = len(cierre)
    ultimo = float(cierre.iloc[-1])

    def retorno(ruedas):
        if n <= ruedas:
            return None
        base = float(cierre.iloc[-1 - ruedas])
        return (ultimo / base - 1) * 100 if base else None

    anio = df.index[-1].year
    del_anio = cierre[cierre.index.year == anio]
    ytd = None
    previos = cierre[cierre.index.year < anio]
    if len(previos):  # el año arranca desde el último cierre del año anterior
        ytd = (ultimo / float(previos.iloc[-1]) - 1) * 100
    elif len(del_anio) > 1:
        ytd = (ultimo / float(del_anio.iloc[0]) - 1) * 100

    def media(ventana):
        return float(cierre.tail(ventana).mean()) if n >= ventana else None

    cambios = cierre.pct_change().dropna()
    volat = float(cambios.tail(30).std() * (252 ** 0.5) * 100) if len(cambios) >= 10 else None

    rsi = None
    if len(cambios) >= 15:
        delta = cierre.diff().dropna().tail(14)
        subas, bajas = delta.clip(lower=0).mean(), (-delta.clip(upper=0)).mean()
        rsi = 100.0 if bajas == 0 else float(100 - 100 / (1 + subas / bajas))

    fila = df.iloc[-1]
    vol = df["Volume"].astype(float)
    vol_prom = float(vol.tail(30).mean()) if n >= 5 else None
    pico = cierre.cummax()
    caida_max = float(((cierre / pico - 1) * 100).min())
    return {
        "ultimo": ultimo, "previo": float(cierre.iloc[-2]),
        "apertura": float(fila["Open"]) if pd.notna(fila["Open"]) else None,
        "maximo_dia": float(fila["High"]) if pd.notna(fila["High"]) else None,
        "minimo_dia": float(fila["Low"]) if pd.notna(fila["Low"]) else None,
        "volumen": float(fila["Volume"]) if pd.notna(fila["Volume"]) else None,
        "volumen_prom": vol_prom,
        "monto": float(fila["Volume"]) * ultimo if pd.notna(fila["Volume"]) else None,
        "ret_1s": retorno(5), "ret_1m": retorno(21), "ret_3m": retorno(63), "ret_6m": retorno(126),
        "ret_ytd": ytd, "ret_1a": retorno(251) if n > 251 else (retorno(n - 1) if n > 200 else None),
        "min_per": float(cierre.min()), "max_per": float(cierre.max()), "dias": n,
        "dist_max": (ultimo / float(cierre.max()) - 1) * 100,
        "dist_min": (ultimo / float(cierre.min()) - 1) * 100,
        "sma20": media(20), "sma50": media(50), "sma200": media(200),
        "volatilidad": volat, "rsi": rsi, "caida_max": caida_max,
        "mejor_dia": float(cambios.max() * 100) if len(cambios) else None,
        "peor_dia": float(cambios.min() * 100) if len(cambios) else None,
        "dias_suba": int((cambios.tail(30) > 0).sum()), "dias_total": int(min(30, len(cambios))),
    }

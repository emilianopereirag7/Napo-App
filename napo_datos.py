"""Obtención de datos de mercado: DolarApi, ArgentinaDatos y Yahoo Finance."""

import time

import pandas as pd
import requests
import streamlit as st
import yfinance as yf

from napo_config import DOLARAPI_URL, HTTP_TIMEOUT, RANGOS, RIESGO_PAIS_URL, SIMBOLOS_TODOS


@st.cache_data(ttl=120, show_spinner=False)
def obtener_dolares():
    """Devuelve {casa: cotización} desde DolarApi, o None si la fuente falla."""
    try:
        resp = requests.get(DOLARAPI_URL, timeout=HTTP_TIMEOUT)
        resp.raise_for_status()
        return {item["casa"]: item for item in resp.json()}
    except Exception:
        return None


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


TAMANO_LOTE = 40  # símbolos por descarga: si Yahoo rechaza un lote, los demás igual se cargan


@st.cache_data(ttl=600, show_spinner="Trayendo precios del mercado…")
def _descargar_precios():
    """Un mes de cotizaciones diarias de todos los símbolos, en lotes (alcanza para variación, ranking y cartera)."""
    partes = []
    for i in range(0, len(SIMBOLOS_TODOS), TAMANO_LOTE):
        lote = SIMBOLOS_TODOS[i:i + TAMANO_LOTE]
        try:
            datos = yf.download(
                lote,
                period="1mo",
                interval="1d",
                group_by="ticker",
                auto_adjust=True,
                progress=False,
                threads=True,
            )
        except Exception:
            continue  # ese lote falló: seguimos con los demás
        if datos is not None and not datos.empty:
            partes.append(datos)
    if not partes:
        raise ValueError("Yahoo Finance no devolvió datos")
    return pd.concat(partes, axis=1) if len(partes) > 1 else partes[0]


def cargar_precios():
    """Tabla de precios del mercado o None. Si falla, no reintenta durante 60 segundos."""
    ahora = time.time()
    if ahora - st.session_state.get("precios_fallo_ts", 0) < 60:
        return None
    try:
        return _descargar_precios()
    except Exception:
        st.session_state["precios_fallo_ts"] = ahora
        return None


@st.cache_data(ttl=600, show_spinner="Trayendo el historial del activo…")
def _descargar_historial(simbolo: str):
    """Un año de cotizaciones diarias de UN símbolo. Lanza error si falla."""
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


def serie_activo(datos, simbolo) -> pd.DataFrame:
    """Extrae Open/High/Low/Close/Volume de un símbolo (vacío si no hay datos)."""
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

"""Logos de las empresas.

Se piden como imagen de fondo a un servicio público de íconos (por dominio). Si no hay dominio cargado, se
usa un círculo de color con las iniciales. Se apagan con LOGOS = "0" en los Secrets.
Solo se aceptan dominios de esta lista (nada que venga de datos externos llega a la URL).
"""

from napo_secretos import secreto

DOMINIOS = {
    # Argentina
    "ALUA": "aluar.com.ar", "BBAR": "bbva.com.ar", "BHIP": "hipotecario.com.ar",
    "BMA": "macro.com.ar", "BYMA": "byma.com.ar", "CEPU": "centralpuerto.com", 
    "CRES": "cresud.com.ar", "EDN": "edenor.com", "GBAN": "naturgy.com.ar",
    "GCLA": "grupoclarin.com", "GGAL": "galicia.ar", "HARG": "holcim.com.ar", "IRSA": "irsa.com.ar",
    "LEDE": "ledesma.com.ar", "LOMA": "lomanegra.com", "METR": "metrogas.com.ar", "MIRG": "mirgor.com.ar",
    "MOLI": "molinos.com.ar", "PAMP": "pampaenergia.com", "SUPV": "supervielle.com.ar",
    "TECO2": "telecom.com.ar", "TGSU2": "tgs.com.ar", "TRAN": "transener.com.ar",
    "TXAR": "ternium.com.ar", "YPF": "ypf.com",
    "AUSO": "autopistasdelsol.com.ar", "CAPX": "capex.com.ar", "CGPA2": "camuzzigas.com", "COME": "scp.com.ar",
    "CVH": "cablevisionholding.com", "DGCU2": "ecogas.com.ar", "MORI": "morixe.com.ar", "OEST": "gcoeste.com.ar",
    "SAMI": "sanmiguelglobal.com", "TGNO4": "tgn.com.ar", "VALO": "grupovalores.com.ar",
    # Exterior (CEDEARs)
    "AAPL": "apple.com", "AMD": "amd.com", "AMZN": "amazon.com", "BABA": "alibaba.com", "CVX": "chevron.com",
    "DIS": "disney.com", "GLOB": "globant.com", "GOOGL": "google.com", "JNJ": "jnj.com", "JPM": "jpmorganchase.com",
    "KO": "coca-colacompany.com", "MA": "mastercard.com", "MELI": "mercadolibre.com", "META": "meta.com",
    "MSFT": "microsoft.com", "NFLX": "netflix.com", "NVDA": "nvidia.com", "ORCL": "oracle.com",
    "PBR": "petrobras.com.br", "PEP": "pepsico.com", "PFE": "pfizer.com", "SNDK": "sandisk.com",
    "TSLA": "tesla.com", "V": "visa.com", "VALE": "vale.com", "VIST": "vistaenergy.com", "WMT": "walmart.com",
    "XOM": "exxonmobil.com", "NU": "nubank.com.br", "INTC": "intel.com", "QCOM": "qualcomm.com",
    "AVGO": "broadcom.com", "TSM": "tsmc.com", "MU": "micron.com", "PLTR": "palantir.com", "UBER": "uber.com",
    "SHOP": "shopify.com", "CRM": "salesforce.com", "ADBE": "adobe.com", "IBM": "ibm.com", "PYPL": "paypal.com",
    "COIN": "coinbase.com", "MCD": "mcdonalds.com", "NKE": "nike.com", "SBUX": "starbucks.com",
    "COST": "costco.com", "PG": "pg.com", "HD": "homedepot.com", "BAC": "bankofamerica.com",
    "GS": "goldmansachs.com", "MRK": "merck.com", "LLY": "lilly.com", "ABBV": "abbvie.com", "BA": "boeing.com",
    "GE": "ge.com", "CAT": "caterpillar.com", "FCX": "fcx.com", "NEM": "newmont.com",
    # ETF
    "SPY": "ssga.com", "QQQ": "invesco.com", "GLD": "spdrgoldshares.com", "EWZ": "ishares.com",
    "EEM": "ishares.com",
}


def logo_url(ticker: str):
    """URL del logo de la empresa, o None si no hay dominio cargado."""
    if secreto("LOGOS", "1") == "0":  # se apagan cargando LOGOS = "0" en los Secrets
        return None
    dominio = DOMINIOS.get(str(ticker or "").strip().upper())
    if not dominio:
        return None
    if ticker_limpio(ticker) in LOGOS_PROPIOS:  # 24/12: logo en buena calidad, guardado en el repo (carpeta logos/)
        return f"https://raw.githubusercontent.com/emilianopereirag7/Napo-App/main/logos/{ticker_limpio(ticker)}.png"
    return f"https://www.google.com/s2/favicons?domain={dominio}&sz=128"


def ticker_limpio(ticker) -> str:
    return str(ticker or "").strip().upper()


# Los que bajó bajar_logos.py (GitHub Actions) y se revisaron a ojo: los que salían pixelados o irreconocibles se
# borraron y siguen con el servicio de favicons. Para sumar uno: dejar logos/TICKER.png (256×256, fondo transparente).
import os as _os
_CARPETA = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "logos")
LOGOS_PROPIOS = {f[:-4] for f in (_os.listdir(_CARPETA) if _os.path.isdir(_CARPETA) else []) if f.endswith(".png")}

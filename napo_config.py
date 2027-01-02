"""Configuración central de Lepo: paleta, activos, fuentes de datos y constantes."""

from datetime import timedelta, timezone

# ---------------------------------------------------------------- Marca
# Lepo, por Leli y Pole (los abuelos de Emiliano). Los archivos y las clases de estilo siguen llamándose «napo_*»:
# son nombres internos que el usuario no ve.
MARCA = "Lepo"

# ---------------------------------------------------------------- Paleta
KLEIN_BLUE = "#2563EB"
KLEIN_BLUE_DARK = "#1D4ED8"
KLEIN_BLUE_LIGHT = "#3B82F6"
BG_DARK = "#0B1120"
BG_CARD = "#111827"
BG_CARD_ALT = "#161F2E"
BORDER_SUBTLE = "#1F2A3C"
TEXT_PRIMARY = "#F1F5F9"
TEXT_SECONDARY = "#94A3B8"
YOSHI_GREEN = "#22C55E"
YOSHI_ORANGE = "#F97316"
YOSHI_RED = "#EF4444"

# Nombre de variable CSS -> color (se inyecta como :root en napo_estilos.py)
PALETA_CSS = {
    "--klein": KLEIN_BLUE,
    "--klein-dark": KLEIN_BLUE_DARK,
    "--klein-light": KLEIN_BLUE_LIGHT,
    "--bg": BG_DARK,
    "--card": BG_CARD,
    "--card-alt": BG_CARD_ALT,
    "--border": BORDER_SUBTLE,
    "--text": TEXT_PRIMARY,
    "--text-2": TEXT_SECONDARY,
    "--green": YOSHI_GREEN,
    "--orange": YOSHI_ORANGE,
    "--red": YOSHI_RED,
}

# ---------------------------------------------------------------- Fuentes de datos
DOLARAPI_URL = "https://dolarapi.com/v1/dolares"
RIESGO_PAIS_URL = "https://api.argentinadatos.com/v1/finanzas/indices/riesgo-pais/ultimo"
HTTP_TIMEOUT = 6  # segundos máximos de espera por cada fuente
TZ_ARG = timezone(timedelta(hours=-3))  # Argentina no usa horario de verano

# ---------------------------------------------------------------- Activos
# (ticker, nombre, sector, tipo, símbolo en Yahoo Finance). Los .BA son los papeles que cotizan en ByMA.
# Los símbolos de Yahoo están cargados de memoria: si alguno no trae datos, aparece en
# La Cocina > Sistema > "Tickers sin datos" para corregirlo o sacarlo.
_LISTA_ACTIVOS = [
    # ---- Acciones argentinas
    ("ALUA", "Aluar", "Industria", "Acción", "ALUA.BA"),
    ("AUSO", "Autopistas del Sol", "Infraestructura", "Acción", "AUSO.BA"),
    ("BBAR", "BBVA Argentina", "Bancos", "Acción", "BBAR.BA"),
    ("BHIP", "Banco Hipotecario", "Bancos", "Acción", "BHIP.BA"),
    ("BMA", "Banco Macro", "Bancos", "Acción", "BMA.BA"),
    ("BYMA", "Bolsas y Mercados Argentinos", "Finanzas", "Acción", "BYMA.BA"),
    ("CAPX", "Capex", "Energía", "Acción", "CAPX.BA"),
    ("CEPU", "Central Puerto", "Energía", "Acción", "CEPU.BA"),
    ("CGPA2", "Camuzzi Gas Pampeana", "Energía", "Acción", "CGPA2.BA"),
    ("COME", "Sociedad Comercial del Plata", "Industria", "Acción", "COME.BA"),
    ("CRES", "Cresud", "Agro e inmobiliario", "Acción", "CRES.BA"),
    ("CVH", "Cablevisión Holding", "Telecomunicaciones", "Acción", "CVH.BA"),
    ("DGCU2", "Distribuidora de Gas Cuyana", "Energía", "Acción", "DGCU2.BA"),
    ("EDN", "Edenor", "Energía", "Acción", "EDN.BA"),
    ("GBAN", "Naturgy Ban", "Energía", "Acción", "GBAN.BA"),
    ("GCLA", "Grupo Clarín", "Medios y entretenimiento", "Acción", "GCLA.BA"),
    ("GGAL", "Grupo Financiero Galicia", "Bancos", "Acción", "GGAL.BA"),
    ("HARG", "Holcim Argentina", "Materiales", "Acción", "HARG.BA"),
    ("IRSA", "IRSA", "Agro e inmobiliario", "Acción", "IRSA.BA"),
    ("LEDE", "Ledesma", "Agro e inmobiliario", "Acción", "LEDE.BA"),
    ("LOMA", "Loma Negra", "Materiales", "Acción", "LOMA.BA"),
    ("METR", "Metrogas", "Energía", "Acción", "METR.BA"),
    ("MIRG", "Mirgor", "Industria", "Acción", "MIRG.BA"),
    ("MOLI", "Molinos Río de la Plata", "Consumo", "Acción", "MOLI.BA"),
    ("MORI", "Morixe Hermanos", "Consumo", "Acción", "MORI.BA"),
    ("OEST", "Grupo Concesionario del Oeste", "Infraestructura", "Acción", "OEST.BA"),
    ("PAMP", "Pampa Energía", "Energía", "Acción", "PAMP.BA"),
    ("SAMI", "San Miguel", "Agro e inmobiliario", "Acción", "SAMI.BA"),
    ("SUPV", "Grupo Supervielle", "Bancos", "Acción", "SUPV.BA"),
    ("TECO2", "Telecom Argentina", "Telecomunicaciones", "Acción", "TECO2.BA"),
    ("TGNO4", "Transportadora de Gas del Norte", "Energía", "Acción", "TGNO4.BA"),
    ("TGSU2", "Transportadora de Gas del Sur", "Energía", "Acción", "TGSU2.BA"),
    ("TRAN", "Transener", "Energía", "Acción", "TRAN.BA"),
    ("TXAR", "Ternium Argentina", "Materiales", "Acción", "TXAR.BA"),
    ("VALO", "Grupo Financiero Valores", "Finanzas", "Acción", "VALO.BA"),
    ("YPF", "YPF", "Energía", "Acción", "YPFD.BA"),
    # ---- CEDEARs
    ("AAPL", "Apple", "Tecnología", "CEDEAR", "AAPL.BA"),
    ("AMD", "AMD", "Tecnología", "CEDEAR", "AMD.BA"),
    ("AMZN", "Amazon", "Consumo", "CEDEAR", "AMZN.BA"),
    ("BABA", "Alibaba", "Tecnología", "CEDEAR", "BABA.BA"),
    ("CVX", "Chevron", "Energía", "CEDEAR", "CVX.BA"),
    ("DIS", "Disney", "Medios y entretenimiento", "CEDEAR", "DIS.BA"),
    ("GLOB", "Globant", "Tecnología", "CEDEAR", "GLOB.BA"),
    ("GOOGL", "Alphabet (Google)", "Tecnología", "CEDEAR", "GOOGL.BA"),
    ("JNJ", "Johnson & Johnson", "Salud", "CEDEAR", "JNJ.BA"),
    ("JPM", "JPMorgan Chase", "Bancos", "CEDEAR", "JPM.BA"),
    ("KO", "Coca-Cola", "Consumo", "CEDEAR", "KO.BA"),
    ("MA", "Mastercard", "Finanzas", "CEDEAR", "MA.BA"),
    ("MELI", "MercadoLibre", "Tecnología", "CEDEAR", "MELI.BA"),
    ("META", "Meta Platforms", "Tecnología", "CEDEAR", "META.BA"),
    ("MSFT", "Microsoft", "Tecnología", "CEDEAR", "MSFT.BA"),
    ("NFLX", "Netflix", "Medios y entretenimiento", "CEDEAR", "NFLX.BA"),
    ("NVDA", "Nvidia", "Tecnología", "CEDEAR", "NVDA.BA"),
    ("ORCL", "Oracle", "Tecnología", "CEDEAR", "ORCL.BA"),
    ("PBR", "Petrobras", "Energía", "CEDEAR", "PBR.BA"),
    ("PEP", "PepsiCo", "Consumo", "CEDEAR", "PEP.BA"),
    ("PFE", "Pfizer", "Salud", "CEDEAR", "PFE.BA"),
    ("QQQ", "ETF Nasdaq 100 (QQQ)", "ETF", "CEDEAR", "QQQ.BA"),
    ("SNDK", "SanDisk", "Tecnología", "CEDEAR", "SNDK.BA"),
    ("SPY", "ETF S&P 500 (SPY)", "ETF", "CEDEAR", "SPY.BA"),
    ("TSLA", "Tesla", "Tecnología", "CEDEAR", "TSLA.BA"),
    ("V", "Visa", "Finanzas", "CEDEAR", "V.BA"),
    ("VALE", "Vale", "Minería", "CEDEAR", "VALE.BA"),
    ("VIST", "Vista Energy", "Energía", "CEDEAR", "VIST.BA"),
    ("WMT", "Walmart", "Consumo", "CEDEAR", "WMT.BA"),
    ("XOM", "ExxonMobil", "Energía", "CEDEAR", "XOM.BA"),
    # ---- CEDEARs: sumados en la v9 (los más operados según BYMA y los más conocidos)
    ("NU", "Nu Holdings (Nubank)", "Finanzas", "CEDEAR", "NU.BA"),
    ("INTC", "Intel", "Tecnología", "CEDEAR", "INTC.BA"),
    ("QCOM", "Qualcomm", "Tecnología", "CEDEAR", "QCOM.BA"),
    ("AVGO", "Broadcom", "Tecnología", "CEDEAR", "AVGO.BA"),
    ("TSM", "TSMC", "Tecnología", "CEDEAR", "TSM.BA"),
    ("MU", "Micron", "Tecnología", "CEDEAR", "MU.BA"),
    ("PLTR", "Palantir", "Tecnología", "CEDEAR", "PLTR.BA"),
    ("UBER", "Uber", "Tecnología", "CEDEAR", "UBER.BA"),
    ("SHOP", "Shopify", "Tecnología", "CEDEAR", "SHOP.BA"),
    ("CRM", "Salesforce", "Tecnología", "CEDEAR", "CRM.BA"),
    ("ADBE", "Adobe", "Tecnología", "CEDEAR", "ADBE.BA"),
    ("IBM", "IBM", "Tecnología", "CEDEAR", "IBM.BA"),
    ("PYPL", "PayPal", "Finanzas", "CEDEAR", "PYPL.BA"),
    ("COIN", "Coinbase", "Finanzas", "CEDEAR", "COIN.BA"),
    ("MCD", "McDonald's", "Consumo", "CEDEAR", "MCD.BA"),
    ("NKE", "Nike", "Consumo", "CEDEAR", "NKE.BA"),
    ("SBUX", "Starbucks", "Consumo", "CEDEAR", "SBUX.BA"),
    ("COST", "Costco", "Consumo", "CEDEAR", "COST.BA"),
    ("PG", "Procter & Gamble", "Consumo", "CEDEAR", "PG.BA"),
    ("HD", "Home Depot", "Consumo", "CEDEAR", "HD.BA"),
    ("BAC", "Bank of America", "Bancos", "CEDEAR", "BA-C.BA"),  # en BYMA es BA.C (BAC = Boeing en dólares cable)
    ("GS", "Goldman Sachs", "Bancos", "CEDEAR", "GS.BA"),
    ("MRK", "Merck", "Salud", "CEDEAR", "MRK.BA"),
    ("LLY", "Eli Lilly", "Salud", "CEDEAR", "LLY.BA"),
    ("ABBV", "AbbVie", "Salud", "CEDEAR", "ABBV.BA"),
    ("BA", "Boeing", "Industria", "CEDEAR", "BA.BA"),
    ("GE", "General Electric", "Industria", "CEDEAR", "GE.BA"),
    ("CAT", "Caterpillar", "Industria", "CEDEAR", "CAT.BA"),
    ("FCX", "Freeport-McMoRan", "Minería", "CEDEAR", "FCX.BA"),
    ("NEM", "Newmont", "Minería", "CEDEAR", "NEM.BA"),
    ("GLD", "ETF Oro (GLD)", "ETF", "CEDEAR", "GLD.BA"),
    ("EWZ", "ETF Brasil (EWZ)", "ETF", "CEDEAR", "EWZ.BA"),
    ("EEM", "ETF Mercados Emergentes (EEM)", "ETF", "CEDEAR", "EEM.BA"),
]
ACTIVOS = {t: {"nombre": n, "sector": s, "tipo": tp, "yahoo": y} for t, n, s, tp, y in _LISTA_ACTIVOS}

# Canales de YouTube que consideramos fuentes confiables para las noticias en Shorts.
# Si cargás un Short de un canal que no está acá, La Cocina te avisa (no lo bloquea).
CANALES_CONFIABLES = (
    "Bloomberg Línea", "Bloomberg", "Reuters", "Ámbito", "El Cronista", "Infobae", "iProfesional",
    "Clarín", "La Nación", "CNBC", "Financial Times", "BBC News Mundo", "TN",
    "Lepo", "lepofinanzas",  # 29/12, pedido de Emiliano: el canal propio de Lepo (los videos de él a cámara)
)

# Índices y commodities de la marquesina: (nombre, símbolo Yahoo, prefijo, decimales)
INDICES_MARQUESINA = [
    ("Merval", "^MERV", "", 0),
    ("S&P 500", "^GSPC", "", 0),
    ("Nasdaq", "^IXIC", "", 0),
    ("Dow Jones", "^DJI", "", 0),
    ("WTI", "CL=F", "US$ ", 2),
    ("Oro", "GC=F", "US$ ", 0),
]

# ADR en Nueva York de las acciones argentinas que tienen (para mostrar su precio en dólares de verdad).
# Los CEDEAR usan su propio ticker en Nueva York (el de Lepo sin «.BA»).
ADR_NUEVA_YORK = {"YPF": "YPF", "GGAL": "GGAL", "BMA": "BMA", "PAMP": "PAM", "CEPU": "CEPU", "TGSU2": "TGS", "EDN": "EDN",
                  "BBAR": "BBAR", "SUPV": "SUPV", "LOMA": "LOMA", "TECO2": "TEO", "CRES": "CRESY", "IRSA": "IRS"}


def simbolo_nueva_york(ticker: str) -> str:
    """Símbolo de Yahoo del papel en Nueva York (ADR o acción subyacente del CEDEAR); vacío si no hay."""
    info = ACTIVOS.get(ticker)
    if not info:
        return ""
    if info["tipo"] == "Acción":
        return ADR_NUEVA_YORK.get(ticker, "")
    return info["yahoo"].removesuffix(".BA")


# Más índices y ETF de referencia, solo para las tarjetas de «Índices del día» en Mercado (no van en la cinta)
INDICES_EXTRA = [
    ("Petróleo Brent", "BZ=F", "US$ ", 2),  # 2/1/2027: es el precio que citan las noticias (Irán, Ormuz)
    ("Bovespa (Brasil)", "^BVSP", "", 0),
    ("Russell 2000", "^RUT", "", 0),
    ("VIX (volatilidad)", "^VIX", "", 2),
    ("EWZ · ETF Brasil", "EWZ", "US$ ", 2),
    ("EEM · ETF emergentes", "EEM", "US$ ", 2),
    ("Bitcoin", "BTC-USD", "US$ ", 0),
]

# Símbolos de respaldo en Yahoo por si el principal viene vacío o atrasado (dic-2026: META.BA dejó de actualizarse;
# el CEDEAR de Meta cotizó como FB.BA hasta el cambio de nombre).
SIMBOLOS_ALTERNATIVOS = {"META.BA": ["FB.BA"], "DIS.BA": ["DISN.BA"]}
# Si un CEDEAR deja de actualizarse en Yahoo, su precio se ESTIMA con la acción en Nueva York × dólar CCL ÷ ratio
# (el ratio sale de la última rueda con precio real de los dos, así que no hay que cargarlo a mano).
SIMBOLOS_ESTIMABLES = {"META.BA": "META", "BA-C.BA": "BAC"}  # 22/12: Yahoo rellena BA-C.BA con $ 260 y volumen 0
# Ratio de respaldo (CEDEARs por acción) si Yahoo no trae NINGÚN precio local para calcularlo. Meta: 24 a 1 (BYMA).
RATIOS_CEDEAR = {"META.BA": 24.0, "BA-C.BA": 4.0}
# Ticker en BYMA (Data912) cuando no coincide con el nuestro: el CEDEAR de Disney cotiza como DISN
TICKERS_BYMA = {"DIS": ["DISN"], "BA-C": ["BA.C"]}
# Símbolo en Nueva York cuando no sale de sacar «.BA» (22/12: BA-C.BA es Bank of America, BAC en Nueva York)
NUEVA_YORK_DE = {"BA-C.BA": "BAC"}
# Precio en vivo de BYMA vía Data912 (API pública y gratuita; ticker local sin «.BA»), para los CEDEARs con problemas.
DATA912_URL = "https://data912.com/live/arg_cedears"
DATA912_ACCIONES_URL = "https://data912.com/live/arg_stocks"  # mismo formato, acciones argentinas en BYMA
SIMBOLOS_TODOS = ([a["yahoo"] for a in ACTIVOS.values()] + [i[1] for i in INDICES_MARQUESINA]
                  + [i[1] for i in INDICES_EXTRA] + [s for alts in SIMBOLOS_ALTERNATIVOS.values() for s in alts]
                  + list(SIMBOLOS_ESTIMABLES.values()))

# Dólares del panel cambiario: (etiqueta, "casa" en DolarApi)
DOLARES_PANEL = [
    ("Dólar Oficial", "oficial"),
    ("Dólar MEP", "bolsa"),
    ("Dólar CCL", "contadoconliqui"),
    ("Dólar Blue", "blue"),
]

# Rangos del gráfico de precios (días hacia atrás)
RANGOS = {"1M": 31, "3M": 92, "6M": 183, "1A": 366}


# Redes de Lepo (dic-2026): el mismo usuario en todas. Se muestran en el pie y en «Quiénes somos».
USUARIO_REDES = "lepofinanzas"
REDES = [
    ("Instagram", f"https://www.instagram.com/{USUARIO_REDES}"),
    ("TikTok", "https://www.tiktok.com/@lepo.finanzas"),  # en TikTok el usuario lleva punto
    ("YouTube", f"https://www.youtube.com/@{USUARIO_REDES}"),
    ("X", f"https://x.com/{USUARIO_REDES}"),
    ("LinkedIn", f"https://www.linkedin.com/company/{USUARIO_REDES}"),
]

# Días sin rueda en BYMA que no siempre figuran como feriado nacional (no laborables, fin de año). Esos días no sale
# ninguna placa automática de redes (dólar ni CEDEARs). Pedido de Emiliano, 23/12: «esos días no debería salir nada».
# 24/12: el 24 y el 31 son «día no laborable» (no feriado) y BYMA abre (Emiliano lo vio en su broker, Data912 tenía
# operaciones) el 24. El 31 de 2026 BYMA NO opera ni liquida (calendario bursátil de BYMA, Ámbito 29/12): va acá.
DIAS_SIN_RUEDA = {"2026-12-25", "2026-12-31", "2027-01-01"}  # 29/12: el 31 BYMA no opera (calendario de BYMA)
# De esos, los que no son feriado sino «día no laborable» (para que el sitio lo diga bien)
# 31/12: fechas clave del mercado que se ven en «Próximos días» (cargadas a mano, con su fuente; las pasadas no se muestran)
EVENTOS_MERCADO = [
    ("2027-01-09", "Pago de bonos soberanos", "Vencen cupón y amortización de Bonares y Globales"),
    ("2027-01-26", "Reunión de la Reserva Federal", "26 y 27 de enero: decide la tasa de EE. UU. (Fed)"),
]

DIAS_NO_LABORABLES = {"2026-12-24", "2026-12-31"}

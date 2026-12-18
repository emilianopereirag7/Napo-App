"""Preparación del texto para la voz: que se lea como lo diría una persona en Argentina.

- Números en palabras («1.450» → «mil cuatrocientos cincuenta», «2,3%» → «dos coma tres por ciento»).
- Fechas «03/12» → «3 de diciembre».
- Tickers por el nombre de la empresa («GGAL» → «Grupo Financiero Galicia»).
- Siglas como se dicen («S&P» → «esanpi», «CCL» → «contado con liquidación»).
"""
from __future__ import annotations

import re

from napo_config import ACTIVOS

_UNIDADES = ["cero", "uno", "dos", "tres", "cuatro", "cinco", "seis", "siete", "ocho", "nueve", "diez",
             "once", "doce", "trece", "catorce", "quince", "dieciséis", "diecisiete", "dieciocho", "diecinueve",
             "veinte", "veintiuno", "veintidós", "veintitrés", "veinticuatro", "veinticinco", "veintiséis",
             "veintisiete", "veintiocho", "veintinueve"]
_DECENAS = {30: "treinta", 40: "cuarenta", 50: "cincuenta", 60: "sesenta", 70: "setenta", 80: "ochenta", 90: "noventa"}
_CENTENAS = {100: "ciento", 200: "doscientos", 300: "trescientos", 400: "cuatrocientos", 500: "quinientos",
             600: "seiscientos", 700: "setecientos", 800: "ochocientos", 900: "novecientos"}
_MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
          "noviembre", "diciembre"]


def _menor_mil(n: int) -> str:
    if n < 30:
        return _UNIDADES[n]
    if n < 100:
        d, u = divmod(n, 10)
        return _DECENAS[d * 10] + (f" y {_UNIDADES[u]}" if u else "")
    if n == 100:
        return "cien"
    c, resto = divmod(n, 100)
    return _CENTENAS[c * 100] + (f" {_menor_mil(resto)}" if resto else "")


def _apocopar(texto: str) -> str:
    """«veintiuno mil» → «veintiún mil», «uno millón» → «un millón»."""
    if texto.endswith("veintiuno"):
        return texto[:-9] + "veintiún"
    if texto.endswith("uno"):
        return texto[:-3] + "un"
    return texto


def numero_en_palabras(n: int) -> str:
    """Entero a palabras en castellano (hasta billones). 1450 → «mil cuatrocientos cincuenta»."""
    if n < 0:
        return "menos " + numero_en_palabras(-n)
    if n < 1000:
        return _menor_mil(n)
    if n < 1_000_000:
        miles, resto = divmod(n, 1000)
        cabeza = "mil" if miles == 1 else _apocopar(_menor_mil(miles)) + " mil"
        return cabeza + (f" {_menor_mil(resto)}" if resto else "")
    millones, resto = divmod(n, 1_000_000)
    cabeza = "un millón" if millones == 1 else _apocopar(numero_en_palabras(millones)) + " millones"
    return cabeza + (f" {numero_en_palabras(resto)}" if resto else "")


def _decimal_en_palabras(entero: str, decimales: str) -> str:
    texto = numero_en_palabras(int(entero.replace(".", "")))
    if decimales:
        decimales = decimales.rstrip("0")
        if decimales:
            # «0,05» → «cero coma cero cinco»; «1,25» → «uno coma veinticinco»
            ceros = len(decimales) - len(decimales.lstrip("0"))
            resto = decimales.lstrip("0")
            texto += " coma " + " ".join(["cero"] * ceros + ([numero_en_palabras(int(resto))] if resto else []))
    return texto


_MONTO_USD = re.compile(r"(?:US\$|u\$s|USD)\s?(\d{1,3}(?:\.\d{3})*(?:,\d+)?)(?:\s*(M\b|millones))?")
_MONTO_ARS = re.compile(r"\$\s?(\d{1,3}(?:\.\d{3})*(?:,\d+)?)(?:\s*(M\b|millones))?")
_NUMERO = re.compile(r"(?<![\w.,])(\d{1,3}(?:\.\d{3})+|\d+)(?:,(\d+))?(?![\w])")
_FECHA = re.compile(r"\b(\d{1,2})/(\d{1,2})(?:/(\d{4}))?\b")

# Siglas y términos: cómo se dicen. El orden importa (lo más largo primero).
_PRONUNCIACION = [
    (r"S&P\s*500", "esanpi quinientos"), (r"S&P", "esanpi"), (r"\bNASDAQ\b|\bNasdaq\b", "násdac"),
    (r"\bCEDEARs\b", "cedears"), (r"\bCEDEAR\b", "cedear"), (r"\bCCL\b", "contado con liquidación"),
    (r"\bMEP\b", "mep"), (r"\bETFs?\b", "e te efe"), (r"\bBCRA\b", "Banco Central"), (r"\bCNV\b", "ce ene ve"),
    (r"\bBYMA\b|\bByMA\b", "baima"), (r"\bYPF\b", "i pe efe"), (r"\bEEUU\b|\bEE\.\s?UU\.?", "Estados Unidos"),
    (r"\bPBI\b", "pe be i"), (r"\bIPC\b", "i pe ce"), (r"\b([Ll]a)\s+(?:Fed|FED)\b", r"\1 Reserva Federal"), (r"\bFed\b|\bFED\b", "la Reserva Federal"),
    (r"US\$", "dólares"), (r"\bpb\b", "puntos básicos"),
    (r"\bq/q\b", "trimestral"), (r"\bi\.a\.", "interanual"), (r"\bvs\.?\b", "contra"),
]

# Nombres que la voz leía «en español» o en inglés raro (pedido de Emiliano, 14/12): se escriben como se dicen acá.
# Solo cambia el audio. Para sumar uno: (patrón, cómo suena). Lo más largo primero.
_NOMBRES_PROPIOS = [
    # 18/12: nombres que aparecieron en las búsquedas reales de noticias
    (r"\bJ\.\s?P\.\s?Morgan\b|\bJP\s?Morgan\b", "Yei Pi Morgan"), (r"\bFedWatch\b", "Féd Uách"),
    (r"\bG-?\s?20\b", "Ge veinte"), (r"\bG-?\s?7\b", "Ge siete"),
    (r"\bSoftBank\b", "Soft Bank"), (r"\bNYSE\b", "Bolsa de Nueva York"),
    (r"\bSEC\b", "Comisión de Valores de Estados Unidos"),
    (r"\bMeta Platforms\b", "Meta"), (r"\bAlphabet\b", "Google"), (r"\bNu Holdings\b", "Nubank"),
    (r"\bJavier Milei\b", "Javier Miléi"), (r"\bMilei\b", "Miléi"),
    (r"\bDonald Trump\b", "Dónald Tramp"), (r"\bTrump\b", "Tramp"),
    (r"\bScott (?:Bess?ent|Besant)\b", "Scot Bésent"), (r"\bBess?ent\b|\bBesant\b", "Bésent"),
    (r"\bJerome Powell\b", "Yérom Páuel"), (r"\bPowell\b", "Páuel"),
    (r"\bElon Musk\b", "Ílon Mask"), (r"\bMusk\b", "Mask"),
    (r"\bMiami\b", "Maiámi"), (r"\bWall Street\b", "Uol Strit"), (r"\bDow Jones\b", "Dau Yóns"),
    (r"\bNvidia\b|\bNVIDIA\b", "Envidia"), (r"\bGoogle\b", "Gúgol"), (r"\bMicrosoft\b", "Máicrosoft"),
    (r"\bApple\b", "Ápel"), (r"\bWalmart\b", "Uólmart"), (r"\bBroadcom\b", "Bródcom"), (r"\bDisney\b", "Dísni"),
    (r"\bJPMorgan(?: Chase)?\b", "Yei Pi Morgan"), (r"\bGoldman Sachs\b", "Góldman Saks"),
    (r"\bMorgan Stanley\b", "Morgan Stánli"), (r"\bBloomberg\b", "Blúmberg"), (r"\bReuters\b", "Róiters"),
    (r"\bBitcoin\b", "Bítcoin"),
]
# «Pampa Energía S.A.», «Apple Inc.»: en el audio va solo el nombre de la empresa
_SOCIEDAD = re.compile(r",?\s+(?:S\.\s?A\.(?:\s?U\.)?|SAU?\b|Inc\b\.?|Corp\b\.?|Corporation\b|Ltd\b\.?)")

# Tickers que también son palabras o siglas comunes: no se reemplazan por el nombre
_TICKERS_AMBIGUOS = {"V", "MA", "BA", "GE", "PG", "NU", "YPF"}


def nombre_hablado(nombre: str) -> str:
    """Nombre sin el ticker entre paréntesis: «ETF S&P 500 (SPY)» → «ETF S&P 500»."""
    return re.sub(r"\s*\([^)]*\)", "", str(nombre or "")).strip()


def _ticker_por_nombre(m: re.Match) -> str:
    ticker = m.group(0)
    if ticker in ACTIVOS and ticker not in _TICKERS_AMBIGUOS:
        return nombre_hablado(ACTIVOS[ticker]["nombre"])
    return ticker


def preparar_para_voz(texto: str, nombres_de_tickers: bool = True) -> str:
    """Devuelve el texto listo para la voz (no toca el texto que se ve en pantalla)."""
    t = str(texto or "")
    t = re.sub(r"https?://\S+", "", t)
    t = re.sub(r"[*_`#>]+", "", t)
    t = re.sub(r"[\U0001F000-\U0001FAFF☀-➿️]", "", t)
    t = re.sub(r"\$(?=[A-Za-z])", "", t)  # $PAMP → PAMP
    t = _SOCIEDAD.sub("", t)
    t = t.replace(" ", " ")
    t = _MONTO_USD.sub(lambda m: m.group(1) + (" millones de dólares" if m.group(2) else " dólares"), t)
    t = _MONTO_ARS.sub(lambda m: m.group(1) + (" millones de pesos" if m.group(2) else " pesos"), t)
    t = re.sub(r"\b([1-4])T(\d{2})\b", lambda m: f"{['primer', 'segundo', 'tercer', 'cuarto'][int(m.group(1)) - 1]} trimestre de 20{m.group(2)}", t)
    t = _FECHA.sub(lambda m: (f"{int(m.group(1))} de {_MESES[int(m.group(2)) - 1]}" + (f" de {m.group(3)}" if m.group(3) else ""))
                   if 1 <= int(m.group(2)) <= 12 else m.group(0), t)
    if nombres_de_tickers:
        t = re.sub(r"\b[A-Z][A-Z0-9]{1,5}\b", _ticker_por_nombre, t)
    for patron, dicho in _NOMBRES_PROPIOS + _PRONUNCIACION:
        t = re.sub(patron, dicho, t)
    # signos delante de un número: «(+2,4%)» → «más dos coma cuatro»; «(-1,5%)» o «−1,5%» → «menos…» (18/12: la voz no
    # los decía). Solo al empezar o después de espacio/paréntesis: «10-20» o «2026-12-18» no se tocan.
    t = re.sub(r"(?:(?<=^)|(?<=[\s(\[]))\+(?=\d)", "más ", t)
    t = re.sub(r"(?:(?<=^)|(?<=[\s(\[]))[-−–](?=\d)", "menos ", t)
    t = re.sub(r"(?<=\d)\s*%", " por ciento", t)
    t = re.sub(r"(?<=\d)\s*x\b", " veces", t)
    t = re.sub(r"(?<=\d)\s*M\b", " millones", t)
    t = _NUMERO.sub(lambda m: _decimal_en_palabras(m.group(1), m.group(2) or ""), t)
    t = t.replace("&", " y ").replace("~", "aproximadamente ").replace("«", "").replace("»", "")
    t = re.sub(r"\s+([.,;:])", r"\1", t)
    # «sesenta y uno millones de dólares» → «sesenta y un millones»; «veintiuno mil» → «veintiún mil»
    t = re.sub(r"\bveintiuno (?=(?:mil|millones|millón)\b)", "veintiún ", t)
    t = re.sub(r"\buno (?=(?:mil|millones|millón)\b)", "un ", t)
    return re.sub(r"\s+", " ", t).strip()

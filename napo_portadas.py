"""Imagen de portada para cada noticia (23/12, pedido de Emiliano: «que funcione como un portal de noticias, con
imágenes, aunque sea creadas por vos»). Sin fotos de agencias ni caras: una ilustración propia de Lepo según el tema
de la noticia (dólar, bolsa, bonos, inflación, tasas, empresas, Wall Street, Congreso, energía, tecnología), con su
color, un ícono de línea grande, un gráfico de fondo que sale del id (siempre el mismo para la misma noticia) y, si la
noticia es de una empresa, su ticker. 1200×675 (16:9, el tamaño que usan Google y las vistas previas de los links).
"""
from __future__ import annotations

import glob
import hashlib
import io
import os
import random
import re
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ANCHO, ALTO = 1200, 675
_AQUI = os.path.dirname(os.path.abspath(__file__))

# tema: (etiqueta, ícono de Material Symbols, color de arriba, color de abajo, palabras)
TEMAS = [
    ("dolar", "Dólar", "payments", (16, 122, 87), (6, 58, 52),
     ["dólar", "dolar", "mep", "contado con liqui*", "ccl", "blue", "cambiario", "cepo", "divisas", "tipo de cambio",
      "brecha"]),
    ("bonos", "Bonos y riesgo país", "account_balance", (64, 88, 242), (24, 32, 110),
     ["riesgo país", "riesgo pais", "bono", "bonos", "deuda", "fmi", "al30", "gd30", "bonar", "global", "default"]),
    ("inflacion", "Inflación y precios", "shopping_cart", (226, 112, 48), (120, 44, 22),
     ["inflación", "inflacion", "precios", "ipc", "indec", "canasta", "aumento", "tarifas", "salario", "sueldo"]),
    ("tasas", "Tasas y BCRA", "percent", (124, 92, 230), (52, 30, 120),
     ["tasa", "tasas", "bcra", "banco central", "plazo fijo", "reservas", "lecap", "caución", "fed", "reserva federal",
      "rem"]),
    ("congreso", "Política y economía", "gavel", (70, 84, 120), (22, 28, 52),
     ["senado", "diputados", "congreso", "ley", "decreto", "gobierno", "milei", "caputo", "presupuesto", "impuesto"]),
    ("energia", "Energía", "bolt", (214, 150, 20), (110, 64, 8),
     ["petróleo", "petroleo", "vaca muerta", "energía", "energia", "gas", "ypf", "combustible*", "nafta", "wti", "opep",
      "brent", "crudo"]),
    ("tecno", "Tecnología", "memory", (20, 150, 190), (8, 60, 92),
     ["chip", "chips", "inteligencia artificial", " ia ", "nvidia", "semiconductor", "tecnológ", "apple", "microsoft",
      "google", "meta", "amd", "tesla", "tecnológica*"]),
    ("wall", "Wall Street", "public", (40, 70, 160), (10, 20, 60),
     ["wall street", "s&p", "nasdaq", "dow jones", "nueva york", "estados unidos", "ee. uu.", "eeuu", "trump", "china",
      "pbi de ee. uu."]),
    ("bolsa", "Bolsa argentina", "candlestick_chart", (30, 110, 200), (10, 40, 90),
     ["merval", "acciones", "bolsa", "byma", "cedear", "adr", "galicia", "pampa", "banco"]),
]
_POR_DEFECTO = ("mercado", "Mercados", "monitoring", (64, 88, 242), (11, 16, 48), [])


def tema_de(evento: dict) -> tuple:
    """El tema que más coincide con el titular (pesa doble) y el resumen. Sin coincidencias: «Mercados»."""
    titulo = f" {str(evento.get('title') or evento.get('titular') or '').lower()} "
    resumen = f" {str(evento.get('summary') or evento.get('resumen') or '').lower()} "

    def veces(texto, w):  # palabra entera («dólar» no cuenta en «dólares»); con «*» al final, la raíz
        raiz = w.strip().endswith("*")
        patron = r"(?<!\w)" + re.escape(w.strip().rstrip("*")) + ("" if raiz else r"(?!\w)")
        return len(re.findall(patron, texto))
    mejor, puntos = _POR_DEFECTO, 0
    for tema in TEMAS:
        p = sum(2 * veces(titulo, w) + veces(resumen, w) for w in tema[5])
        if tema[0] == "congreso":  # lo político es el tema de fondo de casi todo: pesa menos que uno específico
            p *= 0.6
        if p > puntos:
            mejor, puntos = tema, p
    return mejor


def _ticker_de(evento: dict) -> str:
    for clave in ("assets", "activos", "tickers"):
        v = evento.get(clave)
        if isinstance(v, (list, tuple)) and v:
            t = v[0].get("ticker") if isinstance(v[0], dict) else v[0]
            if t and re.fullmatch(r"[A-Z0-9.]{2,6}", str(t)) and str(t) not in ("ARG", "GLOBAL", "EEUU"):
                return str(t)
    return ""


_DATO = re.compile(
    r"(?P<pre>US\$|u\$s|\$)?\s?(?P<num>\d{1,3}(?:\.\d{3})+|\d+(?:,\d+)?)\s?(?P<suf>%|puntos(?: básicos)?|pb|mil millones|millones|"
    r"dólares|pesos)?", re.I)


def titulo_corto(evento: dict, maximo: int = 64) -> str:
    """El titular para la imagen: el «título en Inicio» si lo hay; si no, el titular hasta los dos puntos o la primera
    coma, cortado en palabra entera (nunca se reescribe: son las mismas palabras de la noticia)."""
    t = str(evento.get("home_title") or evento.get("title") or evento.get("titular") or "").strip()
    for corte in (":", " — ", ";"):
        if corte in t and 18 <= t.index(corte) <= maximo:
            return t[:t.index(corte)].strip()
    if len(t) <= maximo:
        return t
    if ", " in t[:maximo] and t.index(", ") >= 24:  # coma de frase, no la de un número («4,3%»)
        return t[:t.index(", ")].strip()
    return t[:maximo].rsplit(" ", 1)[0].rstrip(",.;") + "…"


def dato_principal(titulo: str) -> str:
    """La cifra que resume la noticia, tal cual está en el titular («785 pb», «US$ 90», «4,3%»). Sin cifra con unidad, "".
    Nunca se calcula ni se redondea: es el mismo número del titular."""
    for m in _DATO.finditer(titulo or ""):
        pre, num, suf = (m.group("pre") or ""), m.group("num"), (m.group("suf") or "").lower()
        if not (pre or suf):
            continue  # un número suelto (fecha, «127 áreas») no alcanza
        if re.fullmatch(r"(19|20)\d\d", num) and not suf:
            continue
        if suf.startswith("puntos") or suf == "pb":
            return f"{num} pb"
        if suf == "%":
            return f"{num}%"
        if suf == "dólares" or pre.lower() in ("us$", "u$s"):
            extra = " M" if "millones" in (titulo[m.end():m.end() + 14].lower()) else ""
            return f"US$ {num}{extra}"
        if suf in ("millones", "mil millones"):
            moneda = "US$ " if "dólar" in titulo[m.end():m.end() + 14].lower() else ("$ " if pre == "$" else "")
            return f"{moneda}{num} {'M' if suf == 'millones' else 'mil M'}"
        if pre == "$" or suf == "pesos":
            return f"$ {num}"
    return ""


@lru_cache(maxsize=4)
def _fuente_iconos(tam: int):
    try:
        import streamlit
        ruta = glob.glob(os.path.join(os.path.dirname(streamlit.__file__), "static", "static", "media",
                                      "MaterialSymbols-Rounded*.woff2"))
        return ImageFont.truetype(ruta[0], tam) if ruta else None
    except Exception:
        return None


def _cortar_lineas(d, texto: str, fuente, ancho: int) -> list[str]:
    lineas, actual = [], ""
    texto = re.sub(r"\bEE\. UU\.", "EE.\u00a0UU.", texto)  # que no se parta en dos renglones
    for palabra in [p for p in texto.split(" ") if p]:
        prueba = (actual + " " + palabra).strip()
        if d.textlength(prueba, font=fuente) <= ancho:
            actual = prueba
        else:
            if actual:
                lineas.append(actual)
            actual = palabra
    if actual:
        lineas.append(actual)
    return lineas


def _fuente(nombre: str, tam: int):
    try:
        return ImageFont.truetype(os.path.join(_AQUI, nombre), tam)
    except Exception:
        return ImageFont.load_default()


def _grafico_linea(d, semilla: int, color, ancho=ANCHO, alto=ALTO):  # (versión 1, quedó de respaldo)
    """Una línea tipo cotización que sale del id (cada noticia tiene la suya) y su área suave debajo."""
    rnd = random.Random(semilla)
    puntos, y = [], alto * 0.62
    for i in range(0, 41):
        y = min(alto * 0.85, max(alto * 0.35, y + rnd.uniform(-28, 26)))
        puntos.append((int(ancho * i / 40), int(y)))
    d.polygon(puntos + [(ancho, alto), (0, alto)], fill=(*color, 36))
    d.line(puntos, fill=(255, 255, 255, 150), width=5, joint="curve")


@lru_cache(maxsize=256)
def _portada(clave: str, etiqueta: str, icono: str, arriba: tuple, abajo: tuple, ticker: str, ancho: int,
             dato: str = "", titulo: str = "") -> bytes:
    semilla = int(hashlib.md5(clave.encode()).hexdigest()[:8], 16)
    img = Image.new("RGB", (ANCHO, ALTO), abajo)
    d = ImageDraw.Draw(img)
    for y in range(ALTO):
        t = y / ALTO
        d.line([(0, y), (ANCHO, y)], fill=tuple(int(arriba[i] * (1 - t) + abajo[i] * t) for i in range(3)))
    fondo = Image.new("RGBA", (ANCHO, ALTO), (0, 0, 0, 0))
    df = ImageDraw.Draw(fondo)
    rnd = random.Random(semilla + 7)
    x, y, r = rnd.randint(780, 1050), rnd.randint(-120, 120), rnd.randint(380, 520)
    df.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, 34))
    fondo = fondo.filter(ImageFilter.GaussianBlur(90))
    df = ImageDraw.Draw(fondo)
    for gx in range(0, ANCHO, 60):  # grilla fina, estilo pantalla de broker
        df.line([(gx, 0), (gx, ALTO)], fill=(255, 255, 255, 12), width=1)
    for gy in range(0, ALTO, 60):
        df.line([(0, gy), (ANCHO, gy)], fill=(255, 255, 255, 12), width=1)
    # gráfico de velas sutil a la derecha (sale del id: cada noticia tiene el suyo)
    rv = random.Random(semilla)
    base = ALTO * 0.55
    for i in range(14):
        cx = 760 + i * 30
        cuerpo = rv.uniform(18, 60)
        base += rv.uniform(-26, 22)
        base = min(ALTO * 0.78, max(ALTO * 0.3, base))
        sube = rv.random() > 0.42
        col = (255, 255, 255, 46 if sube else 26)
        df.line([(cx, base - cuerpo - 18), (cx, base + 18)], fill=col, width=3)
        df.rounded_rectangle((cx - 11, base - cuerpo, cx + 11, base), radius=4, fill=col)
    img = Image.alpha_composite(img.convert("RGBA"), fondo)
    frente = Image.new("RGBA", (ANCHO, ALTO), (0, 0, 0, 0))
    d = ImageDraw.Draw(frente)
    m = 72
    # chip arriba: ícono + tema
    f_et = _fuente("Inter-Bold.otf", 28)
    f_ic_chico = _fuente_iconos(40)
    texto = etiqueta.upper()
    w = d.textlength(texto, font=f_et) + (54 if f_ic_chico else 0)
    d.rounded_rectangle((m, m, m + w + 44, m + 56), radius=28, fill=(255, 255, 255, 240))
    xt = m + 22
    if f_ic_chico:
        d.text((xt + 18, m + 28), icono, font=f_ic_chico, fill=abajo, anchor="mm")
        xt += 50
    d.text((xt, m + 13), texto, font=f_et, fill=abajo)
    # titular corto en grande y, abajo, el dato del titular en una pastilla (o el ticker)
    lineas, tam = [], 74
    while tam >= 52:
        f_tit = _fuente("InterDisplay-ExtraBold.otf", tam)
        lineas = _cortar_lineas(d, titulo, f_tit, 660 if tam > 60 else 700)
        if len(lineas) <= 3:
            break
        tam -= 6
    lineas = lineas[:3]
    alto_txt = len(lineas) * int(tam * 1.12)
    # si el titular corto ya muestra la cifra, no se repite en la pastilla (queda el ticker, si hay)
    numero = re.search(r"\d[\d.,]*", dato or "")
    if numero and numero.group(0) in titulo:
        dato = ""
    hay_pastilla = bool(dato or ticker)
    bloque = alto_txt + (106 if hay_pastilla else 0)
    y = max(150, min(int((ALTO - bloque) / 2) + 10, ALTO - 175 - bloque))  # entre el chip de arriba y la marca
    for linea in lineas:
        d.text((m, y), linea, font=f_tit, fill=(255, 255, 255, 252))
        y += int(tam * 1.12)
    if hay_pastilla:
        txt = dato or ticker
        f_p = _fuente("InterDisplay-ExtraBold.otf", 58)
        wp = d.textlength(txt, font=f_p)
        y += 22
        d.rounded_rectangle((m, y, m + wp + 52, y + 84), radius=22, fill=(255, 255, 255, 245))
        d.text((m + 26, y + 9), txt, font=f_p, fill=abajo)
        if dato and ticker:
            d.text((m + wp + 74, y + 22), ticker, font=_fuente("Inter-Bold.otf", 36), fill=(255, 255, 255, 220))
    # ícono grande a la derecha, sobre las velas
    f_ic = _fuente_iconos(230)
    if f_ic is not None:
        d.text((1000, 330), icono, font=f_ic, fill=(255, 255, 255, 60), anchor="mm")
    img = Image.alpha_composite(img, frente)
    d = ImageDraw.Draw(img)
    try:
        logo = Image.open(os.path.join(_AQUI, "favicon.png")).convert("RGBA").resize((50, 50))
        img.alpha_composite(logo, (m, ALTO - m - 50))
    except Exception:
        pass
    d.text((m + 64, ALTO - m - 46), "LEPO", font=_fuente("InterDisplay-ExtraBold.otf", 36), fill="white")
    salida = io.BytesIO()
    final = img.convert("RGB")
    if ancho != ANCHO:
        final = final.resize((ancho, int(ALTO * ancho / ANCHO)), Image.LANCZOS)
    final.save(salida, format="JPEG", quality=84, optimize=True, progressive=True)
    return salida.getvalue()


def imagen_portada(evento: dict, ancho: int = ANCHO) -> bytes:
    """JPEG de la portada de una noticia. Siempre la misma para la misma noticia (se guarda en memoria)."""
    _, etiqueta, icono, arriba, abajo, _ = tema_de(evento)
    clave = str(evento.get("id") or evento.get("title") or evento.get("titular") or "")
    titulo = str(evento.get("title") or evento.get("titular") or "")
    return _portada(clave, etiqueta, icono, arriba, abajo, _ticker_de(evento), ancho, dato_principal(titulo),
                    titulo_corto(evento))


def portada_data_uri(evento: dict, ancho: int = 640) -> str:
    """Para usar en <img src=…> adentro del sitio (sin depender de otro servidor)."""
    import base64
    return "data:image/jpeg;base64," + base64.b64encode(imagen_portada(evento, ancho)).decode()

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


@lru_cache(maxsize=4)
def _fuente_iconos(tam: int):
    try:
        import streamlit
        ruta = glob.glob(os.path.join(os.path.dirname(streamlit.__file__), "static", "static", "media",
                                      "MaterialSymbols-Rounded*.woff2"))
        return ImageFont.truetype(ruta[0], tam) if ruta else None
    except Exception:
        return None


def _fuente(nombre: str, tam: int):
    try:
        return ImageFont.truetype(os.path.join(_AQUI, nombre), tam)
    except Exception:
        return ImageFont.load_default()


def _grafico(d, semilla: int, color, ancho=ANCHO, alto=ALTO):
    """Una línea tipo cotización que sale del id (cada noticia tiene la suya) y su área suave debajo."""
    rnd = random.Random(semilla)
    puntos, y = [], alto * 0.62
    for i in range(0, 41):
        y = min(alto * 0.85, max(alto * 0.35, y + rnd.uniform(-28, 26)))
        puntos.append((int(ancho * i / 40), int(y)))
    d.polygon(puntos + [(ancho, alto), (0, alto)], fill=(*color, 36))
    d.line(puntos, fill=(255, 255, 255, 150), width=5, joint="curve")


@lru_cache(maxsize=256)
def _portada(clave: str, etiqueta: str, icono: str, arriba: tuple, abajo: tuple, ticker: str, ancho: int) -> bytes:
    semilla = int(hashlib.md5(clave.encode()).hexdigest()[:8], 16)
    img = Image.new("RGB", (ANCHO, ALTO), abajo)
    d = ImageDraw.Draw(img)
    for y in range(ALTO):  # degradé en diagonal suave
        t = y / ALTO
        d.line([(0, y), (ANCHO, y)], fill=tuple(int(arriba[i] * (1 - t) + abajo[i] * t) for i in range(3)))
    capa = Image.new("RGBA", (ANCHO, ALTO), (0, 0, 0, 0))
    dc = ImageDraw.Draw(capa)
    rnd = random.Random(semilla + 7)
    for _ in range(2):  # manchas de luz, como el fondo del sitio
        x, y, r = rnd.randint(500, 1200), rnd.randint(-200, 300), rnd.randint(260, 420)
        dc.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, 38))
    capa = capa.filter(ImageFilter.GaussianBlur(70))
    dg = ImageDraw.Draw(capa)
    for x in range(0, ANCHO, 80):  # grilla fina, estilo pantalla de broker
        dg.line([(x, 0), (x, ALTO)], fill=(255, 255, 255, 14), width=1)
    for y in range(0, ALTO, 80):
        dg.line([(0, y), (ANCHO, y)], fill=(255, 255, 255, 14), width=1)
    _grafico(dg, semilla, (255, 255, 255))
    img = Image.alpha_composite(img.convert("RGBA"), capa)
    frente = Image.new("RGBA", (ANCHO, ALTO), (0, 0, 0, 0))  # lo transparente va en su capa (si no, queda opaco)
    d = ImageDraw.Draw(frente)
    # ícono grande en un círculo de vidrio, a la derecha
    cx, cy, r = 905, 250, 150
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(255, 255, 255, 40), outline=(255, 255, 255, 90), width=3)
    f_ic = _fuente_iconos(190)
    if f_ic is not None:
        d.text((cx, cy), icono, font=f_ic, fill=(255, 255, 255, 235), anchor="mm")
    # etiqueta del tema y ticker, arriba a la izquierda
    f_et = _fuente("Inter-Bold.otf", 30)
    texto = etiqueta.upper()
    w = d.textlength(texto, font=f_et)
    d.rounded_rectangle((60, 60, 60 + w + 48, 112), radius=26, fill=(255, 255, 255, 235))
    d.text((84, 70), texto, font=f_et, fill=abajo)
    if ticker:
        d.text((60, 140), ticker, font=_fuente("InterDisplay-ExtraBold.otf", 120), fill=(255, 255, 255, 245))
    img = Image.alpha_composite(img, frente)
    d = ImageDraw.Draw(img)
    # marca, abajo a la izquierda
    try:
        logo = Image.open(os.path.join(_AQUI, "favicon.png")).convert("RGBA").resize((54, 54))
        img.alpha_composite(logo, (60, ALTO - 96))
    except Exception:
        pass
    d.text((128, ALTO - 88), "LEPO", font=_fuente("InterDisplay-ExtraBold.otf", 38), fill="white")
    salida = io.BytesIO()
    final = img.convert("RGB")
    if ancho != ANCHO:
        final = final.resize((ancho, int(ALTO * ancho / ANCHO)), Image.LANCZOS)
    final.save(salida, format="JPEG", quality=82, optimize=True, progressive=True)
    return salida.getvalue()


def imagen_portada(evento: dict, ancho: int = ANCHO) -> bytes:
    """JPEG de la portada de una noticia. Siempre la misma para la misma noticia (se guarda en memoria)."""
    _, etiqueta, icono, arriba, abajo, _ = tema_de(evento)
    clave = str(evento.get("id") or evento.get("title") or evento.get("titular") or "")
    return _portada(clave, etiqueta, icono, arriba, abajo, _ticker_de(evento), ancho)


def portada_data_uri(evento: dict, ancho: int = 640) -> str:
    """Para usar en <img src=…> adentro del sitio (sin depender de otro servidor)."""
    import base64
    return "data:image/jpeg;base64," + base64.b64encode(imagen_portada(evento, ancho)).decode()

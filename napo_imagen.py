"""Imagen vertical (1080×1920) del resumen, para historias de Instagram y estados de WhatsApp.

Se arma con Pillow (viene con Streamlit) y la tipografía Inter (licencia OFL, archivos .otf en la raíz).
Solo usa el texto que ya está en pantalla: no agrega datos ni opiniones.
"""
from __future__ import annotations

import io
import os
import re
from datetime import datetime

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ANCHO, ALTO = 1080, 1920
_AQUI = os.path.dirname(os.path.abspath(__file__))
AZUL, AZUL_OSC, NOCHE, NIEBLA, DURAZNO = (64, 88, 242), (30, 47, 184), (11, 16, 48), (238, 241, 255), (246, 185, 154)
_MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
_DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]


def _fuente(archivo: str, tam: int):
    try:
        return ImageFont.truetype(os.path.join(_AQUI, archivo), tam)
    except Exception:
        try:
            return ImageFont.load_default(tam)
        except Exception:
            return ImageFont.load_default()


def limpiar(texto: str) -> str:
    """Saca emojis y símbolos que la tipografía no dibuja (quedarían como cuadraditos)."""
    texto = str(texto).replace(" ", " ")
    texto = re.sub(r"[\U0001F000-\U0001FAFF☀-➿️‍]", "", texto)
    texto = re.sub(r"\s+", " ", texto).strip()
    return re.sub(r"\$ (?=\d)", "$\u00a0", texto)  # «$ 1.510» no se corta entre el signo y el número


def _cortar(draw, texto: str, fuente, ancho: int) -> list[str]:
    lineas, actual = [], ""
    for palabra in [p for p in texto.split(" ") if p]:
        prueba = f"{actual} {palabra}".strip()
        if draw.textlength(prueba, font=fuente) <= ancho or not actual:
            actual = prueba
        else:
            lineas.append(actual)
            actual = palabra
    if actual:
        lineas.append(actual)
    return lineas


def fecha_larga(cuando: datetime) -> str:
    return f"{_DIAS[cuando.weekday()].capitalize()} {cuando.day} de {_MESES[cuando.month - 1]}"


def _lienzo(titulo: str, cuando: datetime):
    """Fondo, marca, fecha y título (lo común a todas las imágenes). Devuelve (img, draw, margen, y)."""
    img = Image.new("RGB", (ANCHO, ALTO), AZUL_OSC)
    # degradé vertical azul Lepo → azul oscuro
    fondo = ImageDraw.Draw(img)
    for y in range(ALTO):
        t = y / ALTO
        fondo.line([(0, y), (ANCHO, y)], fill=tuple(int(AZUL[i] * (1 - t) + NOCHE[i] * t) for i in range(3)))
    # dos manchas suaves, como en el sitio
    capa = Image.new("RGBA", (ANCHO, ALTO), (0, 0, 0, 0))
    dc = ImageDraw.Draw(capa)
    dc.ellipse((560, -220, 1340, 560), fill=(*DURAZNO, 90))
    dc.ellipse((-320, 1300, 460, 2080), fill=(120, 150, 255, 70))
    img = Image.alpha_composite(img.convert("RGBA"), capa.filter(ImageFilter.GaussianBlur(90)))
    d = ImageDraw.Draw(img)
    m = 84
    # marca
    try:
        logo = Image.open(os.path.join(_AQUI, "favicon.png")).convert("RGBA").resize((96, 96))
        img.alpha_composite(logo, (m, 118))
        x_marca = m + 116
    except Exception:
        x_marca = m
    d.text((x_marca, 124), "LEPO", font=_fuente("InterDisplay-ExtraBold.otf", 52), fill="white")
    d.text((x_marca, 184), "El mercado, para escuchar", font=_fuente("Inter-Regular.otf", 30), fill=(220, 226, 255))
    # fecha y título
    y = 300
    d.text((m, y), fecha_larga(cuando).upper(), font=_fuente("Inter-Bold.otf", 32), fill=DURAZNO)
    y += 60
    f_tit = _fuente("InterDisplay-ExtraBold.otf", 84)
    for linea in _cortar(d, limpiar(titulo), f_tit, ANCHO - 2 * m):
        d.text((m, y), linea, font=f_tit, fill="white")
        y += 98
    y += 34
    return img, d, m, y


def _pie(d, sitio: str = "lepofinanzas.com.ar"):
    d.rounded_rectangle((84, ALTO - 260, ANCHO - 84, ALTO - 140), radius=60, fill=NIEBLA)
    f_pie = _fuente("Inter-Bold.otf", 40)
    pie = f"Escuchalo en {sitio}"
    d.text(((ANCHO - d.textlength(pie, font=f_pie)) / 2, ALTO - 222), pie, font=f_pie, fill=AZUL_OSC)
    f_chico = _fuente("Inter-Regular.otf", 26)
    aviso = "Información con fuente. No es una recomendación de inversión."
    d.text(((ANCHO - d.textlength(aviso, font=f_chico)) / 2, ALTO - 100), aviso, font=f_chico, fill=(205, 212, 250))


def imagen_resumen(titulo: str, frases: list, cuando: datetime, sitio: str = "lepofinanzas.com.ar") -> bytes:
    """PNG con el título, cada dato en una tarjeta y, abajo, dónde escucharlo. Si no entra todo, corta en la última tarjeta que entra."""
    img, d, m, y = _lienzo(titulo, cuando)
    # tarjetas
    f_eti, f_txt = _fuente("Inter-Bold.otf", 30), _fuente("Inter-Regular.otf", 36)
    limite = ALTO - 290
    for etiqueta, texto in frases:
        lineas = _cortar(d, limpiar(texto), f_txt, ANCHO - 2 * m - 76)
        etiqueta = limpiar(etiqueta)
        alto = 40 + (48 if etiqueta else 0) + 50 * len(lineas) + 28
        if y + alto > limite:
            break
        d.rounded_rectangle((m, y, ANCHO - m, y + alto), radius=34, fill=(255, 255, 255, 235))
        yy = y + 40
        if etiqueta:
            d.text((m + 38, yy), etiqueta.upper(), font=f_eti, fill=AZUL)
            yy += 48
        for linea in lineas:
            d.text((m + 38, yy), linea, font=f_txt, fill=NOCHE)
            yy += 50
        y += alto + 24
    _pie(d, sitio)
    salida = io.BytesIO()
    img.convert("RGB").save(salida, format="PNG", optimize=True)
    return salida.getvalue()


def imagen_lista(titulo: str, filas: list, cuando: datetime, aclaracion: str = "") -> bytes:
    """Imagen vertical con el rendimiento de cada activo de una lista: [(ticker, variación %)], de mayor a menor."""
    img, d, m, y = _lienzo(titulo, cuando)
    if aclaracion:
        d.text((m, y - 18), limpiar(aclaracion), font=_fuente("Inter-Regular.otf", 30), fill=(220, 226, 255))
        y += 40
    filas = filas[:10]
    tope = max([abs(v) for _, v in filas] + [1e-9])
    alto_fila = min(104, (ALTO - 300 - y) // max(len(filas), 1))
    f_t, f_v = _fuente("InterDisplay-ExtraBold.otf", 40), _fuente("Inter-Bold.otf", 40)
    for ticker, v in filas:
        d.rounded_rectangle((m, y, ANCHO - m, y + alto_fila - 16), radius=28, fill=(255, 255, 255))
        cy = y + (alto_fila - 16) // 2
        d.text((m + 32, cy), limpiar(ticker), font=f_t, fill=NOCHE, anchor="lm")
        largo = int((ANCHO - 2 * m - 470) * abs(v) / tope)
        color = (22, 163, 74) if v >= 0 else (220, 38, 38)
        d.rounded_rectangle((m + 230, cy - 12, m + 230 + max(largo, 8), cy + 12), radius=12, fill=color)
        txt = f"{'+' if v >= 0 else '−'}{abs(v):.1f}%".replace(".", ",")
        d.text((ANCHO - m - 32, cy), txt, font=f_v, fill=color, anchor="rm")
        y += alto_fila
    _pie(d)
    salida = io.BytesIO()
    img.convert("RGB").save(salida, format="PNG", optimize=True)
    return salida.getvalue()


def _png_cacheado(titulo: str, frases: tuple, dia: str) -> bytes:
    import streamlit as st

    @st.cache_data(ttl=1800, max_entries=20, show_spinner=False)
    def _hacer(titulo, frases, dia):
        return imagen_resumen(titulo, list(frases), datetime.fromisoformat(dia))
    return _hacer(titulo, frases, dia)


def _cb_imagen(clave: str):
    try:
        from napo_eventos import registrar
        registrar("compartir", f"imagen · {clave}")
    except Exception:
        pass


def botones_compartir_resumen(titulo: str, frases: list, clave: str, cuando: datetime, consulta: str = "s=inicio"):
    """«Mandalo por WhatsApp» (texto) y «Compartí en Instagram, X o LinkedIn» (descarga un PNG vertical), uno al lado del otro."""
    import streamlit as st

    from napo_componentes import compartir_resumen_html
    with st.container(key=f"compres_{clave}"):
        c1, c2 = st.columns(2)
        with c1:
            st.markdown(compartir_resumen_html(titulo, frases, consulta), unsafe_allow_html=True)
        with c2:
            try:
                png = _png_cacheado(titulo, tuple((str(a), str(b)) for a, b in frases), cuando.date().isoformat())
            except Exception:
                png = None
            if png:
                st.download_button("📸 Compartí en Instagram, X o LinkedIn", png, file_name=f"lepo-{cuando:%Y-%m-%d}.png", mime="image/png",
                                   key=f"img_{clave}", use_container_width=True, on_click=_cb_imagen, args=(clave,),
                                   help="Descarga una imagen con el resumen, lista para subir a una historia o un posteo.")

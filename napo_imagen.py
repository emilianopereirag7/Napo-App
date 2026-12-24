"""Imagen vertical (1080×1920) del resumen, para historias de Instagram y estados de WhatsApp.

Se arma con Pillow (viene con Streamlit) y la tipografía Inter (licencia OFL, archivos .otf en la raíz).
Solo usa el texto que ya está en pantalla: no agrega datos ni opiniones.
"""
from __future__ import annotations

import io
from functools import lru_cache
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
    """Imagen vertical con el rendimiento de cada activo de una lista: [(ticker, variación %)], de mayor a menor.
    Se recuerda por datos y minuto (18/12): se dibujaba de nuevo en cada toque de Mis activos (~0,4 s)."""
    return _imagen_lista(titulo, tuple((str(t), round(float(v), 4)) for t, v in filas),
                         cuando.replace(second=0, microsecond=0), aclaracion)


@lru_cache(maxsize=32)
def _imagen_lista(titulo: str, filas: tuple, cuando: datetime, aclaracion: str = "") -> bytes:
    filas = list(filas)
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


def imagen_ficha(ticker: str, nombre: str, precio: float, variaciones: list, serie: list, cuando: datetime,
                 detalle: str = "") -> bytes:
    """Ficha de un activo para historias: precio, variaciones [(«Hoy», %)…] y un gráfico de línea del período."""
    titulo = nombre if nombre.upper() == ticker.upper() else f"{nombre}"
    img, d, m, y = _lienzo(titulo, cuando)
    d.text((m, y - 18), limpiar(f"{ticker}{' · ' + detalle if detalle else ''}"), font=_fuente("Inter-Bold.otf", 34),
           fill=(220, 226, 255))
    y += 50
    precio_txt = f"$ {precio:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    d.text((m, y), precio_txt, font=_fuente("InterDisplay-ExtraBold.otf", 96), fill="white")
    y += 130
    # tarjetas de variación
    ancho_t = (ANCHO - 2 * m - 24 * (len(variaciones) - 1)) // max(len(variaciones), 1)
    for i, (etiqueta, v) in enumerate(variaciones):
        x = m + i * (ancho_t + 24)
        d.rounded_rectangle((x, y, x + ancho_t, y + 150), radius=28, fill=(255, 255, 255))
        d.text((x + 28, y + 30), limpiar(etiqueta).upper(), font=_fuente("Inter-Bold.otf", 28), fill=AZUL)
        color = (22, 163, 74) if v >= 0 else (220, 38, 38)
        d.text((x + 28, y + 76), f"{'+' if v >= 0 else '−'}{abs(v):.1f}%".replace(".", ","),
               font=_fuente("InterDisplay-ExtraBold.otf", 50), fill=color)
    y += 190
    # gráfico de línea
    puntos = [float(v) for v in serie if v == v][-260:]
    if len(puntos) >= 2:
        x0, x1, y0, y1 = m, ANCHO - m, y, min(y + 560, ALTO - 330)
        d.rounded_rectangle((x0, y0, x1, y1), radius=32, fill=(255, 255, 255, 230))
        bajo, alto = min(puntos), max(puntos)
        rango = (alto - bajo) or 1
        px = [x0 + 30 + i * (x1 - x0 - 60) / (len(puntos) - 1) for i in range(len(puntos))]
        py = [y1 - 40 - (p_ - bajo) / rango * (y1 - y0 - 80) for p_ in puntos]
        color = (22, 163, 74) if puntos[-1] >= puntos[0] else (220, 38, 38)
        capa = Image.new("RGBA", img.size, (0, 0, 0, 0))  # relleno suave en otra capa (dibujar directo lo deja opaco)
        ImageDraw.Draw(capa).polygon(list(zip(px, py)) + [(px[-1], y1 - 30), (px[0], y1 - 30)], fill=(*color, 46))
        img.alpha_composite(capa)
        d = ImageDraw.Draw(img)
        d.line(list(zip(px, py)), fill=color, width=6, joint="curve")
        d.ellipse((px[-1] - 12, py[-1] - 12, px[-1] + 12, py[-1] + 12), fill=color)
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
                                   key=f"img_{clave}", width="stretch", on_click=_cb_imagen, args=(clave,),
                                   help="Descarga una imagen con el resumen, lista para subir a una historia o un posteo.")


def logo_png(tam: int = 1024) -> bytes:
    """El logo de Lepo (peón blanco sobre azul) en PNG, para prensa. Mismo dibujo que LOGO_SVG (viewBox 64)."""
    s = tam / 64
    img = Image.new("RGBA", (tam, tam), (0, 0, 0, 0))
    fondo = Image.new("RGBA", (tam, tam))
    fd = ImageDraw.Draw(fondo)
    a, b = (59, 130, 246), (29, 78, 216)
    for i in range(2 * tam):  # degradé en diagonal, como el SVG
        t = i / (2 * tam - 1)
        color = tuple(int(a[k] + (b[k] - a[k]) * t) for k in range(3)) + (255,)
        fd.line([(i, 0), (0, i)], fill=color, width=2)
    mascara = Image.new("L", (tam, tam), 0)
    ImageDraw.Draw(mascara).rounded_rectangle([0, 0, tam - 1, tam - 1], radius=int(16 * s), fill=255)
    img.paste(fondo, (0, 0), mascara)
    d = ImageDraw.Draw(img)
    blanco = (255, 255, 255, 255)
    d.ellipse([(32 - 7.5) * s, (17 - 7.5) * s, (32 + 7.5) * s, (17 + 7.5) * s], fill=blanco)
    d.rounded_rectangle([21.3 * s, 27.5 * s, 42.7 * s, 31.9 * s], radius=2.2 * s, fill=blanco)
    d.polygon([(26.7 * s, 31.9 * s), (37.3 * s, 31.9 * s), (40.7 * s, 44.5 * s), (23.3 * s, 44.5 * s)], fill=blanco)
    d.rounded_rectangle([17 * s, 45.5 * s, 47 * s, 52 * s], radius=3.2 * s, fill=blanco)
    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def imagen_vista_previa() -> bytes:
    """Imagen 1200×630 para la vista previa del link (WhatsApp, LinkedIn, X). Se guarda como lepo_og.png en el repo
    y la sirve el Worker de Cloudflare (ver CLOUDFLARE_VISTA_PREVIA.md)."""
    w, h = 1200, 630
    img = Image.new("RGB", (w, h), AZUL_OSC)
    fondo = ImageDraw.Draw(img)
    for x in range(w):
        t = x / w
        fondo.line([(x, 0), (x, h)], fill=tuple(int(AZUL[i] * (1 - t) + NOCHE[i] * t) for i in range(3)))
    capa = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    dc = ImageDraw.Draw(capa)
    dc.ellipse((820, -300, 1460, 340), fill=(*DURAZNO, 60))
    dc.ellipse((-260, 380, 380, 1020), fill=(120, 150, 255, 80))
    img = Image.alpha_composite(img.convert("RGBA"), capa.filter(ImageFilter.GaussianBlur(80)))
    logo = Image.open(io.BytesIO(logo_png(220))).convert("RGBA")
    img.alpha_composite(logo, (80, 92))
    d = ImageDraw.Draw(img)
    d.text((330, 112), "LEPO", font=_fuente("InterDisplay-ExtraBold.otf", 120), fill="white")
    d.text((336, 252), "El mercado, para escuchar", font=_fuente("Inter-Bold.otf", 44), fill=(220, 226, 255))
    y = 380
    for linea in ("Dólar, acciones y CEDEARs en audio, en un minuto.",
                  "Noticias verificadas, con su fuente. Gratis y sin registrarte."):
        d.text((84, y), linea, font=_fuente("Inter-Regular.otf", 36), fill="white")
        y += 54
    d.text((84, 534), "lepofinanzas.com.ar", font=_fuente("Inter-Bold.otf", 34), fill=DURAZNO)
    buf = io.BytesIO()
    img.convert("RGB").save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def imagen_pregunta(pregunta: tuple, cuando: datetime, respuesta: bool = False) -> bytes:
    """Placa vertical de «La pregunta del día»: el desafío (3 opciones) o, con `respuesta`, la correcta marcada en verde y
    la explicación. Para programar los «¿Sabías…?» de la semana."""
    texto, opciones, correcta, explicacion = pregunta
    img, d, m, y = _lienzo("La respuesta" if respuesta else "¿Sabías…?", cuando)
    f_preg, f_op, f_exp = _fuente("InterDisplay-ExtraBold.otf", 50), _fuente("Inter-Bold.otf", 38), _fuente("Inter-Regular.otf", 34)
    for linea in _cortar(d, limpiar(texto), f_preg, ANCHO - 2 * m):
        d.text((m, y), linea, font=f_preg, fill="white")
        y += 64
    y += 30
    verde, verde_txt = (225, 247, 232), (16, 120, 64)
    for i, opcion in enumerate(opciones):
        lineas = _cortar(d, limpiar(f"{'ABC'[i]})  {opcion}"), f_op, ANCHO - 2 * m - 76)
        alto = 44 + 52 * len(lineas) + 20
        es_ok = respuesta and i == correcta
        fondo = verde if es_ok else ((255, 255, 255) if not respuesta else (150, 162, 215))
        d.rounded_rectangle((m, y, ANCHO - m, y + alto), radius=34, fill=fondo,
                            outline=verde_txt if es_ok else None, width=5 if es_ok else 0)
        yy = y + 40
        for linea in lineas:
            d.text((m + 38, yy), linea, font=f_op, fill=verde_txt if es_ok else (NOCHE if not respuesta else (60, 70, 120)))
            yy += 52
        y += alto + 22
    y += 16
    if respuesta:
        for linea in _cortar(d, limpiar(explicacion), f_exp, ANCHO - 2 * m)[:6]:
            d.text((m, y), linea, font=f_exp, fill=(235, 239, 255))
            y += 48
    else:
        d.text((m, y), "¿Cuál es? La respuesta, en la próxima placa.", font=f_exp, fill=DURAZNO)
    d.rounded_rectangle((84, ALTO - 260, ANCHO - 84, ALTO - 140), radius=60, fill=NIEBLA)
    f_pie = _fuente("Inter-Bold.otf", 40)
    pie = "Jugá todos los días en lepofinanzas.com.ar"
    d.text(((ANCHO - d.textlength(pie, font=f_pie)) / 2, ALTO - 222), pie, font=f_pie, fill=AZUL_OSC)
    f_chico = _fuente("Inter-Regular.otf", 26)
    aviso = "Contenido educativo. No es una recomendación de inversión."
    d.text(((ANCHO - d.textlength(aviso, font=f_chico)) / 2, ALTO - 100), aviso, font=f_chico, fill=(205, 212, 250))
    salida = io.BytesIO()
    img.convert("RGB").save(salida, format="PNG", optimize=True)
    return salida.getvalue()


# ---------------------------------------------------------------- carruseles (La Cocina › Para redes)
ANCHO_CAR, ALTO_CAR = 1080, 1350  # 4:5, el formato que Instagram muestra más grande en el feed


def _degrade(img, arriba, abajo):
    d = ImageDraw.Draw(img)
    for y in range(img.height):
        t = y / img.height
        d.line([(0, y), (img.width, y)], fill=tuple(int(arriba[i] * (1 - t) + abajo[i] * t) for i in range(3)))


def _marca_chica(img, d, x, y, color="white"):
    try:
        logo = Image.open(os.path.join(_AQUI, "favicon.png")).convert("RGBA").resize((64, 64))
        img.alpha_composite(logo, (x, y))
        x += 80
    except Exception:
        pass
    d.text((x, y + 8), "LEPO", font=_fuente("InterDisplay-ExtraBold.otf", 40), fill=color)


def imagen_carrusel(titulo: str, texto: str = "", n: int = 1, total: int = 1, tipo: str = "placa") -> bytes:
    """Una placa de carrusel 1080×1350 con el estilo de Lepo. `tipo`: «portada» (azul, título grande y «Deslizá»),
    «placa» (clara, número n/total, título y texto) o «cierre» (azul, link y aviso). Solo dibuja el texto que se le da."""
    m = 90
    if tipo in ("portada", "cierre"):
        img = Image.new("RGB", (ANCHO_CAR, ALTO_CAR), AZUL)
        _degrade(img, AZUL, NOCHE)
        capa = Image.new("RGBA", (ANCHO_CAR, ALTO_CAR), (0, 0, 0, 0))
        ImageDraw.Draw(capa).ellipse((560, -260, 1360, 520), fill=(*DURAZNO, 95))
        img = Image.alpha_composite(img.convert("RGBA"), capa.filter(ImageFilter.GaussianBlur(90)))
        d = ImageDraw.Draw(img)
        _marca_chica(img, d, m, 90)
        f_tit = _fuente("InterDisplay-ExtraBold.otf", 104 if tipo == "portada" else 80)
        lineas = _cortar(d, limpiar(titulo), f_tit, ANCHO_CAR - 2 * m)[:6]
        alto_linea = 120 if tipo == "portada" else 94
        y = (ALTO_CAR - alto_linea * len(lineas)) // 2 - 60
        for linea in lineas:
            d.text((m, y), linea, font=f_tit, fill="white")
            y += alto_linea
        f_txt = _fuente("Inter-Regular.otf", 42)
        y += 26
        for linea in _cortar(d, limpiar(texto), f_txt, ANCHO_CAR - 2 * m)[:4]:
            d.text((m, y), linea, font=f_txt, fill=(225, 230, 255))
            y += 58
        if tipo == "portada":
            d.text((m, ALTO_CAR - 150), "Deslizá  →", font=_fuente("Inter-Bold.otf", 44), fill=DURAZNO)
        else:
            d.rounded_rectangle((m, ALTO_CAR - 300, ANCHO_CAR - m, ALTO_CAR - 180), radius=60, fill=NIEBLA)
            f_pie = _fuente("Inter-Bold.otf", 46)
            pie = "lepofinanzas.com.ar"
            d.text(((ANCHO_CAR - d.textlength(pie, font=f_pie)) / 2, ALTO_CAR - 268), pie, font=f_pie, fill=AZUL_OSC)
            aviso = "Lepo informa, no recomienda."
            f_ch = _fuente("Inter-Regular.otf", 30)
            d.text(((ANCHO_CAR - d.textlength(aviso, font=f_ch)) / 2, ALTO_CAR - 130), aviso, font=f_ch, fill=(205, 212, 250))
    else:
        img = Image.new("RGBA", (ANCHO_CAR, ALTO_CAR), NIEBLA)
        d = ImageDraw.Draw(img)
        d.rounded_rectangle((m - 30, 200, ANCHO_CAR - m + 30, ALTO_CAR - 170), radius=48, fill="white")
        d.text((m, 96), f"{n}/{total}", font=_fuente("Inter-Bold.otf", 36), fill=AZUL)
        ancho = ANCHO_CAR - 2 * m - 20
        f_tit, f_txt = _fuente("InterDisplay-ExtraBold.otf", 84), _fuente("Inter-Regular.otf", 54)
        tit = _cortar(d, limpiar(titulo), f_tit, ancho)[:4]
        cuerpo = []
        for parrafo in [p for p in str(texto).split("\n") if p.strip()]:
            cuerpo += _cortar(d, limpiar(parrafo), f_txt, ancho) + [""]
        cuerpo = cuerpo[:-1][:12]
        alto = 100 * len(tit) + 70 + sum(76 if linea else 26 for linea in cuerpo)
        y = max(250, 200 + (ALTO_CAR - 370 - alto) // 2)  # centrado en la tarjeta blanca
        for linea in tit:
            d.text((m + 10, y), linea, font=f_tit, fill=AZUL_OSC)
            y += 100
        d.rounded_rectangle((m + 10, y + 10, m + 140, y + 20), radius=5, fill=DURAZNO)
        y += 70
        for linea in cuerpo:
            if linea:
                d.text((m + 10, y), linea, font=f_txt, fill=NOCHE)
            y += 76 if linea else 26
        _marca_chica(img, d, m, ALTO_CAR - 120, color=AZUL_OSC)
        f_web = _fuente("Inter-Bold.otf", 32)
        web = "lepofinanzas.com.ar"
        d.text((ANCHO_CAR - m - d.textlength(web, font=f_web), ALTO_CAR - 104), web, font=f_web, fill=AZUL_OSC)
    salida = io.BytesIO()
    img.convert("RGB").save(salida, format="PNG", optimize=True)
    return salida.getvalue()


def imagen_dato(etiqueta: str, numero: str, lineas: list[str], n: int, total: int, sube: bool | None = None) -> bytes:
    """Placa de carrusel 1080×1350 con un número grande (Wrapped): etiqueta arriba, el número y renglones de detalle.
    `sube` pinta el número de verde (True), rojo (False) o azul (None)."""
    m = 90
    img = Image.new("RGBA", (ANCHO_CAR, ALTO_CAR), NIEBLA)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((m - 30, 200, ANCHO_CAR - m + 30, ALTO_CAR - 170), radius=48, fill="white")
    d.text((m, 96), f"{n}/{total}", font=_fuente("Inter-Bold.otf", 36), fill=AZUL)
    ancho = ANCHO_CAR - 2 * m - 20
    f_et, f_num, f_txt = _fuente("Inter-Bold.otf", 44), _fuente("InterDisplay-ExtraBold.otf", 150), _fuente("Inter-Regular.otf", 46)
    et = _cortar(d, limpiar(etiqueta), f_et, ancho)[:3]
    while d.textlength(numero, font=f_num) > ancho - 50 and f_num.size > 48:  # aire con el borde de la tarjeta
        f_num = _fuente("InterDisplay-ExtraBold.otf", f_num.size - 10)
    cuerpo = []
    for linea in lineas:
        cuerpo += _cortar(d, limpiar(linea), f_txt, ancho)
    cuerpo = cuerpo[:8]
    alto = 58 * len(et) + 30 + f_num.size + 50 + 66 * len(cuerpo)
    y = max(250, 200 + (ALTO_CAR - 370 - alto) // 2)
    for linea in et:
        d.text((m + 10, y), linea, font=f_et, fill=AZUL_OSC)
        y += 58
    y += 30
    color = (16, 140, 70) if sube is True else ((200, 40, 50) if sube is False else AZUL)
    d.text((m + 10, y), numero, font=f_num, fill=color)
    y += f_num.size + 50
    for linea in cuerpo:
        d.text((m + 10, y), linea, font=f_txt, fill=NOCHE)
        y += 66
    _marca_chica(img, d, m, ALTO_CAR - 120, color=AZUL_OSC)
    f_web = _fuente("Inter-Bold.otf", 32)
    web = "lepofinanzas.com.ar"
    d.text((ANCHO_CAR - m - d.textlength(web, font=f_web), ALTO_CAR - 104), web, font=f_web, fill=AZUL_OSC)
    salida = io.BytesIO()
    img.convert("RGB").save(salida, format="PNG", optimize=True)
    return salida.getvalue()


def imagen_dolares_dia(filas: list, cuando: datetime, brecha: str = "", mostrar: int | None = None,
                       semana: bool = False) -> bytes:
    """Placa diaria para redes (20/12): «Así cerró el dólar hoy», 1080×1350. `filas` = [(nombre, venta «$ 1.661,30»,
    variación «+0,4%» o "", sube True/False/None)]. Solo datos ya publicados en lepofinanzas.com.ar/dolar-hoy."""
    m = 80
    img = Image.new("RGBA", (ANCHO_CAR, ALTO_CAR), NIEBLA)
    _degrade(img, AZUL_OSC, AZUL)
    d = ImageDraw.Draw(img)
    _marca_chica(img, d, m, 70)
    f_tit, f_fecha = _fuente("InterDisplay-ExtraBold.otf", 84), _fuente("Inter-Bold.otf", 40)
    d.text((m, 180), "Así cerró", font=f_tit, fill="white")
    d.text((m, 272), "el dólar en la semana" if semana else "el dólar hoy", font=f_tit if not semana else
           _fuente("InterDisplay-ExtraBold.otf", 76), fill="white")
    d.text((m, 384), (fecha_larga(cuando).capitalize() + " · contra el viernes anterior") if semana
           else fecha_larga(cuando).capitalize(), font=f_fecha if not semana else _fuente("Inter-Bold.otf", 34), fill=DURAZNO)
    caja = (m - 20, 460, ANCHO_CAR - m + 20, ALTO_CAR - 190)
    d.rounded_rectangle(caja, radius=44, fill="white")
    f_nom, f_val, f_var = _fuente("Inter-Bold.otf", 48), _fuente("InterDisplay-ExtraBold.otf", 58), _fuente("Inter-Bold.otf", 32)
    filas = list(filas)[:6]
    paso = (caja[3] - caja[1] - 60 - (70 if brecha else 0)) // max(1, len(filas))
    y = caja[1] + 40
    visibles = len(filas) if mostrar is None else max(0, min(mostrar, len(filas)))  # para el reel: aparecen de a una
    for i, (nombre, venta, var, sube) in enumerate(filas):
        if i >= visibles:
            y += paso
            continue
        d.text((m + 20, y + 10), limpiar(nombre), font=f_nom, fill=NOCHE)
        ancho_v = d.textlength(venta, font=f_val)
        x_val = ANCHO_CAR - m - 20 - ancho_v
        d.text((x_val, y), venta, font=f_val, fill=AZUL_OSC)
        if var:  # etiqueta en el mismo renglón, a la izquierda del precio
            color = (16, 140, 70) if sube is True else ((200, 40, 50) if sube is False else (90, 100, 130))
            fondo = (226, 245, 233) if sube is True else ((252, 228, 230) if sube is False else (236, 238, 245))
            w = d.textlength(var, font=f_var)
            x2 = x_val - 24
            d.rounded_rectangle((x2 - w - 32, y + 12, x2, y + 66), radius=27, fill=fondo)
            d.text((x2 - w - 16, y + 17), var, font=f_var, fill=color)
        y += paso
        if y < caja[3] - 40 - (70 if brecha else 0):
            d.line([(m + 20, y - 22), (ANCHO_CAR - m - 20, y - 22)], fill=(225, 229, 245), width=2)
    if brecha and visibles == len(filas):
        f_b = _fuente("Inter-Regular.otf", 34)
        for i, linea in enumerate(_cortar(d, limpiar(brecha), f_b, ANCHO_CAR - 2 * m - 40)[:2]):
            d.text((m + 20, caja[3] - 90 + 42 * i), linea, font=f_b, fill=(70, 80, 110))
    f_pie = _fuente("Inter-Regular.otf", 30)
    d.text((m, ALTO_CAR - 150), "Precio de venta · Fuente: DolarApi · Lepo informa, no recomienda.", font=f_pie, fill="white")
    f_web = _fuente("Inter-Bold.otf", 40)
    d.text((m, ALTO_CAR - 100), "🎧 Escuchalo en un minuto: lepofinanzas.com.ar".replace("🎧 ", ""), font=f_web, fill="white")
    salida = io.BytesIO()
    img.convert("RGB").save(salida, format="JPEG", quality=92)
    return salida.getvalue()


def imagen_movidas_dia(suben: list, bajan: list, cuando: datetime, mostrar: int | None = None,
                       titulo: tuple[str, str] = ("Los CEDEARs que más", "se movieron hoy")) -> bytes:
    """Placa «Las que más se movieron hoy» (23/12, pedido de Emiliano: el dólar solo los viernes y los otros días algo
    que se mueva). `suben`/`bajan` = [(ticker, nombre, precio «$ 6.795», variación «+3,3%»)], hasta 5 cada una. Datos de
    BYMA vía Data912, los mismos que muestra Lepo. `mostrar` = cuántos renglones se ven (para el reel)."""
    m = 80
    img = Image.new("RGBA", (ANCHO_CAR, ALTO_CAR), NIEBLA)
    _degrade(img, AZUL_OSC, AZUL)
    d = ImageDraw.Draw(img)
    _marca_chica(img, d, m, 70)
    f_tit, f_fecha = _fuente("InterDisplay-ExtraBold.otf", 76), _fuente("Inter-Bold.otf", 38)
    d.text((m, 170), titulo[0], font=f_tit, fill="white")
    d.text((m, 256), titulo[1], font=f_tit, fill="white")
    d.text((m, 356), fecha_larga(cuando).capitalize() + " · en pesos, en BYMA", font=f_fecha, fill=DURAZNO)
    caja = (m - 20, 430, ANCHO_CAR - m + 20, ALTO_CAR - 170)
    d.rounded_rectangle(caja, radius=44, fill="white")
    f_sec, f_tk, f_nom = _fuente("Inter-Bold.otf", 28), _fuente("InterDisplay-ExtraBold.otf", 40), _fuente("Inter-Regular.otf", 28)
    f_pr, f_var = _fuente("Inter-Bold.otf", 34), _fuente("Inter-Bold.otf", 32)
    renglones = [("t", "▲ SUBIERON MÁS", True)] + [("f", f, True) for f in suben[:5]] \
        + [("t", "▼ BAJARON MÁS", False)] + [("f", f, False) for f in bajan[:5]]
    paso = (caja[3] - caja[1] - 40) / max(1, len(renglones))
    y = caja[1] + 24
    vistos = 0
    for tipo, dato, sube in renglones:
        if tipo == "t":
            d.text((m + 20, y + paso / 2 - 16), dato, font=f_sec, fill=(16, 140, 70) if sube else (200, 40, 50))
        else:
            vistos += 1
            if mostrar is None or vistos <= mostrar:
                ticker, nombre, precio, var = dato
                d.text((m + 20, y + paso / 2 - 24), limpiar(ticker), font=f_tk, fill=NOCHE)
                x_nom = m + 20 + d.textlength(limpiar(ticker), font=f_tk) + 18
                nom = limpiar(nombre)
                while nom and d.textlength(nom, font=f_nom) > 360:
                    nom = nom[:-2].rstrip() + "…"
                d.text((x_nom, y + paso / 2 - 14), nom, font=f_nom, fill=(90, 100, 130))
                color = (16, 140, 70) if sube else (200, 40, 50)
                fondo = (226, 245, 233) if sube else (252, 228, 230)
                w = d.textlength(var, font=f_var)
                x2 = ANCHO_CAR - m - 20
                d.rounded_rectangle((x2 - w - 32, y + paso / 2 - 26, x2, y + paso / 2 + 24), radius=25, fill=fondo)
                d.text((x2 - w - 16, y + paso / 2 - 21), var, font=f_var, fill=color)
                wp = d.textlength(precio, font=f_pr)
                d.text((x2 - w - 56 - wp, y + paso / 2 - 20), precio, font=f_pr, fill=AZUL_OSC)
        y += paso
    f_pie = _fuente("Inter-Regular.otf", 25)
    d.text((m, ALTO_CAR - 140), "Entre los 30 más operados · BYMA vía Data912 · Lepo informa, no recomienda.",
           font=f_pie, fill="white")
    d.text((m, ALTO_CAR - 92), "Escuchalo en un minuto: lepofinanzas.com.ar", font=_fuente("Inter-Bold.otf", 40), fill="white")
    salida = io.BytesIO()
    img.convert("RGB").save(salida, format="JPEG", quality=92)
    return salida.getvalue()


def imagen_semana_numeros(items: list, rango: str, mostrar: int | None = None) -> bytes:
    """Placa «La semana en 5 números» (24/12, pedido de Emiliano: video del domingo con la voz de Lepo).
    `items` = [(etiqueta, valor, variación «+1,2%» o "", sube True/False/None, detalle)], hasta 5. Solo datos reales:
    si falta uno, va con menos. `mostrar` = cuántos se ven (para el reel)."""
    m = 80
    img = Image.new("RGBA", (ANCHO_CAR, ALTO_CAR), NIEBLA)
    _degrade(img, AZUL_OSC, AZUL)
    d = ImageDraw.Draw(img)
    _marca_chica(img, d, m, 70)
    f_tit = _fuente("InterDisplay-ExtraBold.otf", 76)
    d.text((m, 170), "La semana", font=f_tit, fill="white")
    d.text((m, 256), f"en {len(items)} números", font=f_tit, fill="white")
    d.text((m, 356), rango, font=_fuente("Inter-Bold.otf", 38), fill=DURAZNO)
    caja = (m - 20, 430, ANCHO_CAR - m + 20, ALTO_CAR - 170)
    d.rounded_rectangle(caja, radius=44, fill="white")
    paso = (caja[3] - caja[1] - 30) / max(1, len(items))
    f_n, f_et, f_val, f_det, f_var = (_fuente("InterDisplay-ExtraBold.otf", 46), _fuente("Inter-Bold.otf", 26),
                                      _fuente("InterDisplay-ExtraBold.otf", 44), _fuente("Inter-Regular.otf", 25),
                                      _fuente("Inter-Bold.otf", 32))
    y = caja[1] + 15
    for i, (etiqueta, valor, var, sube, detalle) in enumerate(items, 1):
        if mostrar is not None and i > mostrar:
            break
        cy = y + paso / 2
        d.ellipse((m + 6, cy - 32, m + 70, cy + 32), fill=AZUL)
        w = d.textlength(str(i), font=f_n)
        d.text((m + 38 - w / 2, cy - 28), str(i), font=f_n, fill="white")
        x = m + 96
        d.text((x, cy - 52), limpiar(etiqueta).upper(), font=f_et, fill=(90, 100, 130))
        d.text((x, cy - 18), limpiar(valor), font=f_val, fill=NOCHE)
        if detalle:
            d.text((x, cy + 34), limpiar(detalle), font=f_det, fill=(110, 120, 150))
        if var:
            color = (16, 140, 70) if sube else (200, 40, 50) if sube is False else AZUL_OSC
            fondo = (226, 245, 233) if sube else (252, 228, 230) if sube is False else (232, 236, 255)
            wv = d.textlength(var, font=f_var)
            x2 = ANCHO_CAR - m - 20
            d.rounded_rectangle((x2 - wv - 32, cy - 26, x2, cy + 24), radius=25, fill=fondo)
            d.text((x2 - wv - 16, cy - 21), var, font=f_var, fill=color)
        if i < len(items):
            d.line((m + 10, y + paso, ANCHO_CAR - m - 10, y + paso), fill=(228, 232, 245), width=2)
        y += paso
    d.text((m, ALTO_CAR - 140), "Fuentes: DolarApi, ArgentinaDatos, Yahoo y BYMA · Lepo informa, no recomienda.",
           font=_fuente("Inter-Regular.otf", 24), fill="white")
    d.text((m, ALTO_CAR - 92), "Escuchalo en un minuto: lepofinanzas.com.ar", font=_fuente("Inter-Bold.otf", 40), fill="white")
    salida = io.BytesIO()
    img.convert("RGB").save(salida, "JPEG", quality=92)
    return salida.getvalue()

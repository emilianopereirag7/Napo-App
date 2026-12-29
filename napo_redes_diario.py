"""Placa diaria «Así cerró el dólar hoy» para Instagram y TikTok (20/12, pedido de Emiliano: que las redes se muevan
solas). La arma la tarea programada de lunes a viernes a la tarde:

    python napo_redes_diario.py <carpeta>   → deja placa.jpg, textos.json e historial actualizado

Los datos salen de lepofinanzas.com.ar/dolar-hoy (DolarApi, lo mismo que muestra Lepo). Si la página no se actualizó
hoy (feriado, fin de semana o falla), no arma nada: nunca se publica un dato viejo como si fuera de hoy.
"""
from __future__ import annotations

import html
import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone

URL = "https://lepofinanzas.com.ar/dolar-hoy"
TZ = timezone(timedelta(hours=-3))
ORDEN = ["Dólar oficial", "Dólar MEP", "Dólar CCL", "Dólar blue", "Dólar tarjeta", "Dólar cripto"]
HISTORIAL = "dolares_historial.json"


def _numero(texto: str) -> float:
    return float(texto.replace("$", "").replace(".", "").replace(",", ".").strip())


def fmt_pesos(valor: float) -> str:
    return "$ " + f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def fmt_pct(valor: float) -> str:
    return (f"{valor:+.1f}%").replace(".", ",")


def leer_pagina(texto_html: str) -> tuple[dict, str]:
    """{nombre: (compra, venta)} y la fecha «dd/mm» de «Actualizado dd/mm, hh:mm»."""
    t = re.sub(r"<script.*?</script>|<style.*?</style>", " ", texto_html, flags=re.S)
    t = html.unescape(re.sub(r"<[^>]+>", " ", t))
    t = re.sub(r"\s+", " ", t)
    precios = {}
    for nombre in ORDEN + ["Dólar mayorista"]:
        m = re.search(re.escape(nombre) + r" \$ ([\d.]+,\d{2}) \$ ([\d.]+,\d{2})", t, flags=re.I)
        if m:
            precios[nombre] = (_numero(m.group(1)), _numero(m.group(2)))
    fecha = re.search(r"Actualizado (\d{1,2}/\d{1,2})", t)
    return precios, (fecha.group(1) if fecha else "")


def es_de_hoy(fecha_ddmm: str, ahora: datetime) -> bool:
    try:
        dia, mes = (int(x) for x in fecha_ddmm.split("/"))
    except Exception:
        return False
    return (dia, mes) == (ahora.day, ahora.month)


def armar(precios: dict, anterior: dict | None) -> tuple[list, str]:
    """Filas para la placa (con variación contra la rueda anterior si está guardada) y la frase de brecha."""
    filas = []
    for nombre in ORDEN:
        if nombre not in precios:
            continue
        venta = precios[nombre][1]
        var, sube = "", None
        previa = (anterior or {}).get(nombre)
        if previa:
            cambio = (venta / previa - 1) * 100
            var = fmt_pct(cambio) if abs(cambio) >= 0.05 else "sin cambios"
            sube = None if abs(cambio) < 0.05 else cambio > 0
        filas.append((nombre.replace("Dólar ", "").capitalize().replace("Mep", "MEP").replace("Ccl", "CCL"),
                      fmt_pesos(venta), var, sube))
    brecha = ""
    if "Dólar oficial" in precios:
        of = precios["Dólar oficial"][1]
        partes = [f"{n.replace('Dólar ', '').replace('blue', 'Blue')} {fmt_pct((precios[n][1] / of - 1) * 100).lstrip('+')}"
                  for n in ("Dólar MEP", "Dólar blue") if n in precios]
        if partes:
            brecha = "Brecha con el oficial: " + " · ".join(partes)
    return filas, brecha


def textos(filas: list, ahora: datetime, semana: str = "") -> dict:
    """Texto de posteo para Instagram y TikTok. Informa, nunca recomienda. `semana` = «dd/mm» del viernes anterior
    (23/12, pedido de Emiliano: la placa del dólar sale solo los viernes, con la variación de la semana)."""
    renglones = []
    for nombre, venta, var, _ in filas:
        renglones.append(f"• {nombre}: {venta}" + (f" ({var})" if var and var != "sin cambios" else ""))
    dia = ahora.strftime("%d/%m")
    titulo = f"Así cerró el dólar en la semana, {dia}" if semana else f"Así cerró el dólar hoy, {dia}"
    contra = f"contra el viernes {semana}" if semana else "contra la rueda anterior"
    instagram = (f"💵 {titulo}\n\n" + "\n".join(renglones)
                 + f"\n\nPrecios de venta. Entre paréntesis, la variación {contra}."
                 "\n\n🎧 El mercado del día, para escuchar en un minuto: link en la bio."
                 "\n\nFuente: DolarApi. Datos con posible demora. Lepo informa, no recomienda."
                 "\n\n#dolar #dolarhoy #dolarblue #dolarmep #finanzas #economia #argentina")
    tiktok = (f"💵 {titulo}. " + " · ".join(r.lstrip("• ") for r in renglones)
              + ". Todo el mercado, para escuchar en un minuto: lepofinanzas.com.ar · Lepo informa, no recomienda."
              " #dolar #dolarhoy #dolarblue #finanzas #argentina")
    return {"instagram": instagram, "tiktok": tiktok, "titulo_tiktok": f"{titulo} 💵",
            "alt": f"Placa de Lepo: {titulo[0].lower() + titulo[1:]}. " + "; ".join(f"{n} {v}" for n, v, _, _ in filas) + "."}


def guion_voz(filas: list, semana: bool = False) -> str:
    """Lo que dice la voz de Lepo en el reel (28/12: nada mudo en redes)."""
    partes = [f"dólar {n}, {v}" + (f", {var} en la semana" if semana and var and var != "sin cambios" else
                            f", {var}" if var and var != "sin cambios" else "") for n, v, var, _ in filas]
    titulo = "Así cerró el dólar en la semana" if semana else "Así cerró el dólar hoy"
    return (f"{titulo}, con Lepo. Precio de venta. " + ". ".join(partes)
            + ". Todo el mercado, para escuchar, en lepofinanzas punto com punto a erre. Lepo informa, no recomienda.")


def guardar_historia(placa: str, salida: str) -> None:
    """La placa 4:5 dentro de un fondo 9:16 para la historia de Instagram (28/12: subida directa, Instagram la agrandaba y
    cortaba los costados). Queda lejos de la barra de arriba y del «Enviar mensaje» de abajo."""
    try:
        from PIL import Image, ImageDraw, ImageFilter

        import napo_video as v
        fondo = v._fondo().convert("RGBA")
        img = Image.open(placa).convert("RGB")
        ancho = int(v.ANCHO * 0.9); alto = int(img.height * ancho / img.width)
        img = img.resize((ancho, alto), Image.LANCZOS)
        x, y = (v.ANCHO - ancho) // 2, (v.ALTO - alto) // 2 - 30
        sombra = Image.new("RGBA", fondo.size, (0, 0, 0, 0))
        ImageDraw.Draw(sombra).rounded_rectangle((x + 6, y + 16, x + ancho - 6, y + alto + 10), 44, fill=(0, 0, 0, 120))
        fondo.alpha_composite(sombra.filter(ImageFilter.GaussianBlur(18)))
        mascara = Image.new("L", (ancho, alto), 0)
        ImageDraw.Draw(mascara).rounded_rectangle((0, 0, ancho - 1, alto - 1), 44, fill=255)
        fondo.paste(img, (x, y), mascara)
        fondo.convert("RGB").save(salida, quality=92)
    except Exception as e:
        print(f"Sin historia vertical ({e}).")


def main(carpeta: str, texto_html: str | None = None, ahora: datetime | None = None, semana: bool = False) -> int:
    ahora = ahora or datetime.now(TZ)
    if texto_html is None:
        import requests
        texto_html = requests.get(URL, timeout=30).text
    from napo_config import DIAS_SIN_RUEDA
    if ahora.strftime("%Y-%m-%d") in DIAS_SIN_RUEDA:
        print("No hay datos de hoy: feriado o día no laborable (sin rueda), no se arma la placa.")
        return 1
    precios, fecha = leer_pagina(texto_html)
    if len(precios) < 3 or not es_de_hoy(fecha, ahora) or ahora.weekday() >= 5:
        print(f"No hay datos de hoy (actualizado «{fecha}», {len(precios)} dólares): no se arma la placa.")
        return 1
    # 26/12: DolarApi dio el MEP a $ 1.597 / $ 1.928,80 (20% entre compra y venta): dato roto → esos dólares no van
    for nombre in ("Dólar MEP", "Dólar CCL"):
        compra, venta = precios.get(nombre, (0, 0))
        if compra and venta and abs(venta / compra - 1) > 0.08:
            print(f"{nombre} con un dato roto (compra {compra}, venta {venta}): no va en la placa.")
            precios.pop(nombre)
    if len(precios) < 3:
        print("Quedaron pocos dólares sanos: no se arma la placa.")
        return 1
    ruta_hist = os.path.join(carpeta, HISTORIAL)
    historial = json.load(open(ruta_hist, encoding="utf-8")) if os.path.exists(ruta_hist) else {}
    hoy = ahora.strftime("%Y-%m-%d")
    if semana:  # contra el último dato de hace 5 días o más (el viernes anterior; si fue feriado, el jueves)
        limite = (ahora - timedelta(days=5)).strftime("%Y-%m-%d")
        anteriores = sorted(k for k in historial if k <= limite)
    else:
        anteriores = sorted(k for k in historial if k < hoy)
    anterior = historial[anteriores[-1]] if anteriores else None
    desde = datetime.strptime(anteriores[-1], "%Y-%m-%d").strftime("%d/%m") if (semana and anteriores) else ""
    filas, brecha = armar(precios, anterior)
    from napo_imagen import imagen_dolares_dia
    with open(os.path.join(carpeta, "placa.jpg"), "wb") as f:
        f.write(imagen_dolares_dia(filas, ahora, brecha, semana=bool(desde)))
    with open(os.path.join(carpeta, "textos.json"), "w", encoding="utf-8") as f:
        json.dump(textos(filas, ahora, desde), f, ensure_ascii=False, indent=1)
    guardar_historia(os.path.join(carpeta, "placa.jpg"), os.path.join(carpeta, "historia.jpg"))
    try:  # reel de ~8 s (21/12: los reels llegan 10 a 15 veces más lejos que las fotos); si no hay ffmpeg, queda la foto
        from napo_video import video_dolares
        reel = os.path.join(carpeta, "reel.mp4")
        video_dolares(filas, ahora, brecha, reel, semana=bool(desde))
        from napo_video import poner_voz
        falta = poner_voz(reel, guion_voz(filas, bool(desde)), reel)
        if falta:
            print(f"Ojo: sin voz ({falta}); el reel va mudo.")
    except Exception as e:
        print(f"Sin reel ({e}): se publica la foto.")
    historial[hoy] = {n: v for n, (_, v) in precios.items()}
    with open(ruta_hist, "w", encoding="utf-8") as f:
        json.dump(dict(sorted(historial.items())[-60:]), f, ensure_ascii=False, indent=1)
    print(f"Listo: placa del {hoy} con {len(filas)} dólares" + (f", comparada con {anteriores[-1]}" if anterior else ""))
    return 0


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--semana"]
    sys.exit(main(args[0] if args else ".", semana="--semana" in sys.argv))

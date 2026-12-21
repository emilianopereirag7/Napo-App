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


def textos(filas: list, ahora: datetime) -> dict:
    """Texto de posteo para Instagram y TikTok. Informa, nunca recomienda."""
    renglones = []
    for nombre, venta, var, _ in filas:
        renglones.append(f"• {nombre}: {venta}" + (f" ({var})" if var and var != "sin cambios" else ""))
    dia = ahora.strftime("%d/%m")
    instagram = (f"💵 Así cerró el dólar hoy, {dia}\n\n" + "\n".join(renglones)
                 + "\n\nPrecios de venta. Entre paréntesis, la variación contra la rueda anterior."
                 "\n\n🎧 El mercado del día, para escuchar en un minuto: link en la bio."
                 "\n\nFuente: DolarApi. Datos con posible demora. Lepo informa, no recomienda."
                 "\n\n#dolar #dolarhoy #dolarblue #dolarmep #finanzas #economia #argentina")
    tiktok = (f"💵 Así cerró el dólar hoy, {dia}. " + " · ".join(r.lstrip("• ") for r in renglones)
              + ". Todo el mercado, para escuchar en un minuto: lepofinanzas.com.ar · Lepo informa, no recomienda."
              " #dolar #dolarhoy #dolarblue #finanzas #argentina")
    return {"instagram": instagram, "tiktok": tiktok, "titulo_tiktok": f"Así cerró el dólar hoy, {dia} 💵",
            "alt": "Placa de Lepo: así cerró el dólar hoy. " + "; ".join(f"{n} {v}" for n, v, _, _ in filas) + "."}


def main(carpeta: str, texto_html: str | None = None, ahora: datetime | None = None) -> int:
    ahora = ahora or datetime.now(TZ)
    if texto_html is None:
        import requests
        texto_html = requests.get(URL, timeout=30).text
    precios, fecha = leer_pagina(texto_html)
    if len(precios) < 3 or not es_de_hoy(fecha, ahora) or ahora.weekday() >= 5:
        print(f"No hay datos de hoy (actualizado «{fecha}», {len(precios)} dólares): no se arma la placa.")
        return 1
    ruta_hist = os.path.join(carpeta, HISTORIAL)
    historial = json.load(open(ruta_hist, encoding="utf-8")) if os.path.exists(ruta_hist) else {}
    hoy = ahora.strftime("%Y-%m-%d")
    anteriores = sorted(k for k in historial if k < hoy)
    anterior = historial[anteriores[-1]] if anteriores else None
    filas, brecha = armar(precios, anterior)
    from napo_imagen import imagen_dolares_dia
    with open(os.path.join(carpeta, "placa.jpg"), "wb") as f:
        f.write(imagen_dolares_dia(filas, ahora, brecha))
    with open(os.path.join(carpeta, "textos.json"), "w", encoding="utf-8") as f:
        json.dump(textos(filas, ahora), f, ensure_ascii=False, indent=1)
    try:  # reel de ~8 s (21/12: los reels llegan 10 a 15 veces más lejos que las fotos); si no hay ffmpeg, queda la foto
        from napo_video import video_dolares
        video_dolares(filas, ahora, brecha, os.path.join(carpeta, "reel.mp4"))
    except Exception as e:
        print(f"Sin reel ({e}): se publica la foto.")
    historial[hoy] = {n: v for n, (_, v) in precios.items()}
    with open(ruta_hist, "w", encoding="utf-8") as f:
        json.dump(dict(sorted(historial.items())[-60:]), f, ensure_ascii=False, indent=1)
    print(f"Listo: placa del {hoy} con {len(filas)} dólares" + (f", comparada con {anteriores[-1]}" if anterior else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "."))

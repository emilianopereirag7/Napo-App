"""Baja logos en buena calidad para cada empresa de Lepo (lo corre GitHub Actions, «Logos de las empresas»).

Para cada dominio de napo_logos.DOMINIOS prueba, en orden: los íconos que declara el sitio de la empresa
(apple-touch-icon e icon con tamaño), /apple-touch-icon.png y el servicio de favicons de Google a 256 px. Se queda con
el más grande (mínimo 120 px), lo centra en un cuadrado de 256 px con fondo transparente y lo guarda en logos/TICKER.png.
No inventa: si ninguno llega a 120 px, esa empresa sigue con el logo de siempre. Deja logos/hoja.jpg para revisarlos.
"""
import io
import json
import os
import re
import sys
from urllib.parse import urljoin

import requests
from PIL import Image

from napo_logos import DOMINIOS

UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15"}
MINIMO = 120


def _bajar(url):
    try:
        r = requests.get(url, headers=UA, timeout=12, allow_redirects=True)
        if r.status_code != 200 or len(r.content) < 200:
            return None
        im = Image.open(io.BytesIO(r.content))
        if getattr(im, "n_frames", 1) > 1 or im.format == "ICO":  # .ico: el cuadro más grande
            try:
                im.size = max(im.ico.sizes())  # type: ignore[attr-defined]
            except Exception:
                pass
        im.load()
        return im.convert("RGBA")
    except Exception:
        return None


def candidatos(dominio):
    urls = []
    for base in (f"https://{dominio}/", f"https://www.{dominio}/"):
        try:
            r = requests.get(base, headers=UA, timeout=12)
            if r.status_code == 200:
                for tag in re.findall(r"<link[^>]+>", r.text, flags=re.I):
                    if re.search(r'rel=["\'][^"\']*icon', tag, re.I):
                        m = re.search(r'href=["\']([^"\']+)', tag, re.I)
                        if m and not m.group(1).lower().endswith(".svg"):
                            urls.append(urljoin(r.url, m.group(1)))
                urls.append(urljoin(r.url, "/apple-touch-icon.png"))
                break
        except Exception:
            continue
    urls.append(f"https://www.google.com/s2/favicons?domain={dominio}&sz=256")
    return list(dict.fromkeys(urls))


def cuadrado(im, lado=256):
    caja = im.getbbox()
    if caja:
        im = im.crop(caja)
    escala = min((lado * 0.92) / im.width, (lado * 0.92) / im.height)
    im = im.resize((max(1, round(im.width * escala)), max(1, round(im.height * escala))), Image.LANCZOS)
    lienzo = Image.new("RGBA", (lado, lado), (0, 0, 0, 0))
    lienzo.paste(im, ((lado - im.width) // 2, (lado - im.height) // 2), im)
    return lienzo


def main(carpeta="logos"):
    os.makedirs(carpeta, exist_ok=True)
    indice = {}
    for ticker, dominio in sorted(DOMINIOS.items()):
        mejor, origen = None, ""
        for url in candidatos(dominio):
            im = _bajar(url)
            if im and min(im.size) >= MINIMO and (mejor is None or min(im.size) > min(mejor.size)):
                mejor, origen = im, url
        if mejor is None:
            print(f"{ticker:6} {dominio:28} sin logo grande")
            continue
        cuadrado(mejor).save(os.path.join(carpeta, f"{ticker}.png"), optimize=True)
        indice[ticker] = {"dominio": dominio, "origen": origen, "tam": list(mejor.size)}
        print(f"{ticker:6} {dominio:28} {mejor.size} {origen}")
    json.dump(indice, open(os.path.join(carpeta, "indice.json"), "w"), indent=1, ensure_ascii=False)
    # hoja para revisar: cada logo sobre blanco, como se ve en el sitio
    ts = sorted(indice)
    cols = 10
    hoja = Image.new("RGB", (cols * 140, ((len(ts) + cols - 1) // cols) * 160), "white")
    from PIL import ImageDraw
    d = ImageDraw.Draw(hoja)
    for i, t in enumerate(ts):
        im = Image.open(os.path.join(carpeta, f"{t}.png")).resize((110, 110))
        x, y = (i % cols) * 140 + 15, (i // cols) * 160 + 10
        hoja.paste(im, (x, y), im)
        d.text((x, y + 118), t, fill="black")
    hoja.save(os.path.join(carpeta, "hoja.jpg"), quality=85)


if __name__ == "__main__":
    main(*(sys.argv[1:] or []))

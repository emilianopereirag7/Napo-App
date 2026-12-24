"""Historia de Instagram «Lo más importante de hoy» (23/12, pedido de Emiliano: la noticia del día a la noche, sin
saturar el feed). La arma la tarea programada de lunes a viernes a las 20:

    python napo_redes_noticia.py <carpeta>   → historia.jpg (1080×1920) y noticia.json

Lee la vista pública `lepo_noticias_publicas` de Supabase (solo noticias publicadas por Emiliano en Lepo; la clave
publishable la agrega el proxy de la sesión). Elige la más importante de hoy (hora Argentina) y, entre iguales, la más
nueva. Sin noticias de hoy, no arma nada. Informa, no recomienda: el texto es el de la noticia, con su fuente.
"""
from __future__ import annotations

import io
import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone

TZ = timezone(timedelta(hours=-3))
URL = ("https://kdfdfzvbfdnbrwneoykw.supabase.co/rest/v1/lepo_noticias_publicas"
       "?select=id,titular,resumen,importancia,publicado_en,preparado_en,fuentes&order=publicado_en.desc&limit=60")
_PESO = {"alta": 3, "media": 2, "baja": 1}


def _fecha(valor) -> datetime | None:
    try:
        return datetime.fromisoformat(str(valor).replace("Z", "+00:00")).astimezone(TZ)
    except Exception:
        return None


def elegir(noticias: list[dict], ahora: datetime) -> dict | None:
    """La más importante de hoy (por cuándo pasó: preparado_en, si no publicado_en); entre iguales, la más nueva."""
    hoy = []
    for n in noticias:
        cuando = _fecha(n.get("preparado_en")) or _fecha(n.get("publicado_en"))
        if cuando and cuando.date() == ahora.date() and n.get("titular"):
            hoy.append((_PESO.get(str(n.get("importancia") or "").lower(), 0), cuando, n))
    if not hoy:
        return None
    return max(hoy, key=lambda x: (x[0], x[1]))[2]


def primeras_oraciones(texto: str, maximo: int = 260) -> str:
    """Hasta dos oraciones del resumen, sin pasar de `maximo` caracteres (nunca corta una cifra a la mitad)."""
    partes = re.split(r"(?<=[.!?])\s+(?=[A-ZÁÉÍÓÚÑ¿«])", (texto or "").strip())
    salida = ""
    for p in partes[:2]:
        if len(salida) + len(p) + 1 > maximo and salida:
            break
        salida = (salida + " " + p).strip()
    return salida if len(salida) <= maximo else salida[: maximo - 1].rsplit(" ", 1)[0] + "…"


def fuente_de(noticia: dict) -> str:
    fuentes = noticia.get("fuentes") or []
    if isinstance(fuentes, str):
        try:
            fuentes = json.loads(fuentes)
        except Exception:
            fuentes = []
    return next((str(f.get("nombre") or "").strip() for f in fuentes if isinstance(f, dict) and f.get("nombre")), "")


def imagen_historia(noticia: dict, ahora: datetime) -> bytes:
    from napo_imagen import ALTO, ANCHO, AZUL, NOCHE, _cortar, _fuente, _lienzo, _pie, limpiar
    img, d, m, y = _lienzo("Lo más importante de hoy", ahora)
    f_tit, f_txt, f_eti = _fuente("InterDisplay-ExtraBold.otf", 56), _fuente("Inter-Regular.otf", 38), _fuente("Inter-Bold.otf", 30)
    titulares = _cortar(d, limpiar(noticia["titular"]), f_tit, ANCHO - 2 * m - 80)[:6]
    cuerpo = _cortar(d, limpiar(primeras_oraciones(noticia.get("resumen") or "")), f_txt, ANCHO - 2 * m - 80)[:7]
    fuente = fuente_de(noticia)
    alto = 60 + 68 * len(titulares) + 30 + 54 * len(cuerpo) + (80 if fuente else 0) + 40
    alto = min(alto, ALTO - 300 - y)
    d.rounded_rectangle((m, y, ANCHO - m, y + alto), radius=40, fill=(255, 255, 255, 240))
    yy = y + 50
    for linea in titulares:
        d.text((m + 40, yy), linea, font=f_tit, fill=NOCHE)
        yy += 68
    yy += 24
    for linea in cuerpo:
        d.text((m + 40, yy), linea, font=f_txt, fill=(50, 60, 90))
        yy += 54
    if fuente:
        d.text((m + 40, yy + 26), f"FUENTE: {limpiar(fuente).upper()}", font=f_eti, fill=AZUL)
    _pie(d)
    salida = io.BytesIO()
    img.convert("RGB").save(salida, format="JPEG", quality=92)
    return salida.getvalue()


def main(carpeta: str, noticias: list | None = None, ahora: datetime | None = None) -> int:
    ahora = ahora or datetime.now(TZ)
    if noticias is None:
        import requests
        r = requests.get(URL, timeout=30)
        if r.status_code != 200:
            print(f"No se pudieron leer las noticias (HTTP {r.status_code}): no se arma la historia.")
            return 1
        noticias = r.json()
    n = elegir(noticias, ahora)
    if not n:
        print("No hay noticias publicadas hoy: no se arma la historia.")
        return 1
    os.makedirs(carpeta, exist_ok=True)
    with open(os.path.join(carpeta, "historia.jpg"), "wb") as f:
        f.write(imagen_historia(n, ahora))
    link = f"https://lepofinanzas.com.ar/?n={n['id']}&utm_source=instagram&utm_campaign=historia"
    with open(os.path.join(carpeta, "noticia.json"), "w", encoding="utf-8") as f:
        json.dump({"id": n["id"], "titular": n["titular"], "fuente": fuente_de(n), "link": link}, f, ensure_ascii=False, indent=1)
    print(f"Listo: «{n['titular']}» ({fuente_de(n) or 'sin fuente'})")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "."))

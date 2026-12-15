"""«🔗 Cargar desde un link» (La Cocina › Noticia manual, pedido de Emiliano 15/12).

Se pega el link de una nota de una fuente aprobada y se completan solos los campos del formulario: titular, bajada
(como punto de partida del resumen, para reescribir con palabras propias), fuente, fecha y activos mencionados.
No publica nada: el operador revisa, reescribe y guarda el borrador como siempre.
"""
from __future__ import annotations

import html
import re
from datetime import datetime

import requests

from napo_config import ACTIVOS
from napo_fuentes import fuente_aprobada

_UA = {"User-Agent": "Mozilla/5.0 (compatible; LepoBot/1.0; +https://lepofinanzas.com.ar)"}
_META = re.compile(r"<meta\s+[^>]*>", re.I)
_ATTR = re.compile(r'([\w:-]+)\s*=\s*("[^"]*"|\'[^\']*\')', re.S)


def leer_metadatos(pagina: str) -> dict:
    """Título, bajada, sitio y fecha de una página (etiquetas Open Graph / meta / <title>)."""
    metas = {}
    for etiqueta in _META.findall(pagina or ""):
        attrs = {k.lower(): html.unescape(v[1:-1]).strip() for k, v in _ATTR.findall(etiqueta)}
        clave = (attrs.get("property") or attrs.get("name") or attrs.get("itemprop") or "").lower()
        if clave and attrs.get("content") and clave not in metas:
            metas[clave] = re.sub(r"\s+", " ", attrs["content"])
    titulo = metas.get("og:title") or metas.get("twitter:title") or ""
    if not titulo:
        m = re.search(r"<title[^>]*>(.*?)</title>", pagina or "", re.I | re.S)
        titulo = re.sub(r"\s+", " ", html.unescape(m.group(1))).strip() if m else ""
    fecha = (metas.get("article:published_time") or metas.get("datepublished") or metas.get("date")
             or metas.get("og:updated_time") or "")
    return {"titulo": titulo, "bajada": metas.get("og:description") or metas.get("description")
            or metas.get("twitter:description") or "", "sitio": metas.get("og:site_name", ""), "fecha": fecha}


def fecha_corta(iso: str) -> str:
    """«2026-12-15T10:30:00-03:00» → «15/12/2026»; vacío si no se entiende."""
    try:
        return datetime.fromisoformat(str(iso).replace("Z", "+00:00")[:25]).strftime("%d/%m/%Y")
    except Exception:
        m = re.match(r"(\d{4})-(\d{2})-(\d{2})", str(iso))
        return f"{m.group(3)}/{m.group(2)}/{m.group(1)}" if m else ""


def activos_mencionados(texto: str) -> list[str]:
    """Activos de Lepo nombrados en el texto (por nombre o por ticker en mayúsculas), sin repetir."""
    encontrados = []
    for ticker, datos in ACTIVOS.items():
        nombre = re.sub(r"\s*\([^)]*\)", "", datos.get("nombre", "")).strip()
        por_nombre = len(nombre) >= 4 and re.search(rf"\b{re.escape(nombre)}\b", texto, re.I)
        por_ticker = len(ticker) >= 3 and re.search(rf"\b{re.escape(ticker)}\b", texto)
        if por_nombre or por_ticker:
            encontrados.append(ticker)
    return encontrados[:5]


def _sin_sitio(titulo: str, sitio: str) -> str:
    """Saca el «| Ámbito» o «- Infobae» que muchos sitios agregan al final del título."""
    partes = re.split(r"\s+[|\-–—]\s+", titulo)
    if len(partes) > 1 and (not sitio or sitio.lower() in partes[-1].lower() or len(partes[-1]) <= 25):
        return " - ".join(partes[:-1]).strip()
    return titulo


def datos_desde_link(url: str, pagina: str | None = None) -> dict:
    """Lo que se puede completar del formulario a partir del link. `error` si no se pudo.
    `pagina` permite probar sin internet."""
    url = str(url or "").strip()
    fuente = fuente_aprobada(url)
    if not url.startswith(("http://", "https://")):
        return {"error": "Pegá el link completo, que empiece con https://"}
    if pagina is None:
        try:
            r = requests.get(url, headers=_UA, timeout=12)
            r.raise_for_status()
            pagina = r.text
        except Exception:
            return {"error": "No pude abrir la nota (el sitio no respondió o no deja leerla). Cargala a mano."}
    meta = leer_metadatos(pagina)
    if not meta["titulo"]:
        return {"error": "Abrí la nota pero no encontré el título. Cargala a mano."}
    titulo = _sin_sitio(meta["titulo"], meta["sitio"])
    texto = f"{titulo} {meta['bajada']}"
    activos = activos_mencionados(texto)
    argentina = bool(re.search(r"\bargentin|\bBCRA\b|\bINDEC\b|\bMilei\b|\bCaputo\b|\bMerval\b|\bpesos?\b", texto, re.I))
    return {
        "titulo": titulo,
        "bajada": meta["bajada"],
        "fuente_nombre": (fuente or {}).get("nombre") or meta["sitio"],
        "fuente_url": url,
        "fecha": fecha_corta(meta["fecha"]),
        "activos": activos,
        "alcance": "empresa" if activos else ("pais" if argentina else "global"),
        "paises": "Argentina" if argentina else "",
        "aprobada": bool(fuente),
        "tipo_fuente": "primaria" if (fuente or {}).get("categoria", "").startswith("oficial") else "periodistica",
    }

"""Textos para las páginas públicas del dominio (SEO, GEO y AEO, etapa 1, 15/12).

Streamlit arma todo con JavaScript y Google/las IAs ven una página vacía. Por eso el Worker de Cloudflare
(`cloudflare_worker.js`) sirve en lepofinanzas.com.ar páginas de texto común —las mismas para personas y robots—:
/glosario, /glosario/<término>, /preguntas-frecuentes, /que-es-lepo y /dolar-hoy, más sitemap.xml, robots.txt y llms.txt.

Este archivo arma `web_contenido.json` (lo que el Worker lee de GitHub) con los textos que ya tiene Lepo.
Si cambiás el glosario o las preguntas frecuentes, corré:  python web_seo.py   (un test avisa si quedó desactualizado).
"""
from __future__ import annotations

import json
import re
import unicodedata

ARCHIVO = "web_contenido.json"


def slug(texto: str) -> str:
    """«Dólar MEP» → «dolar-mep»; «CCL (Contado con Liqui)» → «ccl-contado-con-liqui»."""
    t = unicodedata.normalize("NFKD", str(texto)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")


def construir() -> dict:
    from napo_contenido import FAQ, GLOSARIO_AMPLIADO, GLOSARIO_DOLARES, PRENSA_AUTOR, PRENSA_ORIGEN, PRENSA_RESUMEN
    from napo_paginas import terminos_glosario
    from napo_buscador import normalizar
    ampliado = {normalizar(re.sub(r"\s*\(.*?\)", "", k)): v for k, v in GLOSARIO_AMPLIADO.items()}
    terminos, vistos = [], set()
    for termino, definicion in terminos_glosario():
        s = slug(re.sub(r"\s*\(.*?\)", "", termino)) or slug(termino)
        if s in vistos:
            continue
        vistos.add(s)
        extra = ampliado.get(normalizar(re.sub(r"\s*\(.*?\)", "", termino)))
        if extra:  # los más buscados llevan un párrafo más en la web (20/12, SEO)
            definicion = definicion.rstrip() + " " + extra
        terminos.append({"slug": s, "termino": termino, "definicion": definicion})
    return {
        "terminos": terminos,
        "faq": [{"pregunta": p, "respuesta": r} for p, r in FAQ],
        "lepo": {"resumen": PRENSA_RESUMEN, "origen": PRENSA_ORIGEN, "autor": PRENSA_AUTOR},
        "dolares": [{"nombre": n, "explicacion": d} for n, d in GLOSARIO_DOLARES],
    }


def texto_json() -> str:
    return json.dumps(construir(), ensure_ascii=False, indent=1) + "\n"


if __name__ == "__main__":
    with open(ARCHIVO, "w", encoding="utf-8") as f:
        f.write(texto_json())
    print(f"Listo: {ARCHIVO} con {len(construir()['terminos'])} términos.")

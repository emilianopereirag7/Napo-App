"""Buscador general de Lepo: una sola caja, debajo del menú, en todas las secciones.

Viene con sugerencias cargadas (todas las empresas y temas frecuentes) y también acepta texto libre.
Busca en activos (ticker, nombre, sector), en noticias publicadas y en reportes. Sin acentos ni mayúsculas:
«dolar» encuentra «Dólar» y «nvidia» encuentra «Nvidia».
"""
from __future__ import annotations

import html
import re
import unicodedata

import streamlit as st

from napo_config import ACTIVOS

# Temas sugeridos y palabras que también los encuentran
TEMAS = {
    "Dólar": ["dolar", "mep", "ccl", "blue", "tipo de cambio", "cambiario"],
    "Riesgo país": ["riesgo pais", "bonos", "deuda"],
    "Merval": ["merval", "bolsa porteña", "acciones argentinas"],
    "Petróleo y energía": ["petroleo", "energia", "vaca muerta", "gas", "crudo", "wti"],
    "Bancos": ["banco", "bancos", "financiero"],
    "Tecnología": ["tecnologia", "tech", "chips", "semiconductores", "inteligencia artificial", "ia"],
    "Tasas e inflación": ["tasa", "tasas", "inflacion", "fed", "bcra", "ipc"],
    "Resultados de empresas": ["resultados", "balance", "ganancias", "trimestre"],
}
PREFIJO_TEMA = "Tema: "


def normalizar(texto) -> str:
    texto = unicodedata.normalize("NFKD", str(texto or "")).encode("ascii", "ignore").decode().lower()
    return re.sub(r"\s+", " ", texto).strip()


def opciones() -> list[str]:
    """Sugerencias precargadas: temas primero, después cada activo («NVDA · Nvidia»)."""
    return [PREFIJO_TEMA + t for t in TEMAS] + [f"{t} · {a['nombre']}" for t, a in ACTIVOS.items()]


def interpretar(eleccion: str) -> tuple[str, str]:
    """De lo elegido o escrito saca (tipo, valor): («activo», «NVDA») o («texto», «dolar mep»)."""
    eleccion = str(eleccion or "").strip()
    if eleccion.startswith(PREFIJO_TEMA):
        return "texto", eleccion[len(PREFIJO_TEMA):]
    ticker = eleccion.split(" · ")[0].strip().upper().lstrip("$")
    if ticker in ACTIVOS:
        return "activo", ticker
    consulta = normalizar(eleccion)
    for t, a in ACTIVOS.items():  # «nvidia», «mercado libre», «galicia» → el activo
        nombre = normalizar(a["nombre"])
        if consulta and (consulta == nombre or (len(consulta) >= 4 and consulta in nombre)):
            return "activo", t
    return "texto", eleccion


def palabras_de(consulta: str) -> list[str]:
    """La consulta y sus sinónimos (si es un tema conocido)."""
    c = normalizar(consulta)
    for tema, sinonimos in TEMAS.items():
        if c == normalizar(tema) or c in sinonimos:
            return [normalizar(tema)] + sinonimos
    return [c] if c else []


def _contiene(texto: str, palabras: list[str]) -> bool:
    t = normalizar(texto)
    return any(p and re.search(r"\b" + re.escape(p), t) for p in palabras)


def es_tema(consulta: str) -> bool:
    c = normalizar(consulta)
    return any(c == normalizar(t) or c in sin for t, sin in TEMAS.items())


def activos_que_coinciden(consulta: str, limite: int = 10) -> list[str]:
    """Activos que coinciden por ticker, nombre o sector, con palabras completas (así «ia» no encuentra «Galicia»).
    Si la consulta es un tema («Tecnología»), primero van las empresas de ese sector."""
    palabras = palabras_de(consulta)
    por_nombre, por_sector = [], []
    for t, a in ACTIVOS.items():
        if _contiene(a.get("sector", ""), palabras):
            por_sector.append(t)
        elif _contiene(f"{t} {a['nombre']}", palabras):
            por_nombre.append(t)
    orden = por_sector + por_nombre if es_tema(consulta) else por_nombre + por_sector
    return orden[:limite]


def noticias_que_coinciden(eventos: list[dict], consulta: str = "", ticker: str = "", limite: int = 4) -> list[dict]:
    palabras = palabras_de(consulta) if consulta else []
    salida = []
    for e in eventos or []:
        tickers = {str(x).upper() for x in e.get("related_tickers", [])}
        texto = " ".join([str(e.get("title", "")), str(e.get("summary", "")), " ".join(e.get("sectors", []))])
        if (ticker and ticker in tickers) or (palabras and _contiene(texto, palabras)):
            salida.append(e)
    return sorted(salida, key=lambda e: str(e.get("updated_at") or ""), reverse=True)[:limite]


def reportes_que_coinciden(reportes: list[dict] | None, consulta: str = "", ticker: str = "", limite: int = 3) -> list[dict]:
    palabras = palabras_de(consulta) if consulta else []
    salida = []
    for r in reportes or []:
        texto = " ".join(str(r.get(k, "")) for k in ("titular", "contexto", "efecto", "justificacion"))
        if (ticker and r.get("ticker") == ticker) or (palabras and _contiene(texto, palabras)):
            salida.append(r)
    return salida[:limite]


def fila_resultado_html(icono: str, titulo: str, detalle: str) -> str:
    return (f'<div class="napo-bus-fila"><span class="napo-bus-ic">{icono}</span>'
            f'<div><b>{html.escape(titulo)}</b><span>{html.escape(detalle)}</span></div></div>')

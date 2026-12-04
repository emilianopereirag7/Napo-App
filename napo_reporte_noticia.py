"""Reporte en audio de cada noticia de Actualidad (dic-2026: «que todo tenga un reporte en audio»).

Al publicar una noticia en La Cocina se crea solo su reporte (sección Reportes) con la misma información:
titular, resumen como contexto y la fuente. No agrega interpretación ni califica el activo.
Si la noticia no tiene un activo vinculado, el reporte va a un tema: «ARG» (economía argentina) o «GLOBAL».
Para no duplicar, una noticia ya tiene reporte si existe uno con el mismo titular.
"""
from __future__ import annotations

from typing import Any

# Temas para noticias sin activo vinculado: (nombre en pantalla, cómo lo dice la voz)
TEMAS = {
    "ARG": ("Economía argentina", "la economía argentina"),
    "GLOBAL": ("Mercado internacional", "el mercado internacional"),
}


def nombre_tema(ticker: str) -> str:
    return TEMAS.get(str(ticker or "").upper(), ("", ""))[0]


def nombre_hablado_tema(ticker: str) -> str:
    return TEMAS.get(str(ticker or "").upper(), ("", ""))[1]


def _clave(titular: str) -> str:
    return " ".join(str(titular or "").split()).casefold()


def ticker_de_noticia(evento: dict) -> str:
    from napo_config import ACTIVOS

    for t in evento.get("related_tickers") or []:
        if str(t).upper() in ACTIVOS:
            return str(t).upper()
    paises = [str(p).casefold() for p in evento.get("countries") or []]
    return "ARG" if "argentina" in paises else "GLOBAL"


def reporte_desde_noticia(evento: dict) -> dict[str, Any]:
    """Arma el reporte con los datos de la noticia publicada (formato de cargar_actualidad_publicada)."""
    fuentes = []
    for f in evento.get("sources") or []:
        partes = [str(f.get("name") or "").strip(), str(f.get("title") or "").strip(), str(f.get("url") or "").strip()]
        if partes[0]:
            fuentes.append(" — ".join(p for p in partes if p))
    return {
        "ticker": ticker_de_noticia(evento),
        "titular": str(evento.get("title") or "").strip(),
        "contexto": str(evento.get("summary") or "").strip(),
        "efecto": "",
        "impacto": "neutral",  # la base lo exige; Lepo no muestra ni dice calificaciones
        "justificacion": "",
        "fuente": "\n".join(fuentes[:3]),
    }


def noticias_sin_reporte(eventos: list[dict], reportes: list[dict] | None) -> list[dict]:
    hechos = {_clave(r.get("titular")) for r in reportes or []}
    return [e for e in eventos if e.get("title") and not e.get("is_demo") and _clave(e["title"]) not in hechos]


def crear_reporte(evento: dict) -> tuple[bool, str]:
    """Genera la voz y publica el reporte de una noticia. Devuelve (ok, mensaje)."""
    from napo_reportes import generar_audio, guion_audio, publicar_reporte

    rep = reporte_desde_noticia(evento)
    if not rep["titular"]:
        return False, "La noticia no tiene titular."
    audio, aviso = generar_audio(guion_audio(rep))
    if not audio:
        return False, f"No se pudo generar la voz ({aviso}). Probá de nuevo en unos minutos."
    return publicar_reporte(rep, audio)


def crear_reportes_faltantes(ids: list[str] | None = None) -> tuple[int, list[str]]:
    """Crea los reportes de las noticias publicadas que todavía no tienen. Con `ids`, solo de esas.

    Devuelve (cuántos se crearon, [errores]).
    """
    from napo_actualidad_datos import cargar_actualidad_publicada
    from napo_reportes import listar_reportes

    cargar_actualidad_publicada.clear()
    datos = cargar_actualidad_publicada()
    if datos.get("status") != "ok":
        return 0, [datos.get("message") or "No se pudieron leer las noticias publicadas."]
    reportes = listar_reportes(100)
    if reportes is None:
        return 0, ["No se pudieron leer los reportes; no creo nada para no duplicar."]
    pendientes = noticias_sin_reporte(datos.get("events", []), reportes)
    if ids is not None:
        pendientes = [e for e in pendientes if str(e.get("id")) in {str(i) for i in ids}]
    creados, errores = 0, []
    for evento in pendientes:
        ok, msg = crear_reporte(evento)
        if ok:
            creados += 1
        else:
            errores.append(f"«{str(evento.get('title'))[:60]}»: {msg[:200]}")
    return creados, errores

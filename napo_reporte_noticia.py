"""Reporte en audio de cada noticia de Actualidad (dic-2026: «que todo tenga un reporte en audio»).

Al publicar una noticia en La Cocina se crea solo su reporte (sección Reportes) con la misma información:
titular, resumen como contexto y la fuente. No agrega interpretación ni califica el activo.
Si la noticia no tiene un activo vinculado, el reporte va a un tema: «ARG» (economía argentina) o «GLOBAL».
Para no duplicar, una noticia ya tiene reporte si existe uno con el mismo titular.
"""
from __future__ import annotations

from typing import Any

import re

MARCA_POR_QUE = "[Por qué importa]"
MAX_POR_QUE = 500
_PALABRAS_PROHIBIDAS = re.compile(
    r"\b(alcista|bajista|compr[aá]|comprar|vend[eé]|vender|recomend\w*|oportunidad de compra|va a subir|va a bajar)\b",
    re.IGNORECASE)


def error_por_que(texto: str) -> str:
    """Mensaje si «Por qué importa» no cumple las reglas de Lepo; vacío si está bien."""
    texto = str(texto or "").strip()
    if len(texto) > MAX_POR_QUE:
        return f"«Por qué importa» tiene {len(texto)} caracteres y el máximo es {MAX_POR_QUE}."
    m = _PALABRAS_PROHIBIDAS.search(texto)
    if m:
        return (f"«Por qué importa» dice «{m.group(0)}»: Lepo no califica activos ni recomienda. "
                "Explicá a quién afecta y por qué, sin anticipar precios.")
    return ""


def agregar_por_que(nota_interna: str, por_que: str) -> str:
    """Guarda «Por qué importa» dentro de la nota interna (no se publica en la noticia; va al reporte en audio)."""
    por_que = " ".join(str(por_que or "").split())
    nota = str(nota_interna or "").strip()
    return f"{nota}\n\n{MARCA_POR_QUE} {por_que}".strip() if por_que else nota


def extraer_por_que(nota_interna: str) -> str:
    """El «¿Por qué importa?» guardado (una línea: después pueden venir otras marcas, como `[Preparada]`)."""
    for linea in str(nota_interna or "").splitlines():
        if linea.startswith(MARCA_POR_QUE):
            return linea[len(MARCA_POR_QUE):].strip()
    return ""


def reemplazar_por_que(nota_interna: str, por_que: str) -> str:
    """La nota interna con el «¿Por qué importa?» nuevo, sin tocar las demás marcas (hora, título de portada)."""
    resto = "\n".join(l for l in str(nota_interna or "").splitlines() if not l.startswith(MARCA_POR_QUE)).strip()
    return agregar_por_que(resto, por_que)


# Temas para noticias sin activo vinculado: (nombre en pantalla, cómo lo dice la voz)
TEMAS = {
    "ARG": ("Economía argentina", "la economía argentina"),
    "EEUU": ("Estados Unidos", "la economía de Estados Unidos"),
    "GLOBAL": ("Mercado internacional", "el mercado internacional"),
}


def nombre_tema(ticker: str) -> str:
    return TEMAS.get(str(ticker or "").upper(), ("", ""))[0]


def nombre_hablado_tema(ticker: str) -> str:
    return TEMAS.get(str(ticker or "").upper(), ("", ""))[1]


def _clave(titular: str) -> str:
    return " ".join(str(titular or "").split()).casefold()


_GENERICAS = {"grupo", "financiero", "banco", "energia", "holdings", "corporacion", "argentina", "argentinos", "platforms",
              "group", "inc", "bolsas", "mercados", "sociedad", "compania", "central", "transportadora", "valores"}


def _sin_tildes(texto: str) -> str:
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", str(texto or "").casefold()) if unicodedata.category(c) != "Mn")


def empresa_nombrada(titulo: str, candidatos, estricto: bool = False) -> str:
    """El primer activo (de `candidatos`) cuyo ticker o nombre aparece en el titular; vacío si ninguno.

    estricto=True (para buscar fuera de los activos vinculados): solo el ticker exacto o el nombre completo."""
    from napo_config import ACTIVOS
    t = " " + re.sub(r"[^a-z0-9& ]", " ", _sin_tildes(titulo)) + " "
    for ticker in candidatos:
        info = ACTIVOS.get(ticker)
        if not info:
            continue
        nombre = re.sub(r"\s*\(.*?\)", "", _sin_tildes(info["nombre"]))
        claves = {ticker.casefold(), nombre}
        if not estricto:
            claves |= {p for p in re.split(r"[^a-z0-9&]+", nombre) if len(p) >= 4 and p not in _GENERICAS}
        if any(c and f" {c} " in t for c in claves):
            return ticker
    return ""


def ticker_de_noticia(evento: dict) -> str:
    """De quién es el reporte: la empresa nombrada en el titular; si no hay, el país o mercado (nunca una empresa al azar)."""
    from napo_config import ACTIVOS

    relacionados = [str(t).upper() for t in evento.get("related_tickers") or [] if str(t).upper() in ACTIVOS]
    titulo = str(evento.get("title") or "")
    nombrada = empresa_nombrada(titulo, relacionados) or empresa_nombrada(titulo, [t for t in ACTIVOS if len(t) >= 3], estricto=True)
    if nombrada:
        return nombrada
    if evento.get("scope") == "empresa" and relacionados:
        return relacionados[0]
    paises = {_sin_tildes(p) for p in evento.get("countries") or []}
    if "argentina" in paises:
        return "ARG"
    if paises & {"estados unidos", "eeuu", "ee. uu.", "usa"}:
        return "EEUU"
    return "GLOBAL"


def reporte_desde_noticia(evento: dict, por_que: str = "") -> dict[str, Any]:
    """Arma el reporte con los datos de la noticia publicada (formato de cargar_actualidad_publicada).

    `por_que`: «Por qué importa» preparado en La Cocina (interpretación, se rotula como tal en el reporte).
    """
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
        "justificacion": "" if error_por_que(por_que) else str(por_que or "").strip(),
        "fuente": "\n".join(fuentes[:3]),
    }


def noticias_sin_reporte(eventos: list[dict], reportes: list[dict] | None) -> list[dict]:
    hechos = {_clave(r.get("titular")) for r in reportes or []}
    return [e for e in eventos if e.get("title") and not e.get("is_demo") and _clave(e["title"]) not in hechos]


def _por_que_de(ids: list[str]) -> dict[str, str]:
    """{id: «Por qué importa»} leído de la nota interna de cada noticia (no se publica en Actualidad)."""
    if not ids:
        return {}
    try:
        from napo_actualidad_admin import _get
        ok, filas = _get("actualidad_eventos", {"select": "id,notas_editoriales_internas",
                                                "id": "in.(" + ",".join(str(i) for i in ids) + ")"})
    except Exception:
        return {}
    if not ok:
        return {}
    return {str(f.get("id")): extraer_por_que(f.get("notas_editoriales_internas")) for f in filas or []}


def crear_reporte(evento: dict, por_que: str = "") -> tuple[bool, str]:
    """Genera la voz y publica el reporte de una noticia. Devuelve (ok, mensaje)."""
    from napo_reportes import generar_audio, guion_audio, publicar_reporte

    rep = reporte_desde_noticia(evento, por_que)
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
    por_que = _por_que_de([str(e.get("id")) for e in pendientes if e.get("id")])
    creados, errores = 0, []
    for evento in pendientes:
        ok, msg = crear_reporte(evento, por_que.get(str(evento.get("id")), ""))
        if ok:
            creados += 1
        else:
            errores.append(f"«{str(evento.get('title'))[:60]}»: {msg[:200]}")
    return creados, errores


def reportes_a_corregir(eventos: list[dict], reportes: list[dict] | None) -> list[tuple[dict, dict]]:
    """[(noticia, reporte)] de reportes automáticos cuyo tema (empresa o país) no es el correcto."""
    por_titulo = {_clave(r.get("titular")): r for r in reportes or []}
    salida = []
    for e in eventos:
        rep = por_titulo.get(_clave(e.get("title")))
        if rep and str(rep.get("ticker")) != ticker_de_noticia(e):
            salida.append((e, rep))
    return salida


def corregir_reportes(eventos: list[dict], reportes: list[dict] | None) -> tuple[int, list[str]]:
    """Borra y vuelve a crear (con su audio) los reportes con el tema equivocado. Devuelve (cuántos, errores)."""
    from napo_reportes import eliminar_reporte
    pendientes = reportes_a_corregir(eventos, reportes)
    if not pendientes:
        return 0, []
    por_que = _por_que_de([str(e.get("id")) for e, _ in pendientes if e.get("id")])
    hechos, errores = 0, []
    for e, rep in pendientes:
        ok, msg = crear_reporte(e, por_que.get(str(e.get("id")), ""))
        if ok:
            eliminar_reporte(rep["id"])
            hechos += 1
        else:
            errores.append(f"«{str(e.get('title'))[:60]}»: {msg[:160]}")
    return hechos, errores

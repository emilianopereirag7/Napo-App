"""Adaptadores puros entre la salida del Prompt Maestro y el modelo de Actualidad.

Este módulo no accede a Streamlit ni a Supabase. Su responsabilidad es reutilizar
el contenido ya interpretado por napo_reportes.parsear_reporte y completarlo con
metadatos de trazabilidad que no forman parte del reporte táctico tradicional.
"""
from __future__ import annotations

import re
from datetime import date, datetime, timedelta, timezone
from urllib.parse import urlparse

from napo_config import ACTIVOS
from typing import Any

ESTADOS = {
    "en_verificacion", "reportada", "confirmada", "en_desarrollo",
    "actualizada", "desmentida", "retirada",
}
ALCANCES = {"global", "pais", "sector", "empresa", "instrumento"}
IMPORTANCIAS = {"alta", "media", "baja"}
TIPOS_FUENTE = {"primaria", "periodistica", "mercado"}
TIPOS_VINCULO = {"directo", "transversal", "referencia", "benchmark"}
RELEVANCIAS = {"alta", "media", "baja"}

_URL_RE = re.compile(r"https?://[^\s<>\]\[()]+", re.IGNORECASE)


def extraer_url_fuente(texto: str) -> str:
    """Devuelve la primera URL explícita de la línea Fuente, si existe."""
    match = _URL_RE.search(str(texto or ""))
    if not match:
        return ""
    return match.group(0).rstrip(".,;:)")


def limpiar_nombre_fuente(texto: str) -> str:
    """Quita etiquetas y URLs de la línea Fuente para sugerir el nombre del medio."""
    valor = str(texto or "").strip()
    valor = re.sub(r"^\s*fuente(?:\s+oficial)?\s*:\s*", "", valor, flags=re.IGNORECASE)
    valor = _URL_RE.sub("", valor)
    valor = valor.strip(" \t-–—|,;:.")
    return valor[:180]


def dominio_de_url(url: str) -> str:
    parsed = urlparse(str(url or "").strip())
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        return ""
    return parsed.netloc.lower().removeprefix("www.")


def _lista_comas(valor: Any) -> list[str]:
    salida = []
    vistos = set()
    for item in str(valor or "").split(","):
        limpio = item.strip()
        clave = limpio.casefold()
        if limpio and clave not in vistos:
            vistos.add(clave)
            salida.append(limpio)
    return salida


def parsear_activos_extra(texto: str, ticker_principal: str) -> tuple[list[dict[str, str]], list[str]]:
    """Parsea activos extra en líneas TICKER | justificación [| tipo | relevancia].

    Formatos aceptados:
      TICKER | justificación
      TICKER | tipo_vinculo | relevancia | justificación
    El ticker principal del Prompt Maestro se agrega automáticamente.
    """
    principal = re.sub(r"[^A-Za-z0-9.\-^]", "", str(ticker_principal or "")).upper()[:24]
    if not principal:
        return [], ["El reporte no contiene un ticker principal válido."]

    activos = [{
        "ticker": principal,
        "nombre_activo": "",
        "mercado": "",
        "tipo_vinculo": "directo",
        "relevancia": "alta",
        "justificacion": "Activo principal indicado en el reporte táctico.",
    }]
    vistos = {principal}
    errores: list[str] = []

    for numero, linea in enumerate(str(texto or "").splitlines(), start=1):
        linea = linea.strip()
        if not linea:
            continue
        partes = [parte.strip() for parte in linea.split("|")]
        ticker = re.sub(r"[^A-Za-z0-9.\-^]", "", partes[0]).upper()[:24]
        if not ticker:
            errores.append(f"Línea {numero}: ticker inválido.")
            continue
        if ticker in vistos:
            errores.append(f"Línea {numero}: ticker repetido ({ticker}).")
            continue
        if len(partes) == 2:
            tipo, relevancia, justificacion = "directo", "media", partes[1]
        elif len(partes) == 4:
            tipo, relevancia, justificacion = partes[1].lower(), partes[2].lower(), partes[3]
        else:
            errores.append(f"Línea {numero}: usá TICKER | justificación o TICKER | tipo | relevancia | justificación.")
            continue
        if tipo not in TIPOS_VINCULO:
            errores.append(f"Línea {numero}: tipo de vínculo inválido ({tipo}).")
            continue
        if relevancia not in RELEVANCIAS:
            errores.append(f"Línea {numero}: relevancia inválida ({relevancia}).")
            continue
        if not justificacion:
            errores.append(f"Línea {numero}: falta la justificación editorial.")
            continue
        vistos.add(ticker)
        activos.append({
            "ticker": ticker,
            "nombre_activo": "",
            "mercado": "",
            "tipo_vinculo": tipo,
            "relevancia": relevancia,
            "justificacion": justificacion,
        })
    return activos, errores



def armar_fuentes_adicionales(fuentes: Any) -> tuple[list[dict[str, str]], list[str]]:
    """Normaliza hasta dos fuentes de contraste para guardar en el modelo editorial.

    Recibe fuentes ya parseadas por napo_ia_reportes; la primera fuente se envía
    como p_fuente y esta función procesa las restantes.
    """
    salida: list[dict[str, str]] = []
    errores: list[str] = []
    if fuentes is None:
        return salida, errores
    if not isinstance(fuentes, list):
        return [], ["Las fuentes adicionales deben ser una lista."]

    for indice, fuente in enumerate(fuentes[:2], start=2):
        if not isinstance(fuente, dict):
            errores.append(f"La fuente adicional {indice} tiene un formato inválido.")
            continue
        tipo = str(fuente.get("tipo") or "").strip().lower()
        nombre = str(fuente.get("nombre") or "").strip()
        titulo = str(fuente.get("titulo") or "").strip()
        url = str(fuente.get("url") or "").strip()
        fecha = str(fuente.get("fecha_publicacion") or "fecha no informada").strip()
        respalda = str(fuente.get("respalda") or "").strip()
        dominio = dominio_de_url(url)
        if tipo not in TIPOS_FUENTE or not nombre or not titulo or not dominio or not respalda:
            errores.append(
                f"La fuente adicional {indice} está incompleta (tipo, nombre, título, URL o afirmación respaldada)."
            )
            continue
        nota = f"Fecha de publicación: {fecha}. Respalda: {respalda}"[:1800]
        salida.append({
            "tipo_fuente": tipo,
            "nombre_fuente": nombre[:200],
            "titulo_original": titulo[:500],
            "url": url,
            "dominio": dominio,
            "idioma": "",
            "nota_verificacion": nota,
            "funcion": "corroboracion",
            "nota_editorial": respalda[:1200],
        })
    if len(fuentes) > 3:
        errores.append("Lepo admite hasta tres fuentes principales por reporte.")
    return salida, errores

def armar_payload_desde_reporte(reporte: dict[str, Any], metadata: dict[str, Any]) -> tuple[dict[str, Any] | None, list[str]]:
    """Construye el payload exacto de la RPC v10 desde el reporte ya parseado."""
    errores: list[str] = []
    ticker = re.sub(r"[^A-Za-z0-9.\-^]", "", str(reporte.get("ticker") or "")).upper()[:24]
    titular = str(reporte.get("titular") or "").strip()
    contexto = str(reporte.get("contexto") or "").strip()
    efecto = str(reporte.get("efecto") or "").strip()
    justificacion = str(reporte.get("justificacion") or "").strip()

    if not ticker:
        errores.append("El reporte necesita un ticker para vincular el acontecimiento.")
    if not titular:
        errores.append("El reporte necesita un titular.")
    if not (contexto or efecto):
        errores.append("El reporte necesita contexto o efecto para crear el acontecimiento.")

    tipo_fuente = str(metadata.get("tipo_fuente") or "periodistica").strip().lower()
    alcance = str(metadata.get("alcance") or "empresa").strip().lower()
    estado = str(metadata.get("estado") or "en_verificacion").strip().lower()
    importancia = str(metadata.get("importancia") or "media").strip().lower()
    fuente_nombre = str(metadata.get("fuente_nombre") or limpiar_nombre_fuente(reporte.get("fuente", ""))).strip()
    fuente_titulo = str(metadata.get("fuente_titulo") or "").strip()
    fuente_url = str(metadata.get("fuente_url") or extraer_url_fuente(reporte.get("fuente", ""))).strip()
    dominio = dominio_de_url(fuente_url)

    if tipo_fuente not in TIPOS_FUENTE:
        errores.append("Seleccioná un tipo de fuente válido.")
    if alcance not in ALCANCES:
        errores.append("Seleccioná un alcance válido.")
    if estado not in ESTADOS:
        errores.append("Seleccioná un estado editorial válido.")
    if importancia not in IMPORTANCIAS:
        errores.append("Seleccioná una importancia válida.")
    if not fuente_nombre:
        errores.append("Completá el nombre del medio o entidad que publicó la fuente.")
    if not fuente_titulo:
        errores.append("Completá el título original de la publicación fuente. No lo inventamos a partir del titular Lepo.")
    if not dominio:
        errores.append("Completá una URL original válida (http:// o https://).")

    activos, errores_activos = parsear_activos_extra(metadata.get("activos_extra", ""), ticker)
    errores.extend(errores_activos)
    if errores:
        return None, errores

    resumen_editorial = str(metadata.get("resumen_actual") or "").strip()
    resumen_partes = [x for x in (contexto, efecto) if x]
    resumen = resumen_editorial or "\n\n".join(resumen_partes)
    detalle_partes = []
    if contexto:
        detalle_partes.append("Contexto: " + contexto)
    if efecto:
        detalle_partes.append("Efecto en la acción: " + efecto)
    if justificacion:  # sin calificación alcista/bajista: Lepo no califica activos
        detalle_partes.append("Por qué importa: " + justificacion)
    detalle = "\n\n".join(detalle_partes)

    nota_fuente = str(metadata.get("nota_fuente") or "").strip()
    nota_interna = str(metadata.get("nota_interna") or "").strip()
    idioma = str(metadata.get("idioma") or "es-AR").strip()

    payload = {
        "p_evento": {
            "titular": titular,
            "resumen_actual": resumen,
            "alcance": alcance,
            "paises": _lista_comas(metadata.get("paises", "")),
            "sectores": _lista_comas(metadata.get("sectores", "")),
            "estado_editorial": estado,
            "vigencia": "activa",
            "importancia": importancia,
            "idioma_redaccion": idioma,
            "origen_ingesta": "manual",
            "notas_editoriales_internas": nota_interna,
        },
        "p_fuente": {
            "tipo_fuente": tipo_fuente,
            "nombre_fuente": fuente_nombre,
            "titulo_original": fuente_titulo,
            "url": fuente_url,
            "dominio": dominio,
            "idioma": idioma,
            "nota_verificacion": nota_fuente,
            "funcion": "fuente_inicial",
            "nota_editorial": nota_fuente,
        },
        "p_actualizacion": {
            "tipo_cambio": "publicacion_inicial",
            "titulo": "Publicación inicial",
            "detalle": detalle,
            "estado_resultante": estado,
            "vigencia_resultante": "activa",
            "nota_editorial_interna": nota_interna,
        },
        "p_activos": activos,
    }
    return payload, []


# ---------------------------------------------------------------------------
# Noticias macro (sin ticker): solo acontecimientos, sin reporte táctico ni audio
# ---------------------------------------------------------------------------

ALCANCES_MACRO = ("global", "pais", "sector", "empresa")


MAX_RESUMEN_MACRO = 1200   # unas 3-4 oraciones: resumen propio, no el texto de la nota original
MAX_ACTIVOS_MACRO = 8
_TZ_ARG = timezone(timedelta(hours=-3))


def parsear_fecha_hecho(texto: Any, hoy: date | None = None) -> tuple[str | None, str | None]:
    """Convierte la fecha del hecho (AAAA-MM-DD, DD/MM/AAAA o DD-MM-AAAA) a ISO con hora argentina.

    Devuelve (iso, None), (None, None) si está vacía o (None, error) si no es válida.
    Se guarda al mediodía de Argentina para que no cambie de día al convertir husos horarios.
    """
    valor = str(texto or "").strip()
    if not valor:
        return None, None
    fecha = None
    for formato in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
        try:
            fecha = datetime.strptime(valor, formato).date()
            break
        except ValueError:
            continue
    if fecha is None:
        return None, "La fecha del hecho no es válida. Usá DD/MM/AAAA, por ejemplo 20/11/2026."
    limite = hoy or datetime.now(_TZ_ARG).date()
    if fecha > limite:
        return None, "La fecha del hecho no puede ser futura."
    return f"{fecha.isoformat()}T12:00:00-03:00", None


def parsear_activos_macro(texto: Any) -> tuple[list[dict[str, str]], list[str]]:
    """Activos relacionados opcionales de una noticia macro, una línea por activo.

    Formatos: TICKER | justificación   o   TICKER | tipo | relevancia | justificación.
    Sin ticker principal: el vínculo por defecto es «transversal» y de relevancia media.
    La justificación es obligatoria: compartir sector no alcanza para vincular un activo.
    """
    activos: list[dict[str, str]] = []
    vistos: set[str] = set()
    errores: list[str] = []
    for numero, linea in enumerate(str(texto or "").splitlines(), start=1):
        linea = linea.strip()
        if not linea:
            continue
        partes = [parte.strip() for parte in linea.split("|")]
        ticker = re.sub(r"[^A-Za-z0-9.\-^]", "", partes[0]).upper()[:24]
        if not ticker:
            errores.append(f"Activo, línea {numero}: ticker inválido.")
            continue
        if ticker in vistos:
            errores.append(f"Activo, línea {numero}: ticker repetido ({ticker}).")
            continue
        if len(partes) == 2:
            tipo, relevancia, justificacion = "transversal", "media", partes[1]
        elif len(partes) == 4:
            tipo, relevancia, justificacion = partes[1].lower(), partes[2].lower(), partes[3]
        else:
            errores.append(f"Activo, línea {numero}: usá TICKER | justificación o TICKER | tipo | relevancia | justificación.")
            continue
        if tipo not in TIPOS_VINCULO:
            errores.append(f"Activo, línea {numero}: tipo de vínculo inválido ({tipo}).")
            continue
        if relevancia not in RELEVANCIAS:
            errores.append(f"Activo, línea {numero}: relevancia inválida ({relevancia}).")
            continue
        if not justificacion:
            errores.append(f"Activo, línea {numero}: falta la justificación editorial.")
            continue
        vistos.add(ticker)
        activos.append({
            "ticker": ticker, "nombre_activo": "", "mercado": "",
            "tipo_vinculo": tipo, "relevancia": relevancia, "justificacion": justificacion[:800],
        })
    if len(activos) > MAX_ACTIVOS_MACRO:
        errores.append(f"Se admiten hasta {MAX_ACTIVOS_MACRO} activos relacionados por noticia.")
    return activos, errores


def armar_activos_seleccionados(
    tickers: Any, justificacion: Any, tipo: Any = "directo", relevancia: Any = "media",
) -> tuple[list[dict[str, str]], list[str]]:
    """Activos elegidos de la lista oficial de Lepo (selector), con una justificación común.

    Solo se aceptan tickers que existen en Lepo, así el vínculo coincide siempre con «Mis activos».
    """
    elegidos = [str(t).strip().upper() for t in (tickers or []) if str(t).strip()]
    if not elegidos:
        return [], []
    errores: list[str] = []
    justificacion = str(justificacion or "").strip()
    tipo = str(tipo or "directo").strip().lower()
    relevancia = str(relevancia or "media").strip().lower()
    if not justificacion:
        errores.append("Explicá en una línea por qué se relacionan los activos elegidos.")
    if tipo not in TIPOS_VINCULO:
        errores.append("Seleccioná un tipo de vínculo válido.")
    if relevancia not in RELEVANCIAS:
        errores.append("Seleccioná una relevancia válida.")
    desconocidos = [t for t in elegidos if t not in ACTIVOS]
    if desconocidos:
        errores.append("Hay activos que no están en Lepo: " + ", ".join(desconocidos) + ".")
    if len(set(elegidos)) > MAX_ACTIVOS_MACRO:
        errores.append(f"Se admiten hasta {MAX_ACTIVOS_MACRO} activos relacionados por noticia.")
    if errores:
        return [], errores
    unicos = list(dict.fromkeys(elegidos))
    return [{
        "ticker": t, "nombre_activo": ACTIVOS[t]["nombre"], "mercado": "",
        "tipo_vinculo": tipo, "relevancia": relevancia, "justificacion": justificacion[:800],
    } for t in unicos], []


def armar_payload_macro(datos: dict[str, Any]) -> tuple[dict[str, Any] | None, list[str]]:
    """Construye el payload de la RPC v10 para una noticia macro sin ticker.

    A diferencia de armar_payload_desde_reporte, no exige ticker ni crea activos
    vinculados: el alcance (global, país o sector) define dónde se muestra.
    Devuelve (payload, []) si es válido o (None, errores) si no.
    """
    errores: list[str] = []
    titular = str(datos.get("titular") or "").strip()
    resumen = str(datos.get("resumen") or "").strip()
    alcance = str(datos.get("alcance") or "").strip().lower()
    paises = _lista_comas(datos.get("paises", ""))
    sectores = _lista_comas(datos.get("sectores", ""))
    estado = str(datos.get("estado") or "en_verificacion").strip().lower()
    importancia = str(datos.get("importancia") or "media").strip().lower()
    tipo_fuente = str(datos.get("tipo_fuente") or "periodistica").strip().lower()
    fuente_nombre = str(datos.get("fuente_nombre") or "").strip()
    fuente_titulo = str(datos.get("fuente_titulo") or "").strip()
    fuente_url = str(datos.get("fuente_url") or "").strip()
    nota_fuente = str(datos.get("nota_fuente") or "").strip()
    nota_interna = str(datos.get("nota_interna") or "").strip()
    from napo_reporte_noticia import agregar_por_que, error_por_que
    error_pq = error_por_que(datos.get("por_que_importa"))
    nota_interna = agregar_por_que(nota_interna, datos.get("por_que_importa"))
    if datos.get("preparado_en") and "[Preparada]" not in nota_interna:  # para ordenar por cuándo pasó (ver extraer_preparada)
        nota_interna = (nota_interna + "\n" if nota_interna else "") + f"[Preparada] {str(datos['preparado_en'])[:40]}"
    idioma = str(datos.get("idioma") or "es-AR").strip()
    dominio = dominio_de_url(fuente_url)
    fecha_hecho, error_fecha = parsear_fecha_hecho(datos.get("fecha_hecho"))
    activos, errores_activos = parsear_activos_macro(datos.get("activos", ""))
    elegidos, errores_elegidos = armar_activos_seleccionados(
        datos.get("activos_tickers"), datos.get("activos_justificacion"),
        datos.get("activos_tipo", "directo"), datos.get("activos_relevancia", "media"),
    )
    errores_activos = errores_activos + errores_elegidos
    ya = {a["ticker"] for a in elegidos}
    activos = elegidos + [a for a in activos if a["ticker"] not in ya]
    if error_fecha:
        errores.append(error_fecha)
    errores.extend(errores_activos)
    if error_pq:
        errores.append(error_pq)

    if not titular:
        errores.append("La noticia necesita un titular.")
    if not resumen:
        errores.append("La noticia necesita un resumen.")
    elif len(resumen) > MAX_RESUMEN_MACRO:
        errores.append(
            f"El resumen tiene {len(resumen)} caracteres y el máximo es {MAX_RESUMEN_MACRO}. "
            "Resumilo con tus palabras en pocas oraciones y dejá el detalle en la fuente original."
        )
    if alcance not in ALCANCES_MACRO:
        errores.append("Elegí el alcance: global, país o sector.")
    if alcance == "pais" and not paises:
        errores.append("Una noticia de alcance país necesita al menos un país.")
    if alcance == "sector" and not sectores:
        errores.append("Una noticia de alcance sector necesita al menos un sector.")
    if alcance == "empresa" and not activos and not errores_activos:
        errores.append("Una noticia de alcance empresa necesita al menos un activo relacionado.")
    if estado not in ESTADOS:
        errores.append("Seleccioná un estado editorial válido.")
    if importancia not in IMPORTANCIAS:
        errores.append("Seleccioná una importancia válida.")
    if tipo_fuente not in TIPOS_FUENTE:
        errores.append("Seleccioná un tipo de fuente válido.")
    if not fuente_nombre:
        errores.append("Completá el nombre del medio o entidad que publicó la fuente.")
    if not fuente_titulo:
        errores.append("Completá el título original de la publicación fuente. No lo inventamos a partir del titular Lepo.")
    if not dominio:
        errores.append("Completá una URL original válida (http:// o https://).")
    else:
        from napo_fuentes import error_fuente
        if error_fuente(fuente_url):
            errores.append(error_fuente(fuente_url))
    if errores:
        return None, errores

    return {
        "p_evento": {
            "titular": titular[:300],
            "resumen_actual": resumen,
            "alcance": alcance,
            "paises": paises,
            "sectores": sectores,
            "estado_editorial": estado,
            "vigencia": "activa",
            "importancia": importancia,
            "idioma_redaccion": idioma,
            "origen_ingesta": "manual",
            "notas_editoriales_internas": nota_interna,
            # La RPC v10 ignora esta clave; napo_actualidad_admin la guarda con un PATCH posterior.
            **({"fecha_acontecimiento": fecha_hecho} if fecha_hecho else {}),
        },
        "p_fuente": {
            "tipo_fuente": tipo_fuente,
            "nombre_fuente": fuente_nombre[:180],
            "titulo_original": fuente_titulo[:300],
            "url": fuente_url,
            "dominio": dominio,
            "idioma": idioma,
            "nota_verificacion": nota_fuente,
            "funcion": "fuente_inicial",
            "nota_editorial": nota_fuente,
        },
        "p_actualizacion": {
            "tipo_cambio": "publicacion_inicial",
            "titulo": "Publicación inicial",
            "detalle": resumen,
            "estado_resultante": estado,
            "vigencia_resultante": "activa",
            "nota_editorial_interna": nota_interna,
        },
        "p_activos": activos,
    }, []


def _sin_tildes_simple(texto) -> str:
    """minúsculas y sin tildes (para buscar nombres dentro de un texto)."""
    import unicodedata
    t = unicodedata.normalize("NFKD", str(texto or "").lower())
    return "".join(c for c in t if not unicodedata.combining(c))

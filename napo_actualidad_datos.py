"""Lectura del modelo editorial v9 de Actualidad desde Supabase.

Solo expone acontecimientos publicables y aprobados. No escribe ni modifica datos.
La carga está cacheada brevemente para evitar consultar Supabase en cada rerun.
"""

from __future__ import annotations

import base64
import json
import re
from typing import Any

import requests

import streamlit as st

from napo_secretos import secreto

ORDEN_VINCULO = {"directo": 0, "benchmark": 1, "referencia": 1, "transversal": 2}

TABLAS = {
    "eventos": "actualidad_eventos",
    "actualizaciones": "actualidad_actualizaciones",
    "fuentes": "actualidad_fuentes",
    "evento_fuentes": "actualidad_evento_fuentes",
    "actualizacion_fuentes": "actualidad_actualizacion_fuentes",
    "activos": "actualidad_evento_activos",
}

TIPOS_FUENTE = {
    "primaria": "Primaria",
    "periodistica": "Periodística",
    "mercado": "Mercado",
}


def _rol_jwt(clave: str) -> str | None:
    """Lee el claim role de un JWT legacy sin mostrar ni registrar el token.

    Esto solo identifica el tipo de credencial configurada; Supabase valida
    realmente la firma y los permisos en cada petición.
    """
    partes = str(clave or "").split(".")
    if len(partes) != 3:
        return None
    try:
        payload = partes[1] + "=" * (-len(partes[1]) % 4)
        datos = json.loads(base64.urlsafe_b64decode(payload.encode("ascii")))
        return str(datos.get("role", "")) or None
    except Exception:
        return None


def credencial_backend_configurada(clave: str | None = None) -> bool:
    """True si la clave privada de backend ya configurada para la API es una credencial backend.

    Se usa SUPABASE_API_KEY (la clave privada de backend del usuario) para no
    elevar accidentalmente los permisos de los demás módulos que usan SUPABASE_KEY.
    """
    clave = secreto("SUPABASE_API_KEY") if clave is None else str(clave or "").strip()
    if clave.startswith("sb_secret_"):
        return True
    if clave.startswith("eyJ"):
        return _rol_jwt(clave) == "service_role"
    return False


def _in_filter(ids: list[str]) -> str:
    """Construye el filtro PostgREST in.(...) para UUIDs ya obtenidos de la DB."""
    seguros = [str(x) for x in ids if re.fullmatch(r"[0-9a-fA-F-]{36}", str(x))]
    return f"in.({','.join(seguros)})" if seguros else "in.()"


def _pedir_lista(tabla: str, params: dict[str, str], timeout: int = 15) -> tuple[bool, list[dict[str, Any]] | str]:
    """Lee una tabla v9 usando la credencial privada configurada en SUPABASE_API_KEY."""
    base = secreto("SUPABASE_URL").rstrip("/")
    clave = secreto("SUPABASE_API_KEY")
    if not base or not clave:
        return False, "Faltan SUPABASE_URL o SUPABASE_API_KEY en Streamlit Secrets."

    headers = {"apikey": clave, "Accept": "application/json"}
    # Las claves JWT legacy requieren también Authorization: Bearer.
    # Las nuevas sb_secret_ se envían solamente mediante apikey.
    if clave.startswith("eyJ"):
        headers["Authorization"] = f"Bearer {clave}"

    try:
        respuesta = requests.get(
            f"{base}/rest/v1/{tabla}",
            headers=headers,
            params=params,
            timeout=timeout,
        )
    except requests.RequestException as error:
        return False, f"No se pudo conectar con Supabase ({type(error).__name__})."

    if respuesta.status_code >= 400:
        return False, f"Supabase respondió {respuesta.status_code}: {respuesta.text[:200]}"
    if not respuesta.content:
        return True, []
    try:
        resultado = respuesta.json()
    except ValueError:
        return False, "Supabase devolvió una respuesta que no es JSON válido."
    if resultado is None:
        return True, []
    if not isinstance(resultado, list):
        return False, "La respuesta de Supabase no tuvo el formato esperado."
    return True, resultado


def _mensaje_error(resultado: str) -> str:
    """Traduce errores técnicos a mensajes seguros para la interfaz."""
    texto = str(resultado or "")
    match = re.search(r"respondió (\d{3})", texto)
    codigo = match.group(1) if match else None
    if codigo in {"401", "403"}:
        return (
            "Supabase rechazó la credencial o los permisos. Revisá que "
            "SUPABASE_API_KEY sea la clave secreta de backend "
            "(sb_secret_) o la antigua service_role, y que la migración v9 esté aplicada."
        )
    if codigo == "404" or "PGRST205" in texto or "PGRST204" in texto:
        return (
            "Supabase no encontró una tabla o columna del modelo v9. "
            "Revisá que la migración de Actualidad esté aplicada y que el esquema public esté actualizado."
        )
    if codigo:
        return f"No se pudo consultar Actualidad en Supabase (HTTP {codigo})."
    return "No se pudo consultar Actualidad en Supabase. Revisá la conexión y los Secrets del servidor."


def falta_columna_imagen(error) -> bool:
    """True si Supabase rechazó la consulta porque todavía no existe la columna de imagen (falta la migración v12)."""
    texto = str(error or "")
    return "imagen_" in texto and ("42703" in texto or "PGRST204" in texto or "does not exist" in texto or "Could not find" in texto)


def _tipo_fuente(tipo: str) -> str:
    return TIPOS_FUENTE.get(str(tipo or "").lower(), "Fuente")


def normalizar_registros(
    filas_eventos: list[dict],
    filas_actualizaciones: list[dict],
    filas_fuentes: list[dict],
    filas_evento_fuentes: list[dict],
    filas_actualizacion_fuentes: list[dict],
    filas_activos: list[dict],
) -> list[dict]:
    """Convierte las seis tablas relacionadas al contrato que renderiza la UI."""
    fuentes = {}
    for fila in filas_fuentes or []:
        fuente_id = str(fila.get("id", ""))
        if not fuente_id:
            continue
        fuentes[fuente_id] = {
            "id": fuente_id,
            "type": _tipo_fuente(fila.get("tipo_fuente")),
            "name": str(fila.get("nombre_fuente") or "Fuente sin nombre"),
            "title": str(fila.get("titulo_original") or ""),
            "url": fila.get("url"),
            "domain": str(fila.get("dominio") or ""),
            "published_at": fila.get("publicado_en"),
            "source_status": str(fila.get("estado_fuente") or "activa"),
        }

    fuentes_evento: dict[str, list[dict]] = {}
    for relacion in filas_evento_fuentes or []:
        if not relacion.get("vigente", True):
            continue
        evento_id = str(relacion.get("evento_id", ""))
        fuente = fuentes.get(str(relacion.get("fuente_id", "")))
        if evento_id and fuente:
            item = dict(fuente)
            item["function"] = str(relacion.get("funcion") or "contexto")
            item["note"] = str(relacion.get("nota_editorial") or "")
            fuentes_evento.setdefault(evento_id, []).append(item)

    fuentes_update: dict[str, list[dict]] = {}
    for relacion in filas_actualizacion_fuentes or []:
        actualizacion_id = str(relacion.get("actualizacion_id", ""))
        fuente = fuentes.get(str(relacion.get("fuente_id", "")))
        if actualizacion_id and fuente:
            item = dict(fuente)
            item["function"] = str(relacion.get("funcion") or "contexto")
            item["note"] = str(relacion.get("nota_editorial") or "")
            fuentes_update.setdefault(actualizacion_id, []).append(item)

    actualizaciones_por_evento: dict[str, list[dict]] = {}
    for fila in filas_actualizaciones or []:
        evento_id = str(fila.get("evento_id", ""))
        actualizacion_id = str(fila.get("id", ""))
        if not evento_id or not actualizacion_id:
            continue
        actualizaciones_por_evento.setdefault(evento_id, []).append({
            "id": actualizacion_id,
            "at": fila.get("creado_en") or fila.get("fecha_informacion"),
            "status": str(fila.get("estado_resultante") or "en_verificacion"),
            "title": str(fila.get("titulo") or "Actualización"),
            "detail": str(fila.get("detalle") or ""),
            "source_ids": [x["id"] for x in fuentes_update.get(actualizacion_id, [])],
            "sources": fuentes_update.get(actualizacion_id, []),
            "change_type": str(fila.get("tipo_cambio") or "otro"),
            "validity": str(fila.get("vigencia_resultante") or "activa"),
        })

    tickers_por_evento: dict[str, list[str]] = {}
    prioridad: dict[tuple[str, str], int] = {}
    for fila in filas_activos or []:
        if not fila.get("vigente", True):
            continue
        evento_id = str(fila.get("evento_id", ""))
        ticker = str(fila.get("ticker", "")).strip().upper()
        if evento_id and ticker:
            tickers_por_evento.setdefault(evento_id, []).append(ticker)
            prioridad[(evento_id, ticker)] = ORDEN_VINCULO.get(str(fila.get("tipo_vinculo") or ""), 1)

    salida = []
    for fila in filas_eventos or []:
        evento_id = str(fila.get("id", ""))
        if not evento_id:
            continue
        # La consulta de Supabase ya entrega las actualizaciones en orden
        # cronológico descendente; preservamos ese orden sin comparar strings
        # de timestamps que podrían tener offsets distintos.
        updates = actualizaciones_por_evento.get(evento_id, [])
        # Primero los vinculados de lleno: son los que se ven como logos en la tarjeta.
        tickers = sorted(set(tickers_por_evento.get(evento_id, [])),
                         key=lambda t: (prioridad.get((evento_id, t), 1), t))
        salida.append({
            "id": evento_id,
            "title": str(fila.get("titular") or "Sin título"),
            "summary": str(fila.get("resumen_actual") or ""),
            "scope": str(fila.get("alcance") or "empresa"),
            "countries": list(fila.get("paises") or []),
            "sectors": list(fila.get("sectores") or []),
            "related_tickers": tickers,
            "status": str(fila.get("estado_editorial") or "en_verificacion"),
            "validity": str(fila.get("vigencia") or "activa"),
            "importance": str(fila.get("importancia") or "media"),
            "home_title": extraer_titulo_portada(fila.get("notas_editoriales_internas")),  # de la nota interna solo salen
            "why": _por_que(fila.get("notas_editoriales_internas")),
            "posts": extraer_posteos(fila.get("notas_editoriales_internas")),
            "video": extraer_video(fila.get("notas_editoriales_internas")),  # 28/12: Short de YouTube de la noticia  # el título de portada y «¿Por qué importa?» (ya público en el reporte)
            "created_at": fila.get("publicado_en") or fila.get("creado_en"),
            "event_date": fila.get("fecha_acontecimiento"),
            "updated_at": fila.get("actualizado_en") or fila.get("creado_en"),
            "sort_at": extraer_preparada(fila.get("notas_editoriales_internas")) or fila.get("creado_en"),
            "sources": fuentes_evento.get(evento_id, []),
            "updates": updates,
            "image_url": fila.get("imagen_url") or None,
            "image_credit": str(fila.get("imagen_credito") or ""),
            "is_demo": False,
        })

    # La consulta de acontecimientos ya viene ordenada por actualizado_en DESC.
    return sin_repetidas(salida)


def sin_repetidas(eventos: list[dict]) -> list[dict]:
    """Si la misma noticia se publicó dos veces (mismo titular), se muestra una sola: la más reciente."""
    vistos, salida = set(), []
    for e in eventos:
        clave = " ".join(str(e.get("title") or "").casefold().split())
        if clave and clave in vistos:
            continue
        vistos.add(clave)
        salida.append(e)
    return salida


# Título de portada (dic-2026): un titular más corto solo para Inicio. Se guarda en la nota interna, en la primera
# línea, tras la marca (sin cambiar tablas). Adentro de la noticia, en Actualidad y en el audio queda el titular completo.
MARCA_POSTEO = "[Posteo X]"  # 15/12: posteos de X (Twitter) incrustados en la página de la noticia
_POSTEO_X = re.compile(r"^https?://(?:www\.|mobile\.)?(?:x|twitter)\.com/(\w{1,15})/status/(\d{5,25})", re.I)


def posteo_valido(url: str) -> str:
    """El link limpio de un posteo de X («https://x.com/usuario/status/123»), o vacío si no es un posteo."""
    m = _POSTEO_X.match(str(url or "").strip())
    return f"https://x.com/{m.group(1)}/status/{m.group(2)}" if m else ""


def extraer_posteos(nota: Any) -> list[str]:
    return [l[len(MARCA_POSTEO):].strip() for l in str(nota or "").splitlines() if l.startswith(MARCA_POSTEO)][:3]


def poner_posteos(nota: Any, urls: list[str]) -> str:
    """La nota interna con los posteos nuevos (reemplaza los anteriores; como mucho 3, solo links válidos)."""
    resto = [l for l in str(nota or "").splitlines() if not l.startswith(MARCA_POSTEO)]
    limpios = list(dict.fromkeys(u for u in (posteo_valido(x) for x in urls) if u))[:3]
    return "\n".join(resto + [f"{MARCA_POSTEO} {u}" for u in limpios]).strip()


MARCA_VIDEO = "[Video YouTube]"  # 28/12: un Short o video de YouTube que se ve adentro de la página de la noticia
_ID_YT = re.compile(r"(?:youtube\.com/(?:watch\?(?:.*&)?v=|shorts/|embed/|live/)|youtu\.be/)([A-Za-z0-9_-]{11})")


def video_valido(url: str) -> str:
    """El link limpio de un video de YouTube (los Shorts quedan como /shorts/ID, el resto como watch?v=ID), o vacío."""
    texto = str(url or "").strip()
    m = _ID_YT.search(texto)
    if not m or not re.match(r"^https?://(?:www\.|m\.)?(?:youtube\.com|youtu\.be)/", texto, re.I):
        return ""
    return (f"https://www.youtube.com/shorts/{m.group(1)}" if "/shorts/" in texto
            else f"https://www.youtube.com/watch?v={m.group(1)}")


def extraer_video(nota: Any) -> str:
    for linea in str(nota or "").splitlines():
        if linea.startswith(MARCA_VIDEO):
            return video_valido(linea[len(MARCA_VIDEO):])
    return ""


def poner_video(nota: Any, url: str) -> str:
    """La nota interna con el video nuevo (reemplaza el anterior; vacío o link inválido = lo saca)."""
    resto = [l for l in str(nota or "").splitlines() if not l.startswith(MARCA_VIDEO)]
    limpio = video_valido(url)
    return "\n".join(resto + ([f"{MARCA_VIDEO} {limpio}"] if limpio else [])).strip()


MARCA_PORTADA = "[Título de portada]"
MAX_TITULO_PORTADA = 120


def _por_que(nota) -> str:
    try:
        from napo_reporte_noticia import extraer_por_que
        return extraer_por_que(nota)
    except Exception:
        return ""


MARCA_PREPARADA = "[Preparada]"


def extraer_preparada(nota: Any) -> str:
    """Hora (ISO) en que la búsqueda automática preparó la noticia: ordena el sitio por cuándo pasó, no por cuándo
    se publicó (si se publican tarde las de la mañana, quedan abajo de las de la tarde)."""
    for linea in str(nota or "").splitlines():
        if linea.startswith(MARCA_PREPARADA):
            return linea[len(MARCA_PREPARADA):].strip()[:40]
    return ""


def extraer_titulo_portada(nota: Any) -> str:
    for linea in str(nota or "").splitlines():
        if linea.startswith(MARCA_PORTADA):
            return " ".join(linea[len(MARCA_PORTADA):].split())
    return ""


def poner_titulo_portada(nota: Any, titulo: str) -> str:
    """Devuelve la nota con el título de portada nuevo arriba (vacío = lo saca)."""
    resto = [l for l in str(nota or "").splitlines() if not l.startswith(MARCA_PORTADA)]
    titulo = " ".join(str(titulo or "").split())
    lineas = ([f"{MARCA_PORTADA} {titulo}"] if titulo else []) + resto
    return "\n".join(lineas).strip()


@st.cache_data(ttl=45, show_spinner=False)
def cargar_actualidad_publicada(limite: int = 100) -> dict[str, Any]:
    """Lee únicamente acontecimientos publicados y aprobados del modelo v9.

    Resultado:
      {"status": "ok", "events": [...], "message": ""}
      {"status": "error", "events": [], "message": "..."}
    """
    if not secreto("SUPABASE_URL") or not secreto("SUPABASE_API_KEY"):
        return {
            "status": "error", "events": [],
            "message": (
                "Faltan SUPABASE_URL o SUPABASE_API_KEY en los Secrets de Streamlit."
            ),
        }
    if not credencial_backend_configurada():
        return {
            "status": "error", "events": [],
            "message": (
                "SUPABASE_API_KEY no parece ser una credencial de backend. "
                "Configurá una clave sb_secret_ o la antigua service_role. "
                "No uses la clave pública sb_publishable_/anon."
            ),
        }

    columnas = (
        "id,titular,resumen_actual,alcance,paises,sectores,estado_editorial,vigencia,"
        "importancia,fecha_acontecimiento,publicado_en,creado_en,actualizado_en,notas_editoriales_internas"
    )
    filtros = {
        "publicable": "eq.true",
        "requiere_revision": "eq.false",
        "order": "actualizado_en.desc",
        "limit": str(max(1, min(int(limite), 200))),
    }
    # La imagen de portada llega con la migración v12. Si todavía no se corrió, se lee como antes.
    ok, eventos = _pedir_lista(TABLAS["eventos"], {"select": columnas + ",imagen_url,imagen_credito", **filtros})
    if not ok and falta_columna_imagen(eventos):
        ok, eventos = _pedir_lista(TABLAS["eventos"], {"select": columnas, **filtros})
    if not ok:
        return {"status": "error", "events": [], "message": _mensaje_error(eventos)}
    if not eventos:
        return {"status": "ok", "events": [], "message": ""}

    ids_eventos = [str(x.get("id", "")) for x in eventos if x.get("id")]
    filtro_eventos = _in_filter(ids_eventos)
    if filtro_eventos == "in.()":
        return {"status": "ok", "events": [], "message": ""}

    consultas = [
        ("actualizaciones", {
            "select": "id,evento_id,tipo_cambio,titulo,detalle,estado_resultante,vigencia_resultante,fecha_informacion,creado_en,orden",
            "evento_id": filtro_eventos,
            "requiere_revision": "eq.false",
            "order": "creado_en.desc,orden.desc",
            "limit": "500",
        }),
        ("evento_fuentes", {
            "select": "evento_id,fuente_id,funcion,nota_editorial,vigente",
            "evento_id": filtro_eventos,
            "vigente": "eq.true",
            "limit": "500",
        }),
        ("activos", {
            "select": "evento_id,ticker,vigente,tipo_vinculo",
            "evento_id": filtro_eventos,
            "vigente": "eq.true",
            "order": "evento_id,ticker",
            "limit": "1000",  # una noticia puede vincular todo un mercado: se pide por páginas (ver abajo)
        }),
    ]
    resultados: dict[str, list[dict]] = {}
    for clave, params in consultas:
        ok, filas = _pedir_lista(TABLAS[clave], params)
        if not ok:
            return {"status": "error", "events": [], "message": _mensaje_error(filas)}
        # Supabase entrega como mucho 1000 filas por pedido: los activos (que pueden ser muchos) se piden por páginas.
        while clave == "activos" and len(filas) and len(filas) % 1000 == 0 and len(filas) < 10000:
            ok, mas = _pedir_lista(TABLAS[clave], {**params, "offset": str(len(filas))})
            if not ok or not mas:
                break
            filas = filas + mas
        resultados[clave] = filas

    ids_actualizaciones = [str(x.get("id", "")) for x in resultados["actualizaciones"] if x.get("id")]
    filas_actualizacion_fuentes: list[dict] = []
    if ids_actualizaciones:
        ok, filas = _pedir_lista(
            TABLAS["actualizacion_fuentes"],
            {
                "select": "actualizacion_id,fuente_id,funcion,nota_editorial",
                "actualizacion_id": _in_filter(ids_actualizaciones),
                "limit": "1000",
            },
        )
        if not ok:
            return {"status": "error", "events": [], "message": _mensaje_error(filas)}
        filas_actualizacion_fuentes = filas

    ids_fuentes = sorted({
        str(x.get("fuente_id", ""))
        for x in resultados["evento_fuentes"] + filas_actualizacion_fuentes
        if x.get("fuente_id")
    })
    filas_fuentes: list[dict] = []
    if ids_fuentes:
        ok, filas = _pedir_lista(
            TABLAS["fuentes"],
            {
                "select": "id,tipo_fuente,nombre_fuente,titulo_original,url,dominio,publicado_en,estado_fuente",
                "id": _in_filter(ids_fuentes),
                "limit": "1000",
            },
        )
        if not ok:
            return {"status": "error", "events": [], "message": _mensaje_error(filas)}
        filas_fuentes = filas

    normalizados = normalizar_registros(
        eventos,
        resultados["actualizaciones"],
        filas_fuentes,
        resultados["evento_fuentes"],
        filas_actualizacion_fuentes,
        resultados["activos"],
    )
    return {"status": "ok", "events": normalizados, "message": ""}

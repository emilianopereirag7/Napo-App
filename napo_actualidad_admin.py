"""Herramientas editoriales de Actualidad para La Cocina de Lepo.

Todas las operaciones usan SUPABASE_API_KEY exclusivamente desde el servidor.
Las escrituras se hacen mediante RPCs transaccionales creadas por la migración v10.
"""
from __future__ import annotations

import html

import re
from typing import Any
from urllib.parse import urlparse

import requests
import streamlit as st

from napo_config import ACTIVOS

from napo_actualidad_datos import credencial_backend_configurada, cargar_actualidad_publicada, falta_columna_imagen
from napo_actualidad_integracion import (
    MAX_RESUMEN_MACRO, armar_fuentes_adicionales, armar_payload_desde_reporte, armar_payload_macro,
)

BASE_RPC = "actualidad_"
ESTADOS = {
    "en_verificacion": "En verificación",
    "reportada": "Reportada",
    "confirmada": "Confirmada",
    "en_desarrollo": "En desarrollo",
    "actualizada": "Actualizada",
    "desmentida": "Desmentida",
    "retirada": "Retirada",
}
ALCANCES = {
    "global": "Global",
    "pais": "País / mercado",
    "sector": "Sector",
    "empresa": "Empresa",
    "instrumento": "Instrumento",
}
TIPOS_FUENTE = {
    "primaria": "Primaria",
    "periodistica": "Periodística",
    "mercado": "Mercado",
}
TIPOS_CAMBIO = {
    "contexto": "Contexto adicional",
    "corroboracion": "Corroboración",
    "confirmacion": "Confirmación",
    "respuesta_oficial": "Respuesta oficial",
    "desmentida": "Desmentida",
    "correccion": "Corrección (aparece en el registro público de correcciones)",
    "cierre": "Cierre",
    "otro": "Otra actualización",
}
VIGENCIAS = {"activa": "Activa", "cerrada": "Cerrada", "archivada": "Archivada"}
ALCANCES_MACRO = {"global": "Global", "pais": "País / mercado", "sector": "Sector", "empresa": "Empresa o activo"}


def _secreto(nombre: str) -> str:
    try:
        return str(st.secrets.get(nombre, "") or "").strip()
    except Exception:
        try:
            return str(st.secrets[nombre] or "").strip()
        except Exception:
            return ""


def _credenciales() -> tuple[str, str] | None:
    url = _secreto("SUPABASE_URL").rstrip("/")
    key = _secreto("SUPABASE_API_KEY")
    if not url or not credencial_backend_configurada(key):
        return None
    return url, key


def _headers(key: str) -> dict[str, str]:
    headers = {"apikey": key, "Content-Type": "application/json", "Accept": "application/json"}
    if key.startswith("eyJ"):
        headers["Authorization"] = f"Bearer {key}"
    return headers


def _rpc(nombre: str, payload: dict[str, Any]) -> tuple[bool, Any]:
    cred = _credenciales()
    if not cred:
        return False, "Falta SUPABASE_URL o SUPABASE_API_KEY, o la clave no es una credencial privada de backend."
    base, key = cred
    try:
        response = requests.post(
            f"{base}/rest/v1/rpc/{nombre}",
            headers=_headers(key),
            json=payload,
            timeout=25,
        )
    except requests.RequestException as exc:
        return False, f"No se pudo conectar con Supabase ({type(exc).__name__})."
    if response.status_code >= 400:
        # El cuerpo no contiene credenciales; limitamos su longitud para la UI.
        return False, f"Supabase respondió HTTP {response.status_code}: {response.text[:500]}"
    if not response.content:
        return True, None
    try:
        return True, response.json()
    except ValueError:
        return True, response.text


def _get(tabla: str, params: dict[str, str]) -> tuple[bool, Any]:
    cred = _credenciales()
    if not cred:
        return False, "Falta la credencial privada de Actualidad (SUPABASE_API_KEY)."
    base, key = cred
    try:
        response = requests.get(
            f"{base}/rest/v1/{tabla}", headers=_headers(key), params=params, timeout=20
        )
    except requests.RequestException as exc:
        return False, f"No se pudo conectar con Supabase ({type(exc).__name__})."
    if response.status_code >= 400:
        return False, f"Supabase respondió HTTP {response.status_code}: {response.text[:400]}"
    try:
        data = response.json() if response.content else []
    except ValueError:
        return False, "Supabase devolvió una respuesta no válida."
    return True, data if isinstance(data, list) else []


def _patch(tabla: str, params: dict[str, str], cuerpo: dict[str, Any]) -> tuple[bool, Any]:
    """PATCH sobre una tabla; devuelve las filas modificadas para poder comprobar que se tocó una."""
    cred = _credenciales()
    if not cred:
        return False, "Falta la credencial privada de Actualidad (SUPABASE_API_KEY)."
    base, key = cred
    headers = {**_headers(key), "Prefer": "return=representation"}
    try:
        response = requests.patch(
            f"{base}/rest/v1/{tabla}", headers=headers, params=params, json=cuerpo, timeout=20
        )
    except requests.RequestException as exc:
        return False, f"No se pudo conectar con Supabase ({type(exc).__name__})."
    if response.status_code >= 400:
        return False, f"Supabase respondió HTTP {response.status_code}: {response.text[:300]}"
    try:
        data = response.json() if response.content else []
    except ValueError:
        return False, "Supabase devolvió una respuesta no válida."
    return True, data if isinstance(data, list) else []


def dominio_de_url(url: str) -> str:
    parsed = urlparse(str(url or "").strip())
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        return ""
    return parsed.netloc.lower().removeprefix("www.")


def guardar_borrador_desde_reporte(reporte: dict[str, Any], metadata: dict[str, Any]) -> tuple[bool, Any]:
    """Crea un acontecimiento usando los mismos campos ya cargados por el Prompt Maestro.

    Solo pide metadatos adicionales de trazabilidad que el reporte táctico no
    contiene necesariamente: título original y URL de la fuente, clasificación
    editorial y, opcionalmente, tickers secundarios.
    """
    payload, errores = armar_payload_desde_reporte(reporte, metadata)
    if errores:
        return False, " ".join(errores)
    resultado = _rpc("actualidad_guardar_evento_editorial", payload)
    if resultado[0]:
        listar_eventos_admin.clear()
    return resultado


def guardar_borrador_macro(datos: dict[str, Any]) -> tuple[bool, Any]:
    """Crea un borrador de noticia manual, macro o de una empresa (sin reporte ni audio), con la RPC v10.

    No se publica: queda pendiente de revisión, como cualquier otro borrador.
    Si trae fecha del hecho, se guarda con un PATCH posterior porque la RPC v10 no la recibe;
    si ese paso falla, el borrador existe igual y el resultado trae un campo «aviso».
    La RPC no es idempotente (no hay ID de reporte que evite duplicados), así que
    quien la llame desde la interfaz debe evitar guardar dos veces el mismo envío.
    """
    payload, errores = armar_payload_macro(datos)
    if errores:
        return False, " ".join(errores)
    resultado = _rpc("actualidad_guardar_evento_editorial", payload)
    if not resultado[0]:
        return resultado
    listar_eventos_admin.clear()

    fecha = payload["p_evento"].get("fecha_acontecimiento")
    evento_id = str(resultado[1].get("evento_id", "")) if isinstance(resultado[1], dict) else ""
    if fecha:
        if not re.fullmatch(r"[0-9a-fA-F-]{36}", evento_id):
            aviso = "No se pudo guardar la fecha del hecho: la base no devolvió el ID del acontecimiento."
        else:
            ok_f, filas = _patch("actualidad_eventos", {"id": f"eq.{evento_id}", "select": "id"},
                                 {"fecha_acontecimiento": fecha})
            aviso = None if ok_f and len(filas) == 1 else (
                "El borrador se guardó, pero no se pudo registrar la fecha del hecho. "
                "Anotala en el resumen y avisá para corregirla."
            )
        if aviso:
            return True, {**(resultado[1] if isinstance(resultado[1], dict) else {}), "aviso": aviso}
    return resultado


def guardar_borrador_y_vincular_reporte(
    reporte: dict[str, Any], metadata: dict[str, Any], reporte_id: str
) -> tuple[bool, Any]:
    """Crea el borrador editorial y lo vincula al reporte en una única RPC.

    La RPC v11 es idempotente por reporte_id: si Streamlit reintenta luego de
    un timeout, devuelve el acontecimiento ya asociado en vez de duplicarlo.
    """
    reporte_id = str(reporte_id or "").strip()
    if not reporte_id.isdigit():
        return False, "El ID del reporte no es válido; no se creó el vínculo editorial."

    payload, errores = armar_payload_desde_reporte(reporte, metadata)
    fuentes_extra, errores_fuentes = armar_fuentes_adicionales(metadata.get("fuentes_adicionales", []))
    errores.extend(errores_fuentes)
    if errores:
        return False, " ".join(errores)

    payload["p_reporte_id"] = reporte_id
    payload["p_fuentes_adicionales"] = fuentes_extra
    resultado = _rpc("actualidad_guardar_y_vincular_reporte_editorial", payload)
    if resultado[0]:
        listar_eventos_admin.clear()
        try:
            from napo_actualidad_datos import cargar_actualidad_publicada
            cargar_actualidad_publicada.clear()
        except Exception:
            pass
    return resultado


@st.cache_data(ttl=15, show_spinner=False)
def listar_eventos_admin(limite: int = 50) -> tuple[bool, Any]:
    columnas = ("id,titular,resumen_actual,alcance,estado_editorial,vigencia,importancia,publicable,requiere_revision,"
                "creado_en,actualizado_en,notas_editoriales_internas,publicado_en,paises")
    params = {"order": "actualizado_en.desc", "limit": str(max(1, min(int(limite), 100)))}
    ok, datos = _get("actualidad_eventos", {"select": columnas + ",imagen_url,imagen_credito,publicar_programado_en", **params})
    if not ok and _falta_columna(datos, "publicar_programado_en"):  # migración v13 sin correr
        ok, datos = _get("actualidad_eventos", {"select": columnas + ",imagen_url,imagen_credito", **params})
    if not ok and falta_columna_imagen(datos):  # migración v12 sin correr: se lista como antes
        return _get("actualidad_eventos", {"select": columnas, **params})
    return ok, datos


def _falta_columna(error, columna: str) -> bool:
    texto = str(error or "")
    return columna in texto and any(c in texto for c in ("42703", "PGRST204", "does not exist", "Could not find"))


FALTA_V13 = ("Para eliminar y programar falta correr una vez la migración "
             "«supabase_migracion_v13_borrar_y_programar.sql» en Supabase (SQL Editor).")


def _sin_v13(resultado) -> bool:
    texto = str(resultado or "")
    return ("actualidad_eliminar_borrador" in texto and ("PGRST202" in texto or "Could not find" in texto)) or \
        _falta_columna(texto, "publicar_programado_en")


def eliminar_borrador(evento_id: str) -> tuple[bool, Any]:
    """Borra un borrador que nunca se publicó (con sus fuentes y actualizaciones). Lo publicado no se borra."""
    ok, res = _rpc("actualidad_eliminar_borrador", {"p_evento_id": evento_id})
    if not ok and _sin_v13(res):
        return False, FALTA_V13
    if ok:
        listar_eventos_admin.clear()
    return ok, res


def programar_evento(evento_id: str, cuando) -> tuple[bool, Any]:
    """Guarda la fecha y hora en que se publica solo (datetime con zona), o la quita con None."""
    valor = cuando.isoformat() if cuando else None
    ok, res = _patch("actualidad_eventos", {"id": f"eq.{evento_id}", "publicable": "eq.false", "select": "id"},
                     {"publicar_programado_en": valor})
    if not ok and _sin_v13(res):
        return False, FALTA_V13
    if ok and not res:
        return False, "No se encontró el borrador (puede que ya esté publicado)."
    if ok:
        listar_eventos_admin.clear()
    return ok, res


def archivar_evento(evento_id: str, archivar: bool = True) -> tuple[bool, str]:
    """Saca de la lista de pendientes un borrador que ya estuvo publicado (no se puede borrar, para que quede registro).
    No se ve en el sitio: sigue siendo borrador. Se puede restaurar."""
    ok, res = _patch("actualidad_eventos", {"id": f"eq.{evento_id}", "publicable": "eq.false", "select": "id"},
                     {"vigencia": "archivada" if archivar else "activa"})
    if not ok or not res:
        return False, str(res or "No se encontró el borrador.")
    listar_eventos_admin.clear()
    return True, "ok"


def despublicar_evento(evento_id: str, titular: str, resumen: str = "") -> tuple[bool, str]:
    """Vuelve una noticia publicada a borrador y saca su reporte en audio automático (mismo titular)."""
    ok, res = _patch("actualidad_eventos", {"id": f"eq.{evento_id}", "select": "id"}, {"publicable": False})
    if not ok or not res:
        return False, str(res or "No se encontró la noticia.")
    listar_eventos_admin.clear()
    cargar_actualidad_publicada.clear()
    aviso = ""
    try:
        from napo_reporte_noticia import _clave
        from napo_reportes import eliminar_reporte, listar_reportes
        for rep in listar_reportes(100) or []:
            if _clave(rep.get("titular")) == _clave(titular) or (resumen and _clave(rep.get("contexto")) == _clave(resumen)):
                eliminar_reporte(rep["id"])
    except Exception as exc:
        aviso = f" (no se pudo sacar su reporte en audio: {type(exc).__name__}; borralo desde Reportes)"
    return True, "La noticia volvió a borrador" + aviso + "."


_ULTIMA_REVISION = [0.0]


HORAS_VIDA_PREPARADA = 24


def importar_preparadas_auto() -> tuple[int, int]:
    """Las noticias que deja la búsqueda automática entran solas como borradores (sin tocar «Traer»), y las que no se
    publican en 24 horas se archivan (salen de pendientes; se pueden recuperar). Devuelve (cargadas, archivadas).
    Entran como «Reportada»: vienen solo de fuentes aprobadas y con su link; el dueño las revisa antes de publicar."""
    import json
    from datetime import datetime, timedelta, timezone

    if not _credenciales():
        return 0, 0
    cargadas = archivadas = 0
    ok, texto, _ = traer_preparadas_del_dia()
    if ok:
        noticias, error = leer_carga_multiple(texto, "reportada")
        if not error:
            existentes = _titulares_existentes()
            for n in noticias:
                titular = str(n["datos"].get("titular", "")).strip().casefold()
                if not titular or titular in existentes or n["errores"]:
                    continue
                ok_g, _ = guardar_borrador_macro(n["datos"])
                if ok_g:
                    cargadas += 1
                    existentes.add(titular)
    ok_l, eventos = listar_eventos_admin()
    if ok_l:
        from napo_actualidad_datos import extraer_preparada
        limite = datetime.now(timezone.utc) - timedelta(hours=HORAS_VIDA_PREPARADA)
        for e in eventos:
            preparada = extraer_preparada(e.get("notas_editoriales_internas"))
            if not preparada or e.get("publicable") or e.get("publicado_en") or e.get("vigencia") == "archivada":
                continue
            try:
                cuando = datetime.fromisoformat(preparada)
            except ValueError:
                continue
            if cuando < limite and archivar_evento(str(e["id"]))[0]:
                archivadas += 1
    if cargadas or archivadas:
        listar_eventos_admin.clear()
    return cargadas, archivadas


def revisar_programadas_en_segundo_plano(cada_segundos: int = 300):
    """Mira si hay noticias programadas para publicar, como mucho cada 5 minutos, sin hacer esperar a nadie."""
    import threading
    import time

    if time.time() - _ULTIMA_REVISION[0] < cada_segundos:
        return
    _ULTIMA_REVISION[0] = time.time()

    def _tarea():
        try:
            publicar_programadas()
        except Exception:
            pass  # si falla, se reintenta en la próxima revisión
        try:
            importar_preparadas_auto()
        except Exception:
            pass

    threading.Thread(target=_tarea, daemon=True).start()


def publicar_programadas() -> int:
    """Publica los borradores cuya hora programada ya pasó, con su reporte en audio. Devuelve cuántos publicó.

    Corre en segundo plano al abrir el sitio (Streamlit no tiene un reloj propio): una noticia programada
    se publica con la primera visita después de su hora.
    """
    from datetime import datetime, timezone

    if not _credenciales():
        return 0
    ahora = datetime.now(timezone.utc).isoformat()
    ok, filas = _get("actualidad_eventos", {"select": "id,estado_editorial", "publicable": "eq.false",
                                            "publicar_programado_en": f"lte.{ahora}", "limit": "10"})
    if not ok or not filas:
        return 0
    publicadas = 0
    for fila in filas:
        if fila.get("estado_editorial") == "en_verificacion":
            continue  # nunca se publica algo sin verificar
        ok_pub, _ = publicar_evento(fila["id"])
        if ok_pub:
            publicadas += 1
            _patch("actualidad_eventos", {"id": f"eq.{fila['id']}"}, {"publicar_programado_en": None})
            _crear_reportes([fila["id"]])
    if publicadas:
        refrescar_sitio()
    return publicadas


def guardar_imagen(evento_id: str, url: str, credito: str) -> tuple[bool, Any]:
    """Guarda (o quita, con url vacía) la imagen de portada de un acontecimiento."""
    url, credito = str(url or "").strip(), str(credito or "").strip()
    if url and not url.lower().startswith("https://"):
        return False, "La imagen tiene que ser un link que empiece con https://"
    if url and not credito:
        return False, "Completá el crédito de la imagen (por ejemplo, «Foto: propia» o «Foto: Unsplash / Autor»)."
    ok, res = _patch("actualidad_eventos", {"id": f"eq.{evento_id}", "select": "id"},
                     {"imagen_url": url or None, "imagen_credito": credito[:120] if url else ""})
    if not ok and falta_columna_imagen(res):
        return False, "Falta la migración v12 (supabase_migracion_v12_imagen_portada.sql): corrila en Supabase y volvé a intentar."
    if ok and not res:
        return False, "No encontré ese acontecimiento."
    if ok:
        listar_eventos_admin.clear()
        try:
            cargar_actualidad_publicada.clear()
        except Exception:
            pass
    return ok, res


def refrescar_sitio():
    """Después de cualquier cambio en una noticia, todo el sitio la ve igual: borra lo que estaba guardado en memoria
    (noticias publicadas, borradores, vínculos y reportes). La próxima visita lee todo de nuevo de la base."""
    for funcion in (listar_eventos_admin, cargar_actualidad_publicada, activos_vinculados):
        try:
            funcion.clear()
        except Exception:
            pass
    try:
        from napo_reportes import listar_reportes, obtener_audio
        listar_reportes.clear()
        obtener_audio.clear()
    except Exception:
        pass


def cambiar_importancia(evento_id: str, nivel: str) -> tuple[bool, str]:
    """Sube o baja la importancia de una noticia (también publicada): decide el orden en Inicio."""
    if nivel not in ("alta", "media", "baja"):
        return False, "Importancia no válida."
    ok, res = _patch("actualidad_eventos", {"id": f"eq.{evento_id}", "select": "id"}, {"importancia": nivel})
    if not ok or not res:
        return False, f"No se pudo cambiar la importancia ({str(res)[:120]})."
    refrescar_sitio()
    return True, f"Importancia {nivel}: el orden de Inicio ya se actualizó."


def cambiar_titulo_portada(evento_id: str, titulo: str) -> tuple[bool, str]:
    """Titular corto solo para Inicio (también en noticias publicadas: no cambia la noticia, solo cómo se ve en la portada)."""
    from napo_actualidad_datos import MAX_TITULO_PORTADA, poner_titulo_portada
    titulo = " ".join(str(titulo or "").split())
    if len(titulo) > MAX_TITULO_PORTADA:
        return False, f"El título de portada tiene {len(titulo)} caracteres y el máximo es {MAX_TITULO_PORTADA}."
    ok, filas = _get("actualidad_eventos", {"select": "id,notas_editoriales_internas", "id": f"eq.{evento_id}"})
    if not ok or not filas:
        return False, "No se encontró la noticia."
    nota = poner_titulo_portada(filas[0].get("notas_editoriales_internas"), titulo)
    ok, res = _patch("actualidad_eventos", {"id": f"eq.{evento_id}", "select": "id"}, {"notas_editoriales_internas": nota})
    if not ok or not res:
        return False, f"No se pudo guardar el título de portada ({str(res)[:120]})."
    refrescar_sitio()
    return True, ("Título de portada guardado: Inicio ya lo muestra." if titulo
                  else "Listo: Inicio vuelve a mostrar el titular completo.")


def cambiar_posteos(evento_id: str, texto: str) -> tuple[bool, str]:
    """Guarda los posteos de X de una noticia (un link por renglón; vacío = los saca)."""
    from napo_actualidad_datos import poner_posteos, posteo_valido
    renglones = [l.strip() for l in str(texto or "").splitlines() if l.strip()]
    malos = [l for l in renglones if not posteo_valido(l)]
    if malos:
        return False, f"Esto no es un link de un posteo de X: {malos[0][:80]} (tiene que ser x.com/usuario/status/…)."
    ok, filas = _get("actualidad_eventos", {"select": "id,notas_editoriales_internas", "id": f"eq.{evento_id}"})
    if not ok or not filas:
        return False, "No se encontró la noticia."
    nota = poner_posteos(filas[0].get("notas_editoriales_internas"), renglones)
    ok, res = _patch("actualidad_eventos", {"id": f"eq.{evento_id}", "select": "id"}, {"notas_editoriales_internas": nota})
    if not ok or not res:
        return False, f"No se pudieron guardar los posteos ({str(res)[:120]})."
    refrescar_sitio()
    return True, ("Posteos guardados: ya se ven en la página de la noticia." if renglones else "Listo: la noticia ya no muestra posteos.")


def cambiar_video(evento_id: str, texto: str) -> tuple[bool, str]:
    """Guarda el Short (o video) de YouTube de una noticia; vacío = lo saca."""
    from napo_actualidad_datos import poner_video, video_valido
    texto = str(texto or "").strip()
    if texto and not video_valido(texto):
        return False, f"Esto no es un link de YouTube: {texto[:80]} (tiene que ser youtube.com/shorts/… o youtu.be/…)."
    ok, filas = _get("actualidad_eventos", {"select": "id,notas_editoriales_internas", "id": f"eq.{evento_id}"})
    if not ok or not filas:
        return False, "No se encontró la noticia."
    nota = poner_video(filas[0].get("notas_editoriales_internas"), texto)
    ok, res = _patch("actualidad_eventos", {"id": f"eq.{evento_id}", "select": "id"}, {"notas_editoriales_internas": nota})
    if not ok or not res:
        return False, f"No se pudo guardar el video ({str(res)[:120]})."
    refrescar_sitio()
    return True, ("Video guardado: ya se ve en la página de la noticia." if texto else "Listo: la noticia ya no muestra video.")


def _cb_pub_video(eid: str):
    ok, msg = cambiar_video(eid, st.session_state.get(f"pub_yt_{eid}", ""))
    _flash("success" if ok else "error", msg)


def _cb_pub_posteos(eid: str):
    ok, msg = cambiar_posteos(eid, st.session_state.get(f"pub_x_{eid}", ""))
    _flash("success" if ok else "error", msg)


def poner_hora(nota: Any, cuando_iso: str) -> str:
    """La nota interna con la marca `[Preparada] <hora>` nueva (reemplaza la anterior si había)."""
    from napo_actualidad_datos import MARCA_PREPARADA
    resto = [l for l in str(nota or "").splitlines() if not l.startswith(MARCA_PREPARADA)]
    return "\n".join(resto + [f"{MARCA_PREPARADA} {cuando_iso}"]).strip()


def cambiar_hora(evento_id: str, cuando) -> tuple[bool, str]:
    """Cambia la hora con la que se ordena la noticia (también publicadas: no toca el contenido)."""
    ok, filas = _get("actualidad_eventos", {"select": "id,notas_editoriales_internas", "id": f"eq.{evento_id}"})
    if not ok or not filas:
        return False, "No se encontró la noticia."
    nota = poner_hora(filas[0].get("notas_editoriales_internas"), cuando.isoformat(timespec="minutes"))
    ok, res = _patch("actualidad_eventos", {"id": f"eq.{evento_id}", "select": "id"}, {"notas_editoriales_internas": nota})
    if not ok or not res:
        return False, f"No se pudo guardar la hora ({str(res)[:120]})."
    refrescar_sitio()
    return True, f"Hora guardada: {cuando:%d/%m %H:%M}. El sitio ya la ordena así."


def editar_borrador(evento_id: str, datos: dict[str, Any]) -> tuple[bool, Any]:
    """Edita titular, resumen, importancia y «¿Por qué importa?» de un borrador (lo publicado se corrige con una
    actualización, así queda registro). Devuelve (ok, mensaje)."""
    from napo_actualidad_integracion import MAX_RESUMEN_MACRO
    from napo_reporte_noticia import error_por_que, reemplazar_por_que
    titular = " ".join(str(datos.get("titular") or "").split())
    resumen = str(datos.get("resumen") or "").strip()
    por_que = str(datos.get("por_que_importa") or "").strip()
    importancia = str(datos.get("importancia") or "media")
    if not titular:
        return False, "El titular no puede quedar vacío."
    if len(titular) > 300:
        return False, "El titular es muy largo (máximo 300 caracteres)."
    if not resumen:
        return False, "El resumen no puede quedar vacío."
    if len(resumen) > MAX_RESUMEN_MACRO:
        return False, f"El resumen tiene {len(resumen)} caracteres y el máximo es {MAX_RESUMEN_MACRO}."
    if error_por_que(por_que):
        return False, error_por_que(por_que)
    if importancia not in ("alta", "media", "baja"):
        return False, "Elegí una importancia válida."
    cuerpo = {"titular": titular, "resumen_actual": resumen, "importancia": importancia,
              "notas_editoriales_internas": reemplazar_por_que(datos.get("nota_anterior"), por_que)}
    ok, res = _patch("actualidad_eventos", {"id": f"eq.{evento_id}", "publicable": "eq.false", "select": "id"}, cuerpo)
    if not ok:
        return False, res
    if not res:
        return False, "No se encontró el borrador (puede que ya esté publicado: para cambiar algo publicado, volvelo a borrador)."
    refrescar_sitio()
    return True, "Cambios guardados."


def editar_publicada(evento_id: str, datos: dict[str, Any]) -> tuple[bool, str]:
    """Arregla el texto de una noticia YA publicada (erratas, redacción) sin volverla a borrador. Para un dato que
    cambió o estaba mal, va una actualización o corrección (`agregar_actualizacion`): así queda registro."""
    from napo_actualidad_integracion import MAX_RESUMEN_MACRO
    from napo_reporte_noticia import error_por_que, reemplazar_por_que
    titular = " ".join(str(datos.get("titular") or "").split())
    resumen = str(datos.get("resumen") or "").strip()
    por_que = str(datos.get("por_que_importa") or "").strip()
    if not titular or not resumen:
        return False, "El titular y el resumen no pueden quedar vacíos."
    if len(titular) > 300:
        return False, "El titular es muy largo (máximo 300 caracteres)."
    if len(resumen) > MAX_RESUMEN_MACRO:
        return False, f"El resumen tiene {len(resumen)} caracteres y el máximo es {MAX_RESUMEN_MACRO}."
    if error_por_que(por_que):
        return False, error_por_que(por_que)
    ok, filas = _get("actualidad_eventos", {"select": "id,notas_editoriales_internas", "id": f"eq.{evento_id}"})
    if not ok or not filas:
        return False, "No se encontró la noticia."
    cuerpo = {"titular": titular, "resumen_actual": resumen,
              "notas_editoriales_internas": reemplazar_por_que(filas[0].get("notas_editoriales_internas"), por_que)}
    ok, res = _patch("actualidad_eventos", {"id": f"eq.{evento_id}", "select": "id"}, cuerpo)
    if not ok or not res:
        return False, f"No se pudo guardar ({str(res)[:120]})."
    refrescar_sitio()
    return True, "Texto corregido: ya se ve así en el sitio."


def publicar_evento(evento_id: str) -> tuple[bool, Any]:
    resultado = _rpc("actualidad_publicar_evento_editorial", {"p_evento_id": evento_id})
    if resultado[0]:
        listar_eventos_admin.clear()
        try:
            cargar_actualidad_publicada.clear()
        except Exception:
            pass
    return resultado


def agregar_actualizacion(evento_id: str, datos: dict[str, Any]) -> tuple[bool, Any]:
    titulo = str(datos.get("titulo", "")).strip()
    detalle = str(datos.get("detalle", "")).strip()
    url = str(datos.get("fuente_url", "")).strip()
    if not titulo or not detalle:
        return False, "Completá el título y el detalle de la actualización."
    if not datos.get("tipo_cambio") in TIPOS_CAMBIO:
        return False, "Tipo de actualización inválido."
    if datos.get("estado") not in ESTADOS or datos.get("vigencia") not in VIGENCIAS:
        return False, "Estado o vigencia inválidos."
    if not str(datos.get("fuente_nombre", "")).strip() or not str(datos.get("fuente_titulo", "")).strip():
        return False, "Completá el nombre y el título original de la fuente."
    dominio = dominio_de_url(url)
    if not dominio:
        return False, "Ingresá una URL válida de la fuente."

    fuente = {
        "tipo_fuente": datos.get("tipo_fuente", "periodistica"),
        "nombre_fuente": str(datos["fuente_nombre"]).strip(),
        "titulo_original": str(datos["fuente_titulo"]).strip(),
        "url": url,
        "dominio": dominio,
        "idioma": datos.get("idioma", "es-AR"),
        "nota_verificacion": str(datos.get("nota_fuente", "")).strip(),
        "funcion": datos.get("funcion_fuente", "contexto"),
        "nota_editorial": str(datos.get("nota_fuente", "")).strip(),
    }
    actualizacion = {
        "tipo_cambio": datos["tipo_cambio"],
        "titulo": titulo,
        "detalle": detalle,
        "estado_resultante": datos["estado"],
        "vigencia_resultante": datos["vigencia"],
        "requiere_revision": False,
        "resumen_actual": str(datos.get("resumen_actual", "")).strip(),
    }
    resultado = _rpc("actualidad_agregar_actualizacion_editorial", {
        "p_evento_id": evento_id,
        "p_actualizacion": actualizacion,
        "p_fuente": fuente,
    })
    if resultado[0]:
        listar_eventos_admin.clear()
        try:
            cargar_actualidad_publicada.clear()
        except Exception:
            pass
    return resultado


def _flash(tipo: str, mensaje: str):
    st.session_state["actualidad_admin_flash"] = (tipo, mensaje)


def _mostrar_error(resultado: Any):
    texto = str(resultado or "Error desconocido")
    if "Solo se pueden eliminar borradores" in texto:
        st.warning("Esta nota ya estuvo publicada alguna vez, así que no se puede borrar (queda registro). "
                   "Usá «🗄️ Archivar»: sale de la lista de pendientes y no se ve en el sitio.")
    elif "PGRST202" in texto or "42883" in texto or "function" in texto.lower():
        st.error("No encuentro las funciones editoriales de la migración v10. Ejecutá primero el SQL v10 en Supabase.")
    elif "401" in texto or "403" in texto:
        st.error("Supabase rechazó la clave o los permisos. Revisá SUPABASE_API_KEY (clave Secret de backend).")
    else:
        st.error(texto[:700])


TIPOS_VINCULO = {"directo": "Directo (la noticia es sobre esta empresa)",
                 "transversal": "De costado (la alcanza por su sector o negocio)",
                 "benchmark": "Referencia (índice o ETF que sirve de comparación)"}


@st.cache_data(ttl=15, show_spinner=False)
def activos_vinculados(ids: tuple[str, ...]) -> dict[str, list[str]]:
    """{evento_id: [tickers vigentes]} de una sola consulta."""
    if not ids:
        return {}
    ok, filas = _get("actualidad_evento_activos", {"select": "evento_id,ticker", "vigente": "eq.true",
                                                    "evento_id": "in.(" + ",".join(ids) + ")"})
    salida: dict[str, list[str]] = {}
    for f in (filas if ok else []):
        salida.setdefault(str(f.get("evento_id")), []).append(str(f.get("ticker")))
    return salida


@st.cache_data(ttl=15, show_spinner=False)
def fuentes_de_eventos(ids: tuple[str, ...]) -> dict[str, list[dict]]:
    """{evento_id: [fuentes vigentes]} para mostrar en cada borrador de dónde sale la noticia."""
    if not ids:
        return {}
    ok, rel = _get("actualidad_evento_fuentes", {"select": "evento_id,fuente_id", "vigente": "eq.true",
                                                 "evento_id": "in.(" + ",".join(ids) + ")"})
    if not ok or not rel:
        return {}
    fids = sorted({str(r.get("fuente_id")) for r in rel if r.get("fuente_id")})
    ok, filas = _get("actualidad_fuentes", {"select": "id,nombre_fuente,titulo_original,url",
                                            "id": "in.(" + ",".join(fids) + ")"})
    por_id = {str(f.get("id")): f for f in (filas if ok else [])}
    salida: dict[str, list[dict]] = {}
    for r in rel:
        fuente = por_id.get(str(r.get("fuente_id")))
        if fuente:
            salida.setdefault(str(r.get("evento_id")), []).append(fuente)
    return salida


def marcar_reportada(evento_id: str) -> tuple[bool, Any]:
    """Pasa un borrador de «En verificación» a «Reportada» cuando el editor ya abrió la fuente.

    Solo toca borradores (nunca algo publicado) y conserva la fuente que ya tenía: no hay que volver a cargarla.
    """
    ok, res = _patch("actualidad_eventos",
                     {"id": f"eq.{evento_id}", "publicable": "eq.false", "estado_editorial": "eq.en_verificacion",
                      "select": "id"},
                     {"estado_editorial": "reportada"})
    if ok and not res:
        return False, "No encontré ese borrador en verificación (puede que ya haya cambiado)."
    if ok:
        listar_eventos_admin.clear()
    return ok, res


def vincular_activos(evento_id: str, tickers: list[str], tipo: str, justificacion: str) -> tuple[bool, Any]:
    """Suma activos vinculados a una noticia. Si alguno se había quitado antes, vuelve a quedar vigente."""
    justificacion = str(justificacion or "").strip()
    tickers = [t for t in dict.fromkeys(str(x).upper() for x in tickers) if t in ACTIVOS]
    if not tickers:
        return False, "Elegí al menos un activo."
    if not justificacion:
        return False, "Escribí por qué se vinculan (se muestra como explicación editorial)."
    if tipo not in TIPOS_VINCULO:
        return False, "Elegí el tipo de vínculo."
    cred = _credenciales()
    if not cred:
        return False, "Falta la credencial privada de Actualidad (SUPABASE_API_KEY)."
    base, key = cred
    filas = [{"evento_id": evento_id, "ticker": t, "nombre_activo": ACTIVOS[t]["nombre"],
              "mercado": "BYMA" if ACTIVOS[t]["tipo"] != "CEDEAR" else "CEDEAR", "tipo_vinculo": tipo,
              "relevancia": "alta" if tipo == "directo" else "media", "justificacion": justificacion[:300],
              "vigente": True} for t in tickers]
    try:
        r = requests.post(f"{base}/rest/v1/actualidad_evento_activos", headers={
            **_headers(key), "Prefer": "resolution=merge-duplicates,return=minimal"},
            params={"on_conflict": "evento_id,ticker"}, json=filas, timeout=20)
    except requests.RequestException as exc:
        return False, f"No se pudo conectar con Supabase ({type(exc).__name__})."
    if r.status_code >= 400:
        return False, f"Supabase respondió HTTP {r.status_code}: {r.text[:300]}"
    activos_vinculados.clear()
    cargar_actualidad_publicada.clear()
    return True, f"Se vincularon {len(tickers)} activo(s)."


def quitar_activos(evento_id: str, tickers: list[str]) -> tuple[bool, Any]:
    """Saca activos vinculados por error. Quedan marcados como no vigentes (la base no permite borrar filas)."""
    tickers = [t for t in dict.fromkeys(str(x).upper() for x in tickers) if t]
    if not tickers:
        return False, "Elegí al menos un activo para quitar."
    ok, res = _patch("actualidad_evento_activos",
                     {"evento_id": f"eq.{evento_id}", "ticker": "in.(" + ",".join(tickers) + ")", "select": "ticker"},
                     {"vigente": False})
    if ok and not res:
        return False, "No encontré esos activos en la noticia."
    if ok:
        activos_vinculados.clear()
        cargar_actualidad_publicada.clear()
        return True, f"Se quitaron {len(res)} activo(s)."
    return ok, res


# Atajos para vincular de una vez todo un mercado (en ACTIVOS: «Acción» = BYMA, «CEDEAR» = cotiza en EE. UU.)
MERCADOS_VINCULO = {
    "🇦🇷 Argentina (todas las de BYMA)": ("Acción", "Noticia del mercado argentino: alcanza a todas las acciones que cotizan en BYMA."),
    "🇺🇸 Estados Unidos (todos los CEDEARs)": ("CEDEAR", "Noticia del mercado de Estados Unidos: alcanza a todas las empresas que cotizan en Wall Street."),
}


def _cb_limpiar_vinculo(eid: str):
    """Vacía lo elegido para vincular (atajos y lista), para arrancar de cero."""
    ss = st.session_state
    ss[f"vinc_merc_{eid}"] = []
    ss[f"vinc_secs_{eid}"] = []
    ss[f"vinc_sel_{eid}__"] = []


def _cb_marcar_todas(eid: str, tickers: list[str]):
    st.session_state[f"vinc_quitar_{eid}"] = tickers


def _editor_activos(evento: dict, actuales: list[str]):
    """Ventanita para sumar las empresas que la noticia alcanza (todo un mercado, varios sectores o una por una)
    y para quitar las que se vincularon por error."""
    eid = evento["id"]
    etiqueta = "🏷️ Activos vinculados" + (f" ({len(actuales)})" if actuales else "")
    with st.popover(etiqueta):
        st.caption("Vinculados ahora: " + (", ".join(sorted(actuales)) if actuales else "ninguno") +
                   ". Sumá todas las empresas que la noticia toca, de lleno o de costado.")
        mercados = st.multiselect("Atajo: todo un mercado", list(MERCADOS_VINCULO), key=f"vinc_merc_{eid}",
                                  placeholder="Argentina, Estados Unidos…")
        sectores = st.multiselect("Atajo: uno o varios sectores", sorted({a["sector"] for a in ACTIVOS.values()}),
                                  key=f"vinc_secs_{eid}", placeholder="Bancos, Energía…")
        tipos_merc = {MERCADOS_VINCULO[m][0] for m in mercados}
        sugeridos = [t for t, a in ACTIVOS.items()
                     if (a["tipo"] in tipos_merc or a["sector"] in sectores) and t not in actuales]
        elegidos = st.multiselect("Activos a sumar (podés agregar o sacar uno por uno)",
                                  [t for t in ACTIVOS if t not in actuales], default=sugeridos,
                                  key=f"vinc_sel_{eid}_{'|'.join(mercados)}_{'|'.join(sectores)}",
                                  format_func=lambda t: f"{t} · {ACTIVOS[t]['nombre']}")
        st.button("🧹 Borrar toda la selección", key=f"vinc_limpiar_{eid}", on_click=_cb_limpiar_vinculo, args=(eid,),
                  disabled=not (elegidos or mercados or sectores))
        tipo = st.selectbox("Tipo de vínculo", list(TIPOS_VINCULO), index=1, format_func=TIPOS_VINCULO.get,
                            key=f"vinc_tipo_{eid}")
        motivo = " ".join(MERCADOS_VINCULO[m][1] for m in mercados) or (
            f"La noticia alcanza al sector {', '.join(sectores)}." if sectores else "")
        justificacion = st.text_input("Por qué se vinculan", value=motivo,
                                      key=f"vinc_just_{eid}_{'|'.join(mercados)}_{'|'.join(sectores)}",
                                      placeholder="Ej.: la medida alcanza a todos los bancos que operan en el país")
        if st.button(f"Vincular {len(elegidos)}" if elegidos else "Vincular", key=f"vinc_ok_{eid}", type="primary"):
            _ejecutar(vincular_activos, eid, elegidos, tipo, justificacion, exito=f"Listo: se sumaron {len(elegidos)} activo(s).")
        if actuales:
            st.divider()
            quitar = st.multiselect("🗑️ Quitar activos que no van", sorted(actuales), key=f"vinc_quitar_{eid}",
                                    format_func=lambda t: f"{t} · {ACTIVOS.get(t, {}).get('nombre', t)}")
            st.button(f"Marcar las {len(actuales)} para quitar", key=f"vinc_quitar_todas_{eid}",
                      on_click=_cb_marcar_todas, args=(eid, sorted(actuales)))
            if st.button(f"Quitar {len(quitar)}" if quitar else "Quitar", key=f"vinc_quitar_ok_{eid}", disabled=not quitar):
                _ejecutar(quitar_activos, eid, quitar, exito=f"Listo: se quitaron {len(quitar)} activo(s).")


def _editor_imagen(evento: dict):
    """Ventanita para cargar la imagen de portada de una noticia (migración v12)."""
    evento_id = evento["id"]
    actual = evento.get("imagen_url") or ""
    with st.popover("🖼️ Imagen de portada" + (" ✓" if actual else ""), width="content"):
        st.caption("Usá una imagen propia o con licencia, con su crédito. Nada de caras de personas reales generadas por IA. "
                   "Sin imagen, la portada muestra los logos y un ícono del tema.")
        with st.form(f"act_img_form_{evento_id}", clear_on_submit=False):
            url = st.text_input("Link de la imagen (https://…)", value=actual, key=f"act_img_url_{evento_id}")
            credito = st.text_input("Crédito", value=evento.get("imagen_credito") or "", key=f"act_img_cred_{evento_id}",
                                    placeholder="Foto: propia / Foto: Unsplash · Nombre del autor")
            guardar = st.form_submit_button("Guardar imagen" if not actual else "Guardar cambios")
        if actual:
            st.image(actual, width="stretch")
        if guardar:
            ok, res = guardar_imagen(evento_id, url, credito)
            if ok:
                _flash("success", "Imagen guardada." if url.strip() else "Imagen quitada.")
                st.rerun()
            else:
                st.error(str(res))


def _seccion_revision():
    st.markdown("#### Borradores y noticias publicadas")
    ok, eventos = listar_eventos_admin()
    if not ok:
        _mostrar_error(eventos)
        return
    if not eventos:
        st.info("Todavía no hay acontecimientos cargados en Supabase.")
        return

    archivadas = [e for e in eventos if not e.get("publicable") and e.get("vigencia") == "archivada"]
    borradores = [e for e in eventos if not e.get("publicable") and e.get("vigencia") != "archivada"]
    publicados = [e for e in eventos if e.get("publicable")]
    vinculos = activos_vinculados(tuple(str(e["id"]) for e in eventos[:40]))
    fuentes = fuentes_de_eventos(tuple(str(e["id"]) for e in borradores[:40]))
    if len(borradores) > 1:
        _acciones_en_lote(borradores, publicados)
    if borradores:
        st.markdown("**Pendientes de revisión / publicación**")
        for evento in borradores:
            with st.container(border=True):
                st.markdown(f"{_etiqueta_borrador(evento)} **{evento.get('titular', 'Sin titular')}**")
                st.caption(f"{ALCANCES.get(evento.get('alcance'), evento.get('alcance'))} · {ESTADOS.get(evento.get('estado_editorial'), evento.get('estado_editorial'))} · Importancia {evento.get('importancia', 'media')}")
                from napo_actualidad_datos import extraer_preparada
                preparada = extraer_preparada(evento.get("notas_editoriales_internas"))
                if preparada:
                    st.caption(f"🤖 Vino de la búsqueda automática de las {preparada[11:16]} del {preparada[8:10]}/{preparada[5:7]}. "
                               "Si no la publicás en 24 horas, se archiva sola.")
                with st.popover("🕘 Cambiar la hora de la noticia"):
                    from napo_actualidad import _editor_hora
                    _editor_hora({"id": evento["id"], "sort_at": preparada or evento.get("creado_en")}, f"bor_{evento['id']}")
                st.write(str(evento.get("resumen_actual") or ""))
                propias = fuentes.get(str(evento["id"]), [])
                if propias:
                    st.markdown("📰 **Fuente:** " + " · ".join(
                        f"{f.get('nombre_fuente', '')} — [«{str(f.get('titulo_original', ''))[:90]}»]({f.get('url', '')})"
                        for f in propias))
                else:
                    st.caption("📰 No encontré la fuente de este borrador.")
                from napo_reporte_noticia import extraer_por_que
                por_que = extraer_por_que(evento.get("notas_editoriales_internas"))
                st.caption("🎧 ¿Por qué importa? (va al reporte en audio): " + por_que if por_que else
                           "🎧 Sin «¿Por qué importa?»: el reporte en audio va a tener solo el resumen.")
                _editor_imagen(evento)
                _editor_activos(evento, vinculos.get(str(evento["id"]), []))
                _acciones_borrador(evento)
    else:
        st.success("No hay borradores pendientes.")
    if archivadas:
        with st.expander(f"🗄️ Archivadas ({len(archivadas)}): no se ven en el sitio"):
            for evento in archivadas:
                c_t, c_b = st.columns([4, 1], vertical_alignment="center")
                c_t.markdown(f"**{evento.get('titular', 'Sin titular')}**")
                if c_b.button("Recuperar", key=f"act_desarch_{evento['id']}", width="stretch"):
                    _ejecutar(archivar_evento, evento["id"], False, exito="Volvió a la lista de pendientes.")

    if publicados:
        st.caption(f"📰 Las {len(publicados)} noticias publicadas se ven y se editan en la solapa «Publicadas».")


def _momento_admin(evento: dict) -> str:
    """ISO de cuándo pasó la noticia (marca [Preparada] o creación), para ordenar y mostrar."""
    from napo_actualidad_datos import extraer_preparada
    return extraer_preparada(evento.get("notas_editoriales_internas")) or str(evento.get("creado_en") or "")


def _cb_pub_texto(eid: str):
    g = st.session_state.get
    ok, msg = editar_publicada(eid, {"titular": g(f"pub_tit_{eid}"), "resumen": g(f"pub_res_{eid}"),
                                     "por_que_importa": g(f"pub_pq_{eid}")})
    _flash("success" if ok else "error", msg)


def _cb_pub_importancia(eid: str):
    ok, msg = cambiar_importancia(eid, st.session_state.get(f"pub_imp_{eid}", "media"))
    _flash("success" if ok else "error", msg)


def _cb_pub_portada(eid: str):
    ok, msg = cambiar_titulo_portada(eid, st.session_state.get(f"pub_port_{eid}", ""))
    _flash("success" if ok else "error", msg)


def _cb_pub_actualizacion(eid: str):
    g = st.session_state.get
    ok, res = agregar_actualizacion(eid, {
        "tipo_cambio": g(f"pub_tipo_{eid}"), "estado": g(f"pub_est_{eid}"), "vigencia": "activa",
        "titulo": g(f"pub_ut_{eid}"), "detalle": g(f"pub_ud_{eid}"), "resumen_actual": g(f"pub_ur_{eid}") or "",
        "tipo_fuente": "periodistica", "fuente_nombre": g(f"pub_fn_{eid}"), "fuente_titulo": g(f"pub_ft_{eid}"),
        "fuente_url": g(f"pub_fu_{eid}"), "nota_fuente": ""})
    if ok:
        refrescar_sitio()
    _flash("success" if ok else "error", "Actualización publicada: queda en el registro de la noticia." if ok
           else (res if isinstance(res, str) else "No se pudo guardar la actualización."))


def _editor_publicada(evento: dict, vinculos: list[str]):
    """Todo lo editable de una noticia ya publicada, en un solo lugar (pedido de Emiliano, 9/12)."""
    from napo_actualidad import _editor_hora
    from napo_actualidad_datos import MAX_TITULO_PORTADA, extraer_titulo_portada
    from napo_reporte_noticia import extraer_por_que
    eid = str(evento["id"])
    nota = evento.get("notas_editoriales_internas")
    st.markdown(f"[👀 Ver en el sitio](?n={eid}&ref=lepo) · {ESTADOS.get(evento.get('estado_editorial'), '')} · "
                f"importancia {evento.get('importancia', 'media')}")
    st.markdown("**✏️ Texto** · para erratas y redacción (sin registro). Si un dato cambió, usá «Actualización o corrección».")
    st.text_input("Titular", value=str(evento.get("titular") or ""), max_chars=300, key=f"pub_tit_{eid}")
    st.text_area("Resumen", value=str(evento.get("resumen_actual") or ""), height=150, key=f"pub_res_{eid}")
    st.text_area("¿Por qué importa? (interpretación, sin recomendar)", value=extraer_por_que(nota), height=80,
                 key=f"pub_pq_{eid}")
    st.button("💾 Guardar el texto", key=f"pub_ok_{eid}", type="primary", on_click=_cb_pub_texto, args=(eid,))
    c1, c2 = st.columns(2)
    with c1:
        opciones = ["alta", "media", "baja"]
        actual = evento.get("importancia") if evento.get("importancia") in opciones else "media"
        st.selectbox("Importancia (ordena Inicio)", opciones, index=opciones.index(actual), key=f"pub_imp_{eid}",
                     on_change=_cb_pub_importancia, args=(eid,))
    with c2:
        st.text_input("Título en Inicio (vacío = el titular)", value=extraer_titulo_portada(nota),
                      max_chars=MAX_TITULO_PORTADA, key=f"pub_port_{eid}", on_change=_cb_pub_portada, args=(eid,))
    from napo_actualidad_datos import extraer_posteos, extraer_video
    st.text_input("▶️ Short o video de YouTube para mostrar en la noticia", value=extraer_video(nota), key=f"pub_yt_{eid}",
                  placeholder="https://www.youtube.com/shorts/…", on_change=_cb_pub_video, args=(eid,),
                  help="Se guarda solo al salir del cuadro. Se ve adentro de la página de la noticia. Vacío = lo saca.")
    st.text_area("🐦 Posteos de X para mostrar en la noticia (un link por renglón, hasta 3)",
                 value="\n".join(extraer_posteos(nota)), height=70, key=f"pub_x_{eid}",
                 placeholder="https://x.com/BCRAoficial/status/…", on_change=_cb_pub_posteos, args=(eid,),
                 help="Se guardan solos al salir del cuadro. Se ven en la página de la noticia, con link para abrirlos en X.")
    b1, b2, b3, b4 = st.columns(4)
    with b1, st.popover("🕘 Hora", width="stretch"):
        _editor_hora({"id": eid, "sort_at": _momento_admin(evento)}, f"pub_{eid}")
    with b2:
        _editor_activos(evento, vinculos)
    with b3:
        _editor_imagen(evento)
    with b4:
        _accion_despublicar(evento)
    with st.popover("📝 Actualización o corrección (queda en el historial)", width="stretch"):
        st.caption("«Corrección» marca la noticia como «Corregida» en público.")
        tipos = ["contexto", "correccion", "confirmacion", "respuesta_oficial", "desmentida", "cierre", "otro"]
        st.selectbox("Tipo", tipos, format_func=lambda x: TIPOS_CAMBIO[x].split(" (")[0], key=f"pub_tipo_{eid}")
        estados = list(ESTADOS)
        est = evento.get("estado_editorial") if evento.get("estado_editorial") in estados else "reportada"
        st.selectbox("Estado después del cambio", estados, index=estados.index(est), format_func=lambda x: ESTADOS[x],
                     key=f"pub_est_{eid}")
        st.text_input("Título de la actualización", key=f"pub_ut_{eid}")
        st.text_area("Qué cambió", height=80, key=f"pub_ud_{eid}")
        st.text_area("Nuevo resumen (opcional)", height=80, key=f"pub_ur_{eid}")
        st.text_input("Fuente: medio u organismo", key=f"pub_fn_{eid}")
        st.text_input("Fuente: título original", key=f"pub_ft_{eid}")
        st.text_input("Fuente: link", key=f"pub_fu_{eid}")
        st.button("Publicar la actualización", key=f"pub_up_{eid}", type="primary", on_click=_cb_pub_actualizacion,
                  args=(eid,))


def _limpieza_activos_de_afuera(publicados: list[dict], vinculos: dict):
    """Noticias ya publicadas de afuera con acciones argentinas vinculadas sin nombrarlas (de antes del filtro del 9/12):
    se muestran juntas para sacarlas con un botón."""
    casos = []
    for e in publicados:
        sobran = acciones_sin_nombrar(e.get("titular"), e.get("resumen_actual"), e.get("paises"), e.get("alcance"),
                                      vinculos.get(str(e["id"]), []))
        if sobran and e.get("paises"):  # sin países cargados no se adivina
            casos.append((e, sobran))
    if not casos:
        return
    with st.expander(f"🧹 {len(casos)} noticia(s) de afuera con acciones argentinas vinculadas sin nombrarlas"):
        st.caption("Vienen de antes del filtro: la búsqueda les ponía GGAL o YPF «por las dudas». Sacarlas no cambia el "
                   "texto de la noticia, solo deja de aparecer en la ficha de esas empresas.")
        for e, sobran in casos:
            c_t, c_b = st.columns([4, 1], vertical_alignment="center")
            c_t.markdown(f"**{str(e.get('titular', ''))[:90]}** · sobran: {', '.join(sobran)}")
            if c_b.button("Sacar", key=f"limp_{e['id']}", width="stretch"):
                _ejecutar(quitar_activos, e["id"], sobran, exito=f"Listo: se sacaron {', '.join(sobran)}.")
        if len(casos) > 1 and st.button(f"Sacar en las {len(casos)}", key="limp_todas", type="primary"):
            for e, sobran in casos:
                quitar_activos(e["id"], sobran)
            refrescar_sitio()
            _flash("success", f"Listo: se limpiaron {len(casos)} noticias.")
            st.rerun()


def _seccion_publicadas():
    """Solapa «📰 Publicadas»: lo que está en el sitio, de la más nueva a la más vieja, cada una editable por completo."""
    from napo_actualidad_integracion import _sin_tildes_simple
    ok, eventos = listar_eventos_admin(100)
    if not ok:
        _mostrar_error(eventos)
        return
    publicados = sorted([e for e in eventos or [] if e.get("publicable")], key=_momento_admin, reverse=True)
    if not publicados:
        st.info("Todavía no hay noticias publicadas.")
        return
    _bloque_reportes_faltantes()
    _aviso_repetidas(publicados)
    buscar = _sin_tildes_simple(st.text_input("🔎 Buscar en las publicadas", key="pub_buscar",
                                              placeholder="Milei, Fed, YPF…"))
    lista = [e for e in publicados if not buscar or buscar in _sin_tildes_simple(
        f"{e.get('titular', '')} {e.get('resumen_actual', '')}")]
    st.caption(f"{len(lista)} de {len(publicados)} publicadas · de la más nueva a la más vieja.")
    vinculos = activos_vinculados(tuple(str(e["id"]) for e in lista[:40]))
    _limpieza_activos_de_afuera(lista[:40], vinculos)
    for evento in lista[:40]:
        cuando = _momento_admin(evento)
        fecha = f"{cuando[8:10]}/{cuando[5:7]} {cuando[11:16]}" if len(cuando) >= 16 else ""
        with st.expander(f"{fecha} · {str(evento.get('titular', 'Sin titular'))[:110]}"):
            _editor_publicada(evento, vinculos.get(str(evento["id"]), []))


def _fecha_programada(evento: dict):
    from datetime import datetime

    from napo_config import TZ_ARG
    valor = evento.get("publicar_programado_en")
    if not valor:
        return None
    try:
        return datetime.fromisoformat(str(valor).replace("Z", "+00:00")).astimezone(TZ_ARG)
    except ValueError:
        return None


def _etiqueta_borrador(evento: dict) -> str:
    cuando = _fecha_programada(evento)
    return f":blue-badge[📅 Programada · {cuando:%d/%m %H:%M}]" if cuando else ":gray-badge[📝 Borrador]"


def _ejecutar(funcion, *args, exito: str):
    ok, res = funcion(*args)
    if ok:
        refrescar_sitio()
        _flash("success", res if isinstance(res, str) and exito == "" else exito)
        st.rerun()
    else:
        _mostrar_error(res)


def _editor_borrador(evento: dict):
    """«✏️ Editar»: cambiar título, resumen, importancia y «¿Por qué importa?» antes de publicar."""
    from napo_reporte_noticia import extraer_por_que
    eid = evento["id"]
    with st.popover("✏️ Editar la nota", width="stretch"):
        with st.form(f"editar_{eid}", clear_on_submit=False):
            titular = st.text_input("Titular", value=str(evento.get("titular") or ""), max_chars=300, key=f"ed_tit_{eid}")
            resumen = st.text_area("Resumen", value=str(evento.get("resumen_actual") or ""), height=160, key=f"ed_res_{eid}")
            por_que = st.text_area("¿Por qué importa? (interpretación, va al reporte en audio)",
                                   value=extraer_por_que(evento.get("notas_editoriales_internas")), height=90,
                                   key=f"ed_pq_{eid}", help="A quién afecta y por qué. Sin «alcista/bajista», sin recomendar.")
            opciones = ["alta", "media", "baja"]
            actual = evento.get("importancia") if evento.get("importancia") in opciones else "media"
            importancia = st.selectbox("Importancia", opciones, index=opciones.index(actual), key=f"ed_imp_{eid}")
            guardar = st.form_submit_button("💾 Guardar cambios", type="primary", width="stretch")
        st.caption("La fuente y los activos vinculados se cambian aparte (🏷️ Activos vinculados).")
        if guardar:
            _ejecutar(editar_borrador, eid, {"titular": titular, "resumen": resumen, "por_que_importa": por_que,
                                             "importancia": importancia,
                                             "nota_anterior": evento.get("notas_editoriales_internas")},
                      exito="✏️ Cambios guardados.")


def _acciones_borrador(evento: dict):
    """Como en WordPress: Publicar ahora · Programar · Eliminar. El borrador queda guardado mientras tanto."""
    from datetime import datetime, timedelta

    from napo_config import TZ_ARG
    eid = evento["id"]
    sin_verificar = evento.get("estado_editorial") == "en_verificacion"
    if sin_verificar:
        st.warning("Todavía está «En verificación»: abrí la fuente de arriba, revisá los datos y, si está todo bien, "
                   "tocá el botón de abajo. La fuente se mantiene: no hay que volver a cargarla.")
        if st.button("✅ Ya abrí la fuente: pasar a «Reportada»", key=f"act_rep_{eid}", width="stretch"):
            _ejecutar(marcar_reportada, eid, exito="Lista: ahora está «Reportada» y ya la podés publicar o programar.")
    _editor_borrador(evento)
    c1, c2, c3 = st.columns(3)
    with c1:
        deshabilitado = sin_verificar or evento.get("vigencia") == "archivada"
        if st.button("🚀 Publicar ahora", key=f"act_pub_{eid}", disabled=deshabilitado, type="primary",
                     width="stretch"):
            with st.spinner("Publicando y creando el reporte en audio..."):
                ok_pub, res_pub = publicar_evento(eid)
                creados, errores = _crear_reportes([eid]) if ok_pub else (0, [])
            if ok_pub:
                refrescar_sitio()
                if evento.get("publicar_programado_en"):
                    programar_evento(eid, None)
                if creados:
                    _flash("success", "Noticia publicada, con su reporte en audio en la sección Reportes.")
                else:
                    _flash("warning", "Noticia publicada, pero no se pudo crear su reporte en audio: "
                           + (" | ".join(errores) or "probá con «Crear los reportes que faltan»."))
                st.rerun()
            else:
                _mostrar_error(res_pub)
    with c2:
        with st.popover("📅 Programar", width="stretch", disabled=sin_verificar):
            actual = _fecha_programada(evento)
            if actual:
                st.caption(f"Se publica sola el {actual:%d/%m a las %H:%M} (hora Argentina), con su reporte en audio.")
            base = actual or (datetime.now(TZ_ARG) + timedelta(hours=1)).replace(minute=0, second=0, microsecond=0)
            dia = st.date_input("Día", value=base.date(), key=f"prog_dia_{eid}", format="DD/MM/YYYY")
            hora = st.time_input("Hora (Argentina)", value=base.time(), key=f"prog_hora_{eid}", step=900)
            if st.button("Programar", key=f"prog_ok_{eid}", type="primary", width="stretch"):
                cuando = datetime.combine(dia, hora, tzinfo=TZ_ARG)
                if cuando <= datetime.now(TZ_ARG):
                    st.error("Elegí un momento futuro. Para publicar ya, usá «Publicar ahora».")
                else:
                    _ejecutar(programar_evento, eid, cuando, exito=f"Programada para el {cuando:%d/%m a las %H:%M}.")
            if actual and st.button("Quitar la programación", key=f"prog_no_{eid}", width="stretch"):
                _ejecutar(programar_evento, eid, None, exito="Se quitó la programación: queda como borrador.")
            st.caption("Se publica con la primera visita al sitio después de esa hora.")
    with c3:
        if evento.get("publicado_en"):  # ya estuvo publicada: no se borra (registro), se archiva
            with st.popover("🗄️ Archivar", width="stretch"):
                st.markdown("**¿Archivar esta nota?**")
                st.caption("Ya estuvo publicada alguna vez, así que no se borra (queda registro). Archivada sale de esta "
                           "lista y no se ve en el sitio. La podés recuperar desde «Archivadas», abajo.")
                if st.button("Sí, archivar", key=f"act_arch_{eid}", type="primary", width="stretch"):
                    _ejecutar(archivar_evento, eid, exito=f"Se archivó «{str(evento.get('titular', ''))[:60]}».")
        else:
            with st.popover("🗑️ Eliminar", width="stretch"):
                st.markdown("**¿Eliminar este borrador?**")
                st.caption("Se borra para siempre, con sus fuentes. No se puede deshacer.")
                if st.button("Sí, eliminar", key=f"act_del_{eid}", type="primary", width="stretch"):
                    _ejecutar(eliminar_borrador, eid, exito=f"Se eliminó «{str(evento.get('titular', ''))[:60]}».")


def _norm_titular(t) -> str:
    import re
    import unicodedata
    t = "".join(c for c in unicodedata.normalize("NFD", str(t or "").lower()) if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9 ]+", "", " ".join(t.split()))


def ya_publicadas(borradores: list[dict], publicados: list[dict]) -> set[str]:
    """Ids de borradores cuyo titular ya está publicado (las búsquedas a veces traen la misma noticia otra vez)."""
    vistos = {_norm_titular(e.get("titular")) for e in publicados}
    return {str(e["id"]) for e in borradores if _norm_titular(e.get("titular")) in vistos}


def _acciones_en_lote(borradores: list[dict], publicados: list[dict]):
    """«⚡ Varias de una»: publicar o descartar muchas noticias juntas (con su reporte en audio)."""
    repetidas = ya_publicadas(borradores, publicados)
    listas = [e for e in borradores if e.get("estado_editorial") != "en_verificacion" and str(e["id"]) not in repetidas]
    etiqueta = {str(e["id"]): (("🔁 YA PUBLICADA · " if str(e["id"]) in repetidas else
                               "🔎 En verificación · " if e.get("estado_editorial") == "en_verificacion" else "")
                              + str(e.get("titular") or "Sin titular")[:110]) for e in borradores}
    with st.expander(f"⚡ Varias de una: publicar o descartar en lote ({len(borradores)} pendientes)", expanded=True):
        if repetidas:
            st.warning(f"{len(repetidas)} {'borrador repite' if len(repetidas) == 1 else 'borradores repiten'} una noticia que ya "
                       "está publicada (marcados con 🔁). Conviene descartarlos.")
        c1, c2 = st.columns(2)
        if c1.button("Marcar la lista para publicar" if len(listas) == 1 else f"Marcar las {len(listas)} listas para publicar", key="lote_todas", width="stretch",
                     disabled=not listas):
            st.session_state["lote_ids"] = [str(e["id"]) for e in listas]
        if c2.button("Marcar la repetida" if len(repetidas) == 1 else f"Marcar las {len(repetidas)} repetidas", key="lote_rep", width="stretch", disabled=not repetidas):
            st.session_state["lote_ids"] = sorted(repetidas)
        if st.session_state.pop("_lote_limpiar", False):
            st.session_state["lote_ids"] = []
        st.session_state["lote_ids"] = [i for i in st.session_state.get("lote_ids", []) if i in etiqueta]
        elegidos = st.multiselect("Noticias elegidas", list(etiqueta), key="lote_ids", format_func=lambda i: etiqueta[i],
                                  placeholder="Elegí una o más (o usá los botones de arriba)")
        publicables = [i for i in elegidos if i not in repetidas
                       and next(e for e in borradores if str(e["id"]) == i).get("estado_editorial") != "en_verificacion"]
        b1, b2 = st.columns(2)
        if b1.button(f"🚀 Publicar {len(publicables)}", key="lote_pub", type="primary", width="stretch",
                     disabled=not publicables,
                     help="Las «En verificación» y las repetidas no se publican desde acá."):
            ok_ids, errores = [], []
            with st.spinner(f"Publicando {len(publicables)} noticias y creando sus reportes en audio..."):
                for i in publicables:
                    ok, res = publicar_evento(i)
                    (ok_ids.append(i) if ok else errores.append(f"«{etiqueta[i][:50]}»: {str(res)[:120]}"))
                creados, err_rep = _crear_reportes(ok_ids) if ok_ids else (0, [])
            refrescar_sitio()
            st.session_state["_lote_limpiar"] = True
            if errores or err_rep:
                _flash("warning", f"Se publicaron {len(ok_ids)} de {len(publicables)} ({creados} reportes en audio). "
                       + " | ".join((errores + list(err_rep))[:4]))
            else:
                _flash("success", f"Listo: {len(ok_ids)} noticias publicadas, con {creados} reportes en audio.")
            st.rerun()
        with b2.popover(f"🗑️ Descartar {len(elegidos)}", width="stretch", disabled=not elegidos):
            st.caption("Las que nunca se publicaron se borran para siempre; las que ya estuvieron publicadas se archivan.")
            if st.button("Sí, descartar", key="lote_del", type="primary", width="stretch"):
                hechas, errores = 0, []
                for i in elegidos:
                    e = next(x for x in borradores if str(x["id"]) == i)
                    ok, res = archivar_evento(i) if e.get("publicado_en") else eliminar_borrador(i)
                    if ok:
                        hechas += 1
                    else:
                        errores.append(str(res)[:120])
                refrescar_sitio()
                st.session_state["_lote_limpiar"] = True
                _flash("success" if not errores else "warning",
                       f"Se descartaron {hechas} de {len(elegidos)}." + (" " + " | ".join(errores[:3]) if errores else ""))
                st.rerun()


def publicadas_repetidas(publicados: list[dict]) -> list[list[dict]]:
    """Grupos de noticias publicadas con el mismo titular (la primera de cada grupo es la más reciente)."""
    grupos: dict[str, list[dict]] = {}
    for e in publicados:
        clave = " ".join(str(e.get("titular") or "").casefold().split())
        if clave:
            grupos.setdefault(clave, []).append(e)
    return [g for g in grupos.values() if len(g) > 1]


def _aviso_repetidas(publicados: list[dict]):
    """Si una noticia quedó publicada dos veces, avisa y deja pasar la copia vieja a borrador (en el sitio ya se ve una sola)."""
    repetidas = publicadas_repetidas(publicados)
    if not repetidas:
        return
    st.warning(f"⚠️ Hay {len(repetidas)} noticia(s) publicada(s) más de una vez. En el sitio se muestra una sola (la más nueva), "
               "pero conviene pasar las copias a borrador. Después tocá «Crear los reportes que faltan» por si hace falta rehacer su audio.")
    for grupo in repetidas:
        for copia in grupo[1:]:
            with st.container(border=True):
                st.markdown(f"**Copia de:** {html.escape(str(copia.get('titular', '')))}")
                st.caption(f"Publicada {copia.get('publicado_en') or copia.get('actualizado_en', '')}")
                _accion_despublicar(copia)


def _accion_despublicar(evento: dict):
    with st.popover("↩️ Volver a borrador"):
        st.markdown("**¿Sacarla del sitio?**")
        st.caption("Deja de verse en Actualidad y se borra su reporte en audio automático. Queda como borrador: "
                   "la podés corregir y volver a publicar (lo que ya se publicó no se elimina). Si el problema es un error en la noticia, "
                   "mejor publicá una corrección: así queda registro.")
        if st.button("Sí, volver a borrador", key=f"act_despub_{evento['id']}", type="primary"):
            _ejecutar(despublicar_evento, evento["id"], str(evento.get("titular", "")), str(evento.get("resumen_actual", "")),
                      exito="")


def _crear_reportes(ids: list[str] | None = None) -> tuple[int, list[str]]:
    try:
        from napo_reporte_noticia import crear_reportes_faltantes
        return crear_reportes_faltantes(ids)
    except Exception as exc:  # que un problema con el audio nunca impida publicar
        return 0, [f"{type(exc).__name__}: {exc}"[:200]]


def _bloque_reportes_faltantes():
    """Cada noticia publicada lleva su reporte en audio: avisa si falta alguno y lo crea con un clic."""
    from napo_actualidad_datos import cargar_actualidad_publicada
    from napo_reporte_noticia import noticias_sin_reporte
    from napo_reportes import listar_reportes

    datos = cargar_actualidad_publicada()
    reportes = listar_reportes(100)
    if datos.get("status") != "ok" or reportes is None:
        return
    from napo_reporte_noticia import corregir_reportes, reportes_a_corregir
    mal = reportes_a_corregir(datos.get("events", []), reportes)
    if mal:
        with st.container(border=True):
            st.markdown(f"**🔁 {len(mal)} reporte(s) en audio con el tema equivocado**")
            st.caption("Por ejemplo, una noticia del empleo en EE. UU. que quedó bajo «Apple». Se rehacen bajo la empresa "
                       "nombrada en el titular o, si no nombra ninguna, bajo el país o mercado (con audio nuevo).")
            if st.button(f"Corregir los {len(mal)} reportes", key="act_corregir_reportes"):
                with st.spinner("Rehaciendo los reportes con su audio..."):
                    hechos, errores = corregir_reportes(datos.get("events", []), reportes)
                refrescar_sitio()
                _flash("warning" if errores else "success",
                       f"Se corrigieron {hechos} reporte(s)." + (" Fallaron: " + " | ".join(errores) if errores else ""))
                st.rerun()
    faltan = noticias_sin_reporte(datos.get("events", []), reportes)
    if not faltan:
        st.caption("🎧 Todas las noticias publicadas tienen su reporte en audio.")
        return
    with st.container(border=True):
        st.markdown(f"**🎧 {len(faltan)} noticia(s) publicada(s) sin reporte en audio**")
        st.caption(" · ".join(str(e.get("title", ""))[:70] for e in faltan[:5]))
        if st.button(f"Crear los {len(faltan)} reportes que faltan", key="act_crear_reportes", type="primary"):
            with st.spinner("Generando la voz y publicando los reportes (puede tardar un minuto)..."):
                creados, errores = _crear_reportes()
            if errores:
                _flash("warning", f"Se crearon {creados} reporte(s). Fallaron: " + " | ".join(errores))
            else:
                _flash("success", f"Se crearon {creados} reporte(s) en audio. Ya están en la sección Reportes.")
            st.rerun()


def _seccion_actualizaciones():
    st.markdown("#### Agregar actualización a un acontecimiento")
    ok, eventos = listar_eventos_admin()
    if not ok:
        _mostrar_error(eventos)
        return
    if not eventos:
        st.info("Primero creá un acontecimiento.")
        return
    opciones = {str(e["id"]): e for e in eventos if e.get("vigencia") != "archivada"}
    if not opciones:
        st.info("No hay acontecimientos activos para actualizar.")
        return
    with st.form("actualidad_admin_update_form", clear_on_submit=False):
        evento_id = st.selectbox(
            "Acontecimiento", list(opciones),
            format_func=lambda x: f"{'Publicado' if opciones[x].get('publicable') else 'Borrador'} · {opciones[x].get('titular', x)}",
        )
        tipo_cambio = st.selectbox("Tipo de actualización", list(TIPOS_CAMBIO), format_func=lambda x: TIPOS_CAMBIO[x])
        estado = st.selectbox("Estado resultante", list(ESTADOS), index=1, format_func=lambda x: ESTADOS[x])
        vigencia = st.selectbox("Vigencia", list(VIGENCIAS), index=0, format_func=lambda x: VIGENCIAS[x])
        titulo = st.text_input("Título de la actualización")
        detalle = st.text_area("Qué cambió y qué evidencia lo respalda", height=110)
        resumen_actual = st.text_area("Nuevo resumen actual (opcional)", height=80)
        st.markdown("**Fuente de esta actualización**")
        col1, col2 = st.columns(2)
        with col1:
            tipo_fuente = st.selectbox("Tipo de fuente de actualización", list(TIPOS_FUENTE), index=1, format_func=lambda x: TIPOS_FUENTE[x])
            fuente_nombre = st.text_input("Nombre de la fuente de actualización")
        with col2:
            fuente_titulo = st.text_input("Título original de la fuente de actualización")
            fuente_url = st.text_input("URL de la fuente de actualización")
        nota_fuente = st.text_input("Nota de verificación de esta fuente (opcional)")
        guardar = st.form_submit_button("Agregar actualización al historial", type="primary", width="stretch")
    if guardar:
        ok_upd, resultado = agregar_actualizacion(evento_id, {
            "tipo_cambio": tipo_cambio, "estado": estado, "vigencia": vigencia,
            "titulo": titulo, "detalle": detalle, "resumen_actual": resumen_actual,
            "tipo_fuente": tipo_fuente, "fuente_nombre": fuente_nombre,
            "fuente_titulo": fuente_titulo, "fuente_url": fuente_url,
            "nota_fuente": nota_fuente,
        })
        if ok_upd:
            _flash("success", "Actualización agregada. El historial anterior se conservó.")
            st.rerun()
        else:
            _mostrar_error(resultado)


def _titulares_existentes() -> set[str]:
    """Titulares ya cargados (en minúsculas), para no duplicar una noticia por un doble clic."""
    ok, eventos = listar_eventos_admin()
    if not ok:
        return set()
    return {str(e.get("titular", "")).strip().casefold() for e in eventos}


CAMPOS_CARGA = ("titular", "resumen", "alcance", "paises", "sectores", "importancia", "fecha_hecho", "tipo_fuente",
                "fuente_nombre", "fuente_titulo", "fuente_url", "nota_fuente", "nota_interna", "activos_tickers",
                "activos_justificacion", "activos_tipo", "activos_relevancia", "por_que_importa", "preparado_en")


def acciones_sin_nombrar(titular, resumen, paises, alcance, tickers) -> list[str]:
    """Acciones argentinas vinculadas «por las dudas» a una noticia que no es de Argentina: las que el titular o el
    resumen no nombran (ni por ticker ni por una palabra propia del nombre). Vacío si la noticia es de Argentina o de
    una empresa."""
    from napo_actualidad_integracion import _sin_tildes_simple
    from napo_config import ACTIVOS
    paises = ", ".join(paises) if isinstance(paises, (list, tuple)) else str(paises or "")
    if "argentin" in _sin_tildes_simple(paises) or alcance == "empresa":
        return []
    texto = _sin_tildes_simple(f"{titular or ''} {resumen or ''}")
    genericas = {"grupo", "financiero", "banco", "energia", "holding", "argentina", "sociedad", "compania", "inversiones"}

    def nombrada(t: str) -> bool:
        nombre = _sin_tildes_simple(ACTIVOS.get(str(t).upper(), {}).get("nombre", ""))
        palabras = [w for w in re.findall(r"[a-z0-9]+", nombre) if len(w) >= 4 and w not in genericas]
        return (bool(re.search(rf"\b{re.escape(str(t).lower())}\b", texto))
                or any(re.search(rf"\b{re.escape(w)}\b", texto) for w in palabras))
    return [t for t in tickers if ACTIVOS.get(str(t).upper(), {}).get("tipo") == "Acción" and not nombrada(t)]


def depurar_activos(noticia: dict) -> dict:
    """Saca las acciones argentinas «por las dudas» de las noticias que no son de Argentina (la búsqueda le ponía GGAL e
    YPF a las noticias de la Fed): quedan solo si la noticia las nombre."""
    tickers = noticia.get("activos_tickers")
    if not tickers:
        return noticia
    lista = tickers if isinstance(tickers, list) else [t.strip() for t in str(tickers).split(",") if t.strip()]
    sobran = set(acciones_sin_nombrar(noticia.get("titular"), noticia.get("resumen"), noticia.get("paises"),
                                      noticia.get("alcance"), lista))
    return dict(noticia, activos_tickers=[t for t in lista if t not in sobran]) if sobran else noticia


def leer_carga_multiple(texto: str, estado: str = "en_verificacion") -> tuple[list[dict], str | None]:
    """Lee el bloque pegado (una lista JSON de noticias) y valida cada una con las mismas reglas que «Noticia manual».

    Devuelve ([{"datos": ..., "errores": [...]}, ...], None) o ([], mensaje de error general).
    El estado lo elige el operador en pantalla (no se toma del texto pegado).
    """
    import json

    from napo_actualidad_integracion import armar_payload_macro

    texto = str(texto or "").strip()
    if not texto:
        return [], "Pegá la lista de noticias."
    inicio, fin = texto.find("["), texto.rfind("]")
    try:
        datos = json.loads(texto[inicio:fin + 1] if inicio != -1 and fin > inicio else texto)
    except (ValueError, json.JSONDecodeError) as exc:
        return [], f"No pude leer el bloque: {exc}"
    if isinstance(datos, dict):
        datos = datos.get("noticias", [datos])
    if not isinstance(datos, list) or not datos:
        return [], "El bloque tiene que ser una lista de noticias."
    salida = []
    for item in datos[:20]:
        if not isinstance(item, dict):
            salida.append({"datos": {}, "errores": ["No es una noticia válida."]})
            continue
        noticia = {k: item.get(k) for k in CAMPOS_CARGA if item.get(k) not in (None, "")}
        if isinstance(noticia.get("paises"), list):
            noticia["paises"] = ", ".join(noticia["paises"])
        if isinstance(noticia.get("sectores"), list):
            noticia["sectores"] = ", ".join(noticia["sectores"])
        noticia["estado"] = estado
        noticia = depurar_activos(noticia)
        _, errores = armar_payload_macro(noticia)
        salida.append({"datos": noticia, "errores": errores})
    return salida, None


def _lista_fuentes_cocina():
    """Desplegable con las fuentes aprobadas: solo se aceptan noticias de estas (napo_fuentes.py)."""
    from napo_fuentes import por_categoria
    with st.expander("✅ Fuentes aprobadas (solo se aceptan noticias de estas)"):
        for titulo, nombres in por_categoria():
            st.markdown(f"**{titulo}:** " + " · ".join(nombres))
        st.caption("Para sumar o sacar una fuente, pedíselo a Claude (se edita en napo_fuentes.py).")


URL_PREPARADAS = "https://raw.githubusercontent.com/emilianopereirag7/Napo-App/noticias/noticias_preparadas.json"


API_COMMITS_PREPARADAS = ("https://api.github.com/repos/emilianopereirag7/Napo-App/commits"
                          "?sha=noticias&path=noticias_preparadas.json&since={desde}&per_page=10")
RAW_PREPARADAS = "https://raw.githubusercontent.com/emilianopereirag7/Napo-App/{sha}/noticias_preparadas.json"


def hora_preparada(texto: str) -> str:
    """«07/12/2026 13:40 (hora Argentina)» → «2026-12-07T13:40:00-03:00» (vacío si no se entiende)."""
    from datetime import datetime
    m = re.search(r"(\d{2})/(\d{2})/(\d{4})\s+(\d{1,2}):(\d{2})", str(texto or ""))
    if not m:
        return ""
    d, mes, a, h, mi = (int(x) for x in m.groups())
    try:
        return datetime(a, mes, d, h, mi).strftime("%Y-%m-%dT%H:%M:00-03:00")
    except ValueError:
        return ""


def juntar_tandas(tandas: list[dict]) -> dict:
    """Une varias tandas de noticias preparadas (la más nueva primero) sin repetir titulares.
    Cada noticia lleva `preparado_en` (la hora de su tanda) para ordenarla en el sitio por cuándo pasó."""
    vistas, noticias, horas = set(), [], []
    for t in tandas:
        if not isinstance(t, dict):
            continue
        if t.get("preparado"):
            horas.append(str(t["preparado"]).replace(" (hora Argentina)", ""))
        cuando = hora_preparada(t.get("preparado"))
        for n in t.get("noticias") or []:
            clave = str((n or {}).get("titular", "")).strip().casefold()
            if clave and clave not in vistas:
                vistas.add(clave)
                noticias.append({**n, "preparado_en": n.get("preparado_en") or cuando} if cuando else n)
    return {"preparado": " · ".join(horas[:6]) + (" (hora Argentina)" if horas else ""), "noticias": noticias}


ATOM_PREPARADAS = "https://github.com/emilianopereirag7/Napo-App/commits/noticias.atom"


def shas_de_atom(xml: str, desde) -> list[str]:
    """Commits «Noticias preparadas …» del feed Atom de la rama noticias, posteriores a `desde` (más nuevo primero)."""
    from datetime import datetime
    shas = []
    for entrada in re.findall(r"<entry>(.*?)</entry>", xml or "", flags=re.S):
        sha = re.search(r"Commit/([0-9a-f]{40})", entrada)
        titulo = re.search(r"<title>\s*(.*?)\s*</title>", entrada, flags=re.S)
        cuando = re.search(r"<updated>([^<]+)</updated>", entrada)
        if not (sha and titulo and cuando) or not titulo.group(1).startswith("Noticias preparadas"):
            continue
        try:
            if datetime.fromisoformat(cuando.group(1).replace("Z", "+00:00")) < desde:
                continue
        except ValueError:
            continue
        shas.append(sha.group(1))
    return shas


def _shas_del_dia(horas: int) -> list[str]:
    """SHAs de las tandas de las últimas `horas`. Primero el feed Atom (no tiene el límite de la API, que en
    Streamlit Cloud se agota porque muchas apps comparten la misma IP); si falla, la API."""
    from datetime import datetime, timedelta, timezone
    desde = datetime.now(timezone.utc) - timedelta(hours=horas)
    try:
        r = requests.get(ATOM_PREPARADAS, timeout=15, headers={"Accept": "application/atom+xml"})
        if r.status_code == 200:
            shas = shas_de_atom(r.text, desde)
            if shas:
                return shas
    except requests.RequestException:
        pass
    try:
        r = requests.get(API_COMMITS_PREPARADAS.format(desde=desde.strftime("%Y-%m-%dT%H:%M:%SZ")), timeout=15,
                         headers={"Accept": "application/vnd.github+json"})
        commits = r.json() if r.status_code == 200 else []
        return [c.get("sha", "") for c in commits if isinstance(c, dict) and c.get("sha")]
    except (requests.RequestException, ValueError):
        return []


def traer_preparadas_del_dia(horas: int = 24) -> tuple[bool, str, str]:
    """Todas las tandas de las últimas `horas` (cada búsqueda reemplaza el archivo: sin esto, la del mediodía pisaba
    la de la mañana). Usa la API pública de GitHub; si falla, la última tanda sola."""
    import json
    try:
        shas = _shas_del_dia(horas)
        if not shas:
            return traer_preparadas()
        tandas = []
        for sha in shas[:10]:  # del más nuevo al más viejo
            r = requests.get(RAW_PREPARADAS.format(sha=sha), timeout=15)
            if r.status_code == 200:
                try:
                    tandas.append(json.loads(r.text))
                except ValueError:
                    continue
        if not tandas:
            return traer_preparadas()
        junto = juntar_tandas(tandas)
        return True, json.dumps(junto["noticias"], ensure_ascii=False, indent=1), junto["preparado"]
    except (requests.RequestException, ValueError):
        return traer_preparadas()


def traer_preparadas() -> tuple[bool, str, str]:
    """Baja la última tanda de noticias preparadas. Devuelve (ok, texto JSON o mensaje de error, cuándo se preparó)."""
    import json

    url = _secreto("NOTICIAS_PREPARADAS_URL") or URL_PREPARADAS
    try:
        resp = requests.get(url, timeout=15, headers={"Cache-Control": "no-cache"})
    except requests.RequestException as exc:
        return False, f"No se pudo conectar ({type(exc).__name__}).", ""
    if resp.status_code == 404:
        return False, "Todavía no hay noticias preparadas.", ""
    if resp.status_code != 200:
        return False, f"No se pudieron traer (error {resp.status_code}).", ""
    try:
        datos = json.loads(resp.text)
    except ValueError:
        return False, "El archivo de noticias preparadas no es válido.", ""
    cuando = str(datos.get("preparado", "")) if isinstance(datos, dict) else ""
    return True, resp.text, cuando


def _cb_traer_preparadas():
    ss = st.session_state
    ok, texto, cuando = traer_preparadas_del_dia()
    if ok:
        ss["carga_texto"] = texto
        ss.pop("carga_guardada", None)
        ss["carga_traer_aviso"] = ("success", "Listo: se trajeron las noticias preparadas"
                                   + (f" ({cuando})" if cuando else "") + ". Revisalas abajo.")
    else:
        ss["carga_traer_aviso"] = ("warning", texto)


def _seccion_carga_multiple():
    """Varias noticias manuales de una vez: pegar, revisar la vista previa y guardar los borradores."""
    st.markdown("#### Cargar varias noticias de una vez")
    st.caption(
        "Pegá una lista de noticias (formato JSON, como el archivo CARGA_NOTICIAS_*.json del repositorio). Se valida cada una "
        "con las mismas reglas que «Noticia manual»; se guardan como borradores y se publican desde «Revisar y publicar». "
        "Las que ya existen (mismo titular) se saltean."
    )
    _lista_fuentes_cocina()
    ss = st.session_state
    st.button("📥 Traer las noticias preparadas (todas las del día)", key="carga_traer", on_click=_cb_traer_preparadas,
              help="Trae todas las tandas de las últimas 24 horas que dejó lista la búsqueda automática (solo fuentes aprobadas). "
                   "Las que ya cargaste se saltean solas.")
    aviso = ss.pop("carga_traer_aviso", None)
    if aviso:
        getattr(st, aviso[0])(aviso[1])
    texto = st.text_area("Noticias", key="carga_texto", height=220, placeholder='[{"titular": "...", "resumen": "...", ...}]')
    estado = st.selectbox(
        "Estado con el que se guardan", ["en_verificacion", "reportada"],
        format_func=lambda x: {"en_verificacion": "En verificación (todavía no abrí las fuentes)",
                               "reportada": "Reportada (ya abrí y revisé cada fuente)"}[x],
        key="carga_estado",
    )
    if not texto.strip():
        return
    noticias, error = leer_carga_multiple(texto, estado)
    if error:
        st.error(error)
        return
    existentes = _titulares_existentes()
    validas = []
    for i, n in enumerate(noticias, start=1):
        titular = str(n["datos"].get("titular", "(sin titular)"))
        repetida = titular.strip().casefold() in existentes
        with st.container(border=True):
            st.markdown(f"**{i}. {titular}**")
            st.caption(f"{n['datos'].get('alcance', '?')} · {n['datos'].get('fuente_nombre', 'sin fuente')} · "
                       f"{n['datos'].get('fecha_hecho', 'sin fecha')}")
            if repetida:
                st.info("Ya está cargada: se saltea.")
            elif n["errores"]:
                st.error(" ".join(n["errores"]))
            else:
                url = str(n["datos"].get("fuente_url", ""))
                if n["datos"].get("por_que_importa"):
                    st.caption("🎧 ¿Por qué importa? (interpretación, va al reporte en audio): "
                               + str(n["datos"]["por_que_importa"]))
                st.markdown(f"✅ Lista para guardar · [abrir la fuente original]({url})")
                validas.append(n["datos"])
    huella = hash(texto.strip() + estado)
    if ss.get("carga_guardada") == huella:
        st.success("Este bloque ya se guardó. Revisá y publicá desde «Revisar y publicar».")
        return
    if not validas:
        return
    if st.button(f"Guardar {len(validas)} borrador(es)", key="carga_guardar", type="primary", width="stretch"):
        ok_total, fallas = 0, []
        with st.spinner("Guardando borradores..."):
            for datos in validas:
                ok, res = guardar_borrador_macro(datos)
                if ok:
                    ok_total += 1
                else:
                    fallas.append(f"«{datos.get('titular', '')[:60]}»: {str(res)[:200]}")
        ss["carga_guardada"] = huella  # evita guardar dos veces el mismo bloque con un doble clic
        if fallas:
            _flash("warning", f"Se guardaron {ok_total}. No se pudieron guardar: " + " | ".join(fallas))
        else:
            _flash("success", f"Se guardaron {ok_total} borradores. Revisalos y publicalos desde «Revisar y publicar».")
        st.rerun()


def _cb_traer_link(n: int):
    from napo_link import datos_desde_link
    ss = st.session_state
    with st.spinner("Leyendo la nota…"):
        d = datos_desde_link(ss.get("link_url", ""))
    if d.get("error"):
        ss["_link_aviso"] = ("error", d["error"])
        return
    ss[f"macro_titular_{n}"] = d["titulo"][:300]
    ss[f"macro_resumen_{n}"] = d["bajada"][:MAX_RESUMEN_MACRO]
    ss[f"macro_ftitulo_{n}"] = d["titulo"][:300]
    ss[f"macro_fnombre_{n}"] = d["fuente_nombre"]
    ss[f"macro_furl_{n}"] = d["fuente_url"]
    ss[f"macro_tipo_{n}"] = d["tipo_fuente"]
    ss[f"macro_alcance_{n}"] = d["alcance"]
    ss[f"macro_paises_{n}"] = d["paises"]
    if d["fecha"]:
        ss[f"macro_fecha_{n}"] = d["fecha"]
    if d["activos"]:
        ss[f"macro_activos_{n}"] = d["activos"]
        ss[f"macro_activos_just_{n}"] = "La noticia trata sobre esta empresa"
    aviso = ("✅ Listo: revisá el formulario de abajo. **Reescribí el resumen con tus palabras** (viene la bajada del "
             "medio como punto de partida) y completá «¿Por qué importa?».")
    if not d["aprobada"]:
        aviso += " ⚠️ Ojo: esta fuente no está en la lista aprobada; no se va a poder guardar con este link."
    ss["_link_aviso"] = ("ok" if d["aprobada"] else "warning", aviso)


def _desde_un_link(n: int):
    """«🔗 Cargar desde un link»: completa el formulario de abajo con los datos de la nota."""
    with st.container(border=True):
        st.markdown("**🔗 Cargar desde un link**")
        c1, c2 = st.columns([4, 1.3], vertical_alignment="bottom")
        with c1:
            st.text_input("Link de la nota (de una fuente aprobada)", key="link_url",
                          placeholder="https://www.ambito.com/…")
        with c2:
            st.button("Traer datos", key="link_traer", on_click=_cb_traer_link, args=(n,), width="stretch")
        tipo, texto = st.session_state.pop("_link_aviso", (None, ""))
        if tipo == "error":
            st.error(texto)
        elif tipo == "warning":
            st.warning(texto)
        elif tipo == "ok":
            st.success(texto)


def _seccion_macro():
    st.markdown("#### Noticia manual (sin reporte)")
    st.caption(
        "Para hechos de la economía o de una empresa que no pasan por un reporte táctico: inflación, decisiones del BCRA o la Fed, regulaciones, una noticia puntual de una compañía, etc. "
        "Se guarda como borrador de Actualidad: no crea reporte ni audio, y se publica desde «Revisar y publicar». "
        "Se ve en Todo el mercado, Global o Argentina; solo aparece en «Mis activos» de quien siga un activo que cargues como relacionado."
    )
    _lista_fuentes_cocina()
    n = st.session_state.get("actualidad_macro_n", 0)  # cambia tras guardar: así el formulario se limpia
    _desde_un_link(n)
    with st.form(f"actualidad_macro_form_{n}", clear_on_submit=False):
        titular = st.text_input("Titular", key=f"macro_titular_{n}")
        resumen = st.text_area(
            f"Resumen propio de lo que se sabe (máximo {MAX_RESUMEN_MACRO} caracteres, con tus palabras)",
            height=130, key=f"macro_resumen_{n}",
        )
        col1, col2 = st.columns(2)
        with col1:
            alcance = st.selectbox("Alcance", list(ALCANCES_MACRO), format_func=lambda x: ALCANCES_MACRO[x], key=f"macro_alcance_{n}")
            paises = st.text_input("Países o mercados (obligatorio si el alcance es País)", key=f"macro_paises_{n}", placeholder="Argentina, Estados Unidos")
            sectores = st.text_input("Sectores (obligatorio si el alcance es Sector)", key=f"macro_sectores_{n}", placeholder="Bancos, Energía")
        with col2:
            estado = st.selectbox("Estado editorial", list(ESTADOS), index=0, format_func=lambda x: ESTADOS[x], key=f"macro_estado_{n}")
            importancia = st.selectbox("Importancia", ["alta", "media", "baja"], index=1, key=f"macro_importancia_{n}")
            fecha_hecho = st.text_input("Fecha en que ocurrió el hecho (opcional)", key=f"macro_fecha_{n}", placeholder="20/11/2026")
        activos_tickers = st.multiselect(
            "Activos relacionados (opcional; obligatorio si el alcance es Empresa o activo)",
            options=sorted(ACTIVOS), format_func=lambda t: f"{t} · {ACTIVOS[t]['nombre']}",
            key=f"macro_activos_{n}", placeholder="Elegí uno o más activos de Lepo",
        )
        col5, col6, col7 = st.columns([3, 1, 1])
        with col5:
            activos_justificacion = st.text_input(
                "Por qué se relacionan (obligatorio si elegís activos)", key=f"macro_activos_just_{n}",
                placeholder="Mercado Libre es la empresa de la que trata la noticia",
            )
        with col6:
            activos_tipo = st.selectbox("Vínculo", ["directo", "transversal", "referencia", "benchmark"], key=f"macro_activos_tipo_{n}")
        with col7:
            activos_relevancia = st.selectbox("Relevancia", ["alta", "media", "baja"], index=1, key=f"macro_activos_rel_{n}")
        st.markdown("**Fuente original**")
        col3, col4 = st.columns(2)
        with col3:
            tipo_fuente = st.selectbox("Tipo de fuente", list(TIPOS_FUENTE), index=1, format_func=lambda x: TIPOS_FUENTE[x], key=f"macro_tipo_{n}")
            fuente_nombre = st.text_input("Medio o entidad que publicó", key=f"macro_fnombre_{n}")
        with col4:
            fuente_titulo = st.text_input("Título original de la publicación", key=f"macro_ftitulo_{n}")
            fuente_url = st.text_input("URL de la publicación original", key=f"macro_furl_{n}")
        nota_fuente = st.text_input("Nota de verificación de la fuente (opcional)", key=f"macro_nota_{n}")
        por_que_importa = st.text_area(
            "¿Por qué importa? (opcional · interpretación para el reporte en audio, máx. 500 caracteres)",
            key=f"macro_porque_{n}", height=80,
            help="A quién afecta y por qué. Sin «alcista/bajista», sin recomendar y sin anticipar precios.")
        nota_interna = st.text_input("Nota interna (no se publica)", key=f"macro_interna_{n}")
        guardar = st.form_submit_button("Guardar borrador de noticia", type="primary", width="stretch")
    if not guardar:
        return
    if str(titular).strip().casefold() in _titulares_existentes():
        _mostrar_error("Ya existe un acontecimiento con ese titular. Si es una novedad de la misma historia, agregala como actualización.")
        return
    with st.spinner("Guardando borrador..."):
        ok_mac, resultado = guardar_borrador_macro({
            "titular": titular, "resumen": resumen, "alcance": alcance,
            "paises": paises, "sectores": sectores, "estado": estado, "importancia": importancia,
            "tipo_fuente": tipo_fuente, "fuente_nombre": fuente_nombre,
            "fuente_titulo": fuente_titulo, "fuente_url": fuente_url,
            "nota_fuente": nota_fuente, "nota_interna": nota_interna, "por_que_importa": por_que_importa,
            "fecha_hecho": fecha_hecho, "activos_tickers": activos_tickers,
            "activos_justificacion": activos_justificacion, "activos_tipo": activos_tipo,
            "activos_relevancia": activos_relevancia,
        })
    if ok_mac:
        st.session_state["actualidad_macro_n"] = n + 1
        aviso = resultado.get("aviso") if isinstance(resultado, dict) else None
        if aviso:
            _flash("warning", f"Borrador guardado. {aviso}")
        else:
            _flash("success", "Borrador guardado. Revisalo y publicalo desde «Revisar y publicar».")
        st.rerun()
    else:
        _mostrar_error(resultado)


def seccion_actualidad_admin():
    """Revisión y seguimiento editorial; el alta nace desde el Prompt Maestro en Reportes."""
    st.markdown("### 🗞️ Noticias")
    st.caption("«Revisar y publicar»: los borradores (la búsqueda automática los trae solos). «Publicadas»: lo que ya está "
               "en el sitio, para editar. «Noticia manual» y «Cargar varias»: para sumar noticias a mano.")
    mensaje = st.session_state.pop("actualidad_admin_flash", None)
    if mensaje:
        getattr(st, mensaje[0])(mensaje[1])
    if not _credenciales():
        st.error("No está disponible la clave privada de Actualidad. Revisá SUPABASE_URL y SUPABASE_API_KEY en Streamlit Secrets.")
        return
    pestañas = st.tabs(["🛡️ Revisar y publicar", "📰 Publicadas", "📝 Noticia manual", "📦 Cargar varias"])
    with pestañas[0]:
        _seccion_revision()
    with pestañas[1]:
        _seccion_publicadas()
    with pestañas[2]:
        _seccion_macro()
    with pestañas[3]:
        _seccion_carga_multiple()

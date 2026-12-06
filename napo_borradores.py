"""Cola de borradores de La Cocina (tabla `cocina_borradores`, migración v11).

Guarda lo que se está cargando en el formulario de Reportes (texto, fuente, metadatos de Actualidad)
para retomarlo más tarde o desde otro dispositivo. El audio NO se guarda: se genera al publicar.

Usa la clave privada de backend (SUPABASE_API_KEY): la tabla tiene RLS sin políticas, así que
nadie con la clave pública puede leer borradores sin publicar.
"""
from __future__ import annotations

import json
import re
from typing import Any

import requests

from napo_actualidad_datos import credencial_backend_configurada
from napo_secretos import secreto

TABLA = "cocina_borradores"
MAX_BORRADORES = 30
# Texto de la plantilla que no puede llegar a publicarse. Se busca con o sin el "[" inicial,
# porque al rellenar los campos el lector del Prompt Maestro a veces lo recorta.
_MARCA_PLANTILLA = re.compile(r"\[\s*completar|completar[^\[\]\n]{0,200}\]", re.IGNORECASE)
_LINK = re.compile(r"https?://[^\s/]+\.[^\s]+", re.IGNORECASE)

PLANTILLA_REPORTE = """**Ticker: $[completar ticker]**
1. **Titular al hueso:** [completar: qué pasó, en una línea]
2. **Contexto clave:**
   * [completar: dato 1, con cifra y fecha]
   * [completar: dato 2]
3. **Efecto directo en la acción:**
   * [completar: qué cambia para la empresa]
4. **Por qué importa:** [completar: qué cambia para la empresa o el mercado, sin decir si conviene comprar o vender]
5. **Fuente oficial:**
   * [completar: medio o entidad] — [completar: título original] — [completar: fecha] — https://"""


def _credenciales() -> tuple[str, str] | None:
    base = secreto("SUPABASE_URL").rstrip("/")
    clave = secreto("SUPABASE_API_KEY")
    if not base or not credencial_backend_configurada(clave):
        return None
    return base, clave


def disponible() -> bool:
    """True si hay credencial de backend (no garantiza que la tabla exista)."""
    return _credenciales() is not None


def _mensaje_error(codigo: int, texto: str) -> str:
    if "cocina_borradores" in texto and ("42P01" in texto or "PGRST205" in texto or "does not exist" in texto
                                          or "Could not find" in texto):
        return "Falta crear la tabla de borradores: corré la migración v11 (supabase_migracion_v11_borradores.sql) en Supabase."
    if codigo in (401, 403):
        return "Supabase rechazó la clave. Revisá SUPABASE_API_KEY (clave Secret de backend)."
    return f"Supabase respondió {codigo}: {texto[:300]}"


def _pedir(metodo: str, params: dict | None = None, cuerpo: Any = None, prefer: str | None = None) -> tuple[bool, Any]:
    cred = _credenciales()
    if not cred:
        return False, "Para usar borradores falta SUPABASE_API_KEY (clave privada de backend) en los Secrets."
    base, clave = cred
    encabezados = {"apikey": clave, "Content-Type": "application/json", "Accept": "application/json"}
    if clave.startswith("eyJ"):
        encabezados["Authorization"] = f"Bearer {clave}"
    if prefer:
        encabezados["Prefer"] = prefer
    try:
        resp = requests.request(metodo, f"{base}/rest/v1/{TABLA}", headers=encabezados, params=params,
                                json=cuerpo, timeout=20)
    except requests.RequestException as error:
        return False, f"No se pudo conectar con Supabase ({type(error).__name__})."
    if resp.status_code >= 400:
        return False, _mensaje_error(resp.status_code, resp.text)
    try:
        return True, (resp.json() if resp.content else None)
    except ValueError:
        return True, None


def _id_valido(borrador_id) -> int | None:
    try:
        valor = int(borrador_id)
    except (TypeError, ValueError):
        return None
    return valor if valor > 0 else None


def solo_serializable(datos: dict) -> dict:
    """Deja afuera lo que no se puede guardar como JSON (por ejemplo, el audio de la vista previa)."""
    limpio = {}
    for clave, valor in datos.items():
        try:
            json.dumps(valor, ensure_ascii=False)
        except (TypeError, ValueError):
            continue
        limpio[clave] = valor
    return limpio


def guardar(datos: dict, ticker: str, titular: str, borrador_id=None) -> tuple[bool, Any]:
    """Crea o actualiza un borrador. Devuelve (ok, id_o_mensaje)."""
    cuerpo = {
        "ticker": str(ticker or "").strip().upper()[:12],
        "titular": str(titular or "").strip()[:300],
        "datos": solo_serializable(datos),
    }
    existente = _id_valido(borrador_id)
    if existente:  # la fecha de actualización la pone el trigger de la tabla
        ok, res = _pedir("PATCH", params={"id": f"eq.{existente}", "select": "id"}, cuerpo=cuerpo,
                         prefer="return=representation")
        if ok and isinstance(res, list) and res:
            return True, existente
        if not ok:
            return False, res
        # el borrador ya no existe (lo descartaron en otro dispositivo): se crea uno nuevo
    ok, res = _pedir("POST", params={"select": "id"}, cuerpo=cuerpo, prefer="return=representation")
    if not ok:
        return False, res
    if isinstance(res, list) and res and res[0].get("id"):
        return True, int(res[0]["id"])
    return False, "Supabase guardó el borrador pero no devolvió su número."


def listar(limite: int = MAX_BORRADORES) -> tuple[bool, Any]:
    """Borradores más recientes primero, sin el contenido completo."""
    return _pedir("GET", params={
        "select": "id,ticker,titular,creado_en,actualizado_en",
        "order": "actualizado_en.desc",
        "ticker": "neq.__INICIO__",  # la fila de ajustes de Inicio no es un borrador
        "limit": str(max(1, min(int(limite), 100))),
    })


def leer(borrador_id) -> tuple[bool, Any]:
    """Contenido completo de un borrador (dict con los campos del formulario)."""
    existente = _id_valido(borrador_id)
    if not existente:
        return False, "Número de borrador inválido."
    ok, res = _pedir("GET", params={"select": "id,datos", "id": f"eq.{existente}", "limit": "1"})
    if not ok:
        return False, res
    if not res:
        return False, "Ese borrador ya no existe (puede que lo hayan descartado)."
    datos = res[0].get("datos") or {}
    return True, datos if isinstance(datos, dict) else {}


def eliminar(borrador_id) -> tuple[bool, Any]:
    existente = _id_valido(borrador_id)
    if not existente:
        return False, "Número de borrador inválido."
    return _pedir("DELETE", params={"id": f"eq.{existente}"}, prefer="return=minimal")


def tiene_plantilla_sin_completar(*textos: str) -> bool:
    return any(_MARCA_PLANTILLA.search(str(t or "")) for t in textos)


def tiene_link(texto: str) -> bool:
    """True si hay un link completo (no alcanza con escribir «https://»)."""
    return bool(_LINK.search(str(texto or "")))

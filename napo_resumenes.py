"""Archivo de «El mercado hoy, en un minuto» (tabla `lepo_resumenes`, migración v14).

Cada día hábil se guarda el resumen que se muestra en Inicio (se actualiza durante el día, como mucho cada
15 minutos y en segundo plano: nunca hace esperar). Así cada día tiene su link fijo `?dia=AAAA-MM-DD`.
Sin la migración o sin SUPABASE_API_KEY, no se guarda nada y el sitio sigue igual.
"""
from __future__ import annotations

import hashlib
import json
import threading
import time
from datetime import date, datetime

import requests

from napo_actualidad_datos import credencial_backend_configurada
from napo_secretos import secreto

TABLA = "lepo_resumenes"
_ULTIMO: dict[str, tuple[float, str]] = {}  # fecha -> (cuándo se guardó, huella del texto)
_CACHE: dict[str, tuple[float, object]] = {}
_CANDADO = threading.Lock()


def _pedir(metodo: str, params=None, cuerpo=None, prefer=None, timeout: int = 5):
    base, clave = secreto("SUPABASE_URL").rstrip("/"), secreto("SUPABASE_API_KEY")
    if not base or not credencial_backend_configurada(clave):
        return None
    enc = {"apikey": clave, "Content-Type": "application/json", "Accept": "application/json"}
    if clave.startswith("eyJ"):
        enc["Authorization"] = f"Bearer {clave}"
    if prefer:
        enc["Prefer"] = prefer
    try:
        r = requests.request(metodo, f"{base}/rest/v1/{TABLA}", headers=enc, params=params, json=cuerpo, timeout=timeout)
        if r.status_code >= 400:
            return None
        return r.json() if r.content else []
    except Exception:
        return None


def fecha_valida(texto: str) -> date | None:
    try:
        d = date.fromisoformat(str(texto).strip()[:10])
    except ValueError:
        return None
    return d if date(2025, 1, 1) <= d <= date(2100, 1, 1) else None


def vale_guardar(frases: list, cuando: datetime) -> bool:
    """Solo días hábiles y solo si el resumen tiene datos del mercado (Bolsa o Dólar)."""
    return cuando.weekday() < 5 and any(t in ("Bolsa", "Dólar") for t, _ in frases)


def guardar_en_segundo_plano(cuando: datetime, titulo: str, frases: list, voz: str, cada: int = 900) -> bool:
    """Guarda (o actualiza) el resumen del día sin hacer esperar. Devuelve True si lanzó el guardado."""
    if not vale_guardar(frases, cuando):
        return False
    dia = cuando.date().isoformat()
    huella = hashlib.sha1(json.dumps([titulo, frases], ensure_ascii=False).encode()).hexdigest()
    with _CANDADO:
        previo = _ULTIMO.get(dia)
        if previo and (previo[1] == huella or time.time() - previo[0] < cada):
            return False
        _ULTIMO[dia] = (time.time(), huella)
    cuerpo = {"fecha": dia, "titulo": titulo[:200], "frases": [[str(a), str(b)] for a, b in frases][:12],
              "voz": voz[:6000], "actualizado_en": datetime.now().astimezone().isoformat()}

    def _ir():
        _pedir("POST", params={"on_conflict": "fecha"}, cuerpo=cuerpo, prefer="resolution=merge-duplicates,return=minimal")
        _CACHE.clear()
    threading.Thread(target=_ir, daemon=True).start()
    return True


def _cacheado(clave: str, hacer, ttl: int = 600):
    ahora = time.time()
    if clave in _CACHE and ahora - _CACHE[clave][0] < ttl:
        return _CACHE[clave][1]
    valor = hacer()
    if valor is not None:
        _CACHE[clave] = (ahora, valor)
    return valor


def leer(dia: date) -> dict | None:
    """{"fecha", "titulo", "frases": [(t, texto)], "voz"} del día pedido, o None."""
    def hacer():
        filas = _pedir("GET", params={"fecha": f"eq.{dia.isoformat()}", "select": "fecha,titulo,frases,voz"})
        return filas if isinstance(filas, list) else []  # si falla, se recuerda «nada» un rato (no reintenta en cada visita)
    filas = _cacheado(f"dia:{dia}", hacer)
    if not filas:
        return None
    f = filas[0]
    return {"fecha": dia, "titulo": f.get("titulo") or "", "voz": f.get("voz") or "",
            "frases": [(str(a), str(b)) for a, b in (f.get("frases") or []) if str(b).strip()]}


def vecino(dia: date, antes: bool = True) -> date | None:
    """El día guardado inmediatamente anterior (o posterior) al pedido."""
    def hacer():
        filas = _pedir("GET", params={"fecha": f"{'lt' if antes else 'gt'}.{dia.isoformat()}", "select": "fecha",
                                      "order": f"fecha.{'desc' if antes else 'asc'}", "limit": "1"})
        return filas if isinstance(filas, list) else []
    filas = _cacheado(f"vecino:{dia}:{antes}", hacer)
    return fecha_valida(filas[0]["fecha"]) if filas else None

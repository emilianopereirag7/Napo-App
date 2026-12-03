"""«El mercado hoy, en un minuto»: resumen del día armado SOLO con datos reales, para leer o escuchar.

Cada frase sale de una fuente que la app ya consulta (Yahoo Finance, DolarApi, ArgentinaDatos y las
noticias publicadas). Si un dato no está, esa frase no se dice: nunca se completa con cifras inventadas.
El texto describe; no interpreta ni recomienda.
"""
from __future__ import annotations

import html
import re
from datetime import datetime

import streamlit as st

from napo_config import ACTIVOS, TZ_ARG
from napo_datos import resumen_serie, serie_activo
from napo_formatos import fmt_numero
from napo_reportes import generar_audio, limpiar_para_voz

_DOLARES = [("oficial", "el oficial"), ("bolsa", "el MEP"), ("contadoconliqui", "el contado con liquidación"), ("blue", "el blue")]


def _pct(valor: float) -> str:
    return fmt_numero(abs(valor), 1) + "%"


def _mueve(valor: float) -> str:
    if abs(valor) < 0.05:
        return "queda prácticamente sin cambios"
    return ("sube " if valor > 0 else "baja ") + _pct(valor)


def _dia(fecha) -> str:
    try:
        return fecha.strftime("%d/%m")
    except Exception:
        return ""


def armar_resumen(precios, dolares, riesgo_pais, eventos: list[dict] | None) -> dict:
    """Devuelve {"frases": [(titulo, texto)], "voz": str}. Lista vacía si no hay ningún dato."""
    frases: list[tuple[str, str]] = []

    # Índices (último dato diario disponible)
    merval = resumen_serie(serie_activo(precios, "^MERV"))
    sp = resumen_serie(serie_activo(precios, "^GSPC"))
    indices = []
    if merval:
        indices.append(f"el Merval {_mueve(merval['var'])} en pesos")
    if sp:
        indices.append(f"el S&P 500 {_mueve(sp['var'])}")
    if indices:
        fecha = _dia((merval or sp)["fecha"])
        texto = " y ".join(indices)
        frases.append(("Índices", f"En la última rueda{f' ({fecha})' if fecha else ''}, {texto}."))

    # Dólares y riesgo país
    partes = []
    for casa, nombre in _DOLARES:
        cot = (dolares or {}).get(casa) or {}
        if cot.get("venta") is not None:
            partes.append(f"{nombre}, a $\u00a0{fmt_numero(cot['venta'], 0)}")  # espacio que no se corta: «$» y el número juntos
    if partes:
        texto = partes[0] if len(partes) == 1 else "; ".join(partes[:-1]) + "; y " + partes[-1]
        frases.append(("Dólar", f"Para la venta, {texto}."))
    if riesgo_pais and riesgo_pais.get("valor") is not None:
        frases.append(("Riesgo país", f"El riesgo país está en {int(round(riesgo_pais['valor']))} pb."))

    # Movimientos entre las más operadas
    filas = []
    for ticker, datos in ACTIVOS.items():
        r = resumen_serie(serie_activo(precios, datos["yahoo"]))
        if r and r["ultimo"]:
            filas.append((ticker, r["var"], r["volumen"] * r["ultimo"]))
    if len(filas) >= 5:
        operadas = sorted(filas, key=lambda f: f[2], reverse=True)[:15]
        sube = max(operadas, key=lambda f: f[1])
        baja = min(operadas, key=lambda f: f[1])
        movs = []
        if sube[1] > 0:
            movs.append(f"la que más subió fue {sube[0]}, con una suba de {_pct(sube[1])}")
        if baja[1] < 0:
            movs.append(f"la que más bajó, {baja[0]}, con una baja de {_pct(baja[1])}")
        if movs:
            frases.append(("Lo más operado", "Entre las quince más operadas, " + "; y ".join(movs) + "."))

    # Noticias verificadas
    if eventos:
        hoy = datetime.now(TZ_ARG).date()

        def _fecha(e):
            try:
                return datetime.fromisoformat(str(e.get("updated_at")).replace("Z", "+00:00")).astimezone(TZ_ARG)
            except (TypeError, ValueError):
                return None

        recientes = sorted((e for e in eventos if _fecha(e)), key=_fecha, reverse=True)
        de_hoy = [e for e in recientes if _fecha(e).date() == hoy]
        if recientes:
            ultima = recientes[0]
            cuantas = f"Hoy hay {len(de_hoy)} {'noticia actualizada' if len(de_hoy) == 1 else 'noticias actualizadas'}. " if de_hoy else ""
            frases.append(("Actualidad", f"{cuantas}La más reciente: «{str(ultima.get('title', '')).strip()}»."))

    voz = ""
    if frases:
        cuerpo = " ".join(texto for _, texto in frases)
        cuerpo = re.sub(r"\s\(\d{2}/\d{2}\)", "", cuerpo)  # «(03/12)» no se lee bien en voz alta
        cuerpo = re.sub(r"\$[ \u00a0]?(\d{1,3}(?:\.\d{3})*(?:,\d+)?)", r"\1 pesos", cuerpo)  # «$ 1.450» → «1.450 pesos» (si no, la voz dice «dólar»)
        voz = limpiar_para_voz(
            f"El mercado hoy, en un minuto. {cuerpo} Son datos con posible demora. Información, no recomendación. Esto fue NAPO."
        )
    return {"frases": frases, "voz": voz}


@st.cache_data(ttl=1800, max_entries=12, show_spinner=False)
def _audio_guardado(texto: str) -> bytes:
    """Genera la voz una vez por texto y la guarda media hora (todas las visitas comparten el mismo audio)."""
    audio, aviso = generar_audio(texto)
    if not audio:
        raise RuntimeError(aviso or "sin audio")  # un error no se guarda: la próxima visita lo vuelve a intentar
    return audio


def audio_resumen(texto: str):
    try:
        return _audio_guardado(texto)
    except Exception:
        return None


def resumen_html(frases: list[tuple[str, str]]) -> str:
    filas = "".join(
        f'<div class="napo-resumen-fila"><span>{html.escape(t)}</span><p>{html.escape(x)}</p></div>' for t, x in frases
    )
    ahora = datetime.now(TZ_ARG).strftime("%H:%M")
    return (
        '<div class="napo-resumen-cab"><div class="napo-resumen-t">🎧 El mercado hoy, en un minuto</div>'
        f'<div class="napo-resumen-h">Actualizado {ahora} hs · se arma solo con datos reales</div></div>'
        f'<div class="napo-resumen-cuerpo">{filas}</div>'
        '<div class="napo-resumen-n">Fuentes: Yahoo Finance, DolarApi, ArgentinaDatos y noticias publicadas en NAPO. '
        'Datos con posible demora. Describe lo que pasó; no es una recomendación.</div>'
    )

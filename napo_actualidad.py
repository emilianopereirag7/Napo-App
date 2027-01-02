"""Prototipo del flujo editorial de actualidad de Lepo.

Esta primera versión usa acontecimientos ficticios de demostración. No consulta APIs,
no persiste datos en Supabase y no debe presentarse como noticias reales.
El modelo de datos está pensado para reemplazar la demo por registros persistidos
sin cambiar la experiencia de lectura.
"""

from datetime import datetime, timedelta, timezone
import copy
import html
import re
import unicodedata
from typing import Any

import streamlit as st

from napo_actualidad_datos import cargar_actualidad_publicada
from napo_componentes import href_activo, avatar_html, boton_ir, logo_link_html, canal_retorno_html, compartir_html, estado_vacio
from napo_config import ACTIVOS
from napo_eventos import registrar_cambio
from napo_secretos import secreto

TZ_ARG = timezone(timedelta(hours=-3))

ESTADOS = {
    "en_verificacion": ("En verificación", "warning"),
    "reportada": ("Reportada", "info"),
    "confirmada": ("Confirmada", "success"),
    "en_desarrollo": ("En desarrollo", "info"),
    "actualizada": ("Actualizada", "success"),
    "desmentida": ("Desmentida", "error"),
    "retirada": ("Retirada", "error"),
}

ALCANCES = {
    "global": "Global",
    "pais": "País / mercado",
    "sector": "Sector",
    "empresa": "Empresa",
    "instrumento": "Instrumento",
}

FILTROS = ["Todo el mercado", "Mis activos", "Global", "Argentina", "Tecnología"]



def lista_activos_corta(tickers: list, maximo: int = 10) -> str:
    """«YPF, GGAL, …» sin hacer un renglón eterno cuando la noticia vincula todo un mercado."""
    tickers = [str(t) for t in tickers or []]
    if not tickers:
        return "Sin activos específicos vinculados"
    if len(tickers) <= maximo + 2:
        return ", ".join(tickers)
    return ", ".join(tickers[:maximo]) + f" y {len(tickers) - maximo} más"

def _ahora() -> datetime:
    return datetime.now(TZ_ARG)


def _hace(minutos: int) -> str:
    return (_ahora() - timedelta(minutes=minutos)).isoformat(timespec="minutes")


def _demo_eventos() -> list[dict[str, Any]]:
    """Datos sintéticos para probar el diseño. Nunca representan noticias reales."""
    return [
        {
            "id": "demo-global-001",
            "title": "DEMO · El mercado revisa sus expectativas sobre las tasas",
            "summary": (
                "Ejemplo ficticio de un acontecimiento macroeconómico con alcance global. "
                "La interpretación inicial cambia a medida que aparece nueva información."
            ),
            "scope": "global",
            "countries": ["Estados Unidos"],
            "sectors": ["Macro", "Tecnología", "Finanzas"],
            "related_tickers": ["SPY", "QQQ", "NVDA", "AAPL"],
            "status": "actualizada",
            "importance": "alta",
            "created_at": _hace(260),
            "updated_at": _hace(12),
            "sources": [
                {"id": "src-demo-001a", "type": "Primaria", "name": "Comunicado oficial de ejemplo", "url": None},
                {"id": "src-demo-001b", "type": "Periodística", "name": "Medio financiero de ejemplo", "url": None},
                {"id": "src-demo-001c", "type": "Mercado", "name": "Proveedor de datos de ejemplo", "url": None},
            ],
            "updates": [
                {
                    "id": "upd-demo-001c", "at": _hace(12), "status": "actualizada",
                    "title": "La lectura del escenario se actualiza",
                    "detail": "En este ejemplo, un dato posterior modifica la interpretación inicial. La actualización queda arriba del historial.",
                    "source_ids": ["src-demo-001a", "src-demo-001b"],
                },
                {
                    "id": "upd-demo-001b", "at": _hace(95), "status": "en_desarrollo",
                    "title": "Aparece información complementaria",
                    "detail": "Se agrega contexto de mercado, pero todavía no alcanza para cerrar la interpretación.",
                    "source_ids": ["src-demo-001b", "src-demo-001c"],
                },
                {
                    "id": "upd-demo-001a", "at": _hace(260), "status": "reportada",
                    "title": "Se publica la información inicial",
                    "detail": "Primera versión del acontecimiento. Se conserva para que el lector pueda reconstruir cómo evolucionó.",
                    "source_ids": ["src-demo-001b"],
                },
            ],
        },
        {
            "id": "demo-company-002",
            "title": "DEMO · Una tecnológica presenta sus resultados trimestrales",
            "summary": (
                "Ejemplo ficticio de una noticia específica de empresa. El acontecimiento se vincula "
                "únicamente con el activo indicado; compartir sector no implica recibir esta noticia."
            ),
            "scope": "empresa",
            "countries": ["Estados Unidos"],
            "sectors": ["Tecnología", "Semiconductores"],
            "related_tickers": ["NVDA"],
            "status": "confirmada",
            "importance": "alta",
            "created_at": _hace(155),
            "updated_at": _hace(34),
            "sources": [
                {"id": "src-demo-002a", "type": "Primaria", "name": "Presentación de resultados de ejemplo", "url": None},
                {"id": "src-demo-002b", "type": "Periodística", "name": "Cobertura especializada de ejemplo", "url": None},
            ],
            "updates": [
                {
                    "id": "upd-demo-002c", "at": _hace(20), "status": "confirmada", "change_type": "correccion",
                    "title": "Corregimos el período de los resultados",
                    "detail": "La primera versión decía «segundo trimestre»; los resultados corresponden al tercero. Ejemplo ficticio del registro de correcciones.",
                    "source_ids": ["src-demo-002a"],
                },
                {
                    "id": "upd-demo-002b", "at": _hace(34), "status": "confirmada",
                    "title": "Se publica la presentación oficial",
                    "detail": "La fuente primaria permite comprobar las cifras citadas en la noticia. Este contenido es ficticio y solo demuestra el flujo.",
                    "source_ids": ["src-demo-002a"],
                },
                {
                    "id": "upd-demo-002a", "at": _hace(155), "status": "reportada",
                    "title": "Se anticipa la publicación de resultados",
                    "detail": "Primera cobertura periodística del acontecimiento.",
                    "source_ids": ["src-demo-002b"],
                },
            ],
        },
        {
            "id": "demo-argentina-003",
            "title": "DEMO · Una empresa energética informa una novedad operativa",
            "summary": (
                "Ejemplo ficticio de noticia de alcance corporativo y local. La ficha identifica "
                "el activo relacionado y evita extenderla automáticamente a otras compañías del sector."
            ),
            "scope": "empresa",
            "countries": ["Argentina"],
            "sectors": ["Energía"],
            "related_tickers": ["YPF"],
            "status": "en_verificacion",
            "importance": "media",
            "created_at": _hace(70),
            "updated_at": _hace(70),
            "sources": [
                {"id": "src-demo-003a", "type": "Primaria", "name": "Comunicación corporativa de ejemplo", "url": None},
                {"id": "src-demo-003b", "type": "Periodística", "name": "Medio argentino de ejemplo", "url": None},
            ],
            "updates": [
                {
                    "id": "upd-demo-003a", "at": _hace(70), "status": "en_verificacion",
                    "title": "Se detecta una publicación inicial",
                    "detail": "El equipo editorial todavía debe contrastar el dato con documentación primaria antes de elevar su estado.",
                    "source_ids": ["src-demo-003b"],
                }
            ],
        },
        {
            "id": "demo-rumor-004",
            "title": "DEMO · Una versión sobre una operación corporativa es desmentida",
            "summary": (
                "Ejemplo ficticio de cómo se conserva una información inicial y se agrega una respuesta "
                "posterior. No describe un acontecimiento real ni se refiere a una empresa real."
            ),
            "scope": "empresa",
            "countries": ["Mercado internacional"],
            "sectors": ["Finanzas"],
            "related_tickers": [],
            "status": "desmentida",
            "importance": "media",
            "created_at": _hace(390),
            "updated_at": _hace(45),
            "sources": [
                {"id": "src-demo-004a", "type": "Periodística", "name": "Publicación inicial de ejemplo", "url": None},
                {"id": "src-demo-004b", "type": "Primaria", "name": "Respuesta oficial de ejemplo", "url": None},
            ],
            "updates": [
                {
                    "id": "upd-demo-004c", "at": _hace(45), "status": "desmentida",
                    "title": "La compañía desmiente la versión",
                    "detail": "La respuesta oficial contradice la información inicial. El acontecimiento queda marcado como desmentido, sin borrar su historial.",
                    "source_ids": ["src-demo-004b"],
                },
                {
                    "id": "upd-demo-004b", "at": _hace(180), "status": "en_desarrollo",
                    "title": "La información sigue sin confirmación",
                    "detail": "Se agregan publicaciones, pero no aparece una confirmación primaria.",
                    "source_ids": ["src-demo-004a"],
                },
                {
                    "id": "upd-demo-004a", "at": _hace(390), "status": "reportada",
                    "title": "Se publica una versión inicial",
                    "detail": "El dato se presenta como una versión atribuida a una fuente, no como un hecho confirmado.",
                    "source_ids": ["src-demo-004a"],
                },
            ],
        },
    ]


def _parse_fecha(valor: str | None) -> datetime:
    if not valor:
        return datetime.min.replace(tzinfo=timezone.utc)
    try:
        fecha = datetime.fromisoformat(str(valor).replace("Z", "+00:00"))
        if fecha.tzinfo is None:
            fecha = fecha.replace(tzinfo=TZ_ARG)
        return fecha
    except (TypeError, ValueError):
        return datetime.min.replace(tzinfo=timezone.utc)


def momento(e: dict) -> datetime:
    """Cuándo pasó la noticia (hora en que se preparó o se cargó), para ordenar: publicarla tarde no la sube arriba.
    Si no hay ese dato, su última actualización."""
    return _parse_fecha(e.get("sort_at") or e.get("updated_at"))


def linea_de_tiempo_html(eventos: list[dict]) -> str:
    """«⏱️ El día, minuto a minuto»: hora y titular de cada noticia, de la más nueva a la más vieja (links a cada una)."""
    filas = []
    for e in ordenar_eventos(eventos)[:12]:
        cuando = momento(e)
        hora = cuando.astimezone(TZ_ARG).strftime("%H:%M") if cuando.year > datetime.min.year else "—"
        titulo = html.escape(str(e.get("home_title") or e.get("title", "")))
        link = f'<a href="{href_noticia(e["id"])}" target="_self">{titulo}</a>' if e.get("id") else titulo
        filas.append(f'<li><time>{hora}</time><span>{link}</span></li>')
    return (f'<details class="napo-tl"><summary>⏱️ El día, minuto a minuto</summary>'
            f'<ol class="napo-tl-l">{"".join(filas)}</ol></details>')


def ordenar_eventos(eventos: list[dict]) -> list[dict]:
    """Ordena acontecimientos por cuándo pasaron, del más nuevo al más viejo."""
    return sorted(eventos or [], key=momento, reverse=True)


def _norm(texto) -> str:
    """Minúsculas y sin tildes, para comparar textos."""
    t = unicodedata.normalize("NFKD", str(texto or ""))
    return "".join(c for c in t if not unicodedata.combining(c)).casefold().strip()


def _clave_ticker(t) -> str:
    return str(t or "").strip().upper().removesuffix(".BA")


def _sectores_de(evento: dict) -> set:
    """Sectores del evento más los de los activos vinculados (así 'Bancos' encuentra la noticia de GGAL)."""
    sec = {_norm(x) for x in evento.get("sectors", [])}
    for t in evento.get("related_tickers", []):
        info = ACTIVOS.get(_clave_ticker(t))
        if info and info.get("sector"):
            sec.add(_norm(info["sector"]))
    return sec


def activos_que_coinciden(consulta: str, maximo: int = 6) -> list[str]:
    """Tickers cuyo símbolo o nombre coincide con lo escrito en el buscador."""
    q = _norm(consulta)
    if len(q) < 2:
        return []
    exactos = [t for t in ACTIVOS if _norm(t) == q]
    parciales = [t for t, a in ACTIVOS.items() if t not in exactos and (_norm(t).startswith(q) or q in _norm(a["nombre"]))]
    return (exactos + parciales)[:maximo]


def secciones_con_noticias(eventos: list[dict], maximo: int = 8) -> list[tuple[str, int]]:
    """Las secciones del portal con noticias (23/12, pedido de Emiliano: entrar directo a «Energía», «Argentina»…):
    Argentina, Global y Tecnología primero, después los sectores con más noticias. Ninguna sale vacía."""
    fijas = ["Argentina", "Global", "Tecnología"]
    salida = [(f, len(filtrar_eventos(eventos, f))) for f in fijas]
    sectores = {}
    for e in eventos:
        for x in _sectores_de(e):
            sectores.setdefault(x, None)
    nombres = {}
    for a in ACTIVOS.values():
        if a.get("sector"):
            nombres.setdefault(_norm(a["sector"]), a["sector"])
    for e in eventos:
        for x in e.get("sectors", []):
            nombres.setdefault(_norm(str(x)), str(x).strip())
    for clave in sectores:
        nombre = nombres.get(clave)
        if not nombre or clave.startswith("tecnolog"):
            continue
        salida.append((nombre, len(filtrar_eventos(eventos, nombre))))
    fijas_n = [x for x in salida[:3] if x[1]]
    resto = sorted([x for x in salida[3:] if x[1]], key=lambda x: (-x[1], _norm(x[0])))
    return (fijas_n + resto)[:maximo]


def filtrar_eventos(
    eventos: list[dict], filtro: str = "Todo el mercado", tickers_seguidos: list[str] | None = None,
    busqueda: str = "",
) -> list[dict]:
    """Aplica filtros editoriales; Mis activos exige vínculo explícito con un ticker."""
    seguidos = {_clave_ticker(t) for t in (tickers_seguidos or [])}
    consulta = _norm(busqueda)
    salida = []
    for evento in ordenar_eventos(eventos):
        tickers = {_clave_ticker(t) for t in evento.get("related_tickers", [])}
        if filtro == "Mis activos" and not (tickers & seguidos):
            continue
        if filtro == "Global" and evento.get("scope") != "global":
            continue
        paises = {str(x).strip().casefold() for x in evento.get("countries", [])}
        sectores = _sectores_de(evento)
        if filtro == "Argentina" and not ({"argentina", "ar", "arg"} & paises):
            continue
        if filtro == "Tecnología" and not any(x.startswith(("tecnolog", "technolog")) for x in sectores):
            continue
        if filtro not in FILTROS and filtro != "Todo el mercado":
            if _norm(filtro) not in sectores:  # incluye los sectores de las empresas vinculadas (_sectores_de)
                continue
        if consulta:
            nombres = [ACTIVOS[_clave_ticker(t)]["nombre"] for t in evento.get("related_tickers", []) if _clave_ticker(t) in ACTIVOS]
            texto = _norm(" ".join([
                str(evento.get("title", "")), str(evento.get("summary", "")),
                " ".join(str(t) for t in evento.get("related_tickers", [])), " ".join(nombres),
                " ".join(evento.get("countries", [])), " ".join(evento.get("sectors", [])),
            ]))
            if not re.search(r"\b" + re.escape(consulta), texto):
                continue
        salida.append(evento)
    return salida


def validar_evento(evento: dict) -> list[str]:
    """Validación básica del contrato editorial que luego usará la persistencia real."""
    errores = []
    for campo in ("id", "title", "summary", "scope", "status", "created_at", "updated_at"):
        if not str(evento.get(campo, "")).strip():
            errores.append(f"Falta {campo}.")
    if evento.get("scope") not in ALCANCES:
        errores.append("Alcance inválido.")
    if evento.get("status") not in ESTADOS:
        errores.append("Estado editorial inválido.")
    if not isinstance(evento.get("updates"), list) or not evento.get("updates"):
        errores.append("El acontecimiento necesita al menos una actualización.")
    if not isinstance(evento.get("sources"), list) or not evento.get("sources"):
        errores.append("El acontecimiento necesita al menos una fuente registrada.")
    ids_fuente = {s.get("id") for s in evento.get("sources", [])}
    for actualizacion in evento.get("updates", []):
        if actualizacion.get("status") not in ESTADOS:
            errores.append("Una actualización tiene un estado editorial inválido.")
        if not actualizacion.get("id") or not actualizacion.get("at"):
            errores.append("Cada actualización necesita ID y fecha.")
        if not set(actualizacion.get("source_ids", [])) <= ids_fuente:
            errores.append("Una actualización referencia una fuente inexistente.")
    return errores


def aplicar_actualizacion_demo(evento: dict, estado: str, titulo: str, detalle: str, ahora: str | None = None) -> dict:
    """Agrega una actualización ficticia y devuelve una copia del acontecimiento."""
    if estado not in ESTADOS:
        raise ValueError("Estado editorial inválido.")
    titulo = str(titulo or "").strip()
    detalle = str(detalle or "").strip()
    if not titulo or not detalle:
        raise ValueError("La actualización necesita título y detalle.")

    actualizado = copy.deepcopy(evento)
    fecha = ahora or _ahora().isoformat(timespec="minutes")
    update_id = f"demo-update-{actualizado.get('id', 'evento')}-{len(actualizado.get('updates', [])) + 1}"
    actualizado.setdefault("updates", []).append({
        "id": update_id,
        "at": fecha,
        "status": estado,
        "title": titulo,
        "detail": detalle,
        "source_ids": [],
        "demo_note": "Simulación de interfaz; no es una fuente real.",
    })
    actualizado["status"] = estado
    actualizado["updated_at"] = fecha
    return actualizado


def _cb_actualizacion_demo(event_id: str, estado: str, titulo: str, detalle: str):
    """Callback de Streamlit: modifica únicamente los datos de demostración de la sesión."""
    eventos = st.session_state.get("actualidad_demo_eventos", [])
    nuevos = []
    for evento in eventos:
        if evento.get("id") == event_id:
            try:
                evento = aplicar_actualizacion_demo(evento, estado, titulo, detalle)
                st.session_state["actualidad_demo_mensaje"] = "Actualización simulada agregada. El acontecimiento subió al inicio del flujo."
                st.session_state["actualidad_demo_error"] = False
            except ValueError as error:
                st.session_state["actualidad_demo_mensaje"] = str(error)
                st.session_state["actualidad_demo_error"] = True
        nuevos.append(evento)
    st.session_state["actualidad_demo_eventos"] = nuevos


def _simulador_actualizacion(eventos: list[dict]):
    """Herramienta temporal para probar cómo cambia una noticia durante el día."""
    with st.expander("🧪 Probar una actualización en tiempo real (solo demo)", expanded=False):
        st.caption(
            "Podés simular una confirmación, actualización o desmentida. "
            "El cambio vive solamente en tu sesión y no se guarda en Supabase."
        )
        por_id = {e["id"]: e for e in eventos}
        opciones = list(por_id)
        if not opciones:
            return
        elegido = st.selectbox(
            "Acontecimiento", opciones,
            format_func=lambda clave: por_id[clave].get("title", clave),
            key="actualidad_demo_evento_sel",
        )
        estado = st.selectbox(
            "Nuevo estado editorial", list(ESTADOS),
            format_func=lambda clave: ESTADOS[clave][0],
            key="actualidad_demo_estado_sel",
        )
        titulo = st.text_input("Título de la actualización", key="actualidad_demo_titulo")
        detalle = st.text_area("Qué cambió", key="actualidad_demo_detalle")
        st.button(
            "Agregar actualización simulada",
            key="actualidad_demo_agregar",
            on_click=_cb_actualizacion_demo,
            args=(elegido, estado, titulo, detalle),
        )
        mensaje = st.session_state.pop("actualidad_demo_mensaje", None)
        es_error = st.session_state.pop("actualidad_demo_error", False)
        if mensaje:
            st.error(mensaje) if es_error else st.success(mensaje)



def _fecha_hora(valor: str) -> str:
    fecha = _parse_fecha(valor)
    if fecha.year == datetime.min.year:
        return "Fecha sin informar"
    # Supabase entrega las fechas en UTC: se convierten a hora argentina (UTC-3, sin horario de verano).
    return fecha.astimezone(TZ_ARG).strftime("%d/%m · %H:%M")


def dia_de_la_noticia(evento: dict):
    """Día al que corresponde la noticia (hora Argentina): el día en que entró a Lepo (hora de la búsqueda o de la carga,
    `sort_at`, la misma que muestra la tarjeta). Algo dicho anoche y contado hoy a la mañana es noticia de hoy (pasó con
    Milei y el riesgo país el 9/12: el hecho era del 8 y quedaba en «Días anteriores»). Sin eso, la fecha del hecho."""
    for campo in ("sort_at", "event_date", "updated_at"):
        fecha = _parse_fecha(evento.get(campo))
        if fecha.year != datetime.min.year:
            try:
                return fecha.astimezone(TZ_ARG).date()
            except (OverflowError, ValueError):
                continue
    return None


def es_de_hoy(evento: dict) -> bool:
    return dia_de_la_noticia(evento) == datetime.now(TZ_ARG).date()


DIAS_SEMANA = ("lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo")


def motivo_cierre(ahora: datetime | None = None) -> str:
    """«Fin de semana» o «Feriado», para los avisos de mercado cerrado."""
    ahora = (ahora or datetime.now(TZ_ARG)).astimezone(TZ_ARG)
    if ahora.weekday() >= 5:
        return "Fin de semana"
    from napo_calendario import nombre_cierre
    return nombre_cierre(ahora.date()).capitalize()


def dia_vigente(eventos: list[dict], ahora: datetime | None = None) -> tuple:
    """El día cuyas noticias se muestran como «las del día»: (fecha, título, es_hoy).

    De lunes a viernes, siempre hoy. Sábado, domingo y feriados nacionales (mercados cerrados), si no hay noticias de hoy, el último día
    con noticias de los 3 anteriores (normalmente el viernes): así el sitio no queda vacío el fin de semana.
    """
    hoy = (ahora or datetime.now(TZ_ARG)).astimezone(TZ_ARG).date()
    if any(dia_de_la_noticia(e) == hoy for e in eventos):
        return hoy, "Hoy", True
    if hoy.weekday() < 5:
        try:  # un feriado nacional de semana se trata como el fin de semana (mercado cerrado)
            from napo_calendario import es_feriado_nacional
            feriado = es_feriado_nacional(hoy)
        except Exception:
            feriado = False
        if not feriado:
            return hoy, "Hoy", True
    dias = sorted({d for d in (dia_de_la_noticia(e) for e in eventos) if d and 0 < (hoy - d).days <= 3}, reverse=True)
    if not dias:
        return hoy, "Hoy", True
    d = dias[0]
    return d, f"Del {DIAS_SEMANA[d.weekday()]} {d.day}/{d.month}", False


def _fecha_dia(valor: str | None) -> str:
    """Solo el día (DD/MM/AAAA) en hora argentina; vacío si no hay fecha válida."""
    fecha = _parse_fecha(valor)
    if fecha.year == datetime.min.year:
        return ""
    return fecha.astimezone(TZ_ARG).strftime("%d/%m/%Y")


def _estado_texto(estado: str) -> str:
    etiqueta, color = ESTADOS.get(estado, ("Estado no definido", "secondary"))
    colores_markdown = {"warning": "orange", "info": "blue", "success": "green", "error": "red", "secondary": "gray"}
    return f":{colores_markdown.get(color, 'gray')}[{etiqueta}]"


def _plural(n: int, singular: str, plural: str) -> str:
    return f"{n} {singular if n == 1 else plural}"


def correcciones(evento: dict) -> list[dict]:
    """Correcciones de Lepo sobre un acontecimiento, de la más nueva a la más vieja.

    Cuenta las actualizaciones de tipo «correccion» y las fuentes retiradas o reemplazadas.
    No incluye las desmentidas: esas cambian el estado del hecho, no corrigen un error nuestro.
    """
    salida = [
        {"at": u.get("at"), "title": str(u.get("title") or "Corrección"), "detail": str(u.get("detail") or "")}
        for u in evento.get("updates", []) if str(u.get("change_type", "")).lower() == "correccion"
    ]
    for fuente in evento.get("sources", []):
        if fuente.get("source_status") in {"retirada", "reemplazada"}:
            salida.append({
                "at": fuente.get("published_at"),
                "title": f"Fuente {fuente.get('source_status')}: {fuente.get('name', 'sin nombre')}",
                "detail": "Dejamos de usar esta fuente para sostener la noticia.",
            })
    return sorted(salida, key=lambda c: _parse_fecha(c.get("at")), reverse=True)


def _render_correcciones(evento: dict):
    lista = correcciones(evento)
    if not lista:
        st.caption("✎ Registro de correcciones: sin correcciones desde su publicación.")
        return
    filas = "".join(
        f'<li><b>{html.escape(_fecha_hora(c.get("at")))} · {html.escape(c["title"])}</b>'
        + (f'<span>{html.escape(c["detail"])}</span>' if c["detail"] else "") + "</li>"
        for c in lista
    )
    st.markdown(
        f'<div class="napo-correcciones"><div class="napo-correcciones-t">✎ Registro de correcciones ({len(lista)})</div>'
        f'<ul>{filas}</ul><div class="napo-correcciones-n">Cuando nos equivocamos, lo corregimos a la vista: '
        f'el texto anterior no se borra del historial.</div></div>',
        unsafe_allow_html=True,
    )


def _render_fuentes(evento: dict):
    fuentes = evento.get("sources", [])
    if not fuentes:
        st.caption("No hay fuentes registradas para este acontecimiento.")
        return
    for fuente in fuentes:
        tipo = html.escape(str(fuente.get("type", "Fuente")))
        nombre = html.escape(str(fuente.get("name", "Sin nombre")))
        titulo = html.escape(str(fuente.get("title", "")))
        st.markdown(f"**{tipo}: {nombre}**")
        if titulo:
            st.caption(titulo)
        dominio = str(fuente.get("domain") or "").strip()
        if dominio:
            st.caption(dominio)
        url = fuente.get("url")
        if isinstance(url, str) and url.startswith(("https://", "http://")):
            st.markdown(f"[Consultar publicación original]({url})")
        if fuente.get("source_status") in {"retirada", "reemplazada"}:
            st.caption("Esta fuente figura como retirada o reemplazada.")


def _render_evento(evento: dict):
    with st.container(border=True):
        col_titulo, col_estado = st.columns([4, 1.5])
        with col_titulo:
            st.markdown(f"#### {html.escape(str(evento.get('title', 'Sin título')))}")
        with col_estado:
            st.markdown(_estado_texto(evento.get("status", "")))

        actualizaciones = sorted(
            evento.get("updates", []),
            key=lambda u: _parse_fecha(u.get("at")),
            reverse=True,
        )
        fecha_creacion = evento.get("created_at")
        fecha_actualizacion = evento.get("updated_at")
        vigencia = {
            "activa": "Activa",
            "cerrada": "Cerrada",
            "archivada": "Archivada",
        }.get(evento.get("validity"), "")
        importancia = str(evento.get("importance") or "media").capitalize()
        fecha_hecho = _fecha_dia(evento.get("event_date"))
        st.caption(
            (f"Hecho ocurrido el {fecha_hecho} · " if fecha_hecho else "")
            + f"Última actualización: {_fecha_hora(fecha_actualizacion)} · "
            f"Publicado inicialmente: {_fecha_hora(fecha_creacion)} · "
            f"{len(actualizaciones)} actualización(es) · Importancia: {importancia}"
            + (f" · Vigencia: {vigencia}" if vigencia else "")
        )
        st.write(evento.get("summary", ""))

        alcance = ALCANCES.get(evento.get("scope"), "Sin clasificar")
        paises = ", ".join(evento.get("countries", [])) or "Sin país asignado"
        sectores = ", ".join(evento.get("sectors", [])) or "Sin sector asignado"
        tickers = lista_activos_corta(evento.get("related_tickers", []))
        st.caption(f"Alcance: {alcance} · Mercado: {paises} · Sector: {sectores}")
        st.caption(f"Activos vinculados: {tickers}")

        with st.expander(f"Ver evolución del acontecimiento ({len(actualizaciones)} actualizaciones)", expanded=False):
            if not actualizaciones:
                st.caption("Todavía no hay actualizaciones editoriales publicadas.")
            for indice, actualizacion in enumerate(actualizaciones):
                st.markdown(
                    f"**{_fecha_hora(actualizacion.get('at'))} · "
                    f"{html.escape(str(actualizacion.get('title', 'Actualización')))}**"
                )
                st.markdown(_estado_texto(actualizacion.get("status", "")))
                st.write(actualizacion.get("detail", ""))
                fuentes_update = actualizacion.get("sources", [])
                if fuentes_update:
                    st.caption("Fuentes de esta actualización:")
                    _render_fuentes({"sources": fuentes_update})
                if actualizacion.get("demo_note"):
                    st.caption(actualizacion["demo_note"])
                if indice < len(actualizaciones) - 1:
                    st.divider()

        with st.expander(f"Fuentes del acontecimiento ({len(evento.get('sources', []))})", expanded=False):
            _render_fuentes(evento)


def texto_voz_noticia(evento: dict) -> str:
    """Lo que se lee en voz alta de una noticia: titular, resumen, fuentes y, solo si el público lo ve escrito
    (desmentida, retirada, en desarrollo), el estado. «Estado: reportada» sobraba en el audio (Emiliano, 14/12)."""
    from napo_voz import preparar_para_voz
    titulo = str(evento.get("title", "")).strip().rstrip(".")
    resumen = str(evento.get("summary", "")).strip()
    estado = ESTADOS.get(evento.get("status"), ("", ""))[0] if evento.get("status") in ESTADOS_VISIBLES_PUBLICO else ""
    fuentes = list(dict.fromkeys(str(f.get("name", "")).strip() for f in evento.get("sources", []) if f.get("name")))
    partes = [f"{titulo}.", resumen]
    if estado:
        partes.append(f"Estado de la noticia: {estado.lower()}.")
    fuentes = [f for f in fuentes if _norm(f) not in _norm(f"{titulo} {resumen}")]  # 18/12: si ya dijo «según CNBC», no repetir
    if fuentes:
        partes.append(("Fuente: " if len(fuentes) == 1 else "Fuentes: ") + ", ".join(fuentes[:3]) + ".")
    return preparar_para_voz(" ".join(p for p in partes if p))


def _cb_audio_noticia(clave: str, titulo: str):
    st.session_state[clave] = True
    try:
        from napo_eventos import registrar
        registrar("audio", f"noticia: {titulo[:60]}")
    except Exception:
        pass


_CON_PLAY: set = set()  # tarjetas cuyo audio va encima de la imagen (las arma _caja_play)


def _caja_play(evento: dict, lugar: str):
    """Tarjeta con imagen + su botón de audio en una misma caja: por CSS el botón queda encima de la imagen, como un
    play (23/12, pedido de Emiliano: «que se pueda escuchar desde la noticia»). Sin imagen, la caja no cambia nada."""
    con_imagen = not evento.get("is_demo") and not _url_segura(evento.get("image_url"))
    if con_imagen:
        _CON_PLAY.add(f"{lugar}_{evento.get('id', '')}")
    return st.container(key=f"nimg_{lugar}_{evento.get('id', '')}" if con_imagen else None)


def _audio_noticia(evento: dict, lugar: str, compartir: bool = False):
    """Botón «Escuchar esta noticia»: la voz se genera al pedirla (y se guarda un rato para las demás visitas)."""
    if evento.get("is_demo") or not evento.get("summary"):
        if compartir and not evento.get("is_demo"):
            st.markdown(compartir_html(str(evento.get("title", "")), f"n={evento.get('id', '')}"), unsafe_allow_html=True)
        return
    clave = f"_audio_noticia_{lugar}_{evento.get('id', '')}"
    # corto en columnas angostas y cuando va encima de la imagen (con compartir al lado), largo en el resto
    etiqueta = "Escuchar" if lugar in ("ini", "cmp", "comp") or compartir else "Escuchar esta noticia"
    titulo = str(evento.get("title", ""))
    if lugar in ("dest", "lista", "ini"):  # las noticias del día: su voz se prepara en segundo plano
        from napo_resumen import precargar_audio
        precargar_audio(texto_voz_noticia(evento))
    if st.session_state.get(clave):
        from napo_componentes import reproductor_audio
        from napo_resumen import audio_resumen
        with st.spinner("Preparando la voz…"):
            audio = audio_resumen(texto_voz_noticia(evento))
        if audio:
            portada = (evento.get("related_tickers") or ["LEPO"])[0]  # logo del activo, si la noticia tiene uno
            # 24/12 (pedido de Emiliano): al tocar ▶ el reproductor aparece encima de la imagen, no abajo
            sobre_imagen = f"{lugar}_{evento.get('id', '')}" in _CON_PLAY
            with st.container(key=f"audplay_{lugar}_{evento.get('id', '')}" if sobre_imagen else None):
                reproductor_audio(audio, portada, titulo, subtitulo="Noticia en audio", autoplay=True, mini=sobre_imagen)
        else:
            st.caption("No pudimos generar la voz ahora. La noticia está escrita arriba; probá el audio en unos minutos.")
        if compartir:
            st.markdown(compartir_html(titulo, f"n={evento.get('id', '')}"), unsafe_allow_html=True)
    elif compartir:  # el botón de audio y «Compartir» en una misma fila
        fila = st.container(key=f"audshare_{lugar}_{evento.get('id', '')}")  # botón y compartir pegados, sin hueco
        c_audio, c_share = fila.columns([1.7, 1], gap="small", vertical_alignment="center")
        with c_audio:
            st.button(etiqueta, key=f"btn{clave}", on_click=_cb_audio_noticia, args=(clave, titulo))
        with c_share:
            st.markdown(compartir_html(titulo, f"n={evento.get('id', '')}").replace('class="napo-share"', 'class="napo-share al-lado"'),
                        unsafe_allow_html=True)
    else:
        st.button(etiqueta, key=f"btn{clave}", on_click=_cb_audio_noticia, args=(clave, titulo))
    if compartir:
        _boton_seguir_noticia(evento, lugar)


def _cb_seguir_desde_noticia(ticker: str):
    from napo_paginas import _cb_seguir
    _cb_seguir(ticker)
    st.session_state["_toast"] = f"⭐ Listo: {ticker} quedó en Mis activos. Ahí ves cómo le va y sus noticias."


def _por_mencion(tickers: list[str], evento: dict) -> list[str]:
    """29/12: primero la empresa que nombra el titular (y después el resumen); los vínculos vienen en orden alfabético
    y la noticia de Nvidia ofrecía «Seguir AMD»."""
    import re
    texto = f"{evento.get('title', '')} \n {evento.get('summary', '')}".lower()

    def lugar(t):
        nombre = ACTIVOS[t]["nombre"].split("(")[0].split()[0].lower()
        pos = [m.start() for clave in {t.lower(), nombre} if len(clave) > 1
               for m in [re.search(rf"\b{re.escape(clave)}\b", texto)] if m]
        return min(pos) if pos else len(texto) + 1
    return sorted(tickers, key=lugar)


def _boton_seguir_noticia(evento: dict, lugar: str):
    """24/12 (Mis activos casi no se usaba): en cada noticia de una empresa, «⭐ Seguir YPF» a un toque."""
    seguidos = set(st.session_state.get("activos_seguidos", []))
    tickers = [t for t in (_clave_ticker(x) for x in evento.get("related_tickers", [])) if t in ACTIVOS]
    pendiente = next((t for t in _por_mencion(tickers, evento) if t not in seguidos), None)
    if not pendiente:
        return
    with st.container(key=f"seguirnota_{lugar}_{evento.get('id', '')}"):
        st.button(f"⭐ Seguir {pendiente}", key=f"segnota_{lugar}_{evento.get('id', '')}", on_click=_cb_seguir_desde_noticia,
                  args=(pendiente,), help=f"Sumá {ACTIVOS[pendiente]['nombre']} a Mis activos: te contamos cómo le va y sus noticias")


def terminos_de(evento: dict, maximo: int = 3) -> list[tuple[str, str]]:
    """Términos de TERMINOS_NOTICIAS que aparecen en el titular o el resumen: [(nombre, explicación)]."""
    from napo_contenido import TERMINOS_NOTICIAS
    texto = _norm(f"{evento.get('home_title') or ''} {evento.get('title', '')} {evento.get('summary', '')}")
    salida = []
    for nombre, patrones, explicacion in TERMINOS_NOTICIAS:
        if any(re.search(p, texto) for p in patrones):
            salida.append((nombre, explicacion))
        if len(salida) >= maximo:
            break
    return salida


def _explicado_simple(evento: dict):
    """«📘 ¿Qué es…?»: explica en criollo los términos que aparecen en la noticia (para quien recién empieza)."""
    terminos = terminos_de(evento)
    if not terminos or evento.get("is_demo"):
        return
    with st.expander("📘 Explicado simple: " + ", ".join(n for n, _ in terminos)):
        st.markdown("".join(f'<p class="napo-termino"><b>{html.escape(n)}:</b> {html.escape(d)}</p>' for n, d in terminos),
                    unsafe_allow_html=True)


def _render_detalle(evento: dict):
    """Evolución, vínculos y fuentes de un acontecimiento, dentro de un desplegable."""
    actualizaciones = sorted(evento.get("updates", []), key=lambda u: _parse_fecha(u.get("at")), reverse=True)
    n_corr, n_fuentes = len(correcciones(evento)), len(evento.get("sources", []))
    partes = [_plural(len(actualizaciones), "actualización", "actualizaciones"), _plural(n_fuentes, "fuente", "fuentes")]
    if n_corr:
        partes.append(_plural(n_corr, "corrección", "correcciones"))
    # Lo público: compartir (la fuente con su link y «Corregida» ya están en la tarjeta).
    # «Compartir» va al lado del botón de audio (_audio_noticia con compartir=True).
    # La evolución, todas las fuentes y el registro de correcciones son internos: solo con la sesión de La Cocina.
    if not st.session_state.get("cocina_ok"):
        return
    with st.expander(f"🔧 Evolución y fuentes · interno ({' · '.join(partes)})"):
        _render_correcciones(evento)
        paises = ", ".join(evento.get("countries", [])) or "Sin país asignado"
        activos = lista_activos_corta(evento.get("related_tickers", []))
        st.caption(f"Mercado: {paises} · Activos vinculados: {activos}")
        st.markdown("**Evolución del hecho**")
        if not actualizaciones:
            st.caption("Todavía no hay actualizaciones editoriales publicadas.")
        for indice, actualizacion in enumerate(actualizaciones):
            es_correccion = str(actualizacion.get("change_type", "")).lower() == "correccion"
            st.markdown(
                f"**{_fecha_hora(actualizacion.get('at'))} · {html.escape(str(actualizacion.get('title', 'Actualización')))}** "
                f"{_estado_texto(actualizacion.get('status', ''))}" + (" :violet[✎ Corrección]" if es_correccion else "")
            )
            st.write(actualizacion.get("detail", ""))
            if actualizacion.get("sources"):
                st.caption("Fuentes de esta actualización:")
                _render_fuentes({"sources": actualizacion["sources"]})
            if actualizacion.get("demo_note"):
                st.caption(actualizacion["demo_note"])
            if indice < len(actualizaciones) - 1:
                st.divider()
        st.markdown("**Fuentes del acontecimiento**")
        _render_fuentes(evento)


def _limpiar_filtros(sufijo: str):
    st.session_state[f"actualidad_filtro_{sufijo}"] = "Todo el mercado"
    st.session_state[f"actualidad_activo_{sufijo}"] = "Todos los activos"
    st.session_state[f"actualidad_busqueda_{sufijo}"] = ""
    st.session_state[f"actualidad_sector_{sufijo}"] = "Todos los sectores"


def agrupar_por_dia(eventos: list[dict]) -> list[tuple]:
    """[(día, [noticias])] del más reciente al más viejo (las que no tienen fecha van al final)."""
    grupos: dict = {}
    for e in eventos:
        grupos.setdefault(dia_de_la_noticia(e), []).append(e)
    return sorted(grupos.items(), key=lambda kv: kv[0] or datetime.min.date(), reverse=True)


def nombre_dia(dia) -> str:
    """«Ayer, jueves 3/12» / «Miércoles 2/12» (hora Argentina)."""
    if dia is None:
        return "Sin fecha"
    hoy = datetime.now(TZ_ARG).date()
    base = f"{DIAS_SEMANA[dia.weekday()]} {dia.day}/{dia.month}"
    if (hoy - dia).days == 1:
        return f"Ayer, {base}"
    return base[:1].upper() + base[1:]


def _grilla_notas(eventos: list[dict], lugar: str):
    for i in range(0, len(eventos), 2):
        cols = st.columns(2, gap="large")
        for col, evento in zip(cols, eventos[i:i + 2]):
            with col:
                with _caja_play(evento, lugar):
                    st.markdown(_nota_html(evento, "normal"), unsafe_allow_html=True)
                    _audio_noticia(evento, lugar, compartir=True)
                _explicado_simple(evento)
                _render_detalle(evento)


def _render_feed(eventos: list[dict], tickers: list[str], sufijo: str, es_demo: bool = False):
    if es_demo:
        _simulador_actualizacion(eventos)

    # 24/12 (UX): arriba solo las secciones, en una fila; buscar por empresa, tema o sector va en un desplegable
    zona_pills = st.container()
    mas_filtros = st.expander("🔎 Buscar por empresa, tema o sector", expanded=bool(
        st.session_state.get(f"actualidad_busqueda_{sufijo}") or st.session_state.get(f"actualidad_activo_{sufijo}")
        not in (None, "Todos los activos")))
    col_activo, col_tema = mas_filtros.columns([1, 1], gap="large")
    with col_activo:
        st.markdown('<div class="napo-etiqueta">Buscar activo</div>', unsafe_allow_html=True)
        # solo los activos que tienen noticias publicadas, con la cantidad
        n_por_activo: dict[str, int] = {}
        for e in eventos:
            for t in {_clave_ticker(x) for x in e.get("related_tickers", [])}:
                if t in ACTIVOS:
                    n_por_activo[t] = n_por_activo.get(t, 0) + 1
        opciones_activo = ["Todos los activos"] + sorted(n_por_activo, key=lambda t: (-n_por_activo[t], t))
        clave_activo = f"actualidad_activo_{sufijo}"
        if st.session_state.get(clave_activo) not in (None, *opciones_activo):
            st.session_state[clave_activo] = "Todos los activos"
        activo_sel = st.selectbox(
            "Buscar activo", opciones_activo, key=clave_activo, label_visibility="collapsed",
            format_func=lambda t: t if t == "Todos los activos" else f"{t} · {ACTIVOS[t]['nombre']} ({n_por_activo[t]})",
        )
    with col_tema:
        st.markdown('<div class="napo-etiqueta">Buscar por tema</div>', unsafe_allow_html=True)
        busqueda = st.text_input(
            "Buscar por tema", placeholder="Por ejemplo: petróleo, resultados, dólar…",
            key=f"actualidad_busqueda_{sufijo}", label_visibility="collapsed",
        )
    todos_sectores = {a["sector"] for a in ACTIVOS.values() if a.get("sector")}
    todos_sectores |= {str(x).strip() for e in eventos for x in e.get("sectors", []) if str(x).strip()}
    vistos, sectores = set(), []
    for x in sorted(todos_sectores, key=_norm):  # sin repetir 'Tecnología' (ya está arriba) ni variantes con/sin tilde
        if _norm(x) not in vistos and not _norm(x).startswith("tecnolog"):
            vistos.add(_norm(x)); sectores.append(x)
    # 23/12: como un portal, las secciones con más noticias van en la barra; el resto, en el desplegable
    destacados = [n for n, _ in secciones_con_noticias(eventos) if n not in FILTROS][:4]
    opciones = FILTROS + destacados
    sectores = [x for x in sectores if x not in destacados]
    clave_filtro = f"actualidad_filtro_{sufijo}"
    clave_sector = f"actualidad_sector_{sufijo}"
    icono = lambda o: {"Todo el mercado": "🌐", "Mis activos": "📌", "Global": "🌎", "Argentina": "🇦🇷", "Tecnología": "💻"}.get(
        o, _ICONO_SECTOR.get(_norm(o), "▫️"))
    etiqueta = lambda o: f"{icono(o)} {o}"
    if st.session_state.get(clave_filtro) not in (None, *opciones):  # un sector elegido antes desde las pastillas
        st.session_state[clave_sector] = st.session_state.pop(clave_filtro)
    col_pills, col_sector = zona_pills, mas_filtros
    with col_pills, st.container(key=f"actfiltros_{sufijo}"):  # en celular los filtros se deslizan de costado
        filtro = st.pills("Filtrar", opciones, default="Todo el mercado", key=clave_filtro, label_visibility="collapsed",
                          format_func=etiqueta) or "Todo el mercado"
    with col_sector:  # los sectores van en un desplegable: la fila de filtros queda corta
        # solo los sectores que tienen noticias, con la cantidad (así ninguno lleva a una página vacía)
        cuantas = {x: len(filtrar_eventos(eventos, x, tickers, "")) for x in sectores}
        con_noticias = [x for x in sectores if cuantas[x]]
        if st.session_state.get(clave_sector) not in (None, "Todos los sectores", *con_noticias):
            st.session_state[clave_sector] = "Todos los sectores"
        sector = st.selectbox("Sector", ["Todos los sectores"] + con_noticias, key=clave_sector, label_visibility="collapsed",
                              format_func=lambda o: o if o == "Todos los sectores" else f"{etiqueta(o)} ({cuantas[o]})")
    if sector != "Todos los sectores":
        filtro = sector

    if not es_demo:
        registrar_cambio("filtro_actualidad", filtro, "_filtro_act_medido")
        registrar_cambio("activo_actualidad", activo_sel, "_activo_act_medido")
    filtrados = filtrar_eventos(eventos, filtro, tickers, busqueda)
    if activo_sel != "Todos los activos":
        filtrados = [e for e in filtrados if activo_sel in {_clave_ticker(t) for t in e.get("related_tickers", [])}]
        st.markdown(
            f'<div class="napo-sugeridos">{avatar_html(activo_sel, 34)}<b>{html.escape(activo_sel)}</b> '
            f'<span class="napo-sug-n">{html.escape(ACTIVOS[activo_sel]["nombre"])}</span>'
            f'<i class="napo-sug-i">{_plural(len(filtrados), "noticia", "noticias")}</i></div>', unsafe_allow_html=True)
    if filtro == "Mis activos" and not tickers:
        estado_vacio("Todavía no seguís activos", "Elegí los que te interesan y este filtro te muestra solo sus noticias.", "📌")
        boton_ir("📌 Armar mi lista", "Mis activos", f"act_ir_mis_{sufijo}")
        return
    if not filtrados:
        detalle_filtro = []
        if activo_sel != "Todos los activos":
            detalle_filtro.append(f"el activo {activo_sel}")
        if busqueda.strip():
            detalle_filtro.append(f"el tema «{busqueda.strip()}»")
        if filtro != "Todo el mercado":
            detalle_filtro.append(f"el filtro «{filtro}»")
        con = " + ".join(detalle_filtro) or "tu búsqueda"
        estado_vacio("Sin noticias para esta selección", f"No hay acontecimientos publicados con {con}.", "🔎")
        st.button("🌐 Ver todas las noticias", key=f"act_reset_{sufijo}", on_click=_limpiar_filtros, args=(sufijo,))
        return

    dia, titulo_dia, es_hoy = dia_vigente(eventos)
    hoy = [e for e in filtrados if dia_de_la_noticia(e) == dia] if not es_demo else filtrados
    anteriores = [e for e in filtrados if e not in hoy]
    if not es_hoy:
        from napo_calendario import vuelve_la_rueda
        st.caption(f"🗓️ {motivo_cierre()}: los mercados están cerrados y vuelven a operar {vuelve_la_rueda(datetime.now(TZ_ARG).date())}. "
                   "Estas son las noticias del último día hábil.")
    if hoy:
        st.markdown(f'<div class="napo-dia-t">{titulo_dia} <span>{_plural(len(hoy), "noticia", "noticias")}</span></div>',
                    unsafe_allow_html=True)
        if len(hoy) >= 3 and not es_demo:
            st.markdown(linea_de_tiempo_html(hoy), unsafe_allow_html=True)
        principal, resto = hoy[0], hoy[1:]
        with _caja_play(principal, "dest"):
            st.markdown(_nota_html(principal, "destacada"), unsafe_allow_html=True)
            _audio_noticia(principal, "dest", compartir=True)
        _explicado_simple(principal)
        _render_detalle(principal)
        _grilla_notas(resto, "lista")
    else:
        st.markdown('<div class="napo-dia-t">Hoy</div>', unsafe_allow_html=True)
        st.caption("Todavía no hay noticias de hoy. Las publicamos a lo largo del día, cada una con su fuente.")
    if anteriores:
        st.markdown(f'<div class="napo-dia-t anteriores">Días anteriores <span>{_plural(len(anteriores), "noticia", "noticias")}</span></div>',
                    unsafe_allow_html=True)
        grupos = agrupar_por_dia(anteriores)
        clave_mas = f"_dias_visibles_{sufijo}"
        visibles = st.session_state.get(clave_mas, 3)
        for dia, notas in grupos[:visibles]:
            st.markdown(f'<div class="napo-dia-sub">{html.escape(nombre_dia(dia))} '
                        f'<span>{_plural(len(notas), "noticia", "noticias")}</span></div>', unsafe_allow_html=True)
            _grilla_notas(notas, f"ant{dia:%m%d}" if dia else "ant")
        if len(grupos) > visibles:
            st.button(f"Ver noticias más viejas ({sum(len(n) for _, n in grupos[visibles:])})", key=f"mas_dias_{sufijo}",
                      on_click=lambda: st.session_state.__setitem__(clave_mas, visibles + 3), width="stretch")

    st.caption(
        "Cada noticia lleva su fuente con el link a la publicación original. "
        "Contenido informativo: no es una recomendación de inversión."
    )


def eventos_de_activos(eventos: list[dict], tickers: list[str], limite: int = 5) -> list[dict]:
    """Eventos publicados vinculados explícitamente a algún activo seguido (más recientes primero)."""
    return filtrar_eventos(eventos, "Mis activos", tickers)[:limite]


_CLASE_ESTADO = {
    "confirmada": "ok", "actualizada": "ok", "en_verificacion": "warn", "reportada": "info",
    "en_desarrollo": "info", "desmentida": "bad", "retirada": "bad",
}
_ICONO_ALCANCE = {"global": "🌎", "pais": "🏛️", "sector": "📊", "empresa": "🏢", "instrumento": "📈"}
_ICONO_SECTOR = {
    "tecnologia": "💻", "energia": "⚡", "bancos": "🏦", "finanzas": "💹", "consumo": "🛒", "salud": "🩺",
    "industria": "⚙️", "agro": "🌾", "mineria": "⛏️", "medios": "📺", "telecomunicaciones": "📡", "etf": "🧺",
    "autos": "🚗", "inmobiliario": "🏘️", "infraestructura": "🛣️", "materiales": "🧱", "holding": "🗂️",
    "siderurgia": "🔩", "agro e inmobiliario": "🌾", "medios y entretenimiento": "🎬",
}
# (palabras que activan el ícono, ícono): se evalúan en orden sobre título + resumen + sectores
_TEMAS = [
    (("starlink", "satélite", "satelite", "satelital", "spacex"), "🛰️"),
    (("internet", "conectividad", "banda ancha", "5g", "telecomunicaciones", "fibra"), "📡"),
    (("avión", "avion", "aerolínea", "aerolinea", "aviación", "aviacion", "vuelo"), "✈️"),
    (("inteligencia artificial", "chip", "semiconductor", "centro de datos", "gpu"), "🤖"),
    (("petróleo", "petroleo", "crudo", "vaca muerta", "shale", "oil"), "🛢️"),
    (("litio", "cobre", "oro ", "minería", "mineria"), "⛏️"),
    (("soja", "cosecha", "trigo", "maíz", "maiz", "agro", "campo"), "🌾"),
    (("dólar", "dolar", "tipo de cambio", "cepo", "reservas", "bcra"), "💵"),
    (("inflación", "inflacion", "ipc", "precios al consumidor"), "📈"),
    (("tasa", "bonos", "deuda", "riesgo país", "riesgo pais"), "🏷️"),
    (("banco", "bancari", "crédito", "credito", "préstamo", "prestamo"), "🏦"),
    (("pagos", "fintech", "billetera", "tarjeta"), "💳"),
    (("logística", "logistica", "envíos", "envios", "centro de distribución", "entrega"), "📦"),
    (("resultados", "balance", "ganancias", "trimestre", "ingresos"), "🧾"),
    (("acuerdo", "alianza", "adquisición", "adquisicion", "fusión", "fusion", "compra de"), "🤝"),
    (("recomendación", "recomendacion", "precio objetivo", "analistas", "calificación", "calificacion"), "🔎"),
    (("eléctrico", "electrico", "vehículo", "vehiculo", "automotriz"), "🚗"),
    (("farmac", "medicamento", "vacuna", "salud"), "💊"),
    (("cripto", "bitcoin"), "₿"),
    (("regulación", "regulacion", "ley ", "justicia", "cnv", "demanda", "multa"), "⚖️"),
    (("elecciones", "gobierno", "presidente", "congreso"), "🏛️"),
    (("dividendo", "recompra"), "💰"),
]


def _texto_tema(texto: str) -> str:
    return " " + str(texto or "").casefold() + " "


def iconos_tema(evento: dict, maximo: int = 2) -> list[str]:
    """Hasta dos emojis que resumen de qué trata la noticia (por palabras clave y por sector)."""
    texto = _texto_tema(" ".join([str(evento.get("title", "")), str(evento.get("summary", "")), " ".join(evento.get("sectors", []))]))
    iconos: list[str] = []
    for palabras, icono in _TEMAS:
        if any(p in texto for p in palabras) and icono not in iconos:
            iconos.append(icono)
        if len(iconos) >= maximo:
            return iconos
    for sector in evento.get("sectors", []):
        clave = str(sector).casefold().replace("í", "i").replace("é", "e").replace("á", "a").replace("ó", "o").replace("ú", "u")
        icono = _ICONO_SECTOR.get(clave)
        if icono and icono not in iconos:
            iconos.append(icono)
            if len(iconos) >= maximo:
                break
    if not iconos:
        iconos.append(_ICONO_ALCANCE.get(evento.get("scope"), "📰"))
    return iconos[:maximo]


def _bajada(texto: str, limite: int = 170) -> str:
    """Primer tramo del resumen, cortado en una palabra completa."""
    texto = " ".join(str(texto or "").split())
    if len(texto) <= limite:
        return texto
    return texto[:limite].rsplit(" ", 1)[0].rstrip(" ,.;:") + "…"


def _url_segura(url) -> str:
    return url if isinstance(url, str) and url.startswith(("https://", "http://")) else ""


ESTADOS_VISIBLES_PUBLICO = {"desmentida", "retirada", "en_desarrollo"}


def href_noticia(evento_id) -> str:
    """Link a la página propia de una noticia (conserva la lista de Mis activos). Ya escapado para HTML."""
    from urllib.parse import quote
    from napo_componentes import _extra_lista
    return html.escape(f"?n={quote(str(evento_id))}&ref=lepo{_extra_lista()}", quote=True)


def _portada_generada(evento: dict, ancho: int) -> str:
    """La portada de Lepo de la noticia como data URI (napo_portadas); "" si no se puede armar o es de demostración."""
    if evento.get("is_demo"):
        return ""
    try:
        from napo_portadas import portada_data_uri
        datos = {"id": evento.get("id"), "title": evento.get("title"), "home_title": evento.get("home_title"),
                 "summary": evento.get("summary"), "assets": [{"ticker": t} for t in evento.get("related_tickers", [])]}
        return portada_data_uri(datos, ancho)
    except Exception:
        return ""


def _nota_html(evento: dict, modo: str = "normal") -> str:
    """Tarjeta de noticia estilo portal. modo: destacada | normal | compacta. Todo el texto va escapado."""
    estado = evento.get("status", "")
    etiqueta_estado = ESTADOS.get(estado, ("Sin estado", ""))[0]
    clase_estado = _CLASE_ESTADO.get(estado, "info")
    alcance = ALCANCES.get(evento.get("scope"), "")
    sectores = ", ".join(str(x) for x in evento.get("sectors", [])[:2])
    kicker = " · ".join(x for x in (alcance, sectores) if x)
    tickers = [str(t) for t in evento.get("related_tickers", [])[:4]]

    fuentes = evento.get("sources", [])
    nombre_fuente = html.escape(str(fuentes[0].get("name", "")).strip()) if fuentes else ""
    url_fuente = _url_segura(fuentes[0].get("url")) if fuentes else ""
    if nombre_fuente and url_fuente:
        fuente = f'Fuente: <a href="{html.escape(url_fuente, quote=True)}" target="_blank" rel="noopener noreferrer">{nombre_fuente}<span class="napo-sr"> (se abre en otra pestaña)</span></a>'
    elif nombre_fuente:
        fuente = f"Fuente: {nombre_fuente}"
    else:
        fuente = "Fuente sin registrar"
    fecha_hecho = _fecha_dia(evento.get("event_date"))
    lista_corr = correcciones(evento)
    corregida = (f'<span class="napo-corregida">✎ Corregida {html.escape(_fecha_hora(lista_corr[0].get("at")))}</span>'
                 if lista_corr else "")
    meta = " · ".join(x for x in (
        f"Hecho del {fecha_hecho}" if fecha_hecho else "",
        f"🕘 {_fecha_hora(evento.get('sort_at') or evento.get('updated_at'))}",  # cuándo pasó (no cuándo se publicó)
        f"Actualizado {_fecha_hora(evento.get('updated_at'))}"
        if len(evento.get("updates") or []) > 1
        and abs((_parse_fecha(evento.get("updated_at")) - momento(evento)).total_seconds()) > 1800 else "",
        fuente,
        corregida,
    ) if x)
    # En lo público solo se avisa lo que cambia la lectura (desmentida, retirada, en desarrollo); «Reportada» o
    # «Confirmada» quedan para La Cocina: lo que se publica ya tiene su fuente a la vista.
    chip = (f'<span class="napo-chip {clase_estado}">{html.escape(etiqueta_estado)}</span>'
            if estado in ESTADOS_VISIBLES_PUBLICO else "")
    # el «título de portada» (si lo hay) se ve en todas las tarjetas; el titular completo queda para el audio y compartir
    titulo = html.escape(str(evento.get("home_title") or evento.get("title", "Sin título")))
    if modo == "pagina":  # la página de la noticia: titular completo y resumen entero
        titulo = html.escape(str(evento.get("title", "Sin título")))
    elif evento.get("id") and not evento.get("is_demo"):  # el titular lleva a la página propia de la noticia
        titulo = f'<a class="napo-nota-link" href="{href_noticia(evento["id"])}" target="_self">{titulo}</a>'
    bajada = html.escape(str(evento.get("summary", "")) if modo == "pagina"
                         else _bajada(evento.get("summary", ""), 340 if modo == "destacada" else 150))

    if modo == "compacta":
        logos = "".join(logo_link_html(t, 24) for t in tickers[:3]) + "".join(
            f'<span class="napo-mini-emoji">{e}</span>' for e in iconos_tema(evento, 1))
        miniatura = ""
        portada_chica = _portada_generada(evento, 360)
        if portada_chica:  # 24/12: también las chicas llevan su imagen, como en un portal (miniatura al costado)
            miniatura = f'<img class="napo-nota-mini" src="{portada_chica}" alt="" loading="lazy" width="16" height="9">'
        return (
            f'<div class="napo-nota compacta{" con-mini" if miniatura else ""}">{miniatura}<div class="napo-nota-body"><div class="napo-nota-fila">{chip}'
            f'<span class="napo-nota-logos">{logos}</span></div>'
            f'<div class="napo-nota-titulo">{titulo}</div><div class="napo-nota-bajada">{bajada}</div>'
            f'<div class="napo-nota-meta">{meta}</div></div></div>'
        )

    imagen = _url_segura(evento.get("image_url"))
    if imagen:
        fondo = (f'background-image:linear-gradient(180deg,rgba(11,18,32,0.05),rgba(11,18,32,0.55)),'
                 f'url(&quot;{html.escape(imagen)}&quot;);background-size:cover;background-position:center;')
        credito = str(evento.get("image_credit") or "").strip()
        centro = f'<span class="napo-cover-credito">{html.escape(credito[:80])}</span>' if credito else ""
    else:
        fondo = ""
        portada = _portada_generada(evento, 960 if modo in ("destacada", "pagina") else 640)
        if portada:  # 23/12: imagen propia de Lepo por noticia (tema, ícono y titular corto); va entera, no se recorta
            alt = html.escape(f"Imagen de Lepo: {evento.get('title') or ''}", quote=True)
            return (
                f'<div class="napo-nota {"destacada pagina" if modo == "pagina" else modo}">'
                f'<div class="napo-nota-cover con-portada"><img class="napo-portada-img" src="{portada}" alt="{alt}" '
                f'loading="lazy" width="16" height="9">{chip}</div>'
                f'<div class="napo-nota-body"><div class="napo-nota-kicker">{html.escape(kicker or "Actualidad")}</div>'
                f'<div class="napo-nota-titulo">{titulo}</div><div class="napo-nota-bajada">{bajada}</div>'
                f'<div class="napo-nota-meta">{meta}</div></div></div>'
            )
        emojis = "".join(f'<span class="napo-cover-emoji">{e}</span>' for e in iconos_tema(evento))
        centro = "".join(logo_link_html(t, 60 if modo in ("destacada", "pagina") else 48) for t in tickers[:3]) + emojis
    return (
        f'<div class="napo-nota {"destacada pagina" if modo == "pagina" else modo}"><div class="napo-nota-cover{" con-imagen" if imagen else ""}" style="{fondo}">'
        f'<div class="napo-cover-logos">{centro}</div>{chip}</div>'
        f'<div class="napo-nota-body"><div class="napo-nota-kicker">{html.escape(kicker or "Actualidad")}</div>'
        f'<div class="napo-nota-titulo">{titulo}</div><div class="napo-nota-bajada">{bajada}</div>'
        f'<div class="napo-nota-meta">{meta}</div></div></div>'
    )


def _render_evento_compacto(evento: dict, seguidos: set[str] | None = None, lugar: str = "cmp"):
    st.markdown(_nota_html(evento, "compacta"), unsafe_allow_html=True)
    _audio_noticia(evento, lugar, compartir=True)


def render_actualidad_de_activos(tickers: list[str], con_titulo: bool = True):
    """Bloque para la solapa Mis activos: noticias publicadas de los activos que sigue la persona."""
    if con_titulo:
        st.markdown("**Actualidad de tus activos**")
    resultado = cargar_actualidad_publicada()
    if resultado.get("status") != "ok":
        st.caption("No pudimos consultar la actualidad en este momento. Probá de nuevo en unos minutos.")
        return
    lista = eventos_de_activos(resultado.get("events", []), tickers)
    if not lista:
        st.caption("Todavía no hay noticias publicadas de los activos que seguís. Cuando salga una, aparece acá.")
        boton_ir("🗞️ Ver toda la Actualidad", "Actualidad", "seg_ir_actualidad")
        return
    for evento in lista:
        _render_evento_compacto(evento)
    st.caption("Todas las noticias, con su fuente, están en la solapa Actualidad.")


def noticias_del_activo(ticker: str, limite: int = 3) -> list[dict]:
    """Noticias publicadas vinculadas explícitamente a un activo (más recientes primero). Vacía si falla la carga."""
    resultado = cargar_actualidad_publicada()
    if resultado.get("status") != "ok":
        return []
    return eventos_de_activos(resultado.get("events", []), [ticker], limite)


def noticias_del_sector(ticker: str, limite: int = 3) -> list[dict]:
    """Noticias del sector del activo que no lo nombran (por ejemplo, una medida para todos los bancos).

    Se muestran aparte y rotuladas «del sector»: compartir sector no es lo mismo que un vínculo explícito.
    """
    info = ACTIVOS.get(str(ticker or "").upper())
    resultado = cargar_actualidad_publicada()
    if not info or resultado.get("status") != "ok":
        return []
    sector = _norm(info["sector"])
    salida = []
    for e in ordenar_eventos(resultado.get("events", [])):
        relacionados = {_clave_ticker(t) for t in e.get("related_tickers", [])}
        if ticker.upper() in relacionados:
            continue
        if sector in _sectores_de(e):
            salida.append(e)
    return salida[:limite]


def render_noticias_del_activo(ticker: str, lista: list[dict]):
    """Noticias de un activo en el Explorador, en tarjetas compactas."""
    for evento in lista:
        _render_evento_compacto(evento)


ORDEN_IMPORTANCIA = {"alta": 0, "media": 1, "baja": 2}


def ordenar_por_importancia(eventos: list[dict]) -> list[dict]:
    """Primero las de importancia alta, después media y baja; dentro de cada nivel, la más reciente primero."""
    recientes = ordenar_eventos(eventos)
    return sorted(recientes, key=lambda e: ORDEN_IMPORTANCIA.get(str(e.get("importance") or "media"), 1))


def _cb_importancia(evento_id: str, nivel: str):
    from napo_actualidad_admin import cambiar_importancia
    ok, msg = cambiar_importancia(evento_id, nivel)
    st.session_state["_toast"] = ("✅ " if ok else "⚠️ ") + msg


def _editor_hora(evento: dict, clave: str):
    """Cambiar la hora de la noticia (ordena Actualidad, Inicio y «minuto a minuto»). Solo La Cocina."""
    actual = momento(evento)
    if actual.year == datetime.min.year:
        actual = datetime.now(TZ_ARG)
    actual = actual.astimezone(TZ_ARG)
    st.caption("La hora en que pasó la noticia: ordena el sitio (la más nueva arriba). No cambia la fecha de la fuente.")
    dia = st.date_input("Día", value=actual.date(), key=f"hora_dia_{clave}", format="DD/MM/YYYY")
    hora = st.time_input("Hora (Argentina)", value=actual.time().replace(second=0, microsecond=0), key=f"hora_h_{clave}", step=300)
    st.button("Guardar hora", key=f"hora_ok_{clave}", type="primary", on_click=_cb_hora,
              args=(str(evento["id"]), f"hora_dia_{clave}", f"hora_h_{clave}"))


def _cb_hora(evento_id: str, k_dia: str, k_hora: str):
    from napo_actualidad_admin import cambiar_hora
    dia, hora = st.session_state.get(k_dia), st.session_state.get(k_hora)
    if not dia or not hora:
        return
    ok, msg = cambiar_hora(evento_id, datetime.combine(dia, hora, tzinfo=TZ_ARG))
    st.session_state["_toast"] = ("✅ " if ok else "⚠️ ") + msg


def _cb_titulo_portada(evento_id: str):
    from napo_actualidad_admin import cambiar_titulo_portada
    ok, msg = cambiar_titulo_portada(evento_id, st.session_state.get(f"tport_{evento_id}", ""))
    st.session_state["_toast"] = ("✅ " if ok else "⚠️ ") + msg


def _en_portada(evento: dict) -> dict:
    """La noticia como se ve en Inicio: con el título de portada si tiene uno."""
    return dict(evento, title=evento["home_title"]) if evento.get("home_title") else evento


def _botones_importancia(evento: dict):
    """Solo con la sesión de La Cocina abierta: subir o bajar la importancia de la noticia desde el mismo Inicio."""
    if not st.session_state.get("cocina_ok") or evento.get("is_demo") or not evento.get("id"):
        return
    actual = str(evento.get("importance") or "media")
    eid = str(evento["id"])
    with st.container(key=f"imp_{eid}"):
        c1, c2 = st.columns(2)
        with c1:
            subir = {"baja": "media", "media": "alta"}.get(actual)
            st.button("⬆️ Más importante", key=f"imp_up_{eid}", disabled=not subir, width="stretch",
                      on_click=_cb_importancia, args=(eid, subir or actual), help=f"Ahora: importancia {actual}")
        with c2:
            bajar = {"alta": "media", "media": "baja"}.get(actual)
            st.button("⬇️ Menos importante", key=f"imp_dn_{eid}", disabled=not bajar, width="stretch",
                      on_click=_cb_importancia, args=(eid, bajar or actual), help=f"Ahora: importancia {actual}")
        with st.popover("🕘 Hora", width="stretch"):
            _editor_hora(evento, f"ini_{eid}")
        with st.popover("✏️ Título en Inicio", width="stretch"):
            st.caption("Arranca con el título que se ve hoy: cambialo como quieras. Es solo para la portada; adentro de la "
                       "noticia y en el audio queda el titular completo. Dejalo vacío para volver al completo.")
            st.text_input("Título de portada", value=str(evento.get("home_title") or evento.get("title") or "")[:120],
                          key=f"tport_{eid}", max_chars=120)
            st.button("Guardar título", key=f"tport_btn_{eid}", type="primary", on_click=_cb_titulo_portada, args=(eid,))


def _cb_ir_seccion(nombre: str):
    """Tocar una sección en la portada: abre Noticias ya filtrada por esa sección."""
    st.session_state["seccion"] = "Actualidad"
    st.session_state["actualidad_filtro_publicado"] = nombre
    st.session_state["actualidad_sector_publicado"] = "Todos los sectores"
    st.session_state["actualidad_activo_publicado"] = "Todos los activos"


def _barra_secciones(eventos: list[dict]):
    """Barra de secciones de la portada, como en un portal: Argentina · Global · Energía… (solo las que tienen notas)."""
    secciones = secciones_con_noticias(eventos, maximo=7)
    if len(secciones) < 2:
        return
    iconos = {"Argentina": "🇦🇷", "Global": "🌎", "Tecnología": "💻"}
    with st.container(key="ini_secciones", horizontal=True, gap="small"):
        for nombre, n in secciones:
            st.button(f"{iconos.get(nombre) or _ICONO_SECTOR.get(_norm(nombre), '')} {nombre}".strip(),
                      key=f"ini_sec_{_norm(nombre)}", on_click=_cb_ir_seccion, args=(nombre,),
                      help=f"{_plural(n, 'noticia', 'noticias')} de {nombre}")


# 2/1/2027: «Tema del momento». Cuando un tema aparece en 3 o más noticias de las últimas 48 h (ej.: los ataques a Irán),
# arriba de Inicio va una franja con un botón que junta todas. Palabras con mayúscula del titular (4 letras o más);
# se dejan afuera las que están siempre (Gobierno, Milei, Trump…) para que la franja solo salga con algo puntual.
_NO_TEMA = {"gobierno", "milei", "trump", "caputo", "estados", "unidos", "wall", "street", "banco", "central", "lepo",
            "mercado", "mercados", "argentina", "nacion", "hoy", "lunes", "martes", "miercoles", "jueves", "viernes",
            "sabado", "domingo", "enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre",
            "octubre", "noviembre", "diciembre", "merval", "nasdaq", "dolar", "bolsa", "tesoro", "reserva", "federal"}


def tema_del_momento(eventos: list[dict], ahora: datetime | None = None, minimo: int = 3) -> tuple[str, int] | None:
    """(tema, cantidad de noticias) o None. Cuenta cada noticia una sola vez por tema."""
    ahora = ahora or _ahora()
    desde = ahora - timedelta(hours=48)
    cuenta, forma = {}, {}
    for e in eventos:
        if e.get("is_demo") or not e.get("title"):
            continue
        cuando = momento(e)
        if cuando.year == datetime.min.year or cuando < desde:
            continue
        palabras = re.findall(r"[A-ZÁÉÍÓÚÑ][a-záéíóúñ]{3,}", str(e["title"]))
        vistas = set()
        for w in palabras:
            clave = _norm(w)
            if clave in _NO_TEMA or clave in vistas:
                continue
            vistas.add(clave)
            cuenta[clave] = cuenta.get(clave, 0) + 1
            forma.setdefault(clave, w)
    if not cuenta:
        return None
    clave, n = max(cuenta.items(), key=lambda x: x[1])
    return (forma[clave], n) if n >= minimo else None


def _cb_ver_tema(tema: str):
    st.session_state["busqueda_global"] = tema
    registrar_cambio("tema", tema[:40], "_tema_medido")


def _franja_tema(eventos: list[dict]):
    tema = tema_del_momento(eventos)
    if not tema:
        return
    palabra, n = tema
    with st.container(key="ini_tema", horizontal=True, gap="small", vertical_alignment="center"):
        st.markdown(f'<div class="napo-tema"><span class="napo-tema-vivo" aria-hidden="true"></span>'
                    f'<b>Tema del momento:</b> {html.escape(palabra)} · {n} noticias en 48 h</div>',
                    unsafe_allow_html=True)
        st.button(f"Ver todo sobre {palabra} →", key="ini_tema_ver", on_click=_cb_ver_tema, args=(palabra,))


def barra_secciones_portada():
    """La barra de secciones de arriba de Inicio (app.py), con las noticias publicadas."""
    resultado = cargar_actualidad_publicada()
    if resultado.get("status") == "ok":
        eventos = ordenar_eventos(resultado.get("events", []))
        _barra_secciones(eventos)
        _franja_tema(eventos)


def render_ultimas_noticias(limite: int = 3):
    """Portada del inicio: una nota destacada y las siguientes en tarjetas chicas."""
    resultado = cargar_actualidad_publicada()
    if resultado.get("status") != "ok":
        st.caption("No pudimos consultar la actualidad en este momento. Probá de nuevo en unos minutos.")
        return
    todas = ordenar_eventos(resultado.get("events", []))
    semana = noticias_de_la_semana(todas, maximo=limite)  # sábado y domingo: lo más importante de la semana
    dia, _, _ = dia_vigente(todas)
    de_hoy = semana or [e for e in todas if dia_de_la_noticia(e) == dia]
    if semana:
        lista = semana
    else:
        base = de_hoy or todas
        principal = ordenar_por_importancia(base)[:1]
        lista = principal + [e for e in ordenar_eventos(base) if e not in principal][:limite - 1]
    if not lista:
        st.caption("Todavía no hay acontecimientos publicados.")
        return
    if not de_hoy:
        st.caption("Todavía no hay noticias de hoy: estas son las últimas publicadas (cada una dice de qué día es).")
    resto, abajo = lista[1:3], lista[3:]  # al lado de la principal, 2 (más estiraba la tarjeta grande); el resto, abajo
    col_principal, col_resto = (st.container(key="ini_notas_par").columns([1.6, 1], gap="large")  # cajas del mismo alto
                                if resto else (st.container(), None))
    with col_principal:  # la noticia principal, grande
        with _caja_play(lista[0], "ini"):
            st.markdown(_nota_html(_en_portada(lista[0]), "destacada"), unsafe_allow_html=True)
            _audio_noticia(lista[0], "ini", compartir=True)
        _botones_importancia(lista[0])
    if resto:
        with col_resto:  # las siguientes, más chicas, una abajo de la otra
            for evento in resto:
                st.markdown(_nota_html(_en_portada(evento), "compacta"), unsafe_allow_html=True)
                _audio_noticia(evento, "ini", compartir=True)
                _botones_importancia(evento)
    if abajo:  # las siguientes, en una fila de tarjetas chicas a todo el ancho
        with st.container(key="ini_notas_mas"):
            for col, evento in zip(st.columns(len(abajo), gap="medium"), abajo):
                with col:
                    st.markdown(_nota_html(_en_portada(evento), "compacta"), unsafe_allow_html=True)
                    _audio_noticia(evento, "ini", compartir=True)
                    _botones_importancia(evento)
    faltan = len(de_hoy) - len(lista) if de_hoy and not semana else 0
    if faltan > 0:
        st.markdown(f'<a class="napo-dia-link" href="?s=actualidad&ref=lepo" target="_self">📰 Ver las {len(de_hoy)} noticias '
                    f'de hoy ({faltan} más) →</a>', unsafe_allow_html=True)


def _mostrar_demo():
    with st.expander("Ver prototipo con ejemplos ficticios", expanded=False):
        st.warning(
            "MODO DEMOSTRACIÓN · Los acontecimientos, fuentes, fechas y actualizaciones son ficticios. "
            "No representan información del mercado."
        )
        if "actualidad_demo_eventos" not in st.session_state:
            st.session_state["actualidad_demo_eventos"] = copy.deepcopy(_demo_eventos())
        tickers = [str(t).upper() for t in st.session_state.get("activos_seguidos", [])]
        _render_feed(st.session_state["actualidad_demo_eventos"], tickers, "demo", es_demo=True)


def _cerrar_destacada():
    st.session_state.pop("_noticia_destacada", None)


def _cb_corregir_texto(eid: str):
    from napo_actualidad_admin import editar_publicada
    g = st.session_state.get
    ok, msg = editar_publicada(eid, {"titular": g(f"cn_tit_{eid}"), "resumen": g(f"cn_res_{eid}"),
                                     "por_que_importa": g(f"cn_pq_{eid}")})
    st.session_state["_toast"] = ("✅ " if ok else "⚠️ ") + msg


def _cb_actualizacion(eid: str):
    from napo_actualidad_admin import agregar_actualizacion
    g = st.session_state.get
    ok, res = agregar_actualizacion(eid, {
        "tipo_cambio": g(f"cn_tipo_{eid}"), "estado": g(f"cn_est_{eid}"), "vigencia": "activa",
        "titulo": g(f"cn_ut_{eid}"), "detalle": g(f"cn_ud_{eid}"), "resumen_actual": g(f"cn_ur_{eid}") or "",
        "tipo_fuente": "periodistica", "fuente_nombre": g(f"cn_fn_{eid}"), "fuente_titulo": g(f"cn_ft_{eid}"),
        "fuente_url": g(f"cn_fu_{eid}"), "nota_fuente": "",
    })
    if ok:
        from napo_actualidad_admin import refrescar_sitio
        refrescar_sitio()
    st.session_state["_toast"] = ("✅ Actualización publicada: queda en el registro de la noticia." if ok
                                  else "⚠️ " + (res if isinstance(res, str) else "No se pudo guardar la actualización."))


def _cb_video(eid: str):
    from napo_actualidad_admin import cambiar_video
    ok, msg = cambiar_video(eid, st.session_state.get(f"cn_yt_{eid}", ""))
    st.session_state["_toast"] = ("✅ " if ok else "⚠️ ") + msg


def _cb_posteos(eid: str):
    from napo_actualidad_admin import cambiar_posteos
    ok, msg = cambiar_posteos(eid, st.session_state.get(f"cn_x_{eid}", ""))
    st.session_state["_toast"] = ("✅ " if ok else "⚠️ ") + msg


def _editor_cocina_noticia(evento: dict):
    """Con la sesión de La Cocina: editar la noticia desde su propia página (pedido de Emiliano, dic-2026).
    «Corregir el texto» = erratas y redacción, sin registro; un dato que cambió o estaba mal va como actualización."""
    if not st.session_state.get("cocina_ok") or evento.get("is_demo") or not evento.get("id"):
        return
    from napo_actualidad_admin import ESTADOS, TIPOS_CAMBIO
    eid = str(evento["id"])
    with st.container(key=f"cocina_nota_{eid}", border=True):
        st.markdown("**🛠️ La Cocina · editar esta noticia**")
        c1, c2 = st.columns(2)
        with c1, st.popover("✏️ Corregir el texto", width="stretch"):
            st.caption("Para erratas o mejorar la redacción. Se cambia directo, sin registro público. "
                       "Si un DATO estaba mal o cambió, usá «Actualización o corrección».")
            st.text_input("Titular", value=str(evento.get("title") or ""), max_chars=300, key=f"cn_tit_{eid}")
            st.text_area("Resumen", value=str(evento.get("summary") or ""), height=170, key=f"cn_res_{eid}")
            st.text_area("¿Por qué importa? (interpretación)", value=str(evento.get("why") or ""), height=90,
                         key=f"cn_pq_{eid}", help="Sin «alcista/bajista», sin recomendar.")
            st.button("💾 Guardar el texto", key=f"cn_ok_{eid}", type="primary", width="stretch",
                      on_click=_cb_corregir_texto, args=(eid,))
            st.caption("El reporte en audio de la noticia no cambia solo: si el cambio es grande, "
                       "en Revisar y publicar usá «Corregir los reportes».")
        with c2, st.popover("📝 Actualización o corrección", width="stretch"):
            st.caption("Queda en el historial de la noticia. «Corrección» además la marca como «Corregida» en público.")
            tipos = ["contexto", "correccion", "confirmacion", "respuesta_oficial", "desmentida", "cierre", "otro"]
            st.selectbox("Tipo", tipos, format_func=lambda x: TIPOS_CAMBIO[x].split(" (")[0], key=f"cn_tipo_{eid}")
            estados = list(ESTADOS)
            actual = evento.get("status") if evento.get("status") in estados else "reportada"
            st.selectbox("Estado de la noticia después del cambio", estados, index=estados.index(actual),
                         format_func=lambda x: ESTADOS[x], key=f"cn_est_{eid}")
            st.text_input("Título de la actualización", key=f"cn_ut_{eid}", placeholder="Ej.: El BCRA confirmó la medida")
            st.text_area("Qué cambió", height=90, key=f"cn_ud_{eid}")
            st.text_area("Nuevo resumen (opcional: si lo dejás vacío queda el actual)", height=90, key=f"cn_ur_{eid}")
            st.text_input("Fuente: medio u organismo", key=f"cn_fn_{eid}")
            st.text_input("Fuente: título original", key=f"cn_ft_{eid}")
            st.text_input("Fuente: link", key=f"cn_fu_{eid}")
            st.button("Publicar la actualización", key=f"cn_up_{eid}", type="primary", width="stretch",
                      on_click=_cb_actualizacion, args=(eid,))
        with st.popover("▶️ Short de YouTube", width="stretch"):
            st.text_input("Link del Short o video de YouTube", value=evento.get("video") or "", key=f"cn_yt_{eid}",
                          placeholder="https://www.youtube.com/shorts/…")
            st.caption("Se ve adentro de la página de la noticia. Dejalo vacío y guardá para sacarlo.")
            st.button("💾 Guardar el video", key=f"cn_ytok_{eid}", type="primary", width="stretch",
                      on_click=_cb_video, args=(eid,))
        with st.popover("🐦 Posteos de X", width="stretch"):
            st.text_area("Links de posteos de X (uno por renglón, hasta 3)", value="\n".join(evento.get("posts") or []),
                         height=90, key=f"cn_x_{eid}", placeholder="https://x.com/BCRAoficial/status/…")
            st.button("💾 Guardar los posteos", key=f"cn_xok_{eid}", type="primary", width="stretch",
                      on_click=_cb_posteos, args=(eid,))
        _botones_importancia(evento)


def posteo_x_html(url: str, oscuro: bool = False) -> str:
    """El posteo de X incrustado (widget oficial de X, dentro de su propio marco). Si X no carga, queda el link."""
    seguro = html.escape(url.replace("://x.com/", "://twitter.com/"), quote=True)
    tema = "dark" if oscuro else "light"
    return ('<!doctype html><html lang="es-AR">'  # 18/12: el marco declara el idioma
            f'<blockquote class="twitter-tweet" data-lang="es" data-dnt="true" data-theme="{tema}">'
            f'<a href="{seguro}">Ver el posteo en X</a></blockquote>'
            '<script async src="https://platform.twitter.com/widgets.js" charset="utf-8"></script>'
            '<style>body{margin:0;font-family:Inter,sans-serif}a{color:#4058F2}</style>')


def video_noticia_html(url: str, titular: str = "") -> str:
    """El Short (vertical) o video de YouTube de la noticia, para verlo ahí mismo, con link escrito a YouTube."""
    from napo_actualidad_datos import video_valido
    limpio = video_valido(url)
    if not limpio:
        return ""
    vid = limpio.rsplit("/", 1)[-1].split("=")[-1]
    clase = "napo-video vertical" if "/shorts/" in limpio else "napo-video"
    titulo = html.escape(f"Video: {titular}" if titular else "Video de la noticia", quote=True)
    return (f'<div class="napo-pag-t">En video</div><div class="{clase}">'
            f'<iframe src="https://www.youtube-nocookie.com/embed/{vid}?rel=0&playsinline=1" title="{titulo}" loading="lazy" '
            'allow="autoplay; encrypted-media; picture-in-picture; fullscreen" allowfullscreen></iframe></div>'
            f'<a class="napo-x-link" href="{html.escape(limpio, quote=True)}" target="_blank" rel="noopener">'
            'Ver el video en YouTube ↗<span class="napo-sr"> (se abre en otra pestaña)</span></a>')


def _posteos_x(urls: list[str]):
    """Posteos de X que el operador sumó a la noticia (hasta 3), con link escrito para quien no ve el marco."""
    if not urls:
        return
    from napo_marco import marco_html
    try:
        from napo_tema import tema
        oscuro = tema() == "oscuro"
    except Exception:
        oscuro = False
    st.markdown('<div class="napo-pag-t">En X</div>', unsafe_allow_html=True)
    for url in urls[:3]:
        marco_html(posteo_x_html(url, oscuro), 560, desplazar=True, titulo="Posteo de X")
        st.markdown(f'<a class="napo-x-link" href="{html.escape(url, quote=True)}" target="_blank" rel="noopener">'
                    'Abrir el posteo en X ↗<span class="napo-sr"> (se abre en otra pestaña)</span></a>', unsafe_allow_html=True)


def _noticia_compartida(eventos: list[dict]) -> bool:
    """La página propia de una noticia (link ?n=<id>, o tocar un titular): la noticia entera, sola.
    Devuelve True si se mostró (entonces no va el resto de Actualidad)."""
    buscada = st.session_state.get("_noticia_destacada")
    if not buscada:
        return False
    evento = next((e for e in eventos if str(e.get("id")) == str(buscada)), None)
    st.button("← Todas las noticias", key="cerrar_compartida", on_click=_cerrar_destacada)
    if not evento:
        st.caption("Esa noticia ya no está disponible (puede que se haya retirado).")
        return True
    st.session_state["_titulo_sub"] = evento.get("title") or ""  # pestaña del navegador: el titular
    with st.container(key="pagina_noticia"):
        with _caja_play(evento, "comp"):
            st.markdown(_nota_html(evento, "pagina"), unsafe_allow_html=True)
            _audio_noticia(evento, "comp", compartir=True)
        if evento.get("video"):  # 28/12: el Short de la noticia, integrado arriba de «¿Por qué importa?»
            st.markdown(video_noticia_html(evento["video"], evento.get("title") or ""), unsafe_allow_html=True)
        if evento.get("why"):
            st.markdown('<div class="napo-porque"><small>¿Por qué importa? · interpretación</small>'
                        f'<p>{html.escape(str(evento["why"]))}</p></div>', unsafe_allow_html=True)
        tickers = [str(t).upper() for t in evento.get("related_tickers", []) if str(t).upper() in ACTIVOS]
        if tickers:
            chips = "".join(f'<a class="napo-chip-activo" href="{href_activo(t)}" target="_self">{avatar_html(t, 22)}<b>{html.escape(t)}</b>'
                            f'<span>{html.escape(ACTIVOS[t]["nombre"])}</span></a>' for t in tickers[:8])
            st.markdown(f'<div class="napo-pag-t">Empresas mencionadas</div><div class="napo-chips-activos">{chips}</div>',
                        unsafe_allow_html=True)
        _posteos_x(evento.get("posts") or [])
        fuentes = evento.get("sources", [])
        if fuentes:
            st.markdown('<div class="napo-pag-t">Fuentes</div>', unsafe_allow_html=True)
            _render_fuentes(evento)
        _explicado_simple(evento)
        _render_detalle(evento)
    _editor_cocina_noticia(evento)
    titulo_seguir, relacionadas = para_seguir_leyendo(evento, eventos)
    if relacionadas:
        st.markdown(f'<div class="napo-pag-t">{titulo_seguir}</div>', unsafe_allow_html=True)
        for e in relacionadas:
            st.markdown(_nota_html(e, "compacta"), unsafe_allow_html=True)
    return True


def para_seguir_leyendo(evento: dict, eventos: list[dict], cuantas: int = 2) -> tuple[str, list[dict]]:
    """Abajo de la página de una noticia: primero las del mismo activo o sector; si no alcanzan, se completa con las
    últimas publicadas (18/12: sin relacionadas, la página terminaba sin nada para seguir)."""
    otras = [e for e in ordenar_eventos(eventos) if e is not evento and e.get("id") != evento.get("id")]
    mismas = [e for e in otras if set(e.get("related_tickers", [])) & set(evento.get("related_tickers", [])) or
              set(e.get("sectors", [])) & set(evento.get("sectors", []))][:cuantas]
    lista = mismas + [e for e in otras if e not in mismas][:cuantas - len(mismas)]
    return ("Seguí leyendo" if mismas else "Lo último en Lepo"), lista


ORDINALES = ("Primera", "Segunda", "Tercera", "Cuarta", "Quinta", "Sexta", "Séptima", "Octava", "Novena", "Décima")


def noticias_para_noticiero(eventos: list[dict], maximo: int = 5, ahora: datetime | None = None) -> tuple[list[dict], bool]:
    """Las noticias del día vigente (hoy; el fin de semana, las del último día hábil), las más recientes primero.

    Devuelve (lista, son_de_hoy)."""
    reales = [e for e in eventos if not e.get("is_demo") and e.get("title")]
    ordenadas = sorted(reales, key=momento, reverse=True)
    dia, _, es_hoy = dia_vigente(reales, ahora)
    del_dia = [e for e in ordenadas if dia_de_la_noticia(e) == dia]
    return del_dia[:maximo], es_hoy


def _oraciones_hasta(texto: str, limite: int) -> str:
    """Oraciones completas hasta `limite` caracteres (para la voz: nunca corta una frase por la mitad)."""
    oraciones = re.split(r"(?<=[.!?])\s+", " ".join(str(texto or "").split()))
    salida = ""
    for o in oraciones:
        if salida and len(salida) + len(o) + 1 > limite:
            break
        salida = f"{salida} {o}".strip()
    return salida


def texto_noticiero(noticias: list[dict], de_hoy: bool) -> str:
    """Guion del noticiero: cada noticia con su titular, su resumen (recortado) y su fuente, como está escrita."""
    from napo_voz import preparar_para_voz
    if not noticias:
        return ""
    if de_hoy:
        intro = "Hola. Estas son las noticias de hoy en Lepo."
    else:
        d = dia_de_la_noticia(noticias[0])
        cuando = f"del {DIAS_SEMANA[d.weekday()]}" if d else "del último día hábil"
        es = motivo_cierre().lower()
        intro = f"Hola. Es {es} y los mercados están cerrados. Estas son las noticias {cuando} en Lepo."
    partes = [intro]
    for i, e in enumerate(noticias):
        resumen = _oraciones_hasta(e.get("summary", ""), 420)
        fuentes = [str(f.get("name", "")).strip() for f in e.get("sources", []) if f.get("name")]
        # 18/12: si el resumen ya dice «según CNBC», no repetir «Fuente: CNBC» al final
        ya_dicha = bool(fuentes) and _norm(fuentes[0]) in _norm(f"{e.get('title', '')} {resumen}")
        partes.append(f"{ORDINALES[i] if i < len(ORDINALES) else 'Otra'} noticia. {str(e['title']).strip().rstrip('.')}. "
                      f"{resumen}" + (f" Fuente: {fuentes[0]}." if fuentes and not ya_dicha else ""))
    partes.append("Cada noticia tiene su fuente y su estado de verificación en la sección Actualidad. "
                  "Esto es información, no una recomendación de inversión. Esto fue Lepo.")
    return preparar_para_voz(" ".join(partes))


def _cb_noticiero(clave: str):
    st.session_state[clave] = True
    try:
        from napo_eventos import registrar
        registrar("audio", "noticiero del día")
    except Exception:
        pass


def _noticiero(eventos: list[dict]):
    """Arriba de Actualidad: todas las noticias del día en un solo audio (pensado para escuchar sin mirar)."""
    noticias, de_hoy = noticias_para_noticiero(eventos)
    if not noticias:
        with st.container(key="noticiero"):
            st.markdown('<div class="napo-noticiero"><div class="napo-noticiero-t">🎧 Las noticias de hoy, en audio</div>'
                        '<p class="napo-noticiero-vacio">Todavía no hay noticias de hoy. Apenas publiquemos la primera, '
                        'la vas a poder escuchar acá.</p></div>', unsafe_allow_html=True)
        return
    texto = texto_noticiero(noticias, de_hoy)
    from napo_resumen import precargar_audio
    precargar_audio(texto)
    minutos = max(1, round(len(texto.split()) / 150))
    if de_hoy:
        titulo = "🎧 Las noticias de hoy, en audio"
    else:
        d = dia_de_la_noticia(noticias[0])
        titulo = f"🎧 Las noticias del {DIAS_SEMANA[d.weekday()]}, en audio" if d else "🎧 Las últimas noticias, en audio"
    lista = "".join(f"<li>{html.escape(str(e['title']))}</li>" for e in noticias)
    with st.container(key="noticiero"):
        st.markdown(f'<div class="napo-noticiero"><div class="napo-noticiero-t">{titulo}</div></div>', unsafe_allow_html=True)
        clave = "_noticiero_pedido"
        if st.session_state.get(clave):
            from napo_componentes import reproductor_audio
            from napo_resumen import audio_resumen
            with st.spinner("Preparando la voz…"):
                audio = audio_resumen(texto)
            if audio:
                reproductor_audio(audio, "LEPO", titulo.replace("🎧 ", ""), subtitulo=f"{len(noticias)} noticias en audio", autoplay=True)
            else:
                st.caption("No pudimos generar la voz ahora. Las noticias están escritas abajo; probá el audio en unos minutos.")
        else:
            cuantas = "la noticia" if len(noticias) == 1 else f"las {len(noticias)} noticias"
            st.button(f"Escuchar {cuantas} · {minutos} min aprox.", key="noticiero_btn", on_click=_cb_noticiero,
                      args=(clave,), type="primary", width="stretch")
        # abajo, los titulares escritos (para leer)
        st.markdown(f'<div class="napo-noticiero"><ol class="napo-sem-lista">{lista}</ol></div>', unsafe_allow_html=True)


def noticias_de_la_semana(eventos: list[dict], maximo: int = 5, ahora: datetime | None = None) -> list[dict]:
    """Sábado y domingo: las noticias más importantes de los últimos 7 días (importancia y después fecha). Vacío en la semana."""
    ahora = ahora or datetime.now(TZ_ARG)
    if ahora.weekday() < 5:
        return []
    hoy = ahora.date()
    reales = [e for e in eventos if not e.get("is_demo") and e.get("title")]
    semana = [e for e in reales if dia_de_la_noticia(e) and 0 <= (hoy - dia_de_la_noticia(e)).days < 7]
    return ordenar_por_importancia(sorted(semana, key=momento, reverse=True))[:maximo]


def texto_semana(noticias: list[dict]) -> str:
    """Guion del resumen semanal: titular, resumen corto y fuente de cada noticia."""
    from napo_voz import preparar_para_voz
    if not noticias:
        return ""
    partes = ["Hola. Es fin de semana y los mercados están cerrados. "
              f"Estas son las {len(noticias)} noticias más importantes de la semana en Lepo."]
    for i, e in enumerate(noticias):
        d = dia_de_la_noticia(e)
        cuando = f"El {DIAS_SEMANA[d.weekday()]}: " if d else ""
        resumen = _oraciones_hasta(e.get("summary", ""), 300)
        fuentes = [str(f.get("name", "")).strip() for f in e.get("sources", []) if f.get("name")]
        ya_dicha = bool(fuentes) and _norm(fuentes[0]) in _norm(f"{e.get('title', '')} {resumen}")  # 18/12: no repetir
        partes.append(f"{ORDINALES[i] if i < len(ORDINALES) else 'Otra'} noticia. {cuando}{str(e['title']).strip().rstrip('.')}. "
                      f"{resumen}" + (f" Fuente: {fuentes[0]}." if fuentes and not ya_dicha else ""))
    partes.append("El lunes seguimos con las noticias del día. Esto es información, no una recomendación de inversión. Esto fue Lepo.")
    return preparar_para_voz(" ".join(partes))


def resumen_semanal(eventos: list[dict] | None = None, lugar: str = "act", compacto: bool = False):
    """«🗓️ La semana en Lepo»: solo sábado y domingo, con las noticias más importantes de la semana y su audio.
    Devuelve True si se mostró."""
    if eventos is None:
        datos = cargar_actualidad_publicada()
        eventos = datos.get("events", []) if datos.get("status") == "ok" else []
    noticias = noticias_de_la_semana(eventos)
    if not noticias:
        return False
    texto = texto_semana(noticias)
    from napo_resumen import precargar_audio
    precargar_audio(texto)
    minutos = max(1, round(len(texto.split()) / 150))
    titulo = f"🗓️ La semana en {len(noticias)} noticias"

    def item(e):
        d = dia_de_la_noticia(e)
        dia = f'<span class="napo-sem-dia">{html.escape(DIAS_SEMANA[d.weekday()][:3].capitalize())} {d.day}/{d.month}</span>' if d else ""
        return f"<li>{dia}{html.escape(str(e.get('home_title') or e['title']))}</li>"
    with st.container(key=f"semana_{lugar}"):
        st.markdown(f'<div class="napo-noticiero semana"><div class="napo-noticiero-t">{titulo}</div>'
                    '<p class="napo-sem-sub">Es fin de semana: te dejamos lo más importante de los últimos días, para escuchar o leer.</p>'
                    '</div>', unsafe_allow_html=True)
        clave = f"_semana_pedido_{lugar}"
        if st.session_state.get(clave):
            from napo_componentes import reproductor_audio
            from napo_resumen import audio_resumen
            with st.spinner("Preparando la voz…"):
                audio = audio_resumen(texto)
            if audio:
                reproductor_audio(audio, "LEPO", "La semana en Lepo", subtitulo=f"{len(noticias)} noticias en audio", autoplay=True)
            else:
                st.caption("No pudimos generar la voz ahora. Las noticias están escritas arriba; probá el audio en unos minutos.")
        else:
            st.button(f"Escuchar la semana · {minutos} min aprox.", key=f"semana_escuchar_{lugar}", on_click=_cb_noticiero,
                      args=(clave,), type="primary", width="stretch")
        # abajo, las mismas noticias escritas (para leer)
        st.markdown(f'<div class="napo-noticiero semana"><ol class="napo-sem-lista">{"".join(item(e) for e in noticias)}</ol></div>',
                    unsafe_allow_html=True)
        if lugar == "ini":  # la semana, lista para mandar a un grupo de WhatsApp
            from napo_imagen import botones_compartir_resumen

            def fecha(e):
                d = dia_de_la_noticia(e)
                return f"{DIAS_SEMANA[d.weekday()].capitalize()} {d.day}/{d.month}" if d else ""
            frases = [(fecha(e), str(e.get("home_title") or e["title"])) for e in noticias]
            from datetime import datetime as _dt
            botones_compartir_resumen("La semana en Lepo", frases, "semana", _dt.now(TZ_ARG))
    return True


def tab_actualidad(tickers_seguidos: list[str] | None = None):
    """Actualidad publicada desde Supabase, con aspecto de portal de noticias."""
    st.markdown('<div class="napo-pagina-titulo"><div class="napo-pt" role="heading" aria-level="1">Noticias</div>'
                '<p>Acontecimientos verificados, con fuentes identificadas e historial de cambios.</p></div>',
                unsafe_allow_html=True)

    tickers = [str(t).upper() for t in (tickers_seguidos or [])]
    resultado = cargar_actualidad_publicada()
    if resultado.get("status") == "ok":
        eventos = resultado.get("events", [])
        if _noticia_compartida(eventos):  # la página de una noticia: se muestra sola
            return
        if eventos:
            # sábado y domingo: arriba solo el audio de la semana (las noticias están abajo, una sola vez) y sin el noticiero del día
            if noticias_de_la_semana(eventos):
                resumen_semanal(eventos, "act", compacto=True)
            else:
                _noticiero(eventos)
            _render_feed(eventos, tickers, "publicado", es_demo=False)
        else:
            estado_vacio("Todavía no hay noticias publicadas", "Cuando se publique la primera, la vas a ver acá con su fuente y su estado de verificación.", "🗞️")
    else:
        estado_vacio("No pudimos cargar la actualidad", "Probá recargar la página en unos minutos.", "🗞️")

    st.markdown(canal_retorno_html(), unsafe_allow_html=True)

    if secreto("MOSTRAR_EXTRAS", "0") == "1":  # prototipo con ejemplos ficticios: solo para uso interno
        _mostrar_demo()

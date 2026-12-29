"""Piezas de interfaz reutilizables: tarjetas, cartel sin datos, marquesina, encabezado y pie."""

import html

import streamlit as st

from napo_config import (
    BG_CARD, BG_CARD_ALT, BORDER_SUBTLE, DOLARES_PANEL, INDICES_MARQUESINA, KLEIN_BLUE_LIGHT, TEXT_PRIMARY, TEXT_SECONDARY,
    YOSHI_GREEN, YOSHI_ORANGE, YOSHI_RED,
)
from napo_contenido import GLOSARIO_INDICADORES, TEXTO_BANNER, TEXTO_PIE
from napo_datos import resumen_serie, serie_activo
from napo_logos import logo_url
from napo_secretos import secreto
from napo_formatos import fmt_numero, fmt_pct, fmt_pesos, fmt_var, parse_iso
from napo_shorts import extraer_video_id, url_miniatura, url_short


def _kpi_html(label: str, value: str, delta: str = None, positive: bool = True, sub: str = None) -> str:
    extra = ""
    if delta:
        color = YOSHI_GREEN if positive else YOSHI_RED
        arrow = "▲" if positive else "▼"
        extra += f'<div class="napo-card-delta" style="color:{color};">{arrow} {html.escape(delta)}</div>'
    if sub:
        extra += f'<div class="napo-card-sub">{html.escape(sub)}</div>'
    return (
        f'<div class="napo-card"><div class="napo-card-label">{html.escape(label)}</div>'
        f'<div class="napo-card-value">{html.escape(value)}</div>{extra}</div>'
    )


def kpi_card(label: str, value: str, delta: str = None, positive: bool = True, sub: str = None):
    st.markdown(_kpi_html(label, value, delta, positive, sub), unsafe_allow_html=True)


def kpi_grid(items: list):
    """Fila de tarjetas que se acomoda sola: varias por fila en escritorio, 2 por fila en celular.
    items: lista de dicts con las claves label, value y opcionalmente delta, positive, sub."""
    celdas = "".join(_kpi_html(**item) for item in items)
    st.markdown(f'<div class="napo-kpi-grid">{celdas}</div>', unsafe_allow_html=True)


def estado_vacio(titulo: str, detalle: str, icono: str = "📡"):
    """Cartel prolijo para cuando una fuente de datos no responde."""
    st.markdown(
        f'<div class="napo-empty"><div class="napo-empty-icon">{icono}</div>'
        f'<div class="napo-empty-title">{html.escape(titulo)}</div>'
        f'<div class="napo-empty-text">{html.escape(detalle)}</div></div>',
        unsafe_allow_html=True,
    )


def _ir_a(seccion: str, extra: dict | None = None):
    """Callback: cambia la sección del menú (y otros valores) antes de redibujar la página."""
    st.session_state["seccion"] = seccion
    for clave, valor in (extra or {}).items():
        st.session_state[clave] = valor


def boton_ir(texto: str, seccion: str, key: str, extra: dict | None = None, ancho: bool = False):
    """Botón que lleva a otra sección (por ejemplo, de un estado vacío a donde sí hay contenido)."""
    st.button(texto, key=key, on_click=_ir_a, args=(seccion, extra), width="stretch" if ancho else "content")


def section_title(text: str, icon: str = ""):
    st.markdown(
        f'<div class="napo-section-title"><span class="bar"></span>{text}</div>',
        unsafe_allow_html=True,
    )


def _lista_html(texto: str) -> str:
    items = [linea.strip() for linea in (texto or "").splitlines() if linea.strip()]
    if not items:
        return ""
    return "<ul>" + "".join(f"<li>{html.escape(item)}</li>" for item in items) + "</ul>"


def _fuente_corta(texto: str) -> tuple[str, str]:
    """«Medio — Título — fecha — https://...» → («Medio», «https://...»). El link se usa para «Ver publicación»."""
    import re

    texto = str(texto or "").strip()
    m = re.search(r"https?://[^\s<>\]\[()]+", texto)
    url = m.group(0).rstrip(".,;") if m else ""
    nombre = re.split(r"\s+[—–-]\s+|https?://", texto)[0].strip(" —–-·") or "Fuente"
    return nombre[:140], url


def sparkline_svg(valores: list[float], ancho: int = 300, alto: int = 56) -> str:
    """Minigráfico del precio (SVG en línea): línea y sombreado suave, sin ejes."""
    vals = [float(v) for v in valores if v == v]
    if len(vals) < 2:
        return ""
    lo, hi = min(vals), max(vals)
    rango = (hi - lo) or 1.0
    pasos = len(vals) - 1
    puntos = [(round(k * ancho / pasos, 1), round(alto - 4 - (v - lo) / rango * (alto - 8), 1)) for k, v in enumerate(vals)]
    linea = " ".join(f"{x},{y}" for x, y in puntos)
    area = f"0,{alto} " + linea + f" {ancho},{alto}"
    return (
        f'<svg class="napo-spark" viewBox="0 0 {ancho} {alto}" preserveAspectRatio="none" aria-hidden="true">'
        f'<polygon points="{area}" fill="rgba(51,140,237,0.16)"/>'
        f'<polyline points="{linea}" fill="none" stroke="#338CED" stroke-width="2" vector-effect="non-scaling-stroke"/>'
        f'<circle cx="{puntos[-1][0]}" cy="{puntos[-1][1]}" r="3.5" fill="#338CED"/></svg>'
    )


def reporte_html(rep: dict, parte: str = "cabeza", precio: dict | None = None) -> str:
    """Tarjeta de un reporte (todo el texto va escapado). Se arma por partes, con el audio en el medio:

    - "cabeza": empresa, fecha, título, bajada (primer dato del contexto) y minigráfico del último mes.
      `precio` = {"serie": [...], "ultimo": float, "var": float} (opcional).
    - "analisis": contexto, efecto y por qué importa, en un desplegable (cada persona elige si lo abre).
    - "fuente": la fuente en una línea, con link a la publicación original.
    """
    ticker = str(rep.get("ticker", ""))
    contexto = [x.strip() for x in str(rep.get("contexto") or "").splitlines() if x.strip()]
    if parte == "cabeza":
        fecha = parse_iso(rep.get("creado"))
        from napo_config import ACTIVOS

        from napo_reporte_noticia import nombre_tema

        nombre = nombre_tema(ticker) or ACTIVOS.get(ticker, {}).get("nombre", "")
        bajada = f'<div class="napo-rep-bajada">{html.escape(contexto[0])}</div>' if contexto else ""
        mercado = ""
        if precio and precio.get("serie"):
            var = precio.get("var")
            pastilla = ""
            if var is not None:
                pastilla = f'<span class="{"napo-up" if var >= 0 else "napo-down"}">{"▲" if var >= 0 else "▼"} {fmt_pct(var)}</span>'
            mercado = (
                f'<div class="napo-rep-mercado"><div class="napo-rep-precio"><small>Último precio</small>'
                f'<b>{fmt_pesos(precio["ultimo"])}</b>{pastilla}</div>'
                f'<div class="napo-rep-spark">{sparkline_svg(precio["serie"])}<small>último mes</small></div></div>'
            )
        abre, cierra = _abrir(ticker, "napo-rep-link")
        etiqueta = f'<span class="napo-tag">{html.escape(ticker)}</span>' if nombre and nombre != ticker else ""
        return (
            '<div class="napo-rep2">'
            f'<div class="napo-rep-head">{abre}<span class="napo-rep-id">{avatar_html(ticker, 34)}'
            f'<span><b class="napo-rep-emp">{html.escape(nombre or ticker)}</b>{etiqueta}</span></span>{cierra}'
            f'<span class="napo-rep-fecha">{fecha.strftime("%d/%m · %H:%M") if fecha else ""}</span></div>'
            f'<div class="napo-rep-titular">{html.escape(str(rep.get("titular", "")))}</div>{bajada}{mercado}</div>'
        )
    if parte == "analisis":
        bloques = []
        if len(contexto) > 1:
            bloques.append(f'<div class="napo-rep-label">Más contexto <i>hechos</i></div>{_lista_html(chr(10).join(contexto[1:]))}')
        if rep.get("efecto"):
            bloques.append(f'<div class="napo-rep-label">Efecto en la empresa <i class="interp">interpretación</i></div>{_lista_html(rep["efecto"])}')
        if str(rep.get("justificacion") or "").strip():
            bloques.append(f'<div class="napo-rep-label">Por qué importa <i class="interp">interpretación</i></div>'
                           f'<p class="napo-rep-just">{html.escape(str(rep["justificacion"]))}</p>')
        if not bloques:
            return ""
        return ('<details class="napo-rep-mas"><summary>Leer el análisis <span>efecto y por qué importa</span></summary>'
                f'<div class="napo-rep-mas-c">{"".join(bloques)}</div></details>')
    if parte == "fuente":
        if not rep.get("fuente"):
            return ""
        nombre, url = _fuente_corta(rep["fuente"])
        enlace = (f' · <a href="{html.escape(url, quote=True)}" target="_blank" rel="noopener noreferrer">Ver publicación ↗<span class="napo-sr"> (se abre en otra pestaña)</span></a>'
                  if url else "")
        return f'<div class="napo-rep-fuente2">Fuente: {html.escape(nombre)}{enlace}</div>'
    return ""


def _tarjeta_short(s: dict) -> str:
    video_id = extraer_video_id(str(s.get("video_id", "")))
    if not video_id:
        return ""
    fecha = parse_iso(s.get("creado"))
    detalle = html.escape(str(s.get("canal", "")))
    if fecha:
        detalle += f" · {fecha.strftime('%d/%m')}"
    nota = f'<div class="napo-short-nota">{html.escape(str(s["nota"]))}</div>' if s.get("nota") else ""
    titulo = html.escape(str(s.get("titulo", "")))
    # 29/12 (pedido de Emiliano): el Short se mira adentro de Lepo, en su tarjeta vertical, sin ir a YouTube
    return (
        f'<div class="napo-short"><div class="napo-short-thumb">'
        f'<iframe src="https://www.youtube-nocookie.com/embed/{video_id}?rel=0&playsinline=1&modestbranding=1" '
        f'title="Video: {titulo}" loading="lazy" allow="autoplay; encrypted-media; picture-in-picture; fullscreen" '
        f'allowfullscreen></iframe></div>'
        f'<div class="napo-short-titulo">{titulo}</div>'
        f'<div class="napo-short-canal">{detalle}</div>{nota}</div>'
    )


def shorts_html(shorts, clase: str = "napo-shorts-grid") -> str:
    """Tarjetas verticales (grilla o carrusel) con el Short adentro: se reproduce sin salir de Lepo."""
    return f'<div class="{clase}">' + "".join(_tarjeta_short(s) for s in shorts) + "</div>"


# Canal de retorno: cada botón aparece solo si su link está cargado en los Secrets.
# Lepo no guarda emails ni teléfonos: el alta la maneja WhatsApp, Telegram o la plataforma de newsletter.
CANALES_RETORNO = [
    ("CANAL_WHATSAPP", "WhatsApp", "💬"),
    ("CANAL_TELEGRAM", "Telegram", "✈️"),
    ("NEWSLETTER_URL", "Newsletter por email", "✉️"),
    ("CANAL_INSTAGRAM", "Instagram", "📸"),
]


def canales_retorno() -> list[tuple[str, str, str]]:
    """(nombre, ícono, url) de los canales configurados."""
    salida = []
    for clave, nombre, icono in CANALES_RETORNO:
        url = secreto(clave)
        if url.lower().startswith("https://"):
            salida.append((nombre, icono, url))
    return salida


def canal_retorno_html(variante: str = "normal") -> str:
    """Tarjeta «Recibí Lepo donde ya estás». Vacía si no hay canales configurados."""
    canales = canales_retorno()
    if not canales:
        return ""
    botones = "".join(
        f'<a class="napo-canal-btn" href="{html.escape(url, quote=True)}" target="_blank" rel="noopener noreferrer">'
        f'<span>{icono}</span>{html.escape(nombre)}<span class="napo-sr"> (se abre en otra pestaña)</span></a>'
        for nombre, icono, url in canales
    )
    return (
        f'<div class="napo-canal {html.escape(variante)}"><div class="napo-canal-txt">'
        '<div class="napo-canal-t">Recibí el resumen del mercado donde ya estás</div>'
        '<p>Las noticias verificadas y el audio del día, sin tener que entrar a buscarlos. Sin spam y te das de baja cuando quieras.</p>'
        f'</div><div class="napo-canal-btns">{botones}</div></div>'
    )


# «Bancá a Lepo» (dic-2026): link de Mercado Pago, Cafecito u otra plataforma de aportes, en el Secret APOYO_URL.
# Lepo no cobra ni guarda datos de pago: el aporte se hace en la plataforma. Sin el Secret, la tarjeta no aparece.
APOYO_URL_POR_DEFECTO = "https://link.mercadopago.com.ar/lepofinanzas"  # link público de Mercado Pago de Lepo


def apoyo_url() -> str:
    url = secreto("APOYO_URL", APOYO_URL_POR_DEFECTO)
    return url if url.lower().startswith("https://") else ""


def apoyo_html(variante: str = "normal", url: str | None = None) -> str:
    """Tarjeta para colaborar con Lepo. Vacía si no hay link cargado."""
    url = apoyo_url() if url is None else url
    if not url.lower().startswith("https://"):
        return ""
    return (
        f'<div class="napo-apoyo {html.escape(variante)}"><div class="napo-apoyo-txt">'
        '<div class="napo-apoyo-t">💙 Bancá a Lepo</div>'
        '<p>Lepo es gratis y sin publicidad. Si te sirve, podés colaborar con lo que quieras: ayuda a pagar los servidores, '
        'la voz y el tiempo para seguir sumando noticias verificadas.</p></div>'
        f'<a class="napo-apoyo-btn" href="{html.escape(url, quote=True)}" target="_blank" rel="noopener noreferrer">'
        'Colaborar con Lepo ↗<span class="napo-sr"> (se abre en otra pestaña)</span></a></div>'
    )


APP_URL_POR_DEFECTO = "https://lepofinanzas.com.ar"  # dominio propio: Cloudflare redirige a lepofinanzas.streamlit.app


def url_app() -> str:
    """Dirección pública de Lepo (Secret APP_URL si hay dominio propio)."""
    url = secreto("APP_URL", APP_URL_POR_DEFECTO).rstrip("/")
    return url if url.startswith("https://") else APP_URL_POR_DEFECTO


# Íconos de las redes (SVG en línea, sin pedir nada a internet)
ICONO_WHATSAPP = ('<svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true"><path fill="#25D366" d="M12 2a10 10 0 0 0-8.6 '
                  '15.1L2 22l5-1.3A10 10 0 1 0 12 2z"/><path fill="#fff" d="M17.3 14.4c-.3-.1-1.7-.8-1.9-.9-.3-.1-.5-.1-.7.1'
                  '-.2.3-.7.9-.9 1.1-.2.2-.3.2-.6.1-.3-.1-1.2-.4-2.3-1.4-.8-.7-1.4-1.6-1.6-1.9-.2-.3 0-.4.1-.6l.4-.5c.1-.2.2-.3.3-.5'
                  '.1-.2 0-.4 0-.5l-.9-2.1c-.2-.5-.5-.5-.7-.5h-.6c-.2 0-.5.1-.7.3-.3.3-1 1-1 2.4s1 2.8 1.2 3c.1.2 2 3.1 4.9 4.3'
                  '.7.3 1.2.5 1.6.6.7.2 1.3.2 1.8.1.6-.1 1.7-.7 1.9-1.4.2-.7.2-1.2.2-1.4-.1-.1-.3-.2-.6-.3z"/></svg>')
ICONO_LINKEDIN = ('<svg viewBox="0 0 24 24" width="15" height="15" aria-hidden="true"><rect width="24" height="24" rx="4" fill="#0A66C2"/>'
                  '<path fill="#fff" d="M7 9.5h2.7V18H7zM8.3 5.5a1.6 1.6 0 1 1 0 3.2 1.6 1.6 0 0 1 0-3.2zM11.2 9.5h2.6v1.2c.4-.7 1.3-1.4'
                  ' 2.6-1.4 2.8 0 3.3 1.8 3.3 4.2V18H17v-4c0-1 0-2.2-1.4-2.2s-1.6 1-1.6 2.1V18h-2.8z"/></svg>')
ICONO_X = ('<svg viewBox="0 0 24 24" width="14" height="14" aria-hidden="true"><path fill="currentColor" d="M17.8 3h3.1l-6.8 7.7'
           'L22 21h-6.2l-4.9-6.4L5.3 21H2.2l7.3-8.3L2 3h6.4l4.4 5.8zm-1.1 16.2h1.7L7.4 4.7H5.6z"/></svg>')


def compartir_html(texto: str, parametro: str) -> str:
    """Botones para compartir por WhatsApp, LinkedIn y X. `parametro` es, por ejemplo, «n=<id>» o «r=<id>».

    Cada red lleva su utm_source: en La Cocina › Uso se ve de cuál llegó la gente.
    """
    from urllib.parse import quote

    def enlace(red: str) -> str:
        return f"{url_app()}/?{parametro}&utm_source={red}"

    texto = " ".join(str(texto or "").split())[:200]
    redes = [
        ("WhatsApp", ICONO_WHATSAPP, f"https://wa.me/?text={quote(texto + ' — en Lepo: ' + enlace('whatsapp'))}"),
        ("LinkedIn", ICONO_LINKEDIN, f"https://www.linkedin.com/sharing/share-offsite/?url={quote(enlace('linkedin'), safe='')}"),
        ("X", ICONO_X, f"https://twitter.com/intent/tweet?text={quote(texto)}&url={quote(enlace('x'), safe='')}"),
    ]
    botones = "".join(
        f'<a class="napo-share-btn" href="{html.escape(url, quote=True)}" target="_blank" rel="noopener noreferrer" '
        f'aria-label="Compartir por {nombre} (se abre en otra pestaña)"><span>{icono}</span>{nombre}</a>'
        for nombre, icono, url in redes
    )
    return f'<div class="napo-share"><span class="napo-share-t">Compartir</span>{botones}</div>'


def texto_para_compartir(titulo: str, frases: list, enlace: str) -> str:
    """El resumen como mensaje de WhatsApp: título, una línea por dato y el link (sin emojis raros ni HTML)."""
    lineas = [f"*{titulo.strip()}*"] + [f"• {str(t).strip()}" for _, t in frases if str(t).strip()]
    return "\n".join(lineas)[:1400] + f"\n\nEscuchalo en Lepo: {enlace}"


def compartir_resumen_html(titulo: str, frases: list, consulta: str = "s=inicio") -> str:
    """Botón «Mandalo por WhatsApp» con el resumen entero escrito (es lo que más circula en grupos).
    `consulta`: a dónde lleva el link (por defecto Inicio; el resumen del día lleva a su página fija, `dia=AAAA-MM-DD`)."""
    from urllib.parse import quote
    enlace = f"{url_app()}/?{consulta}&utm_source=whatsapp&utm_campaign=resumen"
    texto = texto_para_compartir(titulo, frases, enlace)
    return (f'<a class="napo-wa-resumen" href="https://wa.me/?text={html.escape(quote(texto), quote=True)}" target="_blank" '
            f'rel="noopener noreferrer" aria-label="Mandar el resumen por WhatsApp (se abre en otra pestaña)"><span>{ICONO_WHATSAPP}</span>'
            'Mandalo por WhatsApp</a>')


def carrusel_shorts_html(shorts) -> str:
    """Los Shorts en una fila que se desliza con el dedo."""
    return shorts_html(shorts, "napo-shorts-row")


def boton_link_html(texto: str, url: str) -> str:
    """Botón con link (solo http/https)."""
    if not str(url).lower().startswith(("http://", "https://")):
        return ""
    return (
        f'<a class="napo-btn" href="{html.escape(url, quote=True)}" target="_blank" '
        f'rel="noopener noreferrer">{html.escape(texto)}<span class="napo-sr"> (se abre en otra pestaña)</span></a>'
    )


ALTO_REPRODUCTOR = 150  # px del marco del reproductor (entra en celulares desde 320 px de ancho)


def _html_reproductor(audio_b64: str, ticker: str, titular: str, impacto: str = "", subtitulo: str = "Reporte en audio",
                      autoplay: bool = False) -> str:
    """Reproductor compacto: portada, título, barra de progreso y controles. Todo texto va escapado.

    `impacto` se ignora: Lepo no califica activos (queda el parámetro para no romper llamadas viejas).
    """
    import napo_tema

    c = napo_tema.colores()
    url = logo_url(ticker)
    if url:
        portada = f"background:#FFFFFF url('{html.escape(url, quote=True)}') center/62% no-repeat"
        texto_portada = ""
    else:
        portada, texto_portada = "", html.escape(ticker)[:5]
    return f"""<!doctype html><html lang="es-AR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<style>
*{{box-sizing:border-box;margin:0;padding:0;-webkit-tap-highlight-color:transparent}}
html,body{{background:transparent;font-family:Inter,system-ui,-apple-system,Segoe UI,Roboto,sans-serif;color:{c["texto"]};overflow:hidden}}
.pl{{background:{c["jugador"]};border:1px solid {c["borde"]};border-radius:16px;padding:12px 14px;height:{ALTO_REPRODUCTOR - 4}px;display:flex;flex-direction:column;justify-content:space-between}}
.top{{display:flex;align-items:center;gap:11px;min-width:0}}
.cover{{width:44px;height:44px;border-radius:10px;flex:none;display:flex;align-items:center;justify-content:center;
background:linear-gradient(135deg,#1D4ED8,#0B1F66);font-weight:800;font-size:12px;letter-spacing:.4px}}
.info{{min-width:0;flex:1}}
.t{{font-weight:700;font-size:14px;line-height:1.3;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}}
.s{{font-size:11.5px;color:{c["texto2"]};margin-top:2px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
.mid{{display:flex;align-items:center;gap:10px}}
.play{{width:44px;height:44px;border-radius:50%;background:#4058F2;color:#FFFFFF;font-size:17px;flex:none;border:0;cursor:pointer;
display:flex;align-items:center;justify-content:center;box-shadow:0 4px 14px rgba(64,88,242,.38)}}
.play:focus-visible,.mini button:focus-visible,.bar:focus-visible{{outline:2px solid #F6B99A;outline-offset:2px}}
.play:active{{transform:scale(.95)}}
.prog{{flex:1;min-width:0}}
.bar{{height:6px;background:{c["borde"]};border-radius:99px;position:relative;cursor:pointer;touch-action:none}}
.fill{{position:absolute;left:0;top:0;bottom:0;width:0;background:linear-gradient(90deg,#4058F2,#7C8CFF);border-radius:99px}}
.dot{{position:absolute;top:50%;width:13px;height:13px;margin:-6.5px 0 0 -6.5px;background:{c["texto"]};border-radius:50%;left:0}}
.times{{display:flex;justify-content:space-between;font-size:11px;color:{c["texto2"]};margin-top:5px;font-variant-numeric:tabular-nums}}
.mini{{display:flex;gap:4px;flex:none}}
.mini button{{background:none;border:1px solid {c["borde"]};color:{c["texto2"]};border-radius:9px;height:30px;min-width:38px;padding:0 6px;
font:700 11.5px Inter,system-ui,sans-serif;cursor:pointer}}
.mini button:active{{background:rgba(64,88,242,.18)}}
.eq{{display:inline-flex;gap:2px;align-items:flex-end;height:12px;margin-left:6px;vertical-align:-1px}}
.eq i{{width:2.5px;height:4px;background:#4058F2;border-radius:2px}}
.on .eq i{{animation:eq .9s ease-in-out infinite}}.on .eq i:nth-child(2){{animation-delay:-.3s}}.on .eq i:nth-child(3){{animation-delay:-.6s}}
@keyframes eq{{0%,100%{{height:3px}}50%{{height:12px}}}}
@media (prefers-reduced-motion:reduce){{.on .eq i{{animation:none}}}}
@media (max-width:300px){{.mini .bk,.mini .fw{{display:none}}}}
</style></head><body>
<div class="pl" id="pl">
 <div class="top">
  <div class="cover" style="{portada}">{texto_portada}</div>
  <div class="info"><div class="t">{html.escape(titular)}</div><div class="s">Lepo · {html.escape(subtitulo)} · voz argentina<span class="eq" aria-hidden="true"><i></i><i></i><i></i></span></div></div>
 </div>
 <div class="mid">
  <button class="play" id="pp" aria-label="Reproducir el audio">&#9654;</button>
  <div class="prog"><div class="bar" id="bar" role="slider" tabindex="0" aria-label="Avance del audio" aria-valuemin="0" aria-valuemax="100" aria-valuenow="0"><div class="fill" id="fill"></div><div class="dot" id="dot"></div></div>
   <div class="times"><span id="cur">0:00</span><span id="dur">--:--</span></div></div>
  <div class="mini"><button class="bk" id="bk" aria-label="Retroceder 15 segundos">-15</button><button class="fw" id="fw" aria-label="Adelantar 15 segundos">+15</button><button id="sp" aria-label="Velocidad normal. Tocá para cambiarla">1x</button></div>
 </div>
</div>
<audio id="a" preload="metadata" src="data:audio/mpeg;base64,{audio_b64}"></audio>
<script>
const a=document.getElementById('a'),pp=document.getElementById('pp'),fill=document.getElementById('fill'),dot=document.getElementById('dot'),
cur=document.getElementById('cur'),dur=document.getElementById('dur'),bar=document.getElementById('bar'),sp=document.getElementById('sp');
const fmt=s=>{{if(!isFinite(s))return'--:--';s=Math.max(0,Math.floor(s));return Math.floor(s/60)+':'+String(s%60).padStart(2,'0')}};
const vel=[1,1.25,1.5,0.75];let vi=0;try{{const g=parseFloat(localStorage.getItem('lepo_vel'));if(vel.includes(g)){{vi=vel.indexOf(g);a.playbackRate=g;a.defaultPlaybackRate=g;sp.textContent=g+'x';try{{velTxt(g)}}catch(e){{}}}}}}catch(e){{}}
function upd(){{const d=a.duration,c=a.currentTime;cur.textContent=fmt(c);dur.textContent=fmt(d);
const p=isFinite(d)&&d>0?c/d*100:0;fill.style.width=p+'%';dot.style.left=p+'%';bar.setAttribute('aria-valuenow',Math.round(p));bar.setAttribute('aria-valuetext',fmt(c)+' de '+fmt(d))}}
a.addEventListener('timeupdate',upd);a.addEventListener('loadedmetadata',upd);a.addEventListener('durationchange',upd);
const pl=document.getElementById('pl');
a.addEventListener('play',()=>{{pp.innerHTML='&#10074;&#10074;';pp.setAttribute('aria-label','Pausar el audio');pl.classList.add('on');a.playbackRate=vel[vi]}});
a.addEventListener('pause',()=>{{pp.innerHTML='&#9654;';pp.setAttribute('aria-label','Reproducir el audio');pl.classList.remove('on')}});
a.addEventListener('ended',()=>{{pp.innerHTML='&#9654;';pp.setAttribute('aria-label','Volver a escuchar el audio');pl.classList.remove('on')}});
function velTxt(v){{sp.setAttribute('aria-label',(v===1?'Velocidad normal':'Velocidad '+String(v).replace('.',',')+' veces')+'. Tocá para cambiarla')}}
pp.onclick=()=>{{a.paused?a.play().catch(()=>{{}}):a.pause()}};
const salto=n=>{{if(isFinite(a.duration))a.currentTime=Math.min(a.duration,Math.max(0,a.currentTime+n))}};
document.getElementById('bk').onclick=()=>salto(-15);document.getElementById('fw').onclick=()=>salto(15);
sp.onclick=()=>{{vi=(vi+1)%vel.length;a.playbackRate=vel[vi];sp.textContent=vel[vi]+'x';velTxt(vel[vi]);try{{localStorage.setItem('lepo_vel',vel[vi])}}catch(e){{}}}};
document.addEventListener('keydown',e=>{{if(e.target.tagName==='BUTTON'&&(e.key===' '||e.key==='Enter'))return;
if(e.key===' '||e.key==='k'){{e.preventDefault();pp.click()}}else if(e.key==='ArrowRight'){{e.preventDefault();salto(5)}}else if(e.key==='ArrowLeft'){{e.preventDefault();salto(-5)}}}});
function seek(e){{const r=bar.getBoundingClientRect();const x=(e.touches?e.touches[0].clientX:e.clientX)-r.left;
if(isFinite(a.duration))a.currentTime=Math.min(1,Math.max(0,x/r.width))*a.duration}}
bar.addEventListener('click',seek);bar.addEventListener('touchstart',seek,{{passive:true}});
try{{window.frameElement.title='Reproductor de audio: {html.escape(titular, quote=True)}'}}catch(e){{}}
{"a.play().catch(()=>{});" if autoplay else ""}
</script></body></html>"""


ALTO_REPRODUCTOR_MINI = 58  # 24/12: el de encima de la imagen de cada noticia (solo controles)

_CSS_MINI = """<style>
.pl.mini-pl{height:54px;padding:6px 10px 6px 6px;border-radius:999px;flex-direction:row;align-items:center;gap:8px;
background:rgba(11,16,48,.62);border:1px solid rgba(255,255,255,.18);backdrop-filter:blur(12px);-webkit-backdrop-filter:blur(12px);color:#fff}
.mini-pl .top{display:none}.mini-pl .mid{flex:1;gap:8px}.mini-pl .play{width:42px;height:42px}
.mini-pl .bar{background:rgba(255,255,255,.28)}.mini-pl .dot{background:#fff}.mini-pl .times{color:rgba(255,255,255,.8);margin-top:3px;font-size:10.5px}
.mini-pl .mini button{border-color:rgba(255,255,255,.3);color:#fff;height:28px;min-width:34px}
@media (max-width:360px){.mini-pl .mini .bk,.mini-pl .mini .fw{display:none}}
@media (max-width:460px){.pl.mini-pl{height:42px;padding:4px 8px 4px 4px}.mini-pl .play{width:34px;height:34px;font-size:13px}
.mini-pl .times{display:none}.mini-pl .mini button{height:26px}}
</style>"""


def reproductor_audio(audio: bytes, ticker: str, titular: str, impacto: str = "", subtitulo: str = "Reporte en audio",
                      autoplay: bool = False, mini: bool = False):
    """Reproductor compacto dentro de un marco de alto fijo. autoplay=True cuando aparece porque la persona tocó ▶."""
    import base64

    contenido = base64.b64encode(audio).decode("ascii")
    from napo_marco import marco_html
    pagina = _html_reproductor(contenido, ticker, titular, impacto, subtitulo, autoplay)
    if mini:  # solo play, barra, ±15 y velocidad, en una pastilla esmerilada (va encima de la imagen de la noticia)
        pagina = pagina.replace("</head>", _CSS_MINI + "</head>", 1).replace('<div class="pl" id="pl">',
                                                                             '<div class="pl mini-pl" id="pl">', 1)
    marco_html(pagina, ALTO_REPRODUCTOR_MINI if mini else ALTO_REPRODUCTOR, titulo="Reproductor de audio")


def simbolo_tradingview(yahoo: str) -> str:
    """Símbolo de TradingView a partir del de Yahoo: los .BA van a la bolsa de Buenos Aires (BCBA)."""
    import re

    base = str(yahoo or "").upper().strip()
    local = base.endswith(".BA")
    base = re.sub(r"[^A-Z0-9]", "", base[:-3] if local else base)
    return f"BCBA:{base}" if local else base


def tradingview_html(simbolo: str, altura: int = 640) -> str:
    """Gráfico avanzado gratuito de TradingView, en un marco de tamaño fijo (se mantiene su atribución)."""
    import re
    from urllib.parse import quote

    import napo_tema

    c = napo_tema.colores()
    seguro = re.sub(r"[^A-Z0-9:._-]", "", str(simbolo).upper())
    params = (
        f"frameElementId=napo_tv&symbol={quote(seguro, safe='')}&interval=D&hidesidetoolbar=0&symboledit=0"
        f"&saveimage=1&toolbarbg={c['barra_tv']}&studies=%5B%5D&theme={c['tradingview']}&style=1&timezone=America%2FArgentina%2FBuenos_Aires"
        "&withdateranges=1&hideideas=1&locale=es&utm_source=lepofinanzas.streamlit.app&utm_medium=widget"
    )
    enlace = f"https://www.tradingview.com/symbols/{seguro.replace(':', '-')}/"
    return (
        '<!doctype html><html lang="es-AR">'  # 18/12: el marco declara el idioma (lectores de pantalla en castellano)
        f"<style>html,body{{margin:0;padding:0;background:#{c['barra_tv']}}}</style>"
        f"<script>try{{window.frameElement.title='Gráfico interactivo de {seguro} (TradingView)'}}catch(e){{}}</script>"
        f'<iframe id="napo_tv" title="Gráfico de {seguro}" src="https://s.tradingview.com/widgetembed/?{params}" '
        f'style="width:100%;height:{altura - 30}px;border:0;border-radius:12px;display:block" allowfullscreen></iframe>'
        '<div style="font:12px sans-serif;text-align:right;padding-top:6px">'
        f'<a href="{enlace}" rel="noopener nofollow" target="_blank" style="color:#60A5FA" aria-label="Ver en TradingView (se abre en otra pestaña)">Ver en TradingView</a></div>'
    )


def grafico_tradingview(yahoo: str, altura: int = 640):
    from napo_marco import marco_html
    marco_html(tradingview_html(simbolo_tradingview(yahoo), altura), altura, titulo="Gráfico de TradingView")


def cassette(titulo: str, lado: str, tiempo: str, sello: str):
    """Reproductor retro: etiqueta, dos rollos animados y una línea de datos."""
    st.markdown(
        f"""
        <div class="napo-cassette">
            <div class="napo-cassette-label">{titulo}</div>
            <div class="napo-reels">
                <div class="napo-reel"></div>
                <div class="napo-reel"></div>
            </div>
            <div class="napo-cassette-meta">
                <span>{lado}</span><span>{tiempo}</span><span>{sello}</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _item_marquesina(nombre, valor, chg, sube):
    cambio = ""
    if chg is not None:
        clase = "napo-up" if sube else "napo-down"
        flecha = "▲" if sube else "▼"
        cambio = f' <span class="{clase}">{flecha} {chg}</span>'
    return f'<span class="napo-ticker-item"><b>{nombre}</b>{valor}{cambio}</span>'


def marquesina(dolares, riesgo_pais, precios):
    """Cinta superior con dólares, riesgo país, índices y commodities (solo datos reales)."""
    marquee_items = []  # (nombre, valor, variación en texto o None, sube True/False/None)
    for etiqueta, casa in DOLARES_PANEL:
        cot = (dolares or {}).get(casa)
        if cot and cot.get("venta") is not None:
            marquee_items.append((etiqueta, fmt_pesos(cot["venta"]), None, None))
    if riesgo_pais:
        marquee_items.append(("Riesgo País", f"{int(round(riesgo_pais['valor']))} pb", None, None))
    for nombre, simbolo, prefijo, decimales in INDICES_MARQUESINA:
        r = resumen_serie(serie_activo(precios, simbolo))
        if r:
            marquee_items.append(
                (nombre, f"{prefijo}{fmt_numero(r['ultimo'], decimales)}", fmt_pct(r["var"]), r["var"] >= 0)
            )
    if not marquee_items:
        marquee_items = [("Lepo", "El mercado, para escuchar", None, None)]

    ticker_html = "".join(_item_marquesina(*item) for item in (marquee_items * 4))
    # Para lectores de pantalla: cada dato una sola vez (la cinta visual se repite 4 veces y queda oculta para ellos)
    texto_lector = "; ".join(f"{n} {v}" + (f", {'sube' if sube else 'baja'} {var}" if var else "") for n, v, var, sube in marquee_items)
    st.markdown(
        f'<div class="napo-sr">Cotizaciones: {html.escape(texto_lector)}.</div>'
        f'<div class="napo-ticker-wrap" aria-hidden="true"><div class="napo-ticker-inner">{ticker_html}</div></div>',
        unsafe_allow_html=True,
    )


# Logo de Lepo: un peón, por las partidas de ajedrez con el abuelo Pole (estrategia, avanzar siempre).
LOGO_SVG = (
    '<svg class="napo-logo" width="42" height="42" viewBox="0 0 64 64" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Lepo"><defs><linearGradient id="lepo-g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#3B82F6"/><stop offset="1" stop-color="#1D4ED8"/></linearGradient></defs><rect width="64" height="64" rx="16" fill="url(#lepo-g)"/><g class="napo-peon-g" fill="#FFFFFF"><circle cx="32" cy="17" r="7.5"/><path d="M23.5 27.5 h17 a2.2 2.2 0 0 1 0 4.4 h-3.2 l3.4 12.6 h-17.4 l3.4 -12.6 h-3.2 a2.2 2.2 0 0 1 0 -4.4 Z"/><rect x="17" y="45.5" width="30" height="6.5" rx="3.2"/></g></svg>'
)


_DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
_MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
          "noviembre", "diciembre"]


def fecha_larga_arg(ahora=None) -> str:
    """'Jueves 3 de diciembre de 2026' en hora argentina."""
    from datetime import datetime, timedelta, timezone

    ahora = ahora or datetime.now(timezone(timedelta(hours=-3)))
    return f"{_DIAS[ahora.weekday()].capitalize()} {ahora.day} de {_MESES[ahora.month - 1]} de {ahora.year}"


def hora_arg(ahora=None) -> str:
    """'14:32 hs · hora Argentina'."""
    from datetime import datetime, timedelta, timezone

    ahora = ahora or datetime.now(timezone(timedelta(hours=-3)))
    return f"{ahora:%H:%M} hs · hora Argentina"


def encabezado():
    """Cabecera tipo diario: logo y nombre a la izquierda; fecha y lema a la derecha."""
    st.markdown(
        f'<div class="napo-header"><a class="napo-brand napo-brand-link" href="{html.escape("?s=inicio&ref=lepo" + _extra_lista(), quote=True)}" '
        f'target="_self" aria-label="Lepo: volver al inicio" title="Volver al inicio">{LOGO_SVG}'
        '<div class="napo-brand-text"><span class="napo-brand-mark">Lepo</span>'
        '<span class="napo-brand-sub">El mercado, para escuchar</span></div></a>'
        f'<div class="napo-header-der"><span class="napo-fecha">{fecha_larga_arg()}</span><span class="napo-hora">{hora_arg()}</span>'
        '<span class="napo-pill">Menos ruido, más decisión</span></div></div>',
        unsafe_allow_html=True,
    )


def banner_demo():
    st.markdown(f'<div class="napo-demo-banner">{TEXTO_BANNER}</div>', unsafe_allow_html=True)


_ICONOS_REDES = {
    "Instagram": '<rect x="3" y="3" width="18" height="18" rx="5" fill="none" stroke="currentColor" stroke-width="2"/>'
                 '<circle cx="12" cy="12" r="4" fill="none" stroke="currentColor" stroke-width="2"/><circle cx="17.3" cy="6.7" r="1.3" fill="currentColor"/>',
    "TikTok": '<path fill="currentColor" d="M14.5 3h3c.3 2.2 1.6 3.6 3.5 3.8v3.1c-1.3 0-2.5-.4-3.5-1v6.2a5.9 5.9 0 1 1-5.9-5.9h.6v3.2a2.7 2.7 0 1 0 2.3 2.7z"/>',
    "YouTube": '<rect x="2" y="5" width="20" height="14" rx="4" fill="currentColor"/><path d="M10 9l5 3-5 3z" fill="var(--bg, #0B1030)"/>',
    "X": '<path fill="currentColor" d="M17.8 3h3.1l-6.8 7.7L22 21h-6.2l-4.9-6.3L5.3 21H2.2l7.3-8.3L2 3h6.4l4.4 5.8zm-1.1 16.2h1.7L7.4 4.7H5.6z"/>',
    "LinkedIn": '<rect x="2" y="2" width="20" height="20" rx="4" fill="currentColor"/><path fill="var(--bg, #0B1030)" d="M6.5 9.5h2.6V18H6.5zm1.3-4a1.5 1.5 0 1 1 0 3 1.5 1.5 0 0 1 0-3zm3.1 4h2.5v1.2c.4-.7 1.3-1.4 2.6-1.4 2.7 0 3.2 1.8 3.2 4.1V18h-2.6v-4c0-1 0-2.2-1.3-2.2s-1.6 1-1.6 2.1V18h-2.6z"/>',
}


def redes_html(variante: str = "pie") -> str:
    """Íconos con link a las redes de Lepo (@lepofinanzas)."""
    from napo_config import REDES, USUARIO_REDES
    botones = "".join(
        f'<a class="napo-red" href="{html.escape(url, quote=True)}" target="_blank" rel="noopener noreferrer" '
        f'aria-label="Lepo en {html.escape(nombre)} (se abre en otra pestaña)" title="{html.escape(nombre)}">'
        f'<svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true">{_ICONOS_REDES.get(nombre, "")}</svg></a>'
        for nombre, url in REDES)
    return (f'<div class="napo-redes {html.escape(variante)}"><span class="napo-redes-t">Seguinos en @{USUARIO_REDES}</span>'
            f'<div class="napo-redes-iconos">{botones}</div></div>')


def pie_de_pagina():
    # Los links recargan la página: llevan la lista de «Mis activos» para no perderla.
    from urllib.parse import quote

    from napo_seguimiento import escribir_listas

    mis = ",".join(st.session_state.get("activos_seguidos", []))
    listas = escribir_listas(st.session_state.get("listas", {}))
    extra = (f"&amp;mis={html.escape(mis, quote=True)}" if mis else "") + (f"&amp;listas={quote(listas)}" if listas else "")
    st.markdown(
        f"""
        <div class="napo-footer">
            <div class="napo-footer-links"><a href="?s=metodologia{extra}" target="_self">Cómo trabajamos</a>
            · <a href="?s=nosotros{extra}" target="_self">Quiénes somos</a> · <a href="?s=legal{extra}" target="_self">Aviso legal</a> · <a href="?s=privacidad{extra}" target="_self">Privacidad</a> · <a href="?s=prensa{extra}" target="_self">Prensa</a> · <a href="?s=app{extra}" target="_self">📲 Instalá Lepo</a></div>
            {redes_html()}
            Lepo — El mercado, para escuchar. Por Leli y Pole.<br>
            {TEXTO_PIE}
        </div>
        """,
        unsafe_allow_html=True,
    )


# ================================================================ piezas del estilo "app financiera"

_PALETA_AVATAR = ["#2563EB", "#7C3AED", "#0891B2", "#DB2777", "#059669", "#D97706", "#4F46E5", "#DC2626"]


def avatar_html(ticker: str, tam: int = 40) -> str:
    """Logo de la empresa en un círculo blanco; sin logo cargado, círculo de color con las iniciales.

    El logo va como imagen de fondo (si el servicio no responde no aparece un ícono roto). Si pasara,
    se apagan todos los logos con LOGOS = "0" en los Secrets.
    """
    url = logo_url(ticker)
    if url:
        return (f'<div class="napo-av" role="img" aria-label="{html.escape(ticker)}" '
                f'style="background:#FFFFFF url(&quot;{html.escape(url)}&quot;) center/62% no-repeat;'
                f'width:{tam}px;height:{tam}px;border:1px solid rgba(255,255,255,0.14)"></div>')
    color = _PALETA_AVATAR[sum(map(ord, ticker)) % len(_PALETA_AVATAR)]
    return (f'<div class="napo-av" style="background:{color};width:{tam}px;height:{tam}px;font-size:{round(tam * 0.3)}px">'
            f'{html.escape(ticker[:3])}</div>')


def pill_html(var) -> str:
    """Variación en pastilla: verde ▲ si sube, rojo ▼ si baja."""
    clase = "napo-badge-up" if var >= 0 else "napo-badge-down"
    return f'<span class="{clase}">{"▲" if var >= 0 else "▼"} {fmt_pct(var)}</span>'


def _hay(valor) -> bool:
    return valor is not None and valor == valor  # descarta None y NaN


def _extra_lista() -> str:
    """«&mis=…&listas=…» para que un link que recarga la página no pierda la lista de Mis activos."""
    from urllib.parse import quote

    try:
        import streamlit as st

        from napo_seguimiento import escribir_listas
        mis = ",".join(st.session_state.get("activos_seguidos", []))
        listas = escribir_listas(st.session_state.get("listas", {}))
    except Exception:
        return ""
    extra = (f"&mis={quote(mis, safe=',')}" if mis else "") + (f"&listas={quote(listas)}" if listas else "")
    return extra


def href_activo(ticker: str) -> str:
    """Link a la ficha del activo en el Explorador (vacío si no es un activo de Lepo). Ya escapado para HTML."""
    from urllib.parse import quote

    from napo_config import ACTIVOS
    t = str(ticker or "").upper()
    if t not in ACTIVOS:
        return ""
    return html.escape(f"?s=explorador&a={quote(t)}&ref=lepo{_extra_lista()}", quote=True)


def _abrir(ticker: str, clase: str, extra_attrs: str = "") -> tuple[str, str]:
    """(<a … o <div …, cierre) para envolver una pieza con el link a la ficha, si corresponde."""
    href = href_activo(ticker)
    if href:
        nombre = html.escape(str(ticker), quote=True)
        return (f'<a class="{clase} napo-link-activo" href="{href}" target="_self" '
                f'aria-label="Ver la ficha de {nombre}"{extra_attrs}>', "</a>")
    return f'<div class="{clase}"{extra_attrs}>', "</div>"


def logo_link_html(ticker: str, tam: int = 24) -> str:
    """Logo chico que lleva a la ficha del activo (en las tarjetas de noticias)."""
    href = href_activo(ticker)
    logo = avatar_html(ticker, tam)
    if not href:
        return logo
    return (f'<a class="napo-logo-link" href="{href}" target="_self" '
            f'title="Ver {html.escape(str(ticker), quote=True)}">{logo}</a>')


def fila_activo_html(ticker: str, nombre: str, detalle: str, derecha: str, var=None) -> str:
    pastilla = pill_html(var) if _hay(var) else ""
    abre, cierra = _abrir(ticker, "napo-fila", f' data-t="{html.escape(ticker)}"')
    return (
        f'{abre}{avatar_html(ticker)}'
        f'<div class="napo-fila-t"><b>{html.escape(nombre)}</b><span>{html.escape(detalle)}</span></div>'
        f'<div class="napo-fila-d"><b>{html.escape(derecha)}</b>{pastilla}</div>{cierra}'
    )


def lista_activos_html(filas: list) -> str:
    """Lista de activos en una tarjeta. filas: dicts con ticker, nombre, detalle, derecha y var (opcional)."""
    return '<div class="napo-lista">' + "".join(fila_activo_html(**f) for f in filas) + "</div>"


def movers_html(items: list) -> str:
    """Fila que se desliza con los activos que más se mueven. items: (ticker, nombre, variación)."""
    tarjetas = ""
    for t, n, v in items:
        abre, cierra = _abrir(t, "napo-mv", f' data-t="{html.escape(t)}"')
        tarjetas += f'{abre}{avatar_html(t, 34)}<b>{html.escape(t)}</b><span>{html.escape(n)}</span>{pill_html(v) if _hay(v) else ""}{cierra}'

    return f'<div class="napo-movers">{tarjetas}</div>'


def indices_html(precios) -> str:
    """«Índices del día»: tarjetas con el valor, la variación y el minigráfico del último mes (solo datos reales)."""
    from napo_config import INDICES_EXTRA, INDICES_MARQUESINA
    tarjetas = ""
    for nombre, simbolo, prefijo, decimales in INDICES_MARQUESINA + INDICES_EXTRA:
        df = serie_activo(precios, simbolo)
        r = resumen_serie(df)
        if not r:
            continue
        serie = df["Close"].tail(22).tolist()
        clase = "sube" if r["var"] >= 0 else "baja"
        from urllib.parse import quote
        # 24/12 (pedido de Emiliano): cada índice abre su página propia, con el historial
        tarjetas += (f'<a class="napo-ix {clase}" href="?s=indice&i={quote(simbolo)}&ref=lepo" target="_self" '
                     f'aria-label="{html.escape(nombre, quote=True)}: ver su página">'
                     f'<small>{html.escape(nombre)}</small>'
                     f'<b>{html.escape(prefijo)}{fmt_numero(r["ultimo"], decimales)}</b>{pill_html(r["var"])}'
                     f'<div class="napo-ix-spark">{sparkline_svg(serie, 200, 40)}</div></a>')
    return (f'<div class="napo-ixs" role="region" aria-label="Índices del día" tabindex="0">{tarjetas}</div>'
            if tarjetas else "")


def grilla_logos_html(items: list) -> str:
    """Grilla de logos redondos con ticker y variación (como los «destacados» de una app). items: (ticker, var)."""
    celdas = ""
    for t, v in items:
        abre, cierra = _abrir(t, "napo-gl-item")
        var = (f'<span class="{"napo-up" if v >= 0 else "napo-down"}">{fmt_var(v)}</span>' if _hay(v) else "")
        celdas += f'{abre}<span class="napo-gl-logo">{avatar_html(t, 48)}</span><b>{html.escape(t)}</b>{var}{cierra}'
    return f'<div class="napo-gl">{celdas}</div>'


def resultados_html(items: list) -> str:
    """Tarjetas de «Próximos resultados»: logo, empresa y fecha estimada. items: dicts de napo_calendario.agenda."""
    from napo_config import ACTIVOS
    meses = ("ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic")
    tarjetas = ""
    for i in items:
        t = i["ticker"]
        abre, cierra = _abrir(t, "napo-res-card")
        nombre = ACTIVOS.get(t, {}).get("nombre", t)
        tarjetas += (f'{abre}<div class="napo-res-card-top">{avatar_html(t, 40)}<div><b>{html.escape(t)}</b>'
                     f'<small>{html.escape(nombre)}</small></div></div>'
                     f'<div class="napo-res-card-fecha">{i["fecha"].day:02d} {meses[i["fecha"].month - 1]}</div>'
                     f'<span>Presenta resultados · fecha estimada</span>{cierra}')
    return f'<div class="napo-res-cards" role="region" aria-label="Próximos resultados" tabindex="0">{tarjetas}</div>'


def aprende_html(items: list) -> str:
    """Carrusel «Aprendé en un minuto»: tarjetas cortas para quien recién empieza. items: (emoji, título, texto)."""
    tarjetas = "".join(
        f'<div class="napo-ap c{n % 4}"><div class="napo-ap-e" aria-hidden="true">{e}</div><b>{html.escape(t)}</b>'
        f'<p>{html.escape(x)}</p></div>' for n, (e, t, x) in enumerate(items))
    return f'<div class="napo-aps" role="region" aria-label="Aprendé en un minuto" tabindex="0">{tarjetas}</div>'


def id_youtube(url: str) -> str:
    """ID de un video de YouTube a partir de su link (watch, youtu.be, shorts o embed); vacío si no lo es."""
    import re
    m = re.search(r"(?:youtube\.com/(?:watch\?(?:.*&)?v=|shorts/|embed/|live/)|youtu\.be/)([A-Za-z0-9_-]{11})", str(url or ""))
    return m.group(1) if m else ""


def video_presentacion_html(url: str) -> str:
    """El video de presentación de Inicio (Secret VIDEO_URL). Los Shorts van verticales y centrados (con st.video
    quedaban chiquitos, con barras negras, y el link /shorts/ a veces no cargaba); los demás, horizontales."""
    vid = id_youtube(url)
    if not vid:
        return ""
    vertical = "/shorts/" in str(url)
    clase = "napo-video vertical" if vertical else "napo-video"
    return (f'<div class="{clase}"><iframe src="https://www.youtube-nocookie.com/embed/{vid}?rel=0&playsinline=1" '
            'title="Video: cómo funciona Lepo" loading="lazy" allow="autoplay; encrypted-media; picture-in-picture; fullscreen" '
            'allowfullscreen></iframe></div>')


def leer_videos(texto: str) -> list[tuple[str, str, str]]:
    """«Título | link | canal» por renglón → [(título, id, canal)]. Renglones sin link válido se ignoran."""
    salida = []
    for linea in str(texto or "").splitlines():
        partes = [p.strip() for p in linea.split("|")]
        if len(partes) >= 2 and id_youtube(partes[1]):
            salida.append((partes[0] or "Video", id_youtube(partes[1]), partes[2] if len(partes) > 2 else ""))
    return salida[:12]


def videos_html(videos: list[tuple[str, str, str]]) -> str:
    """Carrusel de videos que se reproducen adentro de Lepo (28/12, pedido de Emiliano: «es rechoto si apretás y se va a
    YouTube»): el reproductor de YouTube (sin cookies) en cada tarjeta, cargado recién cuando se acerca a la pantalla."""
    tarjetas = "".join(
        f'<div class="napo-vid"><div class="napo-vid-img"><iframe src="https://www.youtube-nocookie.com/embed/{vid}?rel=0&playsinline=1&modestbranding=1" '
        f'title="Video: {html.escape(t, quote=True)}" loading="lazy" allow="autoplay; encrypted-media; picture-in-picture; fullscreen" '
        f'allowfullscreen></iframe></div><b>{html.escape(t)}</b>'
        + (f'<small>{html.escape(c)}</small>' if c else "") + '</div>'
        for t, vid, c in videos)
    return f'<div class="napo-vids" role="region" aria-label="Videos para aprender" tabindex="0">{tarjetas}</div>'


def titulo_app(texto: str) -> str:
    return f'<div class="napo-sec">{html.escape(texto)}</div>'


def _chip_dato(etiqueta: str, valor: str, clase: str) -> str:
    return f'<div class="napo-hv-chip {clase}"><small>{html.escape(etiqueta)}</small><b>{html.escape(valor)}</b></div>'


def hero_html(dolares=None, riesgo_pais=None) -> str:
    """Portada del inicio: la propuesta a la izquierda y una escena animada a la derecha.

    La escena (tarjeta de celular con una línea que se dibuja y un reproductor con barras que se mueven) es
    ilustrativa y va oculta para lectores de pantalla. Las etiquetas flotantes muestran datos reales del día:
    si falta un dato, esa etiqueta no aparece (nunca se inventa).
    """
    chips = []
    mep = (dolares or {}).get("bolsa") or {}
    ccl = (dolares or {}).get("contadoconliqui") or {}
    if mep.get("venta") is not None:
        chips.append(_chip_dato("Dólar MEP", f"$ {fmt_numero(mep['venta'], 0)}", "c1"))
    if riesgo_pais and riesgo_pais.get("valor") is not None:
        chips.append(_chip_dato("Riesgo país", f"{int(round(riesgo_pais['valor']))} pb", "c2"))
    if ccl.get("venta") is not None:
        chips.append(_chip_dato("Dólar CCL", f"$ {fmt_numero(ccl['venta'], 0)}", "c3"))
    barras = "".join(f'<i style="animation-delay:-{d}s"></i>' for d in (0.0, 0.35, 0.7, 0.2, 0.55, 0.9, 0.15, 0.45, 0.8, 0.3))
    escena = (
        '<div class="napo-hv" aria-hidden="true">'
        '<div class="napo-hv-orbe"></div>'
        '<div class="napo-hv-tel">'
        f'<div class="napo-hv-top"><span class="napo-hv-logo">{LOGO_SVG}</span><b>Lepo</b><em>● hoy</em></div>'
        '<svg class="napo-hv-linea" viewBox="0 0 300 110" preserveAspectRatio="none">'
        '<defs><linearGradient id="napoHvG" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#4058F2" stop-opacity=".35"/>'
        '<stop offset="1" stop-color="#4058F2" stop-opacity="0"/></linearGradient></defs>'
        '<path class="area" d="M0,82 C30,78 45,60 70,64 C95,68 105,40 135,44 C165,48 175,70 200,58 C225,46 240,22 270,26 L300,18 L300,110 L0,110 Z"/>'
        '<path class="trazo" d="M0,82 C30,78 45,60 70,64 C95,68 105,40 135,44 C165,48 175,70 200,58 C225,46 240,22 270,26 L300,18"/>'
        '</svg>'
        f'<div class="napo-hv-player"><span class="napo-hv-play">▶</span><div><b>El mercado hoy</b><small>en un minuto</small></div>'
        f'<span class="napo-hv-eq">{barras}</span></div>'
        '</div>'
        + "".join(chips) +
        '</div>'
    )
    return (
        '<div class="napo-hero napo-hero2">'
        '<div class="napo-hero-txt">'
        '<div class="napo-hero-eyebrow">Mercado argentino · noticias con fuente · audio</div>'
        '<div class="napo-hero-h1" role="heading" aria-level="1">El mercado,<br><em>para escuchar.</em></div>'
        '<p class="napo-hero-p">Lo que pasa con el dólar, las acciones y tus activos, verificado y contado en audio en '
        'castellano rioplatense. Gratis y sin registrarte.</p>'
        '<div class="napo-hero-chips"><span>🔎 Fuentes a la vista</span><span>🎧 Todo se puede escuchar</span>'
        '<span>📌 Tus activos, sin registrarte</span></div>'
        '</div>'
        f'{escena}</div>'
    )


def selector_pildoras(etiqueta: str, opciones: list, key: str, default=None, format_func=None):
    """Selector en píldoras (más lindo que el radio). Si la versión de Streamlit no tiene pills, usa radio horizontal."""
    default = default if default is not None else opciones[0]
    st.markdown(f'<div class="napo-etiqueta">{html.escape(etiqueta)}</div>', unsafe_allow_html=True)
    kwargs = {"format_func": format_func} if format_func else {}
    if hasattr(st, "pills"):
        # si el valor ya está en la sesión (se eligió antes o lo puso el código), no se pasa `default`: Streamlit avisa
        # «created with a default value but also had its value set via the Session State API»
        inicial = None if key in st.session_state else default
        valor = st.pills(etiqueta, opciones, default=inicial, key=key, label_visibility="collapsed", **kwargs)
    else:
        valor = st.radio(etiqueta, opciones, horizontal=True, key=key, label_visibility="collapsed", **kwargs)
    return valor if valor is not None else default


def como_funciona_html(pasos) -> str:
    tarjetas = "".join(
        f'<div class="napo-paso"><div class="napo-paso-n">{n}</div><div class="napo-paso-ico">{ico}</div>'
        f'<div class="napo-paso-t">{html.escape(t)}</div><div class="napo-paso-d">{html.escape(d)}</div></div>'
        for n, ico, t, d in pasos
    )
    return f'<div class="napo-pasos" role="region" aria-label="Cómo funciona" tabindex="0">{tarjetas}</div>'


def aviso_legal_html(texto: str) -> str:
    return f'<div class="napo-legal"><b>Aviso legal</b><p>{html.escape(texto)}</p></div>'


def _celda_dato(titulo, valor, nota="", clase=""):
    return f'<div><small>{html.escape(titulo)}</small><b class="{clase}">{valor}</b><span>{html.escape(nota)}</span></div>'


def glosario_html(titulo: str, items) -> str:
    """Desplegable nativo (<details>): funciona en celular sin JavaScript y no ocupa lugar si no se abre."""
    filas = "".join(f"<div><b>{html.escape(t)}</b><span>{html.escape(d)}</span></div>" for t, d in items)
    return f'<details class="napo-glosario"><summary>📘 {html.escape(titulo)}</summary><div class="napo-glosario-c">{filas}</div></details>'


def estadisticas_html(e: dict, rango_largo: bool, con_hoy: bool = True) -> str:
    """Bloques de datos del explorador: hoy, rendimiento, rango, tendencia y riesgo."""
    if not e:
        return ""
    num = lambda v, d=2: fmt_numero(v, d) if v is not None else "s/d"
    pesos = lambda v: fmt_pesos(v) if v is not None else "s/d"

    def pct(v):
        if v is None:
            return '<span class="napo-nd">s/d</span>'
        return f'<span class="{"napo-up" if v >= 0 else "napo-down"}">{"▲" if v >= 0 else "▼"} {fmt_var(v)}</span>'

    vs_prom = ""
    if e.get("volumen") and e.get("volumen_prom"):
        vs_prom = f"{e['volumen'] / e['volumen_prom'] * 100:.0f}% del promedio de 30 ruedas"
    hoy = "".join([
        _celda_dato("Apertura", pesos(e.get("apertura")), "primer precio de la rueda"),
        _celda_dato("Cierre anterior", pesos(e.get("previo")), "referencia de la variación"),
        _celda_dato("Máximo del día", pesos(e.get("maximo_dia")), "precio más alto de la rueda"),
        _celda_dato("Mínimo del día", pesos(e.get("minimo_dia")), "precio más bajo de la rueda"),
        _celda_dato("Volumen", num(e.get("volumen"), 0), vs_prom or "papeles operados"),
        _celda_dato("Monto operado", ("$ " + fmt_numero(e["monto"] / 1e6, 1) + " M") if e.get("monto") else "s/d", "precio × volumen"),
    ])
    rend = [("1 semana", "ret_1s", "últimas 5 ruedas"), ("1 mes", "ret_1m", "últimas 21 ruedas"), ("3 meses", "ret_3m", "últimas 63 ruedas"),
            ("6 meses", "ret_6m", "últimas 126 ruedas"), ("En el año", "ret_ytd", "desde el último cierre del año anterior")]
    if rango_largo:
        rend.append(("1 año", "ret_1a", "últimas ~250 ruedas"))
    rendimiento = "".join(_celda_dato(t, pct(e.get(k)), nota) for t, k, nota in rend)

    def vs_media(valor, etiqueta):
        if valor is None:
            return _celda_dato(etiqueta, "s/d", "no hay suficiente historia")
        arriba = e["ultimo"] >= valor
        return _celda_dato(etiqueta, pesos(valor), "el precio está por encima" if arriba else "el precio está por debajo",
                           "napo-up" if arriba else "napo-down")

    rsi = e.get("rsi")
    rsi_txt = "s/d" if rsi is None else f"{rsi:.0f}"
    rsi_nota = "" if rsi is None else ("zona alta (&gt;70)" if rsi > 70 else "zona baja (&lt;30)" if rsi < 30 else "zona neutral")
    tendencia = "".join([
        vs_media(e.get("sma20"), "Media 20 ruedas"), vs_media(e.get("sma50"), "Media 50 ruedas"), vs_media(e.get("sma200"), "Media 200 ruedas"),
        f'<div><small>RSI (14)</small><b>{rsi_txt}</b><span>{rsi_nota or "índice de fuerza relativa"}</span></div>',
        _celda_dato("Volatilidad (30 ruedas)", (num(e.get("volatilidad"), 1) + "%") if e.get("volatilidad") is not None else "s/d", "anualizada: cuánto se mueve el precio"),
        _celda_dato("Caída máxima", fmt_var(e["caida_max"]), "peor baja desde un máximo del período", "napo-down"),
        _celda_dato("Mejor día", pct(e.get("mejor_dia")), "del período mostrado"),
        _celda_dato("Peor día", pct(e.get("peor_dia")), "del período mostrado"),
        _celda_dato("Ruedas en suba", f'{e["dias_suba"]} de {e["dias_total"]}', "en las últimas 30 ruedas"),
    ])
    etiqueta_rango = "Rango de 52 semanas" if rango_largo else "Rango del último mes"
    pos = 50.0 if e["max_per"] == e["min_per"] else max(0.0, min(100.0, (e["ultimo"] - e["min_per"]) / (e["max_per"] - e["min_per"]) * 100))
    rango = (f'<div class="napo-bloque-rango"><div class="napo-bloque-t">{etiqueta_rango}</div>'
             f'<div class="napo-barra"><i style="left:{pos:.1f}%"></i></div>'
             f'<div class="napo-barra-ext"><span>Mínimo {fmt_pesos(e["min_per"])}</span><span>Máximo {fmt_pesos(e["max_per"])}</span></div>'
             f'<div class="napo-rango-notas"><span>{pct(e["dist_max"])} vs. el máximo</span><span>{pct(e["dist_min"])} vs. el mínimo</span></div></div>')
    return (
        '<div class="napo-stats">'
        + (f'<div class="napo-bloque"><div class="napo-bloque-t">Hoy</div><div class="napo-ficha-datos">{hoy}</div></div>' if con_hoy else '')
        + f'<div class="napo-bloque"><div class="napo-bloque-t">Rendimiento</div><div class="napo-ficha-datos">{rendimiento}</div></div>'
        f'<div class="napo-bloque">{rango}</div>'
        f'<div class="napo-bloque"><div class="napo-bloque-t">Tendencia y riesgo</div><div class="napo-ficha-datos">{tendencia}</div>'
        '<div class="napo-bloque-nota">Indicadores calculados por Lepo sobre precios de cierre diarios. Son descriptivos: '
        'no anticipan lo que va a pasar ni constituyen una recomendación.</div>'
        + glosario_html("¿Qué significa cada dato? Acá te lo explicamos fácil", GLOSARIO_INDICADORES) + '</div>'
        '</div>'
    )


def saludo_html() -> str:
    return '<div class="napo-saludo"><small>Hola 👋</small><div class="napo-pt" style="font-size:22px" role="heading" aria-level="3">Tu resumen de hoy</div></div>'


def saldo_html(tot=None) -> str:
    """Tarjeta grande de saldo. Sin cartera cargada, invita a armarla."""
    if not tot or not tot.get("n_activos"):
        return ('<div class="napo-saldo"><small>Tu cartera hoy</small>'
                '<div class="napo-saldo-vacio">Armá tu cartera</div>'
                '<div class="napo-saldo-sub">Cargá tus activos y mirá cuánto valen hoy. '
                'No se guarda en nuestros servidores.</div></div>')
    cuerpo, _, centavos = fmt_pesos(tot["valor_total"]).rpartition(",")
    sub = ""
    if _hay(tot.get("var_dia_pct")):
        signo = "+" if tot["var_dia"] >= 0 else "-"
        flecha = "▲" if tot["var_dia"] >= 0 else "▼"
        sub = f'<div class="napo-saldo-sub">{flecha} {signo}{fmt_pesos(abs(tot["var_dia"]))} ({fmt_var(tot["var_dia_pct"])}) hoy</div>'
    return (f'<div class="napo-saldo"><small>Tu cartera hoy</small>'
            f'<div class="napo-saldo-n">{html.escape(cuerpo)}<span>,{html.escape(centavos)}</span></div>{sub}</div>')


def acciones_rapidas_html() -> str:
    """Documento para un iframe: cuatro botones redondos que cambian de solapa de la página.

    Es un atajo opcional: si el navegador no permite tocar las solapas desde el iframe, no pasa nada.
    """
    accesos = [("🗞️", "Actualidad", "Actualidad"), ("📡", "Explorar un activo", "Explorador"), ("🔥", "Mapa de calor", "Ranking"),
               ("📌", "Mis activos", "Mis activos"), ("🎧", "Reportes en audio", "Reportes")]
    botones = "".join(
        f'<button onclick="ir(\'{buscar}\')" aria-label="Ir a {etiqueta}"><i>{icono}</i>{etiqueta}</button>'
        for icono, etiqueta, buscar in accesos
    )
    return f"""<!doctype html><html lang="es-AR"><head><meta charset="utf-8"><style>
body{{margin:0;font-family:Inter,-apple-system,Segoe UI,Roboto,sans-serif;background:transparent}}
.f{{display:flex;gap:10px;flex-wrap:nowrap;overflow-x:auto;padding:6px 2px 10px;scrollbar-width:none}}.f::-webkit-scrollbar{{display:none}}
button{{display:inline-flex;align-items:center;gap:8px;background:{BG_CARD};border:1px solid {BORDER_SUBTLE};cursor:pointer;color:{TEXT_PRIMARY};font-size:13.5px;font-weight:700;font-family:inherit;padding:11px 18px;border-radius:999px;transition:all .15s ease;white-space:nowrap;flex:none}}
i{{font-style:normal;font-size:16px}}
button:hover{{border-color:{KLEIN_BLUE_LIGHT};background:{BG_CARD_ALT};transform:translateY(-1px)}}
</style></head><body><div class="f">{botones}</div><script>
function ir(texto){{try{{var t=window.parent.document.querySelectorAll('button[data-baseweb="tab"]');
for(var i=0;i<t.length;i++){{if(t[i].textContent.indexOf(texto)!==-1){{t[i].click();break;}}}}}}catch(e){{}}}}
</script></body></html>"""



# ================================================================ mosaico de calor, tabla y tarjetas de activos

def _color_var(var) -> str:
    from napo_graficos import color_variacion

    return color_variacion(var)


def mosaico_calor_html(df, tamano: str = "monto") -> str:
    """Mapa de calor en mosaico: una tarjeta por sector; el tamaño de cada casillero según su peso (monto operado)."""
    sectores = {}
    for _, fila in df.iterrows():
        crudo = str(fila.get("Sector", "")).strip() if "Sector" in df.columns else ""
        sector = crudo if crudo and crudo != "nan" else "Otros"
        sectores.setdefault(sector, []).append(fila)

    def monto(fila):
        try:
            return float(fila.get("Monto (M $)", 0) or 0)
        except (TypeError, ValueError):
            return 0.0

    def variacion(fila):
        try:
            return float(fila.get("Variación (%)", 0) or 0)
        except (TypeError, ValueError):
            return 0.0

    # el tamaño del casillero: por monto operado o por cuánto se movió (en valor absoluto)
    peso = monto if tamano == "monto" else (lambda f: abs(variacion(f)))
    montos = sorted(peso(f) for fs in sectores.values() for f in fs)
    def cuantil(q):
        return montos[min(len(montos) - 1, int(q * len(montos)))] if montos else 0.0
    umbral_grande, umbral_ancho = cuantil(0.88), cuantil(0.62)

    orden = sorted(sectores.items(), key=lambda kv: -sum(monto(f) for f in kv[1]))
    tarjetas = []
    for sector, filas in orden:
        filas = sorted(filas, key=lambda f: -monto(f)) if tamano == "monto" else sorted(filas, key=lambda f: -float(f["Variación (%)"]))
        casilleros = []
        for fila in filas:
            var = float(fila["Variación (%)"])
            clase = ""
            if len(montos) >= 8 and len(filas) >= 6:  # en sectores chicos, todos iguales (sin cajas estiradas)
                m = peso(fila)
                clase = " big" if m >= umbral_grande and m > 0 else " wide" if m >= umbral_ancho and m > 0 else ""
            ticker = html.escape(str(fila["Ticker"]))
            nombre = html.escape(str(fila.get("Activo", fila["Ticker"])))
            abre, cierra = _abrir(str(fila["Ticker"]), f"napo-tile{clase}",
                                  f' style="background:{_color_var(var)}" title="{ticker} · {nombre} · {fmt_var(var)}"')
            casilleros.append(
                f'{abre}<div class="napo-tile-top">{avatar_html(str(fila["Ticker"]), 30 if clase == " big" else 22)}<b>{ticker}</b></div>'
                f'<div class="napo-tile-var">{fmt_var(var)}</div>{cierra}'
            )
        prom = sum(float(f["Variación (%)"]) for f in filas) / len(filas)
        clase_prom = "napo-up" if prom >= 0 else "napo-down"
        tarjetas.append(
            f'<div class="napo-sector"><div class="napo-sector-head"><span>{html.escape(sector)}</span>'
            f'<span class="{clase_prom}">{fmt_var(prom)}</span></div><div class="napo-tiles">{"".join(casilleros)}</div></div>'
        )
    return f'<div class="napo-mosaico">{"".join(tarjetas)}</div>'


def tabla_mercado_html(df, ccl=None) -> str:
    """Tabla del mercado con logos y variación en pastilla; con scroll y encabezado fijo. Con el dólar CCL, debajo del
    precio en pesos va su equivalente en dólares."""
    ccl = float(ccl) if ccl else None
    filas = []
    for _, r in df.iterrows():
        ticker = str(r["Ticker"])
        abre, cierra = _abrir(ticker, "napo-td-link")
        filas.append(
            f'<tr><td class="activo">{abre}{avatar_html(ticker, 30)}<div><b>{html.escape(ticker)}</b>'
            f'<span>{html.escape(str(r.get("Activo", "")))}</span></div>{cierra}</td>'
            f'<td>{html.escape(fmt_pesos(r["Último"]))}'
            + (f'<span class="napo-td-usd">US$ {fmt_numero(float(r["Último"]) / ccl, 2)}</span>' if ccl else "")
            + '</td>'
            f'<td>{pill_html(float(r["Variación (%)"]))}</td>'
            f'<td class="sec">{fmt_numero(r["Volumen"], 0)}</td>'
            f'<td class="sec">$ {fmt_numero(r["Monto (M $)"], 0)} M</td></tr>'
        )
    return (
        '<div class="napo-tabla-wrap"><table class="napo-tabla"><thead><tr><th>Activo</th>'
        '<th>Último</th>'
        '<th>Variación</th><th class="sec">Volumen</th><th class="sec">Monto operado</th></tr></thead>'
        f'<tbody>{"".join(filas)}</tbody></table></div>'
    )


def _pastilla_periodo(etiqueta: str, valor) -> str:
    if not _hay(valor):
        return f'<div class="napo-per"><small>{etiqueta}</small><span class="napo-per-nd">s/d</span></div>'
    clase = "napo-up" if valor >= 0 else "napo-down"
    return f'<div class="napo-per"><small>{etiqueta}</small><span class="{clase}">{fmt_var(valor)}</span></div>'


def tarjeta_activo_html(fila: dict) -> str:
    """Tarjeta de un activo seguido: logo, nombre, precio en ARS, USD CCL estimado y variaciones."""
    ticker = str(fila["ticker"])
    if fila.get("precio_ars") is None:
        precio = '<div class="napo-act-precio nd">Sin cotización</div>'
        usd = ""
    else:
        precio = f'<div class="napo-act-precio">{html.escape(fmt_pesos(fila["precio_ars"]))}</div>'
        usd = (f'<div class="napo-act-usd">USD CCL est. {fmt_numero(fila["precio_usd_ccl"], 2)}</div>'
               if _hay(fila.get("precio_usd_ccl")) else "")
    return (
        '<div class="napo-act">'
        f'{_abrir(ticker, "napo-act-top")[0]}{avatar_html(ticker, 44)}<div class="napo-act-nombre"><b>{html.escape(str(fila["nombre"]))}</b>'
        f'<span>{html.escape(ticker)} · {html.escape(str(fila.get("tipo", "")))}</span></div>{_abrir(ticker, "napo-act-top")[1]}'
        f'{precio}{usd}'
        f'<div class="napo-act-pers">{_pastilla_periodo("Día", fila.get("var_dia"))}'
        f'{_pastilla_periodo("Semana", fila.get("var_semana"))}{_pastilla_periodo("Mes", fila.get("var_mes"))}</div>'
        '</div>'
    )


def resumen_seguimiento_html(filas: list) -> str:
    """Franja de resumen de la lista: tus activos (logos), mejor y peor del día."""
    con_dato = [f for f in filas if _hay(f.get("var_dia"))]

    def caja(titulo, valor, detalle=""):
        return f'<div class="napo-res"><small>{titulo}</small><b>{valor}</b><span>{detalle}</span></div>'

    logos = "".join(avatar_html(str(f["ticker"]), 34) for f in filas[:8])
    extra = f'<span class="napo-res-mas">+{len(filas) - 8}</span>' if len(filas) > 8 else ""
    cajas = [
        f'<div class="napo-res napo-res-lista"><small>Tu lista · {len(filas)} {"activo" if len(filas) == 1 else "activos"}</small>'
        f'<div class="napo-res-logos">{logos}{extra}</div></div>'
    ]
    if con_dato:
        mejor = max(con_dato, key=lambda f: f["var_dia"])
        peor = min(con_dato, key=lambda f: f["var_dia"])
        signo = lambda v: f'<span class="{"napo-up" if v >= 0 else "napo-down"}">{fmt_var(v)}</span>'  # color según el signo real
        if len(con_dato) == 1:
            cajas.append(caja("Hoy", f'{avatar_html(str(mejor["ticker"]), 26)} {html.escape(mejor["ticker"])}', signo(mejor["var_dia"])))
        else:
            cajas.append(caja("Mejor del día", f'{avatar_html(str(mejor["ticker"]), 26)} {html.escape(mejor["ticker"])}',
                              signo(mejor["var_dia"])))
            cajas.append(caja("Peor del día", f'{avatar_html(str(peor["ticker"]), 26)} {html.escape(peor["ticker"])}',
                              signo(peor["var_dia"])))
    return f'<div class="napo-res-fila">{"".join(cajas)}</div>'


def _monto(valor, ccl=None) -> str:
    """Precio en pesos o, si viene el dólar CCL, en dólares (equivalencia)."""
    if valor is None:
        return "s/d"
    return f"US$ {fmt_numero(valor / ccl, 2)}" if ccl else fmt_pesos(valor)


def _cuando_var() -> str:
    """«hoy» de lunes a viernes; el fin de semana la variación es la de la última rueda."""
    from datetime import datetime as _dt
    from napo_config import TZ_ARG
    return "en la última rueda" if _dt.now(TZ_ARG).weekday() >= 5 else "hoy"


def _otra_moneda(ultimo, ccl, ccl_ref) -> str:
    """Debajo del precio grande, el mismo precio en la otra moneda: en dólares CCL si se ve en pesos, y al revés."""
    if not ultimo:
        return ""
    if ccl:
        return f'<em class="napo-fc-otra">{html.escape(fmt_pesos(ultimo))} en pesos</em>'
    if ccl_ref:
        return f'<em class="napo-fc-otra">≈ US$ {fmt_numero(float(ultimo) / float(ccl_ref), 2)} (CCL)</em>'
    return ""


def ficha_cabecera_html(ticker: str, info: dict, resumen: dict, ccl=None, link_oficial=None, exterior: dict | None = None,
                        ccl_ref=None) -> str:
    """Encabezado compacto de la ficha: logo, nombre, tipo y sector; a la derecha, el último precio y la variación.
    `ccl_ref` (dólar CCL de hoy) suma el precio en la otra moneda debajo del grande."""
    var = float(resumen["var"])
    clase = "napo-up" if var >= 0 else "napo-down"
    enlace = ""
    if link_oficial:
        url, etiqueta = link_oficial
        if str(url).startswith(("https://", "http://")):
            enlace = (f'<a class="napo-ir-link" href="{html.escape(url, quote=True)}" target="_blank" '
                      f'rel="noopener noreferrer">{html.escape(str(etiqueta))} ↗<span class="napo-sr"> (se abre en otra pestaña)</span></a>')
    fecha = resumen.get("fecha")
    cuando = f"Último dato · {fecha.strftime('%d/%m/%Y')}" if fecha is not None else "Último dato"
    moneda = " · equivalente en dólar CCL" if ccl else ""
    return (
        '<div class="napo-fc">'
        f'<div class="napo-fc-id">{avatar_html(ticker, 64)}<div>'
        f'<div class="napo-fc-t">{html.escape(ticker)}</div>'
        f'<div class="napo-fc-n">{html.escape(info["nombre"])}</div>'
        f'<div class="napo-fc-chips"><span>{html.escape(info["tipo"])}</span><span>{html.escape(info["sector"])}</span>{enlace}</div>'
        '</div></div>'
        '<div class="napo-fc-precios">'
        f'<div class="napo-fc-precio"><small>{html.escape(cuando)}{html.escape(moneda)}</small>'
        f'<b>{html.escape(_monto(resumen["ultimo"], ccl))}</b>'
        f'<span class="{clase}">{"▲" if var >= 0 else "▼"} {fmt_var(var)} {_cuando_var()}</span>'
        f'{_otra_moneda(resumen.get("ultimo"), ccl, ccl_ref)}</div>'
        + _precio_exterior_html(exterior) +
        '</div></div>'
    )


def _precio_exterior_html(exterior: dict | None) -> str:
    """Segundo precio de la cabecera: el papel en Nueva York (ADR o acción del CEDEAR) y su equivalencia."""
    if not exterior:
        return ""
    v = float(exterior["var"])
    clase = "napo-up" if v >= 0 else "napo-down"
    equivalencia = f'<em>{html.escape(exterior["texto"])}</em>' if exterior.get("texto") else ""
    return (f'<div class="napo-fc-precio napo-fc-ny"><small>{html.escape(exterior["que"])} en Nueva York '
            f'({html.escape(exterior["simbolo"])})</small><b>US$ {fmt_numero(exterior["precio"], 2)}</b>'
            f'<span class="{clase}">{"▲" if v >= 0 else "▼"} {fmt_var(v)}</span>{equivalencia}</div>')


def tabla_dos_columnas_html(titulo: str, filas: list[tuple[str, str]], ayuda: str = "") -> str:
    """Tabla de datos en dos columnas (etiqueta a la izquierda, valor a la derecha), como en las plataformas de bolsa."""
    celdas = "".join(f'<div class="napo-dc-fila"><span>{html.escape(e)}</span><b>{html.escape(v)}</b></div>' for e, v in filas)
    nota = f'<span class="napo-dc-ayuda" title="{html.escape(ayuda, quote=True)}">ⓘ</span>' if ayuda else ""
    return f'<div class="napo-dc"><div class="napo-dc-t">{html.escape(titulo)}{nota}</div><div class="napo-dc-grid">{celdas}</div></div>'


def datos_generales_html(df, ccl=None) -> str:
    """«Últimos datos» y «52 semanas» a partir de la serie diaria (lo que no se puede calcular dice s/d)."""
    if df is None or len(df) < 2:
        return ""
    fila, previa = df.iloc[-1], df.iloc[-2]
    num = lambda v, d=0: fmt_numero(v, d) if v == v and v is not None else "s/d"
    fecha = df.index[-1].strftime("%d/%m/%Y")
    ultimos = [
        ("Fecha", fecha), ("Volumen", num(float(fila["Volume"]))),
        ("Precio mínimo", _monto(float(fila["Low"]), ccl)), ("Apertura", _monto(float(fila["Open"]), ccl)),
        ("Precio máximo", _monto(float(fila["High"]), ccl)), ("Cierre anterior", _monto(float(previa["Close"]), ccl)),
    ]
    anio = df.tail(252)
    titulo_rango = "52 semanas" if len(df) > 150 else f"Últimas {len(anio)} ruedas"
    rango = [
        ("Precio mínimo", _monto(float(anio["Close"].min()), ccl)), ("Volumen promedio", num(float(anio["Volume"].mean()))),
        ("Precio máximo", _monto(float(anio["Close"].max()), ccl)), ("Cierre promedio", _monto(float(anio["Close"].mean()), ccl)),
    ]
    return (tabla_dos_columnas_html("Últimos datos", ultimos, "Datos de la última rueda disponible (pueden tener demora).")
            + tabla_dos_columnas_html(titulo_rango, rango, "Calculado sobre precios de cierre diarios."))


def ficha_activo_html(ticker: str, info: dict, resumen: dict, rango_largo: bool, link_oficial=None) -> str:
    """Ficha del explorador: logo y nombre, precio grande con variación y datos clave con barra de rango."""
    var = float(resumen["var"])
    clase = "napo-up" if var >= 0 else "napo-down"
    minimo, maximo, ultimo = resumen["min_1a"], resumen["max_1a"], resumen["ultimo"]
    pos = 50.0 if maximo == minimo else max(0.0, min(100.0, (ultimo - minimo) / (maximo - minimo) * 100))
    enlace = ""
    if link_oficial:
        url, etiqueta = link_oficial
        if str(url).startswith(("https://", "http://")):
            enlace = (f'<a class="napo-ir-link" href="{html.escape(url, quote=True)}" target="_blank" '
                      f'rel="noopener noreferrer">{html.escape(str(etiqueta))} ↗<span class="napo-sr"> (se abre en otra pestaña)</span></a>')
    fecha = resumen.get("fecha")
    dato = f" · último dato {fecha.strftime('%d/%m/%Y')}" if fecha is not None else ""
    return (
        '<div class="napo-ficha">'
        f'<div class="napo-ficha-cab">{avatar_html(ticker, 60)}<div class="napo-ficha-id">'
        f'<div class="napo-ficha-nombre">{html.escape(info["nombre"])}</div>'
        f'<div class="napo-ficha-chips"><span>{html.escape(ticker)}</span><span>{html.escape(info["tipo"])}</span>'
        f'<span>{html.escape(info["sector"])}</span></div></div>{enlace}</div>'
        f'<div class="napo-ficha-precio"><span class="napo-ficha-p">{html.escape(fmt_pesos(ultimo))}</span>'
        f'<span class="napo-ficha-var {clase}">{"▲" if var >= 0 else "▼"} {fmt_var(var)}</span></div>'
        f'<div class="napo-ficha-sub">Variación diaria vs. cierre anterior{dato}</div>'
        '</div>'
    )


def al_tocar(armar):
    """Datos para st.download_button que se arman recién cuando la persona toca el botón (18/12, velocidad: las
    imágenes para compartir se dibujaban en cada carga aunque casi nadie las baja). Si la versión de Streamlit no
    acepta datos diferidos, se arman en el momento, como antes."""
    if "callable" in (st.download_button.__doc__ or ""):
        return armar
    return armar()


def descripcion_grafico(texto: str):
    """Texto solo para lectores de pantalla antes de un gráfico (18/12): Plotly no tiene descripción propia y el lector
    leía números sueltos de los ejes. Dice qué muestra y dónde están los mismos datos escritos."""
    st.markdown(f'<p class="napo-sr napo-sr-graf">Gráfico: {html.escape(texto)}</p>', unsafe_allow_html=True)

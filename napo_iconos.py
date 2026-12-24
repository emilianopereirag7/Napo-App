"""Íconos en vez de emojis (23/12, pedido de Emiliano: «entran y ven emojis… parece muy trucho»).

En vez de tocar los ~380 textos uno por uno, `activar()` (se llama al arrancar app.py) envuelve las funciones de
Streamlit que muestran texto: cada emoji se cambia por un ícono de línea de Material Symbols (la familia de íconos
que Streamlit ya trae) y los que no tienen equivalente se sacan. En las etiquetas (botones, desplegables, pastillas)
se usa el atajo `:material/nombre:` de Streamlit; en el HTML propio, un `<span class="napo-mi">nombre</span>` con la
misma fuente. Los símbolos tipográficos (✓ ✕ ↗ ▲ ▼ ↕ ↺) quedan como están. Las imágenes para redes no pasan por acá.
"""
from __future__ import annotations

import functools
import re

ICONOS = {
    "🎧": "headphones", "✅": "check_circle", "📰": "newspaper", "🗞": "newspaper", "⚠": "warning", "📲": "install_mobile",
    "📈": "trending_up", "📉": "trending_down", "💵": "payments", "⭐": "star", "🔎": "search", "🔍": "search",
    "⬇": "arrow_downward", "⬆": "arrow_upward", "✏": "edit", "✎": "edit", "👀": "visibility", "💰": "savings",
    "🧠": "psychology", "⚡": "bolt", "💾": "save", "💼": "work", "📌": "push_pin", "📊": "bar_chart", "🎬": "movie",
    "📘": "menu_book", "🏦": "account_balance", "🏛": "account_balance", "🗓": "calendar_month", "📅": "event",
    "📝": "edit_note", "🔁": "repeat", "🔥": "local_fire_department", "🎓": "school", "🌎": "public", "🌐": "language",
    "📡": "sensors", "🕘": "schedule", "📥": "download", "📤": "upload", "🗑": "delete", "➕": "add", "❌": "close",
    "💬": "chat", "📱": "smartphone", "🔧": "build", "💻": "computer", "🩺": "stethoscope", "🌾": "agriculture",
    "🤖": "smart_toy", "🏷": "sell", "🗄": "inventory_2", "🧹": "cleaning_services", "🔗": "link", "✉": "mail",
    "📸": "photo_camera", "👋": "waving_hand", "🧩": "extension", "💱": "currency_exchange", "🎯": "ads_click",
    "⚙": "settings", "⛏": "hardware", "🚗": "directions_car", "🗂": "folder", "📁": "folder", "✈": "flight",
    "📦": "inventory", "🧾": "receipt_long", "🐦": "alternate_email", "🚀": "rocket_launch", "♿": "accessible",
    "📋": "assignment", "✍": "draw", "📄": "description", "💙": "favorite", "🧭": "explore", "🌡": "thermostat",
    "🧮": "calculate", "🔔": "notifications", "🎨": "palette", "🎁": "redeem", "☀": "light_mode", "🌙": "dark_mode",
    "🧪": "science", "🏢": "apartment", "💹": "monitoring", "🛒": "shopping_cart", "📺": "tv", "🧺": "shopping_basket",
    "🏘": "holiday_village", "🛣": "add_road", "🧱": "foundation", "🔩": "hardware", "🛰": "satellite_alt",
    "🛢": "oil_barrel", "💳": "credit_card", "🤝": "handshake", "💊": "medication", "⚖": "balance", "🛠": "construction",
    "🖼": "image", "↩": "undo", "🛡": "shield", "📣": "campaign", "🔓": "lock_open", "🪄": "auto_fix_high",
    "🔊": "volume_up", "🔄": "sync", "🚫": "block", "🍎": "nutrition", "📏": "straighten", "🔖": "bookmark",
    "👆": "touch_app", "📨": "send", "🍪": "cookie", "🏅": "military_tech", "🥈": "workspace_premium",
    "🏆": "emoji_events", "🌱": "eco", "🎉": "celebration", "👉": "arrow_forward", "🎙": "mic", "🏠": "home",
    "▶": "play_arrow", "🇦🇷": "flag", "🇺🇸": "flag", "🌍": "public", "🌏": "public", "💡": "lightbulb",
}
# Se quedan: puntos de color de La Cocina (🟢🔴⚪🟡) y símbolos tipográficos
_SE_QUEDAN = set("🟢🔴⚪🟡🟠✓✕↗↕↺▲▼")
EMOJI = re.compile("(?:[\U0001F1E6-\U0001F1FF]{2})|[\U0001F300-\U0001FAFF\u2600-\u27BF\u2B50\u2B06\u2B07\u21A9\u23F0-\u23FF]"
                   "[\uFE0F\u200D]?")


def _nombre(emoji: str) -> str | None:
    base = emoji.replace("\ufe0f", "").replace("\u200d", "")
    return ICONOS.get(base)


def a_etiqueta(texto):
    """Para etiquetas de Streamlit (aceptan :material/x:). Emoji conocido → ícono; desconocido → afuera."""
    if not isinstance(texto, str) or not EMOJI.search(texto):
        return texto

    def cambio(m):
        if m.group(0).rstrip("\ufe0f\u200d") in _SE_QUEDAN:
            return m.group(0)
        n = _nombre(m.group(0))
        return f":material/{n}:" if n else ""
    return re.sub(r"\s{2,}", " ", EMOJI.sub(cambio, texto)).strip()


def a_html(html_txt):
    """Para HTML propio: solo en el texto (nunca adentro de una etiqueta o un atributo)."""
    if not isinstance(html_txt, str) or not EMOJI.search(html_txt):
        return html_txt
    partes = re.split(r"(<[^>]*>)", html_txt)

    def cambio(m):
        if m.group(0).rstrip("\ufe0f\u200d") in _SE_QUEDAN:
            return m.group(0)
        n = _nombre(m.group(0))
        return f'<span class="napo-mi" aria-hidden="true">{n}</span>' if n else ""
    dentro_estilo = False
    for i, p in enumerate(partes):
        if p.startswith("<"):
            low = p.lower()
            if EMOJI.search(p):  # adentro de una etiqueta (aria-label, title…): el emoji se saca
                partes[i] = re.sub(r'="\s+', '="', EMOJI.sub(lambda m: m.group(0) if m.group(0).rstrip("\ufe0f\u200d")
                                                               in _SE_QUEDAN else "", p))
            if low.startswith("<style") or low.startswith("<script"):
                dentro_estilo = True
            elif low.startswith("</style") or low.startswith("</script"):
                dentro_estilo = False
            continue
        if not dentro_estilo:
            partes[i] = EMOJI.sub(cambio, p)
    return "".join(partes)


def sin_emoji(texto):
    """Para textos donde no entran íconos (placeholder, ayuda): el emoji se saca."""
    if not isinstance(texto, str):
        return texto
    return re.sub(r"\s{2,}", " ", EMOJI.sub(lambda m: m.group(0) if m.group(0).rstrip("\ufe0f\u200d") in _SE_QUEDAN
                                           else "", texto)).strip()


def _limpiar_extras(kwargs):
    for k in ("placeholder", "help"):
        if k in kwargs:
            kwargs[k] = sin_emoji(kwargs[k])


def _envolver_etiqueta(func, nombre_arg="label"):
    @functools.wraps(func)
    def envuelta(*args, **kwargs):
        _limpiar_extras(kwargs)
        if args:
            args = (a_etiqueta(args[0]),) + tuple(args[1:]) if not hasattr(args[0], "_root_container") else \
                (args[0], a_etiqueta(args[1])) + tuple(args[2:]) if len(args) > 1 else args
        if nombre_arg in kwargs:
            kwargs[nombre_arg] = a_etiqueta(kwargs[nombre_arg])
        return func(*args, **kwargs)
    envuelta._napo_iconos = True
    return envuelta


def _envolver_opciones(func):
    """Pastillas, radios y selectores: solo cambia cómo se MUESTRA cada opción (los valores siguen iguales)."""
    @functools.wraps(func)
    def envuelta(*args, **kwargs):
        _limpiar_extras(kwargs)
        original = kwargs.get("format_func") or str
        kwargs["format_func"] = lambda x, _f=original: a_etiqueta(_f(x))
        a = list(args)
        if a and not hasattr(a[0], "_root_container") and isinstance(a[0], str):
            a[0] = a_etiqueta(a[0])
        elif len(a) > 1 and isinstance(a[1], str):
            a[1] = a_etiqueta(a[1])
        if "label" in kwargs:
            kwargs["label"] = a_etiqueta(kwargs["label"])
        return func(*a, **kwargs)
    envuelta._napo_iconos = True
    return envuelta


def _envolver_markdown(func):
    @functools.wraps(func)
    def envuelta(*args, **kwargs):
        a = list(args)
        i = 1 if a and hasattr(a[0], "_root_container") else 0
        if len(a) > i:
            a[i] = a_html(a[i]) if kwargs.get("unsafe_allow_html") else a_etiqueta(a[i])
        elif "body" in kwargs:
            kwargs["body"] = a_html(kwargs["body"]) if kwargs.get("unsafe_allow_html") else a_etiqueta(kwargs["body"])
        return func(*a, **kwargs)
    envuelta._napo_iconos = True
    return envuelta


_ETIQUETAS = ("button", "download_button", "link_button", "expander", "popover", "toggle", "checkbox",
              "text_input", "number_input", "text_area", "multiselect", "caption", "info", "warning", "success",
              "error", "toast")
_OPCIONES = ("pills", "segmented_control", "radio", "selectbox")


def activar():
    """Envuelve las funciones de Streamlit (módulo y DeltaGenerator) una sola vez."""
    import streamlit as st
    from streamlit.delta_generator import DeltaGenerator
    for destino in (DeltaGenerator, st):
        for n in _ETIQUETAS:
            f = getattr(destino, n, None)
            if f is not None and not getattr(f, "_napo_iconos", False):
                setattr(destino, n, _envolver_etiqueta(f, "body" if n in ("caption", "info", "warning", "success",
                                                                          "error", "toast") else "label"))
        for n in _OPCIONES:
            f = getattr(destino, n, None)
            if f is not None and not getattr(f, "_napo_iconos", False):
                setattr(destino, n, _envolver_opciones(f))
        f = getattr(destino, "markdown", None)
        if f is not None and not getattr(f, "_napo_iconos", False):
            setattr(destino, "markdown", _envolver_markdown(f))

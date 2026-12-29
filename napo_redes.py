"""La Cocina › «🎬 Para redes»: el material del día listo para los cortos y posteos (dic-2026, pedido de Emiliano).

Todo sale de lo que Lepo ya publica (resumen del día, noticia principal, pregunta del día): no se inventa nada.
- «El mercado en 20 segundos»: guion corto para leer a cámara, el audio del resumen en MP3 (voz para CapCut),
  la imagen vertical y el texto del posteo.
- «Pasó hoy»: la noticia más importante del día con su «¿Por qué importa?» y su fuente.
- «¿Sabías…?»: la pregunta del día como desafío, con la respuesta para el final del video.
"""
from __future__ import annotations

from datetime import datetime

from napo_config import TZ_ARG

SITIO = "lepofinanzas.com.ar"
AVISO = "Contenido informativo. No constituye recomendación de inversión."


def guion_corto(frases: list[tuple[str, str]], maximo: int = 3) -> str:
    """Guion de ~20 segundos: arranque, los primeros datos del resumen y el cierre con el sitio."""
    cuerpo = [str(t).strip().rstrip(".") + "." for _k, t in frases[:maximo] if str(t).strip()]
    if not cuerpo:
        return ""
    return "\n".join(["El mercado hoy, en 20 segundos."] + cuerpo + [f"El resumen completo, para escuchar, en {SITIO}."])


def texto_posteo(frases: list[tuple[str, str]], red: str = "instagram") -> str:
    """Texto para acompañar el corto. Instagram lleva hashtags y «link en la bio»; X y LinkedIn, el link con utm."""
    datos = [f"• {str(t).strip()}" for _k, t in frases[:4] if str(t).strip()]
    if not datos:
        return ""
    cabeza = "El mercado hoy, en un minuto 🎧"
    if red == "instagram":
        cierre = f"El resumen completo, para escuchar: link en la bio.\n\n{AVISO}\n\n#dolar #merval #mercados #finanzas #argentina"
    else:
        cierre = f"Para escuchar 👉 {SITIO}/?s=inicio&utm_source={red}&utm_campaign=20segundos\n\n{AVISO}"
    return "\n".join([cabeza, ""] + datos + ["", cierre])


def noticia_principal(eventos: list[dict]) -> dict | None:
    """La noticia más importante de hoy (si no hay de hoy, la más importante y reciente)."""
    try:
        from napo_actualidad import es_de_hoy, ordenar_por_importancia
    except Exception:
        return None
    if not eventos:
        return None
    hoy = [e for e in eventos if es_de_hoy(e)]
    lista = ordenar_por_importancia(hoy or eventos)
    return lista[0] if lista else None


def texto_noticia(evento: dict, red: str = "instagram") -> str:
    """«Pasó hoy»: titular, resumen, por qué importa (interpretación) y fuente."""
    if not evento:
        return ""
    fuentes = evento.get("sources") or []
    fuente = next((str(f.get("name") or f.get("domain") or "").strip() for f in fuentes if isinstance(f, dict)), "")
    partes = [f"📰 Pasó hoy: {str(evento.get('title') or '').strip()}", "", str(evento.get("summary") or "").strip()]
    if evento.get("why"):
        partes += ["", f"¿Por qué importa? {str(evento['why']).strip()}"]
    if fuente:
        partes += ["", f"Fuente: {fuente}"]
    link = (f"{SITIO}/?n={evento.get('id')}&utm_source={red}&utm_campaign=pasohoy" if red != "instagram"
            else "Link en la bio.")
    partes += ["", link, "", AVISO]
    return "\n".join(partes)


def texto_canal_whatsapp(eventos: list[dict], cuando=None, maximo: int = 3) -> str:
    """El mensaje del día para el canal de WhatsApp (29/12): las noticias más importantes de hoy, con fuente y link.
    WhatsApp no deja publicar solo en los canales: Emiliano lo copia y lo pega."""
    try:
        from napo_actualidad import es_de_hoy, ordenar_por_importancia
    except Exception:
        return ""
    hoy = [e for e in eventos or [] if es_de_hoy(e)]
    if not hoy:
        return ""
    cuando = cuando or datetime.now(TZ_ARG)
    dias = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
    lineas = [f"*Lo más importante de hoy, {dias[cuando.weekday()]} {cuando:%d/%m}* 📰", ""]
    for e in ordenar_por_importancia(hoy)[:maximo]:
        fuente = next((str(f.get("name") or "").strip() for f in e.get("sources") or [] if isinstance(f, dict)), "")
        lineas.append(f"• *{str(e.get('title') or '').strip()}*" + (f" ({fuente})" if fuente else ""))
        lineas.append(f"{SITIO}/?n={e.get('id')}&utm_source=whatsapp&utm_campaign=canal")
        lineas.append("")
    lineas += ["🎧 Todo el mercado, para escuchar en un minuto:", f"{SITIO}/?utm_source=whatsapp&utm_campaign=canal",
               "", AVISO]
    return "\n".join(lineas)


def texto_pregunta(pregunta: tuple) -> tuple[str, str]:
    """(guion del desafío, respuesta para el final) de la pregunta del día."""
    texto, opciones, correcta, explicacion = pregunta
    letras = "ABC"
    guion = "\n".join([f"¿Sabías…? {texto}", ""] + [f"{letras[i]}) {o}" for i, o in enumerate(opciones)]
                      + ["", "Pensalo tres segundos…"])
    respuesta = f"Respuesta: {letras[correcta]}) {opciones[correcta]}. {explicacion}\n\nTodos los días una pregunta nueva en {SITIO}"
    return guion, respuesta


def preguntas_de_la_semana(desde=None, dias: int = 7) -> list[tuple]:
    """[(fecha, pregunta)] de los próximos días: rotan por fecha, así que se pueden programar por adelantado."""
    from datetime import timedelta

    from napo_paginas import pregunta_de_hoy
    desde = desde or datetime.now(TZ_ARG).date()
    return [(desde + timedelta(days=i), pregunta_de_hoy(desde + timedelta(days=i))[1]) for i in range(dias)]


def zip_preguntas(semana: list[tuple]) -> bytes:
    """ZIP con las placas (desafío y respuesta) y un texto con los guiones de cada día."""
    import io
    import zipfile

    from napo_imagen import imagen_pregunta
    buf = io.BytesIO()
    guiones = []
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for fecha, preg in semana:
            cuando = datetime(fecha.year, fecha.month, fecha.day, tzinfo=TZ_ARG)
            z.writestr(f"{fecha:%Y-%m-%d}_1_desafio.png", imagen_pregunta(preg, cuando))
            z.writestr(f"{fecha:%Y-%m-%d}_2_respuesta.png", imagen_pregunta(preg, cuando, respuesta=True))
            guion, resp = texto_pregunta(preg)
            guiones.append(f"=== {fecha:%d/%m/%Y} ===\n{guion}\n\n{resp}\n")
        z.writestr("textos.txt", "\n".join(guiones) + f"\n{AVISO}\n")
    return buf.getvalue()


def seccion_redes():
    """Pantalla de La Cocina con el material del día."""
    import streamlit as st

    from napo_actualidad_datos import cargar_actualidad_publicada
    from napo_datos import cargar_precios, obtener_dolares, obtener_riesgo_pais
    from napo_imagen import imagen_resumen
    from napo_resumen import armar_resumen, audio_resumen

    ahora = datetime.now(TZ_ARG)
    publicadas = cargar_actualidad_publicada()
    eventos = publicadas.get("events", []) if publicadas.get("status") == "ok" else []
    resumen = armar_resumen(cargar_precios(), obtener_dolares(), obtener_riesgo_pais(), eventos)
    st.caption("Material del día para los cortos y los posteos. Todo sale de lo que ya está publicado en Lepo.")

    st.markdown("#### ⏱️ El mercado en 20 segundos")
    if not resumen["frases"]:
        st.info("Todavía no hay datos del día para armar el resumen.")
    else:
        st.text_area("Guion para leer a cámara (o para subtítulos)", guion_corto(resumen["frases"]), height=150,
                     key="redes_guion")
        c1, c2 = st.columns(2)
        with c1:
            if st.button("🎙️ Preparar el audio del resumen (MP3)", key="redes_audio_btn", width="stretch"):
                with st.spinner("Preparando la voz…"):
                    st.session_state["_redes_audio"] = audio_resumen(resumen["voz"])
            audio = st.session_state.get("_redes_audio")
            if audio:
                st.audio(audio, format="audio/mp3")
                st.download_button("⬇️ Bajar el MP3", audio, file_name=f"lepo_resumen_{ahora:%Y%m%d}.mp3",
                                   mime="audio/mpeg", key="redes_audio_dl", width="stretch")
                st.caption("Usalo de voz en CapCut, abajo de tu cara o de la pantalla de Lepo.")
        with c2:
            st.download_button("⬇️ Bajar la imagen vertical", imagen_resumen("El mercado hoy, en un minuto",
                                                                           resumen["frases"], ahora),
                               file_name=f"lepo_resumen_{ahora:%Y%m%d}.png", mime="image/png", key="redes_img_dl",
                               width="stretch")
        r1, r2 = st.columns(2)
        with r1:
            st.text_area("Texto para Instagram / TikTok", texto_posteo(resumen["frases"], "instagram"), height=230,
                         key="redes_txt_ig")
        with r2:
            st.text_area("Texto para X / LinkedIn", texto_posteo(resumen["frases"], "x"), height=230, key="redes_txt_x")

    st.markdown("#### 📰 Pasó hoy")
    principal = noticia_principal(eventos)
    if not principal:
        st.info("No hay noticias publicadas todavía.")
    else:
        r1, r2 = st.columns(2)
        with r1:
            st.text_area("Para Instagram / TikTok", texto_noticia(principal, "instagram"), height=260, key="redes_not_ig")
        with r2:
            st.text_area("Para X / LinkedIn", texto_noticia(principal, "x"), height=260, key="redes_not_x")

    st.markdown("#### 💬 Para el canal de WhatsApp")
    canal = texto_canal_whatsapp(eventos, ahora)
    if not canal:
        st.info("Todavía no hay noticias de hoy publicadas.")
    else:
        st.code(canal, language=None)
        st.caption("Tocá el ícono de copiar (arriba a la derecha del cuadro) y pegalo en el canal. "
                   "Cada link lleva a la noticia en Lepo y cuenta como visita desde WhatsApp.")

    st.markdown("#### 🧠 ¿Sabías…? (la pregunta del día)")
    from napo_paginas import pregunta_de_hoy
    _n, pregunta = pregunta_de_hoy()
    guion, respuesta = texto_pregunta(pregunta)
    r1, r2 = st.columns(2)
    with r1:
        st.text_area("Desafío (al principio del video)", guion, height=170, key="redes_preg")
    with r2:
        st.text_area("Respuesta (al final)", respuesta, height=170, key="redes_resp")
    st.caption("Es la misma pregunta que ve la gente hoy en Inicio: el video la manda a jugar al sitio.")

    st.markdown("#### 📅 Las preguntas de los próximos 7 días (para programar)")
    st.caption("Las preguntas rotan por fecha: cada placa sale el mismo día que la pregunta aparece en Lepo. "
               "Programá el desafío a la mañana y la respuesta a la tarde (en carrusel de 2 o en historias).")
    semana = preguntas_de_la_semana()
    st.markdown("\n".join(f"- **{fecha:%d/%m}** · {preg[0]}" for fecha, preg in semana))
    if st.button("🗂️ Preparar las 14 placas de la semana (ZIP)", key="redes_zip_btn", width="stretch"):
        with st.spinner("Armando las placas…"):
            st.session_state["_redes_zip"] = zip_preguntas(semana)
    if st.session_state.get("_redes_zip"):
        st.download_button("⬇️ Bajar el ZIP con las placas y los textos", st.session_state["_redes_zip"],
                           file_name=f"lepo_preguntas_{semana[0][0]:%Y%m%d}.zip", mime="application/zip",
                           key="redes_zip_dl", width="stretch")


    st.divider()
    _seccion_carrusel()
    st.divider()
    _seccion_wrapped()

# Ejemplo que arranca cargado: el aguinaldo de diciembre (el operador lo cambia por lo que quiera)
CARRUSEL_EJEMPLO = """¿Qué es el aguinaldo?
Es el sueldo anual complementario (SAC): un sueldo extra por año que se paga en dos cuotas, en junio y en diciembre.

¿Cuándo se cobra?
La segunda cuota vence el 18 de diciembre. La ley da hasta 4 días hábiles más para pagarla.

¿Cómo se calcula?
Es la mitad del mejor sueldo bruto del semestre. Si trabajaste menos de 6 meses, se paga en proporción.

Un ejemplo
Con un mejor sueldo bruto de $1.000.000, el medio aguinaldo es de $500.000 brutos. En mano, unos $415.000 (se descuenta el 17% de aportes).

Calculá el tuyo
En Lepo tenés la calculadora: ponés tu sueldo y te dice cuánto te toca, también en dólares."""


def placas_de_texto(texto: str) -> list[tuple[str, str]]:
    """«Título\ntexto…» separados por una línea en blanco → [(título, texto)] (hasta 8 placas)."""
    placas = []
    for bloque in [b for b in str(texto or "").replace("\r", "").split("\n\n") if b.strip()]:
        lineas = [l.strip() for l in bloque.strip().split("\n")]
        placas.append((lineas[0], "\n".join(lineas[1:])))
    return placas[:8]


def armar_carrusel(portada: str, bajada: str, texto: str, cierre: bool = True) -> list[tuple[str, bytes]]:
    """[(nombre de archivo, PNG)]: portada, una placa por bloque y, si se pide, el cierre con el link."""
    from napo_imagen import imagen_carrusel
    placas = placas_de_texto(texto)
    total = len(placas) + 1 + int(cierre)
    salida = [("01_portada.png", imagen_carrusel(portada, bajada, 1, total, "portada"))]
    for i, (tit, cuerpo) in enumerate(placas, start=2):
        salida.append((f"{i:02d}_placa.png", imagen_carrusel(tit, cuerpo, i, total)))
    if cierre:
        salida.append((f"{total:02d}_cierre.png", imagen_carrusel("Todo el mercado, para escuchar en un minuto", "", total,
                                                              total, "cierre")))
    return salida


def _seccion_carrusel():
    import io
    import zipfile

    import streamlit as st

    st.markdown("#### 🧩 Armá un carrusel (Instagram, 1080×1350)")
    st.caption("Escribí cada placa con el título en el primer renglón y el texto abajo; separá las placas con una línea "
               "en blanco. Arranca con un ejemplo del aguinaldo: cambialo por lo que quieras. Revisá cada dato antes de "
               "publicar: Lepo informa, no recomienda.")
    c1, c2 = st.columns(2)
    with c1:
        portada = st.text_input("Título de la portada", "Aguinaldo: lo que tenés que saber", key="car_portada")
    with c2:
        bajada = st.text_input("Bajada de la portada (opcional)", "Cuándo se cobra y cómo se calcula", key="car_bajada")
    texto = st.text_area("Placas", CARRUSEL_EJEMPLO, height=300, key="car_texto")
    cierre = st.checkbox("Sumar la placa final con el link de Lepo", value=True, key="car_cierre")
    placas = placas_de_texto(texto)
    st.caption(f"Van a salir {len(placas) + 1 + int(cierre)} placas (máximo 8 del medio).")
    if st.button("🎨 Armar las placas", key="car_btn", width="stretch", disabled=not portada.strip()):
        with st.spinner("Dibujando…"):
            st.session_state["_carrusel"] = armar_carrusel(portada, bajada, texto, cierre)
    hechas = st.session_state.get("_carrusel")
    if hechas:
        cols = st.columns(4)
        for i, (nombre, png) in enumerate(hechas):
            with cols[i % 4]:
                st.image(png, width="stretch")
                st.download_button("⬇️ Bajar", png, file_name=nombre, mime="image/png", key=f"car_dl_{i}",
                                   width="stretch")
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            for nombre, png in hechas:
                z.writestr(nombre, png)
        st.download_button("⬇️ Bajar todas (ZIP, para la compu)", buf.getvalue(), file_name="lepo_carrusel.zip",
                           mime="application/zip", key="car_zip", width="stretch")


def _seccion_wrapped():
    """«🎁 El año del mercado (Wrapped)»: baja los datos reales del año y arma las placas para revisar y bajar."""
    import io
    import zipfile

    import streamlit as st

    import napo_wrapped
    from napo_config import ACTIVOS
    st.markdown("#### 🎁 El año del mercado (Wrapped)")
    st.caption("Baja los datos reales del año (dólares, inflación, riesgo país, bolsas y las acciones argentinas y los CEDEARs "
               "—en dólares, en Nueva York— que más subieron y bajaron) y arma las placas. Tarda un minuto. **Revisá cada número antes de publicar.**")
    if st.button("📊 Calcular el año con datos reales", key="wr_btn", width="stretch"):
        barra = st.progress(0.0, "Bajando datos…")
        st.session_state["_wrapped"] = napo_wrapped.calcular(progreso=lambda p, t: barra.progress(min(p, 1.0), t))
        barra.empty()
        st.session_state.pop("_wrapped_png", None)
    datos = st.session_state.get("_wrapped")
    if not datos:
        return
    en_ranking = [t for grupo in ("suben", "bajan", "ced_suben", "ced_bajan") for t, _ in datos.get(grupo, [])]
    sacar = st.multiselect("¿Algún dato no cierra? Sacalo del ranking (entra el siguiente)",
                           sorted(set(en_ranking) | set(st.session_state.get("wr_sacar", []))), key="wr_sacar",
                           format_func=lambda t: f"{t} · {ACTIVOS[t]['nombre']}" if t in ACTIVOS else t)
    napo_wrapped.rankear(datos, sacar)
    # inflación y Merval a mano (con el dato oficial que el operador chequeó: INDEC, TradingView). Siempre visibles:
    # 15/12 Yahoo no trajo el Merval y la placa de índices salió sin él.
    st.markdown("**Inflación y Merval** (cargalos con el dato oficial; en 0 no aparecen o queda el que bajó Lepo):")
    c1, c2, c3 = st.columns(3)
    with c1:
        inf = st.number_input("Inflación acumulada del año (%)", min_value=0.0, step=0.1, key="wr_inf")
    with c2:
        hasta = st.selectbox("Hasta el mes", napo_wrapped._MESES, index=10, key="wr_inf_mes")
    with c3:
        mer = st.number_input("Merval en el año, en pesos (%) · TradingView, BCBA:IMV, YTD", step=0.1, key="wr_merval")
    if inf:
        datos["inflacion_manual"] = (inf, "enero", hasta)
        datos["inflacion"] = None  # el dato a mano manda
    else:
        datos.pop("inflacion_manual", None)
    if mer:
        datos["merval_manual"] = mer
    else:
        datos.pop("merval_manual", None)
    firma = (datos.get("inflacion_manual"), datos.get("merval_manual"), tuple(sacar))
    if st.session_state.get("_wrapped_firma") != firma:  # cambió algo: las placas viejas ya no sirven, hay que rearmarlas
        st.session_state["_wrapped_firma"] = firma
        st.session_state.pop("_wrapped_png", None)
    st.markdown("**Los números (revisalos):**\n" + "\n".join(f"- {f}" for f in napo_wrapped.resumen_texto(datos)))
    st.caption("Para chequear: en TradingView, «Año hasta la fecha» (YTD). Lepo calcula igual: contra el cierre del 31/12. "
               f"(Cálculo v3 · base {datos.get('base', '2 de enero, versión vieja: volvé a calcular')})")
    if st.button("🎨 Armar las placas", key="wr_placas", type="primary", width="stretch"):
        with st.spinner("Dibujando…"):
            st.session_state["_wrapped_png"] = napo_wrapped.placas(datos)
    hechas = st.session_state.get("_wrapped_png")
    if hechas:
        cols = st.columns(4)
        for i, (nombre, png) in enumerate(hechas):
            with cols[i % 4]:
                st.image(png, width="stretch")
                st.download_button("⬇️ Bajar", png, file_name=f"wrapped_{nombre}", mime="image/png", key=f"wr_dl_{i}",
                                   width="stretch")
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            for nombre, png in hechas:
                z.writestr(f"wrapped_{nombre}", png)
        st.download_button("⬇️ Bajar todas (ZIP)", buf.getvalue(), file_name="lepo_wrapped.zip", mime="application/zip",
                           key="wr_zip", width="stretch")

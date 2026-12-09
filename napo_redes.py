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
            if st.button("🎙️ Preparar el audio del resumen (MP3)", key="redes_audio_btn", use_container_width=True):
                with st.spinner("Preparando la voz…"):
                    st.session_state["_redes_audio"] = audio_resumen(resumen["voz"])
            audio = st.session_state.get("_redes_audio")
            if audio:
                st.audio(audio, format="audio/mp3")
                st.download_button("⬇️ Bajar el MP3", audio, file_name=f"lepo_resumen_{ahora:%Y%m%d}.mp3",
                                   mime="audio/mpeg", key="redes_audio_dl", use_container_width=True)
                st.caption("Usalo de voz en CapCut, abajo de tu cara o de la pantalla de Lepo.")
        with c2:
            st.download_button("⬇️ Bajar la imagen vertical", imagen_resumen("El mercado hoy, en un minuto",
                                                                           resumen["frases"], ahora),
                               file_name=f"lepo_resumen_{ahora:%Y%m%d}.png", mime="image/png", key="redes_img_dl",
                               use_container_width=True)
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
    if st.button("🗂️ Preparar las 14 placas de la semana (ZIP)", key="redes_zip_btn", use_container_width=True):
        with st.spinner("Armando las placas…"):
            st.session_state["_redes_zip"] = zip_preguntas(semana)
    if st.session_state.get("_redes_zip"):
        st.download_button("⬇️ Bajar el ZIP con las placas y los textos", st.session_state["_redes_zip"],
                           file_name=f"lepo_preguntas_{semana[0][0]:%Y%m%d}.zip", mime="application/zip",
                           key="redes_zip_dl", use_container_width=True)

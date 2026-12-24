"""Medición de uso anónima: visitas, audios escuchados, activos vistos, etc.

No se guarda ningún dato personal: cada visita recibe un código al azar que dura lo que dura la sesión.
Para saber si la gente vuelve, el navegador guarda además un código de visitante al azar (cookie «napo_v»,
un año). No identifica a nadie: es un número inventado que solo sirve para contar regresos.
Las sesiones del operador (La Cocina) no se cuentan.
"""

import re
import threading
import uuid
from datetime import datetime, timedelta

import pandas as pd
import requests
import streamlit as st

import napo_basedatos as basedatos
from napo_config import TZ_ARG

TABLA = "eventos"


def es_despertador() -> bool:
    """La visita automática que mantiene a Lepo despierto (GitHub Actions, `?ref=despertador`, navegador sin pantalla).
    No es una persona: no se mide. Se recuerda en la sesión porque el link se limpia después de la primera carga."""
    ss = st.session_state
    if "_despertador" not in ss:
        robot = False
        try:
            robot = st.query_params.get("ref") == "despertador"
        except Exception:
            pass
        try:
            robot = robot or "HeadlessChrome" in str(st.context.headers.get("User-Agent", ""))
        except Exception:
            pass
        ss["_despertador"] = robot
    return ss["_despertador"]


def _es_operador() -> bool:
    if st.session_state.get("cocina_ok") or es_despertador():
        return True
    try:
        return bool(st.query_params.get("cocina"))
    except Exception:
        return False


def _enviar(url, encabezados, cuerpo):
    try:
        requests.request("POST", url, headers={**encabezados, "Prefer": "return=minimal"}, json=cuerpo, timeout=5)
    except Exception:
        pass  # medir nunca puede romper ni frenar la página


def registrar(tipo: str, detalle: str = ""):
    """Registra un evento anónimo en un hilo aparte (no frena la página y falla en silencio)."""
    if _es_operador():
        return
    # clave privada: la tabla «eventos» tiene RLS sin reglas desde la v8; con la clave común Supabase rechazaba cada
    # registro en silencio y La Cocina › Uso marcaba 0 (descubierto el 10/12, día del lanzamiento)
    con = basedatos.conexion(TABLA, privada=True)
    if con is None:
        return
    ss = st.session_state
    if "_sesion_id" not in ss:
        ss["_sesion_id"] = uuid.uuid4().hex[:12]
    cuerpo = {"tipo": str(tipo)[:40], "detalle": str(detalle)[:120], "sesion": ss["_sesion_id"]}
    threading.Thread(target=_enviar, args=(con[0], con[1], cuerpo), daemon=True).start()


COOKIE_VISITANTE = "napo_v"
_VISITANTE_VALIDO = re.compile(r"^[a-f0-9]{16}$")


def id_visitante() -> str:
    """Código anónimo del navegador (el mismo en cada visita). Si no hay, crea uno y lo guarda en una cookie."""
    ss = st.session_state
    if "_visitante" in ss:
        return ss["_visitante"]
    try:
        guardado = str(st.context.cookies.get(COOKIE_VISITANTE, ""))
    except Exception:
        guardado = ""
    if _VISITANTE_VALIDO.match(guardado):
        ss["_visitante"] = guardado
    else:
        ss["_visitante"] = uuid.uuid4().hex[:16]
        ss["_visitante_nuevo"] = True
    return ss["_visitante"]


# En computadora, la rueda del mouse desliza de costado los carruseles (Aprendé, Videos, Próximos resultados, Índices)
# cuando el puntero está encima. Se instala una sola vez en la página; no cambia ningún dato.
_JS_RUEDA = r"""
try{(function(){const w=window.parent; if(w.__lepoRueda) return; w.__lepoRueda=1;
w.document.addEventListener('wheel',function(e){
  const c=e.target.closest&&e.target.closest('.napo-aps,.napo-vids,.napo-res-cards,.napo-ixs,.napo-movers');
  if(!c||Math.abs(e.deltaX)>Math.abs(e.deltaY)) return;
  const max=c.scrollWidth-c.clientWidth; if(max<=0) return;
  if((e.deltaY>0&&c.scrollLeft>=max-1)||(e.deltaY<0&&c.scrollLeft<=0)) return;  /* en los bordes, la página sigue bajando */
  c.scrollLeft+=e.deltaY; e.preventDefault();
},{passive:false});
})();}catch(e){}
"""


import json as _json


def _titulo_pestana(seccion, sub: str = "") -> str:
    """Lo que dice la pestaña del navegador: la sección en la que estás («Mercado · Lepo»). Con `sub` (página de una
    noticia, solapa de Ayuda) dice esa página: «Glosario · Ayuda · Lepo» (lo primero que lee un lector de pantalla)."""
    seccion = {"Actualidad": "Noticias", "Reportes en audio": "Reportes"}.get(seccion, seccion)  # el nombre que se ve
    sub = " ".join(str(sub or "").split())
    if sub:
        sub = sub if len(sub) <= 70 else sub[:69].rstrip() + "…"
        return f"{sub} · {seccion} · Lepo" if seccion and seccion != "Inicio" else f"{sub} · Lepo"
    if not seccion or seccion == "Inicio":
        return "Lepo · El mercado, para escuchar"
    return f"{seccion} · Lepo"


_RAW = "https://raw.githubusercontent.com/emilianopereirag7/Napo-App/main/"
# Lepo «como una app» (dic-2026): ícono y nombre para «Agregar a la pantalla de inicio» (iPhone, Android y compu) y
# manifiesto para que Chrome ofrezca «Instalar». Streamlit no deja tocar el <head>: se agregan desde este marco a la
# página que lo contiene y a la de arriba de todo (Streamlit Cloud envuelve la app), si no estaban.
_JS_APP = (
    "function lepoHead(d){if(!d||d.getElementById('lepo-app'))return;const h=d.head;"
    # el iPhone toma el ícono que ya trae Streamlit (el suyo): se sacan los íconos ajenos antes de poner el de Lepo
    "d.querySelectorAll('link[rel~=\"icon\"],link[rel=\"apple-touch-icon\"],link[rel=\"apple-touch-icon-precomposed\"],"
    "link[rel=\"shortcut icon\"],link[rel=\"manifest\"],meta[name=\"apple-mobile-web-app-title\"]').forEach(e=>e.remove());"
    "const add=(t,a)=>{const e=d.createElement(t);"
    "for(const k in a)e.setAttribute(k,a[k]);e.setAttribute('data-lepo','1');h.appendChild(e);return e;};"
    f"add('link',{{id:'lepo-app',rel:'apple-touch-icon',sizes:'180x180',href:'{_RAW}lepo_icono_180.png'}});"
    f"add('link',{{rel:'apple-touch-icon-precomposed',sizes:'180x180',href:'{_RAW}lepo_icono_180.png'}});"
    f"add('link',{{rel:'icon',type:'image/png',sizes:'192x192',href:'{_RAW}lepo_icono_192.png'}});"
    f"add('link',{{rel:'manifest',href:'{_RAW}lepo.webmanifest',crossorigin:'anonymous'}});"
    "add('meta',{name:'apple-mobile-web-app-title',content:'Lepo'});add('meta',{name:'application-name',content:'Lepo'});"
    "add('meta',{name:'apple-mobile-web-app-capable',content:'yes'});add('meta',{name:'mobile-web-app-capable',content:'yes'});"
    "add('meta',{name:'theme-color',content:'#4058F2'});"
    # Streamlit vuelve a poner su favicon al cambiar de página: se vigila y se vuelve a sacar
    "new MutationObserver(()=>{d.querySelectorAll('link[rel~=\"icon\"]:not([data-lepo]),link[rel=\"apple-touch-icon\"]:not([data-lepo])')"
    ".forEach(e=>{if(!e.href.includes('lepo_icono'))e.remove();});}).observe(h,{childList:true});}"
    "try{lepoHead(window.parent.document);}catch(e){}try{lepoHead(window.top.document);}catch(e){}"
)


def ajustes_del_navegador():
    """Marco oculto que, en cada carga, deja la página en castellano (lang="es-AR", para que los lectores de
    pantalla no lean con pronunciación inglesa) y, si es un visitante nuevo, guarda su cookie anónima."""
    ss = st.session_state
    cookie = ""
    if ss.pop("_visitante_nuevo", False):
        cookie = f"document.cookie = '{COOKIE_VISITANTE}={ss['_visitante']}; max-age=31536000; path=/; SameSite=Lax';"
    try:
        from napo_marco import marco_html

        import napo_tema

        import napo_bienvenida

        import napo_cocina

        cookie += napo_tema.cookie_js() + napo_bienvenida.cookie_js() + napo_cocina.cookie_js()
        for nombre, valor in (ss.get("_guardar_en_navegador") or {}).items():  # «Mis activos» se recuerda en este navegador
            cookie += (f"document.cookie='{nombre}='+encodeURIComponent({_json.dumps(str(valor))})"
                       "+'; max-age=31536000; path=/; SameSite=Lax';")
        lista_app = {k: str(v) for k, v in (ss.get("_guardar_en_navegador") or {}).items() if k in ("napo_mis", "napo_listas", "napo_cookies")}
        if lista_app:  # dentro de lepofinanzas.com.ar/app (iPhone no deja cookies adentro): la página de la app la guarda
            cookie += f"try{{window.top.postMessage({{lepo:{_json.dumps(lista_app)}}},'*');}}catch(e){{}}"
        subir = ss.pop("_subir_arriba", 0)
        if subir:  # cambió la sección: arranca desde arriba (con el menú abajo en el celular, si no, quedaba a mitad de página)
            cookie += (f"/*{subir}*/const m=window.parent.document.querySelector('[data-testid=\"stMain\"]');"
                       "if(m){m.scrollTo({top:0});} window.parent.scrollTo({top:0});")
        with st.container(key="napo_cookie"):
            marco_html(
                "<script>try{" + cookie
                + "const d=window.parent.document; d.documentElement.lang='es-AR';"
                + f"d.title={_json.dumps(_titulo_pestana(ss.get('_ultima_seccion'), ss.get('_titulo_sub', '')))};"
                + "window.frameElement.title='Ajustes de la página'; window.frameElement.setAttribute('aria-hidden','true');"
                + "window.frameElement.tabIndex=-1;}catch(e){}" + _JS_APP + _JS_RUEDA + "</script>",
                0, titulo="Ajustes de la página",
            )
    except Exception:
        pass


guardar_cookie_visitante = ajustes_del_navegador  # nombre anterior


def registrar_visita():
    """Una visita por sesión, con el código anónimo del visitante (para medir cuántos vuelven)."""
    if st.session_state.get("_visita_ok"):
        return
    st.session_state["_visita_ok"] = True
    registrar("visita", f"v:{id_visitante()}")


def registrar_cambio(tipo: str, valor: str, clave: str):
    """Registra solo cuando el valor cambia (el valor inicial por defecto no cuenta)."""
    ss = st.session_state
    anterior = ss.get(clave)
    ss[clave] = valor
    if anterior is not None and anterior != valor:
        registrar(tipo, valor)


def registrar_una_vez(tipo: str, detalle: str, clave: str):
    """Registra el evento una sola vez por sesión."""
    if st.session_state.get(clave):
        return
    st.session_state[clave] = True
    registrar(tipo, detalle)


# ---------------------------------------------------------------- lectura para el panel del operador

@st.cache_data(ttl=120, show_spinner=False)
def leer_eventos(dias: int = 30):
    """Eventos de los últimos días (hasta 5.000). None si no se pudo leer."""
    desde = (pd.Timestamp.now(tz="UTC") - pd.Timedelta(days=dias)).isoformat()
    filas = []
    for pagina in range(5):
        ok, datos = basedatos.pedir(
            TABLA, "GET",
            params={"select": "creado,tipo,detalle,sesion", "creado": f"gte.{desde}",
                    "order": "creado.desc", "limit": "1000", "offset": str(pagina * 1000)},
            privada=True,
        )
        if not ok or not isinstance(datos, list):
            return None if pagina == 0 else filas
        filas += datos
        if len(datos) < 1000:
            break
    return filas


def _top(serie: pd.Series, n: int = 5):
    return [(str(k), int(v)) for k, v in serie.value_counts().head(n).items()]


def _retorno(visitas: pd.DataFrame, hoy) -> dict:
    """Cuántos visitantes (código anónimo del navegador) vuelven.

    - recurrentes_30d: visitantes que entraron en 2 o más días distintos.
    - retorno_7d: de los que entraron por primera vez hace entre 7 y 30 días, qué % volvió otro día dentro
      de la semana siguiente. Solo cuenta visitantes con ventana completa de 7 días para volver.
    """
    v = visitas[visitas["detalle"].astype(str).str.startswith("v:")]
    if v.empty:
        return {"visitantes_30d": 0, "recurrentes_30d": 0, "retorno_7d": None, "cohorte_7d": 0}
    dias = v.groupby(v["detalle"].astype(str))["dia"].apply(lambda d: sorted(set(d)))
    recurrentes = int(sum(1 for d in dias if len(d) >= 2))
    cohorte = [d for d in dias if timedelta(days=7) <= hoy - d[0] <= timedelta(days=30)]
    volvieron = sum(1 for d in cohorte if any(timedelta(days=1) <= x - d[0] <= timedelta(days=7) for x in d[1:]))
    return {
        "visitantes_30d": int(len(dias)),
        "recurrentes_30d": recurrentes,
        "retorno_7d": round(volvieron / len(cohorte) * 100, 1) if cohorte else None,
        "cohorte_7d": len(cohorte),
    }


def resumir(filas) -> dict:
    """Convierte los eventos en los números del panel de uso."""
    hoy = datetime.now(TZ_ARG).date()
    dias = [hoy - timedelta(days=i) for i in range(13, -1, -1)]
    vacio = {"eventos": 0, "visitas_hoy": 0, "visitas_7d": 0, "visitas_30d": 0, "audios": 0, "audios_top": [],
             "tickers_top": [], "shorts": 0, "usaron_cartera": 0, "secciones_top": [], "entradas_top": [],
             "filtros_top": [], "pct_interaccion": None, "pct_audio": None, "pct_mis_activos": None,
             "visitantes_30d": 0, "recurrentes_30d": 0, "retorno_7d": None, "cohorte_7d": 0,
             "por_dia": pd.Series([0] * 14, index=pd.to_datetime(dias), name="Visitas")}
    if not filas:
        return vacio
    df = pd.DataFrame(filas)
    df["creado"] = pd.to_datetime(df["creado"], utc=True, errors="coerce")
    df = df.dropna(subset=["creado"])
    if df.empty:
        return vacio
    df["dia"] = df["creado"].dt.tz_convert(TZ_ARG).dt.date
    visitas = df[df["tipo"] == "visita"]
    por_dia = visitas.groupby("dia")["sesion"].nunique().reindex(dias, fill_value=0)
    por_dia.index = pd.to_datetime(dias)  # fechas reales: el gráfico las ordena bien (antes 20/11 quedaba después de 03/12)
    por_dia.name = "Visitas"
    sesiones = visitas["sesion"].nunique()

    def pct(tipos) -> float | None:
        """Porcentaje de las visitas (sesiones) que hicieron al menos una de estas acciones."""
        if not sesiones:
            return None
        con_accion = df[df["tipo"].isin(tipos) & df["sesion"].isin(visitas["sesion"])]["sesion"].nunique()
        return round(con_accion / sesiones * 100, 1)

    interacciones = [t for t in df["tipo"].unique() if t not in ("visita", "entrada")]
    retorno = _retorno(visitas, hoy)
    return {
        **retorno,
        "secciones_top": _top(df[df["tipo"] == "seccion"]["detalle"], 8),
        "entradas_top": _top(df[df["tipo"] == "entrada"]["detalle"], 8),
        "filtros_top": _top(df[df["tipo"].isin(["filtro_actualidad", "activo_actualidad"])]["detalle"], 6),
        "pct_interaccion": pct(interacciones),
        "pct_audio": pct(["audio"]),
        "pct_mis_activos": pct(["cartera"]),
        "eventos": len(df),
        "visitas_hoy": int(visitas[visitas["dia"] == hoy]["sesion"].nunique()),
        "visitas_7d": int(visitas[visitas["dia"] >= hoy - timedelta(days=6)]["sesion"].nunique()),
        "visitas_30d": int(visitas["sesion"].nunique()),
        "audios": int((df["tipo"] == "audio").sum()),
        "audios_top": _top(df[df["tipo"] == "audio"]["detalle"]),
        "tickers_top": _top(df[df["tipo"] == "ticker"]["detalle"]),
        "shorts": int((df["tipo"] == "short").sum()),
        "imagenes": int((df["tipo"] == "compartir").sum()),
        "preguntas": int((df["tipo"] == "pregunta").sum()),
        "preguntas_bien": int(((df["tipo"] == "pregunta") & df["detalle"].astype(str).str.endswith("bien")).sum()),
        "desde_whatsapp": int(df[(df["tipo"] == "entrada") & df["detalle"].astype(str).str.contains("whatsapp", case=False)]["sesion"].nunique()),
        "usaron_cartera": int(df[df["tipo"] == "cartera"]["sesion"].nunique()),
        "por_dia": por_dia,
    }

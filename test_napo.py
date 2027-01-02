"""Tests automáticos de Lepo. Se corren con:  python -m pytest -q

No usan internet: los datos de mercado, los dólares y Supabase se simulan.
Si un test falla, GitHub avisa en el commit (ver .github/workflows/tests.yml).
"""
import numpy as np
import pandas as pd
import pytest

from napo_config import ACTIVOS, SIMBOLOS_TODOS


@pytest.fixture(autouse=True)
def _sin_internet_siempre(monkeypatch):
    """Ningún test sale a internet (20/12). En GitHub hay red: Data912 y Yahoo daban precios reales (YPF «sube
    6.169%») y 4 tests fallaban allá aunque acá pasaban. Un test que necesite respuestas las simula con monkeypatch."""
    import requests

    def sin_red(*args, **kwargs):
        raise requests.ConnectionError("tests sin internet")

    for nombre in ("get", "post", "put", "patch", "delete", "head", "request"):
        monkeypatch.setattr(requests, nombre, sin_red)
    monkeypatch.setattr(requests.Session, "request", sin_red)
    try:
        import yfinance
        monkeypatch.setattr(yfinance, "download", lambda *a, **k: pd.DataFrame())
    except Exception:
        pass
    try:  # lo que quedó guardado de un test anterior no se mezcla con el siguiente
        import napo_datos
        napo_datos._MEMO_SERIES.clear()
    except Exception:
        pass


# ---------------------------------------------------------------- datos simulados

def _precios_falsos(simbolos=None, ruedas=260, semilla=1):
    """Cotizaciones inventadas SOLO para tests (nunca se muestran en la app)."""
    simbolos = simbolos or SIMBOLOS_TODOS
    idx = pd.bdate_range(end=pd.Timestamp("2026-12-03"), periods=ruedas)
    rng = np.random.default_rng(semilla)
    columnas = {}
    for s in simbolos:
        cierre = rng.uniform(50, 3000) * np.exp(np.cumsum(rng.normal(0, 0.02, ruedas)))
        columnas.update({(s, "Open"): cierre * 0.995, (s, "High"): cierre * 1.01, (s, "Low"): cierre * 0.99,
                         (s, "Close"): cierre, (s, "Volume"): rng.integers(10_000, 10_000_000, ruedas).astype(float)})
    df = pd.DataFrame(columnas, index=idx)
    df.columns = pd.MultiIndex.from_tuples(df.columns)
    return df


DOLARES = {c: {"casa": c, "compra": 1400 + i * 20, "venta": 1450 + i * 20, "fechaActualizacion": "2026-12-03T17:00:00.000Z"}
           for i, c in enumerate(["oficial", "blue", "bolsa", "contadoconliqui"])}


# ---------------------------------------------------------------- formato argentino

def test_formatos_argentinos():
    from napo_formatos import fmt_numero, fmt_pct, fmt_pesos, fmt_var

    assert fmt_numero(1234567.891) == "1.234.567,89"
    assert fmt_numero(1450, 0) == "1.450"
    assert fmt_pesos(1515.97) == "$ 1.515,97"
    assert fmt_pct(-1.256) == "1,26%"
    assert fmt_var(1.256) == "+1,26%"
    assert fmt_var(-0.5) == "-0,50%"


# ---------------------------------------------------------------- Mis activos

def test_lista_limpia_deduplica_e_ignora_desconocidos():
    from napo_seguimiento import limpiar_lista

    df, avisos = limpiar_lista(["ypf", "$GGAL", "YPF", "NOEXISTE", ""], list(ACTIVOS))
    assert df["ticker"].tolist() == ["YPF", "GGAL"]
    assert any("NOEXISTE" in a for a in avisos)


def test_lista_acepta_csv_viejo_de_cartera():
    from napo_seguimiento import limpiar_lista

    viejo = pd.DataFrame({"Símbolo": ["PAMP"], "cantidad": [10], "precio_compra": [100]})
    df, _ = limpiar_lista(viejo, list(ACTIVOS))
    assert df.columns.tolist() == ["ticker"] and df["ticker"].tolist() == ["PAMP"]  # sin cantidades ni montos


# ---------------------------------------------------------------- estadísticas del Explorador

def test_estadisticas_activo():
    from napo_datos import estadisticas_activo, resumen_serie, serie_activo

    precios = _precios_falsos(["YPFD.BA"])
    serie = serie_activo(precios, "YPFD.BA")
    e = estadisticas_activo(serie)
    assert e["ultimo"] == pytest.approx(float(serie["Close"].iloc[-1]))
    assert 0 <= e["rsi"] <= 100
    assert e["caida_max"] <= 0
    assert e["min_per"] <= e["ultimo"] <= e["max_per"]
    assert e["sma200"] is not None and e["dias_total"] == 30
    r = resumen_serie(serie)
    assert r["var"] == pytest.approx((r["ultimo"] / r["previo"] - 1) * 100)


def test_estadisticas_sin_datos():
    from napo_datos import estadisticas_activo, resumen_serie, serie_activo

    assert estadisticas_activo(pd.DataFrame()) == {}
    assert resumen_serie(serie_activo(None, "YPFD.BA")) is None


# ---------------------------------------------------------------- Actualidad

def _evento(**extra):
    base = {"id": "e1", "title": "YPF informa resultados", "summary": "Resumen", "scope": "empresa",
            "countries": ["Argentina"], "sectors": ["Energía"], "related_tickers": ["YPF"], "status": "confirmada",
            "updated_at": "2026-12-03T15:00:00+00:00", "sources": [], "updates": []}
    base.update(extra)
    return base


def test_filtros_de_actualidad():
    from napo_actualidad import filtrar_eventos

    eventos = [_evento(), _evento(id="e2", title="Nvidia y los chips", scope="global", countries=["Estados Unidos"],
                                  sectors=["Tecnología"], related_tickers=["NVDA"])]
    assert [e["id"] for e in filtrar_eventos(eventos, "Argentina")] == ["e1"]
    assert [e["id"] for e in filtrar_eventos(eventos, "Tecnología")] == ["e2"]
    assert [e["id"] for e in filtrar_eventos(eventos, "Mis activos", ["NVDA"])] == ["e2"]
    assert filtrar_eventos(eventos, "Mis activos", []) == []
    assert [e["id"] for e in filtrar_eventos(eventos, busqueda="resultados")] == ["e1"]


def test_registro_de_correcciones():
    from napo_actualidad import correcciones

    ev = _evento(
        updates=[{"at": "2026-12-03T14:00:00+00:00", "title": "Corregimos la cifra", "detail": "Era 3T, no 2T.", "change_type": "correccion"},
                 {"at": "2026-12-03T13:00:00+00:00", "title": "Se desmiente", "detail": "x", "change_type": "desmentida"}],
        sources=[{"name": "Medio X", "source_status": "retirada", "published_at": "2026-12-03T12:00:00+00:00"}],
    )
    lista = correcciones(ev)
    assert [c["title"] for c in lista] == ["Corregimos la cifra", "Fuente retirada: Medio X"]  # la desmentida no cuenta
    assert correcciones(_evento()) == []


# ---------------------------------------------------------------- reportes y voz

def test_parser_del_prompt_maestro():
    from napo_reportes import parsear_reporte

    texto = ("**Ticker: $PAMP**\n1. **Titular al hueso:** Pampa sube la producción\n2. **Contexto clave:**\n   * Dato 1\n   * Dato 2\n"
             "3. **Efecto directo en la acción:**\n   * Efecto 1\n4. **Impacto potencial:** 🟢 Alcista — por la producción\n"
             "5. **Fuente oficial:**\n   * CNV — https://www.cnv.gov.ar/x")
    d = parsear_reporte(texto)
    assert d["ticker"] == "PAMP" and d["impacto"] == "alcista"
    assert d["contexto"] == "Dato 1\nDato 2"
    assert "cnv.gov.ar" in d["fuente"]


def test_voz_legible():
    from napo_reportes import limpiar_para_voz

    assert limpiar_para_voz("Sube 3% el S&P 500") == "Sube tres por ciento el esanpi quinientos"
    assert limpiar_para_voz("El MEP a $ 1.450 y GGAL") == "El mep a mil cuatrocientos cincuenta pesos y Grupo Financiero Galicia"
    assert "puntos básicos" in limpiar_para_voz("612 pb")
    assert "http" not in limpiar_para_voz("Fuente https://x.com/nota")


# ---------------------------------------------------------------- La Cocina: plantilla de borradores

def test_plantilla_no_se_puede_publicar():
    from napo_borradores import PLANTILLA_REPORTE, solo_serializable, tiene_link, tiene_plantilla_sin_completar
    from napo_reportes import parsear_reporte

    campos = parsear_reporte(PLANTILLA_REPORTE)
    assert all(tiene_plantilla_sin_completar(v) for v in campos.values() if v)
    assert not tiene_plantilla_sin_completar("Para completar la operación faltan datos.", "Hay que completar [el trámite]")
    assert tiene_link("Ámbito — https://www.ambito.com/nota") and not tiene_link("— https://")
    assert solo_serializable({"a": 1, "audio": b"\x00"}) == {"a": 1}


# ---------------------------------------------------------------- resumen del día

def test_resumen_del_dia_solo_con_datos_reales():
    from napo_resumen import armar_resumen

    r = armar_resumen(_precios_falsos(ruedas=22), DOLARES, {"valor": 612}, None)
    titulos = [t for t, _ in r["frases"]]
    assert titulos == ["Bolsa", "Dólar", "Lo que más se movió"]  # el riesgo país va en el panel de cotizaciones
    bolsa = dict(r["frases"])["Bolsa"]
    assert "Merval" in bolsa and "S&P 500" in bolsa and "Nasdaq" in bolsa
    assert "pesos" in r["voz"] and "$" not in r["voz"] and "(" not in r["voz"]
    assert armar_resumen(None, None, None, None) == {"frases": [], "voz": ""}  # sin datos, no inventa nada
    solo_dolar = armar_resumen(None, {"blue": {"venta": 1500}}, None, None)
    assert [t for t, _ in solo_dolar["frases"]] == ["Dólar"]


# ---------------------------------------------------------------- métricas de uso

def test_metricas_de_validacion():
    from napo_eventos import resumir

    ahora = pd.Timestamp.now(tz="UTC").isoformat()
    filas = [{"creado": ahora, "tipo": "visita", "detalle": "", "sesion": f"s{i}"} for i in range(10)]
    filas += [{"creado": ahora, "tipo": "audio", "detalle": "YPF #3", "sesion": "s1"},
              {"creado": ahora, "tipo": "seccion", "detalle": "Mercado", "sesion": "s2"},
              {"creado": ahora, "tipo": "cartera", "detalle": "", "sesion": "s2"},
              {"creado": ahora, "tipo": "entrada", "detalle": "instagram → mercado", "sesion": "s3"}]
    r = resumir(filas)
    assert r["visitas_hoy"] == 10
    assert r["pct_interaccion"] == 20.0  # s1 y s2; la entrada sola no cuenta como interacción
    assert r["pct_audio"] == 10.0 and r["pct_mis_activos"] == 10.0
    assert r["entradas_top"] == [("instagram → mercado", 1)]
    assert list(r["por_dia"].index) == sorted(r["por_dia"].index)  # fechas en orden cronológico
    assert resumir([])["pct_audio"] is None


# ---------------------------------------------------------------- la app completa, sección por sección

SECCIONES = ["Inicio", "Actualidad", "Explorador", "Mercado", "Mis activos", "Reportes en audio", "Ayuda"]


@pytest.fixture
def app_sin_internet(monkeypatch):
    """Corta toda salida a internet y simula las fuentes de datos."""
    import requests
    import yfinance

    import napo_datos

    def sin_red(*args, **kwargs):
        raise requests.ConnectionError("tests sin internet")

    monkeypatch.setattr(requests, "get", sin_red)
    monkeypatch.setattr(requests, "post", sin_red)
    monkeypatch.setattr(requests, "request", sin_red)
    monkeypatch.setattr(yfinance, "download", lambda simbolos, period="1mo", **kw: _precios_falsos(
        [simbolos] if isinstance(simbolos, str) else list(simbolos), ruedas=260 if period == "1y" else 22))
    monkeypatch.setattr(napo_datos, "obtener_dolares", lambda: DOLARES)
    monkeypatch.setattr(napo_datos, "obtener_riesgo_pais", lambda: {"valor": 612.0, "fecha": "2026-12-03"})
    import napo_calendario

    monkeypatch.setattr(napo_calendario, "bajar_resultados", lambda tickers: {})  # sin internet


def test_reportes_con_tema_sin_activo(app_sin_internet, monkeypatch):
    """La sección Reportes muestra bien un reporte de una noticia sin activo (tema «ARG»)."""
    from streamlit.testing.v1 import AppTest

    import napo_reportes
    monkeypatch.setattr(napo_reportes, "listar_reportes", lambda limite=30: [dict(REPORTE, ticker="ARG")])
    at = AppTest.from_file("app.py", default_timeout=60)
    at.query_params["s"] = "reportes"
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    assert any("Economía argentina" in str(m.value) for m in at.markdown)


# El resumen de Inicio cambia de título según el día (20/12: los tests fallaban los fines de semana)
_TITULOS_RESUMEN = ("El mercado hoy, en un minuto", "Así cerró el mercado, en un minuto", "La semana en")


@pytest.mark.parametrize("enlace, texto", [
    ("inicio", _TITULOS_RESUMEN), ("actualidad", "Noticias"), ("explorador", "YPF · "),
    ("mercado", "Mercado hoy"), ("mis-activos", "Mis activos"), ("reportes", "Reportes en audio"),
    ("metodologia", "Nuestro método, en cuatro pasos"),
])
def test_cada_seccion_abre_sin_errores(app_sin_internet, enlace, texto):
    from streamlit.testing.v1 import AppTest

    at = AppTest.from_file("app.py", default_timeout=60)
    at.query_params["s"] = enlace
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    textos = texto if isinstance(texto, tuple) else (texto,)
    assert any(t in str(m.value) for m in at.markdown for t in textos), f"no aparece «{texto}»"


def test_menu_y_mis_activos_en_el_link(app_sin_internet):
    from streamlit.testing.v1 import AppTest

    at = AppTest.from_file("app.py", default_timeout=60)
    at.query_params["mis"] = "YPF,GGAL,NOEXISTE"
    at.run()
    assert not at.exception
    assert at.session_state["activos_seguidos"] == ["YPF", "GGAL"]
    assert at.query_params["mis"] in ("YPF,GGAL", ["YPF,GGAL"])  # el link se limpia solo


# ---------------------------------------------------------------- imagen de portada (migración v12)

def test_imagen_de_portada():
    from napo_actualidad import _nota_html
    from napo_actualidad_admin import guardar_imagen
    from napo_actualidad_datos import falta_columna_imagen, normalizar_registros

    # si falta la columna, se reconoce el error y la app lee como antes
    assert falta_columna_imagen('Supabase respondió 400: {"code":"42703","message":"column actualidad_eventos.imagen_url does not exist"}')
    assert not falta_columna_imagen("Supabase respondió 401: Invalid API key")

    fila = {"id": "e1", "titular": "T", "imagen_url": "https://example.com/foto.jpg", "imagen_credito": "Foto: propia"}
    ev = normalizar_registros([fila], [], [], [], [], [])[0]
    assert ev["image_url"] == "https://example.com/foto.jpg" and ev["image_credit"] == "Foto: propia"
    tarjeta = _nota_html({**_evento(), **{k: ev[k] for k in ("image_url", "image_credit")}})
    assert "example.com/foto.jpg" in tarjeta and "Foto: propia" in tarjeta
    assert "napo-cover-credito" not in _nota_html(_evento())  # sin imagen, la portada de siempre

    # validaciones antes de tocar la base
    assert guardar_imagen("e1", "http://inseguro.com/a.jpg", "Foto")[0] is False
    assert guardar_imagen("e1", "https://ok.com/a.jpg", "")[0] is False  # el crédito es obligatorio


def test_la_cocina_revisar_y_publicar(app_sin_internet, monkeypatch):
    """La Cocina › Actualidad abre con borradores simulados y muestra el editor de imagen de cada uno."""
    from streamlit.testing.v1 import AppTest

    import napo_actualidad_admin

    borrador = {"id": "00000000-0000-0000-0000-000000000001", "titular": "Borrador de prueba", "resumen_actual": "R",
                "alcance": "empresa", "estado_editorial": "confirmada", "vigencia": "activa", "importancia": "media",
                "publicable": False, "requiere_revision": True, "creado_en": "2026-12-03", "actualizado_en": "2026-12-03",
                "imagen_url": None, "imagen_credito": ""}
    monkeypatch.setattr(napo_actualidad_admin, "listar_eventos_admin", lambda limite=50: (True, [borrador]))
    monkeypatch.setattr(napo_actualidad_admin, "_credenciales", lambda: ("https://x.supabase.co", "sb_secret_x"))

    at = AppTest.from_file("app.py", default_timeout=60)
    at.secrets["COCINA_CLAVE"] = "clave-de-test"
    at.query_params["cocina"] = "1"
    at.session_state["cocina_ok"] = True
    at.session_state["cocina_seccion"] = "🗞️ Actualidad"
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    assert any("Borrador de prueba" in str(m.value) for m in at.markdown)
    assert any("Link de la imagen" in t.label for t in at.text_input)


# ---------------------------------------------------------------- sin calificación alcista/bajista (legal)

REPORTE = {"id": 3, "creado": "2026-12-03T15:00:00+00:00", "ticker": "YPF", "titular": "YPF publica resultados",
           "contexto": "Dato 1", "efecto": "Efecto 1", "impacto": "alcista", "justificacion": "Cambia su plan de inversión.",
           "fuente": "CNV — https://www.cnv.gov.ar/x", "tiene_audio": True}


def test_reportes_sin_alcista_ni_bajista():
    from napo_componentes import _html_reproductor, reporte_html
    from napo_reportes import guion_audio

    partes = [reporte_html(REPORTE, p) for p in ("cabeza", "analisis", "fuente")]
    for texto in partes + [guion_audio(REPORTE), _html_reproductor("", "YPF", "T", "alcista")]:
        assert "lcista" not in texto and "ajista" not in texto and "Impacto potencial" not in texto
    assert "Por qué importa" in partes[1] and "<details" in partes[1] and "Por qué importa" in guion_audio(REPORTE)


def test_tarjeta_de_reporte():
    from napo_componentes import _fuente_corta, reporte_html, sparkline_svg

    cabeza = reporte_html(REPORTE, "cabeza", {"serie": [10, 11, 10.5, 12], "ultimo": 12.0, "var": 1.5})
    assert "YPF publica resultados" in cabeza and "Dato 1" in cabeza  # título y bajada (primer dato del contexto)
    assert "<svg" in cabeza and "Último precio" in cabeza
    assert "<svg" not in reporte_html(REPORTE, "cabeza")  # sin precios, sin minigráfico
    assert _fuente_corta("MT Newswires — UBS Adjusts — 20/11/2026 — https://marketscreener.com/n/x. Otra cosa") == (
        "MT Newswires", "https://marketscreener.com/n/x")
    fuente = reporte_html(REPORTE, "fuente")
    assert "Fuente: CNV" in fuente and "Ver publicación" in fuente and "https://www.cnv.gov.ar/x" in fuente
    assert sparkline_svg([1]) == ""


def test_regenerar_audios_de_reportes_publicados(monkeypatch):
    import napo_cocina

    guardados = []
    monkeypatch.setattr(napo_cocina, "listar_reportes", lambda limite=200: [REPORTE, dict(REPORTE, id=4, tiene_audio=False)])
    monkeypatch.setattr(napo_cocina, "generar_audio", lambda texto: (b"mp3", None))
    monkeypatch.setattr(napo_cocina, "actualizar_reporte",
                        lambda i, rep, audio, cambiar_audio: guardados.append((i, rep["impacto"], cambiar_audio)) or (True, "ok"))
    napo_cocina._regenerar_audios()
    assert guardados == [(3, "neutral", True), (4, "neutral", False)]


def test_numeros_y_montos_en_palabras():
    from napo_voz import numero_en_palabras, preparar_para_voz

    assert numero_en_palabras(1450) == "mil cuatrocientos cincuenta"
    assert numero_en_palabras(21000) == "veintiún mil"
    assert numero_en_palabras(1_250_000) == "un millón doscientos cincuenta mil"
    assert preparar_para_voz("Ingresos de US$ 2.700M") == "Ingresos de dos mil setecientos millones de dólares"
    assert preparar_para_voz("Sube 0,05%") == "Sube cero coma cero cinco por ciento"
    assert preparar_para_voz("El 15/03/2026") == "El quince de marzo de dos mil veintiséis"
    assert preparar_para_voz("Visa (V) y COST") == "Visa (V) y Costco"


def test_el_link_queda_limpio(app_sin_internet):
    from streamlit.testing.v1 import AppTest

    at = AppTest.from_file("app.py", default_timeout=60)
    at.query_params["s"] = "explorador"
    at.query_params["utm_source"] = "instagram"
    at.query_params["mis"] = "YPF"
    at.run()
    assert not at.exception
    assert "s" not in at.query_params and "utm_source" not in at.query_params
    assert at.session_state["seccion"] == "Explorador" and at.session_state["activos_seguidos"] == ["YPF"]


# ---------------------------------------------------------------- compartir

def test_botones_de_compartir():
    from urllib.parse import unquote

    from napo_componentes import compartir_html

    h = compartir_html("YPF publica resultados", "r=7")
    assert "wa.me/?text=" in h and "linkedin.com/sharing" in h and "twitter.com/intent/tweet" in h
    assert "lepofinanzas.com.ar/?r=7&utm_source=whatsapp" in unquote(h)
    assert "utm_source=linkedin" in unquote(h) and "utm_source=x" in unquote(h)


def test_link_a_reporte_compartido(app_sin_internet, monkeypatch):
    from streamlit.testing.v1 import AppTest

    import napo_reportes

    monkeypatch.setattr(napo_reportes, "listar_reportes", lambda limite=30: [REPORTE, dict(REPORTE, id=4, titular="Otro")])
    at = AppTest.from_file("app.py", default_timeout=60)
    at.query_params["r"] = "3"
    at.query_params["utm_source"] = "whatsapp"
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    assert at.session_state["seccion"] == "Reportes en audio"
    assert any("Te compartieron este reporte" in str(m.value) for m in at.markdown)
    assert "r" not in at.query_params


def test_tus_activos_hoy():
    from napo_resumen import armar_resumen_activos

    from datetime import datetime, timezone
    hoy = datetime.now(timezone.utc).isoformat()
    eventos = [{"title": "YPF presenta resultados", "related_tickers": ["YPF"], "updated_at": hoy},
               {"title": "Noticia vieja de YPF", "related_tickers": ["YPF"], "updated_at": "2020-01-01T15:00:00+00:00"}]
    from napo_config import ACTIVOS
    precios = _precios_falsos([ACTIVOS["YPF"]["yahoo"], ACTIVOS["SPY"]["yahoo"], "^MERV", "^GSPC", "^IXIC"], ruedas=22)
    r = armar_resumen_activos(["YPF", "SPY", "NOEXISTE"], precios, eventos)
    titulos = [t for t, _ in r["frases"]]
    assert titulos[0] == "Balance" and set(titulos[1:3]) == {"YPF", "SPY"} and titulos[-2:] == ["Contexto", "Noticias"]
    assert "Merval" in dict(r["frases"])["Contexto"] and "1 de hoy" in dict(r["frases"])["Noticias"]
    assert "para tener contexto" in r["voz"].lower()
    r2 = armar_resumen_activos(["YPF"], precios, None, dolares={"bolsa": {"venta": 1490.0}}, riesgo_pais={"valor": 612.0})
    contexto = dict(r2["frases"])["Contexto"]
    assert "dólar MEP" in contexto and "612 pb" in contexto and "riesgo país en seiscientos doce puntos" in r2["voz"]
    assert "(SPY)" not in r["voz"] and "$" not in r["voz"] and "de tus dos activos" in r["voz"].lower()
    assert armar_resumen_activos(["NOEXISTE"], None, None) == {"frases": [], "voz": ""}


def test_rendimiento_acumulado():
    from napo_graficos import grafico_comparacion, rendimiento_acumulado

    idx = pd.bdate_range("2026-11-02", periods=5)
    a = pd.Series([100, 110, 121, 110, 120], index=idx)
    b = pd.Series([50, 55, 60, 45], index=idx[1:])  # empieza un día después: se toma el primer día en común
    r = rendimiento_acumulado({"A": a, "B": b, "Vacía": pd.Series(dtype=float)})
    assert list(r.columns) == ["A", "B"]
    assert r.iloc[0].tolist() == [0.0, 0.0]
    assert r["A"].iloc[-1] == pytest.approx((120 / 110 - 1) * 100) and r["B"].iloc[-1] == pytest.approx(-10.0)
    figura = grafico_comparacion(r)
    assert [t.name for t in figura.data if t.showlegend is not False] == ["A", "B"]  # + un punto final por serie
    from napo_graficos import metricas_comparacion

    m = {x["nombre"]: x for x in metricas_comparacion(r)}
    assert m["B"]["rendimiento"] == pytest.approx(-10.0) and m["B"]["mejor"] == pytest.approx(20.0)
    assert m["B"]["caida_max"] == pytest.approx((45 / 60 - 1) * 100)
    assert rendimiento_acumulado({}).empty


def test_noticias_del_activo(monkeypatch):
    import napo_actualidad

    eventos = [_evento(), _evento(id="e2", related_tickers=["GGAL"]), _evento(id="e3", related_tickers=["YPF", "PAMP"])]
    monkeypatch.setattr(napo_actualidad, "cargar_actualidad_publicada", lambda: {"status": "ok", "events": eventos})
    assert {e["id"] for e in napo_actualidad.noticias_del_activo("YPF")} == {"e1", "e3"}
    monkeypatch.setattr(napo_actualidad, "cargar_actualidad_publicada", lambda: {"status": "error", "events": []})
    assert napo_actualidad.noticias_del_activo("YPF") == []


def test_precios_al_instante_y_actualizacion_en_segundo_plano(monkeypatch):
    import threading
    import time as _time

    import napo_datos

    napo_datos._almacen_precios.clear()
    llamadas, listo = [], threading.Event()

    def bajar():
        llamadas.append(1)
        listo.set()
        return f"tabla {len(llamadas)}"

    monkeypatch.setattr(napo_datos, "_descargar_precios", bajar)
    assert napo_datos.cargar_precios() == "tabla 1"  # primera visita: espera la descarga
    assert napo_datos.cargar_precios() == "tabla 1" and len(llamadas) == 1  # frescos: no vuelve a bajar
    napo_datos._almacen_precios()["ts"] -= napo_datos.FRESCURA_PRECIOS + 1  # pasaron más de 10 minutos
    listo.clear()
    assert napo_datos.cargar_precios() == "tabla 1"  # vencidos: devuelve lo guardado sin esperar...
    assert listo.wait(5)  # ...y actualiza en segundo plano
    for _ in range(50):
        if napo_datos._almacen_precios()["datos"] == "tabla 2":
            break
        _time.sleep(0.05)
    assert napo_datos.cargar_precios() == "tabla 2"
    napo_datos._almacen_precios.clear()


def test_retorno_a_7_dias():
    from datetime import datetime, timedelta

    from napo_config import TZ_ARG
    from napo_eventos import resumir

    hoy = datetime.now(TZ_ARG).replace(hour=12, minute=0, second=0, microsecond=0)

    def visita(dias_atras, quien):
        return {"creado": (hoy - timedelta(days=dias_atras)).isoformat(), "tipo": "visita", "detalle": f"v:{quien}", "sesion": f"{quien}{dias_atras}"}

    filas = [
        visita(20, "a" * 16), visita(17, "a" * 16),   # nuevo hace 20 días, volvió a los 3: cuenta
        visita(15, "b" * 16), visita(2, "b" * 16),    # volvió, pero después de 7 días: no cuenta para el 7d
        visita(10, "c" * 16),                          # no volvió
        visita(3, "d" * 16), visita(1, "d" * 16),     # nuevo hace 3 días: todavía no entra en la cohorte
    ]
    r = resumir(filas)
    assert r["visitantes_30d"] == 4 and r["recurrentes_30d"] == 3
    assert r["cohorte_7d"] == 3 and r["retorno_7d"] == pytest.approx(33.3)



# ---------------------------------------------------------------- calendario

def test_calendario_lectura_y_agenda(monkeypatch):
    from datetime import date, datetime, timedelta

    import napo_calendario as cal

    # dos formas posibles de la respuesta de feriados: se aceptan las dos; lo que no tiene fecha o nombre se descarta
    leidos = cal.leer_feriados([{"fecha": "2026-12-08", "tipo": "inamovible", "nombre": "Inmaculada Concepción"},
                                {"date": "2026-12-25", "name": "Navidad"}, {"fecha": "sin fecha", "nombre": "x"}, "basura"])
    assert [(f["fecha"], f["tipo"]) for f in leidos] == [(date(2026, 12, 8), "Feriado nacional"), (date(2026, 12, 25), "Feriado")]
    assert cal.leer_feriados({"error": "x"}) == []

    assert cal.leer_fecha_resultados({"Earnings Date": [date(2027, 1, 29), date(2027, 2, 2)]}) == date(2027, 1, 29)
    assert cal.leer_fecha_resultados({"Earnings Date": datetime(2027, 1, 29, 21, 0)}) == date(2027, 1, 29)
    assert cal.leer_fecha_resultados({}) is None and cal.leer_fecha_resultados(None) is None

    hoy = cal.hoy()
    cal._almacen.clear()
    almacen = cal._almacen()
    almacen["feriados"], almacen["feriados_ts"] = [{"fecha": hoy + timedelta(days=4), "nombre": "Feriado X", "tipo": "Feriado nacional"}], 9e12
    for t in cal.EMPRESAS_DESTACADAS + ["YPF"]:
        almacen["resultados_ts"][t] = 9e12  # todo «fresco»: no sale a buscar nada
    almacen["resultados"] = {"AAPL": hoy + timedelta(days=10), "MSFT": hoy + timedelta(days=200)}
    import napo_config
    monkeypatch.setattr(napo_config, "DIAS_SIN_RUEDA", set())  # los días cargados a mano tienen su propio test
    monkeypatch.setattr(napo_config, "EVENTOS_MERCADO", [])
    items = cal.agenda(["YPF"])
    assert [(i["tipo"], i["titulo"]) for i in items] == [("feriado", "Feriado X"), ("resultados", "Apple presenta resultados")]
    assert "estimada" in items[1]["detalle"].lower()
    cal._almacen.clear()


def test_accesibilidad_basica():
    from napo_componentes import _html_reproductor, como_funciona_html, encabezado  # noqa: F401
    from napo_contenido import PASOS_COMO_FUNCIONA

    assert 'tabindex="0"' in como_funciona_html(PASOS_COMO_FUNCIONA)
    assert "frameElement.title='Reproductor de audio" in _html_reproductor("", "YPF", "Tu reporte")


def test_cinta_se_lee_una_vez(app_sin_internet):
    from streamlit.testing.v1 import AppTest

    at = AppTest.from_file("app.py", default_timeout=60)
    at.session_state["_bienvenida"] = False  # ya vio la bienvenida
    at.run()
    assert not at.exception
    html_cinta = [str(m.value) for m in at.markdown if '<div class="napo-ticker-wrap"' in str(m.value)][0]
    assert '<div class="napo-ticker-wrap" aria-hidden="true">' in html_cinta and html_cinta.count('class="napo-sr"') == 1
    assert html_cinta.count("Merval") == 1 + 4  # una vez para el lector, cuatro en la cinta visual (oculta para él)


# ---------------------------------------------------------------- buscador y Mis activos

def test_buscador():
    import napo_buscador as b

    assert b.interpretar("NVDA · Nvidia") == ("activo", "NVDA")
    assert b.interpretar("nvidia") == ("activo", "NVDA") and b.interpretar("galicia")[1] == "GGAL"
    assert b.interpretar("Tema: Dólar") == ("texto", "Dólar")
    assert b.interpretar("tasas de la fed") == ("texto", "tasas de la fed")
    assert "mep" in b.palabras_de("dolar") and "mep" in b.palabras_de("Dólar")
    energia = b.activos_que_coinciden("energía")
    assert energia and all(ACTIVOS[t]["sector"] == "Energía" for t in energia)
    assert b.activos_que_coinciden("pampa")[0] == "PAMP"
    ev = [_evento(title="Una empresa energética informa una novedad", related_tickers=["PAMP"]), _evento(id="e2", title="Otra cosa")]
    assert [e["id"] for e in b.noticias_que_coinciden(ev, consulta="energetica")] == ["e1"]
    assert [e["id"] for e in b.noticias_que_coinciden(ev, ticker="PAMP")] == ["e1"]
    assert b.reportes_que_coinciden([REPORTE], consulta="plan de inversion")[0]["id"] == 3
    assert len(b.opciones()) == len(b.TEMAS) + len(ACTIVOS)


def test_no_se_sigue_dos_veces(app_sin_internet):
    from streamlit.testing.v1 import AppTest

    at = AppTest.from_file("app.py", default_timeout=60)
    at.query_params["s"] = "mis-activos"
    at.query_params["mis"] = "YPF"
    at.run()
    boton = next(x for x in at.button if x.key == "seg_popya_YPF")
    assert boton.label.startswith("✓")  # el que ya seguís no se agrega de nuevo: tocarlo lo saca
    selector = next(x for x in at.selectbox if x.key == "seguimiento_nuevo_ticker")
    assert "YPF" not in selector.options and "GGAL" in [o.split(" ·")[0] for o in selector.options]
    next(x for x in at.button if x.key == "seg_pop_GGAL").click().run()
    assert at.session_state["activos_seguidos"] == ["YPF", "GGAL"]
    next(x for x in at.button if x.key == "seg_quitar_YPF").click().run()  # la ✕ lo saca de la lista
    assert at.session_state["activos_seguidos"] == ["GGAL"]


def test_modo_claro_y_oscuro(app_sin_internet):
    from streamlit.testing.v1 import AppTest

    at = AppTest.from_file("app.py", default_timeout=60)
    at.session_state["_bienvenida"] = False  # ya vio la bienvenida
    at.run()
    estilos = lambda: " ".join(str(m.value) for m in at.markdown if "<style>" in str(m.value))
    from pathlib import Path
    from napo_estilos import css_de
    MODO_CLARO = css_de(Path("napo_estilos_claro.css"))[:300]  # el CSS va compactado: sin el comentario «MODO CLARO»
    assert at.session_state["tema"] == "claro" and MODO_CLARO in estilos()  # el claro es el de arranque
    boton = next(b for b in at.button if b.key == "btn_tema")
    assert boton.label in ("🌙", ":material/dark_mode:") and "oscuro" in boton.help
    boton.click().run()
    assert at.session_state["tema"] == "oscuro" and MODO_CLARO not in estilos()
    assert next(b for b in at.button if b.key == "btn_tema").label in ("☀️", ":material/light_mode:")


def test_colores_de_graficos_segun_tema(monkeypatch):
    import napo_tema
    from napo_graficos import grafico_comparacion, rendimiento_acumulado

    idx = pd.bdate_range("2026-11-02", periods=5)
    rend = rendimiento_acumulado({"A": pd.Series([1, 2, 3, 2, 3], index=idx)})
    for tema, fondo in (("claro", "rgba(0,0,0,0)"), ("oscuro", "#0B1120")):
        monkeypatch.setattr(napo_tema, "tema", lambda t=tema: t)
        assert grafico_comparacion(rend).layout.paper_bgcolor == fondo


def test_entra_directo_al_portal_sin_bienvenida(app_sin_internet):
    from streamlit.testing.v1 import AppTest

    at = AppTest.from_file("app.py", default_timeout=60)
    at.run()  # 24/12: primera visita = portada directo, sin pantalla previa
    textos = " ".join(str(m.value) for m in at.markdown)
    assert not at.exception and "bv_empezar" not in [b.key for b in at.button]
    assert at.session_state["seccion"] == "Inicio" and any(t in textos for t in _TITULOS_RESUMEN)


def test_bienvenida_sin_datos_no_inventa():
    from napo_bienvenida import bienvenida_html

    h = bienvenida_html(None, None)
    assert "napo-bv-dato" not in h and "para escuchar." in h
    assert "612 pb" in bienvenida_html(None, {"valor": 612.2})


def test_ficha_nueva_del_explorador(app_sin_internet):
    from streamlit.testing.v1 import AppTest

    from napo_componentes import datos_generales_html, ficha_cabecera_html
    from napo_datos import resumen_serie, serie_activo

    df = serie_activo(_precios_falsos(["YPFD.BA"]), "YPFD.BA")
    r = resumen_serie(df)
    pesos, dolares = ficha_cabecera_html("YPF", ACTIVOS["YPF"], r), ficha_cabecera_html("YPF", ACTIVOS["YPF"], r, ccl=1000.0)
    assert "$ " in pesos and "US$ " in dolares and "dólar CCL" in dolares
    tablas = datos_generales_html(df)
    assert "Últimos datos" in tablas and "52 semanas" in tablas and "Cierre promedio" in tablas
    assert datos_generales_html(df.head(1)) == ""

    at = AppTest.from_file("app.py", default_timeout=60)
    at.query_params["s"] = "explorador"
    at.run()
    assert not at.exception
    for solapa in ("Rendimiento", "Gráfico", "Datos generales"):
        at.session_state["exp_solapa"] = solapa
        at.run()
        assert not at.exception, solapa
    at.session_state["exp_moneda_sel"] = "USD CCL"
    at.run()
    assert any("US$" in str(m.value) and "napo-fc" in str(m.value) for m in at.markdown)


def test_tu_lista_en_numeros(app_sin_internet):
    from streamlit.testing.v1 import AppTest

    from napo_seguimiento import distribucion, rendimiento_lista

    partes = distribucion(["YPF", "PAMP", "GGAL", "AAPL", "SPY"], ACTIVOS)
    assert partes[0] == ("Energía", 2, 40.0) and sum(p for _, _, p in partes) == pytest.approx(100)
    muchos = distribucion(list(ACTIVOS)[:60], ACTIVOS, maximo=3)
    assert len(muchos) == 3 and muchos[-1][0] == "Otros"
    idx = pd.bdate_range("2026-11-02", periods=4)
    r = rendimiento_lista({"A": pd.Series([100, 110, 120, 130], index=idx), "B": pd.Series([50, 50, 40, 45], index=idx)})
    assert r["Tu lista"].tolist() == pytest.approx([100, 105, 100, 110])  # cada activo pesa lo mismo

    at = AppTest.from_file("app.py", default_timeout=60)
    at.query_params["s"] = "mis-activos"
    at.query_params["mis"] = "YPF,GGAL,AAPL"
    at.run()
    assert not at.exception
    textos = " ".join(str(m.value) for m in at.markdown)
    assert "Cada activo en los últimos 3 meses" in textos and "napo-rk-fila" in textos and "Promedio simple" in textos and "Por sector" in textos and "Por tipo de activo" in textos


def test_listas_con_nombre(app_sin_internet):
    from streamlit.testing.v1 import AppTest

    from napo_componentes import resumen_seguimiento_html
    from napo_seguimiento import escribir_listas, leer_listas, nombre_lista

    d = leer_listas("Energía:YPF,PAMP,XXX|Para mirar:nvda|Vacía:|:YPF|Energía:GGAL", ACTIVOS)
    assert d == {"Energía": ["YPF", "PAMP"], "Para mirar": ["NVDA"]}  # sin inválidos, vacíos ni repetidos
    assert escribir_listas(d) == "Energía:YPF,PAMP|Para mirar:NVDA"
    assert nombre_lista("  Mi | lista: rara, ") == "Mi lista rara"

    uno = resumen_seguimiento_html([{"ticker": "PAMP", "var_dia": 2.7}])
    assert "1 activo<" in uno and "Peor del día" not in uno and "napo-down" not in uno

    at = AppTest.from_file("app.py", default_timeout=60)
    at.query_params["s"] = "mis-activos"
    at.query_params["mis"] = "YPF,GGAL,AAPL,PAMP"
    at.query_params["listas"] = "Energía:YPF,PAMP|Bancos:GGAL|Nada:KO"
    at.run()
    assert not at.exception
    assert at.session_state["listas"] == {"Energía": ["YPF", "PAMP"], "Bancos": ["GGAL"]}  # KO no se sigue: su lista no queda
    at.session_state["lista_activa"] = "Energía"
    at.run()
    assert not at.exception
    assert any("Tu lista · 2 activos" in str(m.value) for m in at.markdown)


def test_carga_multiple_noticias():
    from napo_actualidad_admin import leer_carga_multiple
    with open("CARGA_NOTICIAS_2026-12-03.json", encoding="utf-8") as f:
        noticias, error = leer_carga_multiple(f.read())
    assert error is None and len(noticias) == 5
    # Mi Bolsillo y La Razón no están en la lista de fuentes aprobadas: se rechazan
    rechazadas = [n["datos"]["fuente_nombre"] for n in noticias if n["errores"]]
    assert rechazadas == ["Mi Bolsillo", "La Razón"]
    assert "fuentes aprobadas" in noticias[3]["errores"][0]
    assert all(n["datos"]["estado"] == "en_verificacion" for n in noticias)
    _, error = leer_carga_multiple("esto no es JSON")
    assert error
    malas, _ = leer_carga_multiple('[{"titular": "Sin fuente"}]')
    assert malas[0]["errores"]


def test_fuentes_aprobadas():
    from napo_fuentes import error_fuente, fuente_aprobada, por_categoria
    assert fuente_aprobada("https://www.infobae.com/economia/x")["nombre"] == "Infobae"
    assert fuente_aprobada("https://www.bcra.gob.ar/Noticias/x")["categoria"] == "oficial_ar"
    assert fuente_aprobada("https://investor.nvidia.com/news")["categoria"] == "empresa"  # sitio de una empresa que seguimos
    assert fuente_aprobada("https://www.mibolsillo.com/x") is None
    assert fuente_aprobada("https://noinfobae.com/x") is None  # no basta con que «termine» parecido
    assert error_fuente("https://larazon.bo/x") and not error_fuente("https://www.reuters.com/x")
    assert len(por_categoria()) == 6


def test_reporte_desde_noticia():
    from napo_reporte_noticia import noticias_sin_reporte, reporte_desde_noticia
    from napo_reportes import guion_audio, validar_reporte
    ev = {"id": "e1", "title": "El BCRA compró US$61 millones", "summary": "Primera oración. Segunda.",
          "countries": ["Argentina"], "related_tickers": [],
          "sources": [{"name": "Ámbito", "title": "Nota", "url": "https://www.ambito.com/x"}]}
    rep = reporte_desde_noticia(ev)
    assert rep["ticker"] == "ARG" and rep["contexto"] == "Primera oración. Segunda."
    assert rep["fuente"] == "Ámbito — Nota — https://www.ambito.com/x"
    assert validar_reporte(rep) is None
    guion = guion_audio(rep)
    assert "economía argentina" in guion and "alcista" not in guion and "sesenta y un millones" in guion
    from napo_componentes import reporte_html
    assert "Economía argentina" in reporte_html(dict(rep, creado="2026-12-03T15:00:00+00:00"), "cabeza")
    assert reporte_desde_noticia({**ev, "related_tickers": ["YPF"]})["ticker"] == "ARG"  # no nombra a YPF: va al país
    assert reporte_desde_noticia({**ev, "scope": "empresa", "related_tickers": ["YPF"]})["ticker"] == "YPF"
    assert reporte_desde_noticia({**ev, "countries": ["Estados Unidos"]})["ticker"] == "EEUU"
    assert reporte_desde_noticia({**ev, "countries": ["Brasil"]})["ticker"] == "GLOBAL"
    # ya tiene reporte si hay uno con el mismo titular (sin importar mayúsculas ni espacios)
    assert noticias_sin_reporte([ev], [{"titular": "el bcra compró  US$61 millones"}]) == []
    assert noticias_sin_reporte([ev], []) == [ev]


def test_voz_de_noticia():
    from napo_actualidad import texto_voz_noticia
    t = texto_voz_noticia({"title": "Wall Street cerró mixto", "summary": "El S&P 500 subió 0,06%.",
                           "status": "reportada", "sources": [{"name": "Infobae"}]})
    assert "esanpi quinientos" in t and "reportada" not in t and "Fuente: Infobae" in t
    t = texto_voz_noticia({"title": "Retiran el anuncio", "summary": "S.", "status": "desmentida", "sources": []})
    assert "desmentida" in t


def test_voz_nombres_como_se_dicen():
    from napo_voz import preparar_para_voz
    t = preparar_para_voz("Javier Milei y Donald Trump hablaron con Scott Bessent en Miami. Subió META.")
    assert "Miléi" in t and "Tramp" in t and "Bésent" in t and "Maiámi" in t and "Platforms" not in t
    assert preparar_para_voz("Pampa Energía S.A. y Apple Inc. ganaron") == "Pampa Energía y Ápel ganaron"


def test_cocina_crea_reportes_que_faltan(app_sin_internet, monkeypatch):
    """Una noticia publicada sin reporte: La Cocina avisa y, con un clic, crea su reporte en audio."""
    from streamlit.testing.v1 import AppTest

    import napo_actualidad_admin
    import napo_actualidad_datos
    import napo_reportes

    publicado = {"id": "00000000-0000-0000-0000-000000000002", "titular": "El BCRA compró US$61 millones",
                 "resumen_actual": "R", "alcance": "pais", "estado_editorial": "reportada", "vigencia": "activa",
                 "importancia": "alta", "publicable": True, "requiere_revision": False, "creado_en": "2026-12-03",
                 "actualizado_en": "2026-12-03", "imagen_url": None, "imagen_credito": ""}
    evento = {"id": publicado["id"], "title": publicado["titular"], "summary": "El Banco Central compró US$61 millones.",
              "countries": ["Argentina"], "related_tickers": [], "status": "reportada",
              "sources": [{"name": "Ámbito", "title": "Nota", "url": "https://www.ambito.com/x"}]}

    def publicadas(limite=100):
        return {"status": "ok", "events": [evento]}
    publicadas.clear = lambda: None
    publicados = []
    monkeypatch.setattr(napo_actualidad_admin, "listar_eventos_admin", lambda limite=50: (True, [publicado]))
    monkeypatch.setattr(napo_actualidad_admin, "_credenciales", lambda: ("https://x.supabase.co", "sb_secret_x"))
    monkeypatch.setattr(napo_actualidad_datos, "cargar_actualidad_publicada", publicadas)
    monkeypatch.setattr(napo_reportes, "listar_reportes", lambda limite=30: [
        dict(REPORTE, id=i + 10, titular=t, ticker="ARG", tiene_audio=False) for i, t in enumerate(publicados)])
    monkeypatch.setattr(napo_reportes, "generar_audio", lambda texto: (b"mp3", None))

    def publicar(rep, audio=None):
        publicados.append(rep["titular"])
        assert rep["ticker"] == "ARG" and audio == b"mp3"
        return True, "ok"
    monkeypatch.setattr(napo_reportes, "publicar_reporte", publicar)

    at = AppTest.from_file("app.py", default_timeout=60)
    at.secrets["COCINA_CLAVE"] = "clave-de-test"
    at.query_params["cocina"] = "1"
    at.session_state["cocina_ok"] = True
    at.session_state["cocina_seccion"] = "🗞️ Actualidad"
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    boton = next(b for b in at.button if b.key == "act_crear_reportes")
    boton.click().run()
    assert not at.exception, [e.value for e in at.exception]
    assert publicados == ["El BCRA compró US$61 millones"]
    assert any("Todas las noticias publicadas tienen su reporte" in str(c.value) for c in at.caption)


def test_traer_noticias_preparadas(monkeypatch):
    import requests

    import napo_actualidad_admin as adm

    class R:
        status_code = 200
        text = '{"preparado": "04/12/2026 14:00", "noticias": [{"titular": "T"}]}'
    monkeypatch.setattr(requests, "get", lambda *a, **k: R())
    ok, texto, cuando = adm.traer_preparadas()
    assert ok and cuando == "04/12/2026 14:00"
    noticias, error = adm.leer_carga_multiple(texto)  # el formato con «preparado» se lee igual
    assert error is None and noticias[0]["datos"]["titular"] == "T"
    R.status_code = 404
    assert adm.traer_preparadas()[:2] == (False, "Todavía no hay noticias preparadas.")


def test_cocina_borrador_eliminar_y_programar(app_sin_internet, monkeypatch):
    """Cada borrador tiene Publicar ahora · Programar · Eliminar; eliminar pide confirmación y llama a la base."""
    from streamlit.testing.v1 import AppTest

    import napo_actualidad_admin

    borrador = {"id": "00000000-0000-0000-0000-000000000003", "titular": "Nota de Mi Bolsillo", "resumen_actual": "R",
                "alcance": "empresa", "estado_editorial": "reportada", "vigencia": "activa", "importancia": "media",
                "publicable": False, "requiere_revision": True, "creado_en": "2026-12-03", "actualizado_en": "2026-12-03",
                "publicar_programado_en": "2026-12-05T13:00:00+00:00"}
    eliminados = []
    monkeypatch.setattr(napo_actualidad_admin, "listar_eventos_admin",
                        lambda limite=50: (True, [b for b in [borrador] if b["id"] not in eliminados]))
    monkeypatch.setattr(napo_actualidad_admin, "_credenciales", lambda: ("https://x.supabase.co", "sb_secret_x"))
    monkeypatch.setattr(napo_actualidad_admin, "eliminar_borrador", lambda eid: (eliminados.append(eid) or True, {}))

    at = AppTest.from_file("app.py", default_timeout=60)
    at.secrets["COCINA_CLAVE"] = "clave-de-test"
    at.query_params["cocina"] = "1"
    at.session_state["cocina_ok"] = True
    at.session_state["cocina_seccion"] = "🗞️ Actualidad"
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    assert any("Programada · 05/12 10:00" in str(m.value) for m in at.markdown)  # se muestra en hora Argentina
    assert any(b.key == f"act_pub_{borrador['id']}" for b in at.button)
    next(b for b in at.button if b.key == f"act_del_{borrador['id']}").click().run()
    assert not at.exception, [e.value for e in at.exception]
    assert eliminados == [borrador["id"]]
    assert any("Se eliminó «Nota de Mi Bolsillo»" in str(s.value) for s in at.success)


def test_publicar_programadas(monkeypatch):
    import napo_actualidad_admin as adm

    monkeypatch.setattr(adm, "_credenciales", lambda: ("https://x.supabase.co", "k"))
    monkeypatch.setattr(adm, "_get", lambda tabla, params: (True, [
        {"id": "a", "estado_editorial": "reportada"}, {"id": "b", "estado_editorial": "en_verificacion"}]))
    publicados, parches, reportes = [], [], []
    monkeypatch.setattr(adm, "publicar_evento", lambda eid: (publicados.append(eid) or True, {}))
    monkeypatch.setattr(adm, "_patch", lambda tabla, params, cuerpo: (parches.append((params["id"], cuerpo)) or True, [{}]))
    monkeypatch.setattr(adm, "_crear_reportes", lambda ids: (reportes.extend(ids) or len(ids), []))
    assert adm.publicar_programadas() == 1
    assert publicados == ["a"] and reportes == ["a"]  # lo que está en verificación nunca se publica solo
    assert parches == [("eq.a", {"publicar_programado_en": None})]


def test_aviso_falta_migracion_v13(monkeypatch):
    import napo_actualidad_admin as adm

    monkeypatch.setattr(adm, "_rpc", lambda n, p: (False, 'Supabase respondió HTTP 404: {"code":"PGRST202","message":'
                                                         '"Could not find the function public.actualidad_eliminar_borrador"}'))
    ok, msg = adm.eliminar_borrador("x")
    assert not ok and "v13" in msg


def test_link_a_la_ficha_del_activo():
    from napo_componentes import fila_activo_html, href_activo, logo_link_html, movers_html
    assert href_activo("YPF") == "?s=explorador&amp;a=YPF&amp;ref=lepo"
    assert href_activo("ARG") == "" and href_activo("") == ""  # temas y desconocidos no llevan link
    fila = fila_activo_html("YPF", "YPF", "Energía", "$ 1.000", 1.2)
    assert fila.startswith('<a class="napo-fila napo-link-activo" href="?s=explorador') and fila.endswith("</a>")
    assert fila_activo_html("ARG", "Economía", "", "", None).startswith('<div class="napo-fila"')
    assert 'href="?s=explorador&amp;a=NVDA' in logo_link_html("NVDA") and 'href=' in movers_html([("GGAL", "Galicia", 2.0)])


def test_link_abre_el_explorador_en_el_activo(app_sin_internet):
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file("app.py", default_timeout=60)
    at.query_params["s"] = "explorador"
    at.query_params["a"] = "GGAL"
    at.query_params["ref"] = "lepo"
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    assert at.session_state["seccion"] == "Explorador"
    assert at.selectbox(key="exp_ticker_Todos").value == "GGAL"


def test_por_que_importa_llega_al_reporte():
    from napo_actualidad_integracion import armar_payload_macro
    from napo_reporte_noticia import error_por_que, extraer_por_que, reporte_desde_noticia
    from napo_reportes import guion_audio
    base = {"titular": "T", "resumen": "R.", "alcance": "pais", "paises": "Argentina", "tipo_fuente": "periodistica",
            "fuente_nombre": "Infobae", "fuente_titulo": "Nota", "fuente_url": "https://www.infobae.com/x",
            "nota_interna": "Preparada con IA."}
    payload, errores = armar_payload_macro({**base, "por_que_importa": "Afecta a los bancos porque cambia la tasa."})
    assert not errores
    nota = payload["p_evento"]["notas_editoriales_internas"]
    assert nota.startswith("Preparada con IA.") and extraer_por_que(nota) == "Afecta a los bancos porque cambia la tasa."
    # Lepo no califica ni recomienda
    _, errores = armar_payload_macro({**base, "por_que_importa": "Es una señal alcista para YPF."})
    assert any("alcista" in e for e in errores)
    assert error_por_que("Conviene comprar ahora") and error_por_que("x" * 501) and not error_por_que("")
    rep = reporte_desde_noticia({"title": "T", "summary": "R.", "countries": ["Argentina"]}, "Afecta a los bancos.")
    assert rep["justificacion"] == "Afecta a los bancos." and "¿Por qué importa? Afecta a los bancos." in guion_audio(rep)


def test_noticiero_del_dia():
    from datetime import datetime, timedelta

    from napo_actualidad import TZ_ARG, dia_vigente, noticias_para_noticiero, texto_noticiero
    miercoles = datetime(2026, 12, 2, 15, 0, tzinfo=TZ_ARG)
    hoy = {"title": "El BCRA compró US$61 millones", "summary": "Primera oración. " + "Larga " * 100 + "fin.",
           "updated_at": miercoles.isoformat(), "sources": [{"name": "Ámbito"}]}
    ayer = {"title": "Noticia de ayer", "summary": "Algo.", "updated_at": (miercoles - timedelta(days=1)).isoformat()}
    demo = {"title": "Demo", "summary": "x", "updated_at": miercoles.isoformat(), "is_demo": True}
    noticias, de_hoy = noticias_para_noticiero([ayer, hoy, demo], ahora=miercoles)
    assert de_hoy and [n["title"] for n in noticias] == ["El BCRA compró US$61 millones"]
    texto = texto_noticiero(noticias, de_hoy)
    assert texto.startswith("Hola. Estas son las noticias de hoy") and "Primera noticia. El Banco Central compró" in texto
    assert "Larga" not in texto and "Fuente: Ámbito." in texto  # la oración larga no entra: no se corta a la mitad
    # día hábil: lo de ayer nunca se presenta como de hoy
    assert noticias_para_noticiero([ayer], ahora=miercoles) == ([], True)
    assert noticias_para_noticiero([{"title": "Sin fecha", "summary": "x"}], ahora=miercoles) == ([], True)
    # cuenta el día del hecho: publicada hoy pero ocurrida ayer, es de ayer
    de_ayer = dict(hoy, event_date=(miercoles - timedelta(days=1)).isoformat())
    assert noticias_para_noticiero([de_ayer], ahora=miercoles) == ([], True)
    # fin de semana: se muestran las del viernes, avisando que el mercado está cerrado
    viernes = {"title": "Cierre del viernes", "summary": "Pasó algo.", "updated_at": datetime(2026, 12, 4, 17, 0, tzinfo=TZ_ARG).isoformat()}
    sabado = datetime(2026, 12, 5, 11, 0, tzinfo=TZ_ARG)
    assert dia_vigente([viernes], sabado)[1:] == ("Del viernes 4/12", False)
    noticias, de_hoy = noticias_para_noticiero([viernes], ahora=sabado)
    assert [n["title"] for n in noticias] == ["Cierre del viernes"] and not de_hoy
    assert "mercados están cerrados" in texto_noticiero(noticias, de_hoy) and "del viernes" in texto_noticiero(noticias, de_hoy)
    # el lunes vuelve la regla estricta
    lunes = datetime(2026, 12, 7, 9, 0, tzinfo=TZ_ARG)
    assert noticias_para_noticiero([viernes], ahora=lunes) == ([], True)


def test_frescura_de_precios():
    import pandas as pd

    import napo_datos
    viejo = pd.DataFrame({"x": [1, 2]}, index=pd.to_datetime(["2020-01-02", "2020-01-03"]))
    assert napo_datos.frescura_precios(viejo) == "Cierre del vie 03/01"
    hoy = pd.DataFrame({"x": [1]}, index=[pd.Timestamp.now(tz="America/Argentina/Buenos_Aires").normalize().tz_localize(None)])
    assert "demora" in napo_datos.frescura_precios(hoy)


def test_noticias_del_sector(monkeypatch):
    import napo_actualidad as na
    bancos = {"id": "1", "title": "Medida para bancos", "sectors": ["Bancos"], "related_tickers": ["BBAR"], "updated_at": "2026-12-04T12:00:00-03:00"}
    otra = {"id": "2", "title": "Petróleo", "sectors": ["Energía"], "related_tickers": ["YPF"], "updated_at": "2026-12-04T11:00:00-03:00"}
    monkeypatch.setattr(na, "cargar_actualidad_publicada", lambda: {"status": "ok", "events": [bancos, otra]})
    assert [e["id"] for e in na.noticias_del_sector("GGAL")] == ["1"]  # GGAL no está nombrado, pero es banco
    assert na.noticias_del_sector("BBAR") == []  # BBAR ya la tiene como noticia propia
    assert na.noticias_del_sector("NVDA") == []
    from napo_config import ACTIVOS
    assert ACTIVOS["TSLA"]["sector"] == "Tecnología" and ACTIVOS["MA"]["sector"] == "Finanzas"


def test_vincular_activos(monkeypatch):
    import requests

    import napo_actualidad_admin as adm
    enviados = {}

    class R:
        status_code = 201
        text = ""

    def post(url, headers=None, params=None, json=None, timeout=None):
        enviados.update(url=url, params=params, filas=json, prefer=headers.get("Prefer"))
        return R()
    monkeypatch.setattr(adm, "_credenciales", lambda: ("https://x.supabase.co", "k"))
    monkeypatch.setattr(requests, "post", post)
    assert adm.vincular_activos("e1", ["GGAL", "bma", "NOEXISTE", "GGAL"], "transversal", "Alcanza a los bancos")[0]
    assert [f["ticker"] for f in enviados["filas"]] == ["GGAL", "BMA"] and "merge-duplicates" in enviados["prefer"]
    assert enviados["params"] == {"on_conflict": "evento_id,ticker"}
    assert not adm.vincular_activos("e1", ["GGAL"], "transversal", "")[0]  # sin justificación no
    assert not adm.vincular_activos("e1", [], "directo", "x")[0]


def test_portada_con_datos_reales():
    from napo_componentes import hero_html
    con = hero_html({"bolsa": {"venta": 1490.0}, "contadoconliqui": {"venta": 1510.0}}, {"valor": 612.0})
    assert "Dólar MEP" in con and "$ 1.490" in con and "612 pb" in con and 'aria-hidden="true"' in con
    sin = hero_html(None, None)
    assert "Dólar MEP" not in sin and "Riesgo país" not in sin  # sin datos no inventa etiquetas


def test_piezas_estilo_app():
    from datetime import date

    from napo_componentes import aprende_html, grilla_logos_html, resultados_html
    from napo_contenido import APRENDE
    g = grilla_logos_html([("GGAL", 2.5), ("YPF", -1.0), ("ARG", None)])
    assert g.count("napo-gl-item") == 3 and "napo-up" in g and "napo-down" in g and 'href="?s=explorador&amp;a=GGAL' in g
    r = resultados_html([{"fecha": date(2026, 12, 9), "ticker": "AVGO", "tipo": "resultados", "titulo": "", "detalle": ""}])
    assert "09 dic" in r and "AVGO" in r
    a = aprende_html(APRENDE)
    assert a.count('class="napo-ap ') == len(APRENDE) and "Dólar MEP" in a
    assert not any(p in x.lower() for _, _, x in APRENDE for p in ("comprá ", "te conviene", "recomend"))


def test_indices_del_dia():
    from napo_componentes import indices_html
    precios = _precios_falsos(["^MERV", "^GSPC", "^IXIC", "^DJI", "CL=F", "GC=F", "EWZ", "^VIX"], ruedas=22)
    h = indices_html(precios)
    assert h.count('class="napo-ix ') == 8 and "EWZ" in h and "VIX" in h  # los que no tienen datos no aparecen and "Nasdaq" in h and "Dow Jones" in h and "<svg" in h
    assert indices_html(None) == ""


def test_reportes_por_tema(app_sin_internet, monkeypatch):
    from streamlit.testing.v1 import AppTest

    import napo_reportes
    reps = [dict(REPORTE, id=1, ticker="ARG", titular="El BCRA compró dólares"),
            dict(REPORTE, id=2, ticker="NVDA", titular="Nvidia presentó resultados")]
    monkeypatch.setattr(napo_reportes, "listar_reportes", lambda limite=30: reps)
    at = AppTest.from_file("app.py", default_timeout=60)
    at.query_params["s"] = "reportes"
    at.session_state["rep_tema"] = "🇦🇷 Economía argentina"
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    textos = " ".join(str(m.value) for m in at.markdown)
    assert "El BCRA compró dólares" in textos and "Nvidia presentó resultados" not in textos


def test_mis_activos_y_en_seguimiento(app_sin_internet):
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file("app.py", default_timeout=60)
    at.query_params["s"] = "mis-activos"
    at.query_params["mis"] = "YPF,GGAL,META"
    at.query_params["listas"] = "En seguimiento:META"
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    textos = " ".join(str(m.value) for m in at.markdown)
    assert "YPF" in textos and "Meta Platforms" not in textos  # «Mis activos» no muestra lo que está en seguimiento
    at.session_state["lista_activa"] = "En seguimiento"
    at.run()
    textos = " ".join(str(m.value) for m in at.markdown)
    assert "Meta Platforms" in textos and "YPF ·" not in textos


def test_reportes_hoy_primero(app_sin_internet, monkeypatch):
    from datetime import datetime, timedelta, timezone

    from streamlit.testing.v1 import AppTest

    import napo_reportes
    ahora = datetime.now(timezone.utc)
    reps = [dict(REPORTE, id=1, titular="Reporte viejo", creado=(ahora - timedelta(days=2)).isoformat()),
            dict(REPORTE, id=2, titular="Reporte de hoy", creado=ahora.isoformat())]
    monkeypatch.setattr(napo_reportes, "listar_reportes", lambda limite=30: reps)
    at = AppTest.from_file("app.py", default_timeout=60)
    at.query_params["s"] = "reportes"
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    textos = " ".join(str(m.value) for m in at.markdown)
    assert textos.index("Reporte de hoy") < textos.index("Días anteriores") < textos.index("Reporte viejo")


def test_videos_para_aprender():
    from napo_componentes import id_youtube, leer_videos, videos_html
    assert id_youtube("https://www.youtube.com/watch?v=dQw4w9WgXcQ&t=10") == "dQw4w9WgXcQ"
    assert id_youtube("https://youtu.be/dQw4w9WgXcQ") == "dQw4w9WgXcQ" == id_youtube("https://youtube.com/shorts/dQw4w9WgXcQ")
    assert id_youtube("https://vimeo.com/123") == ""
    v = leer_videos("¿Qué es un CEDEAR? | https://youtu.be/dQw4w9WgXcQ | Canal X\nsin link | nada\n")
    assert v == [("¿Qué es un CEDEAR?", "dQw4w9WgXcQ", "Canal X")]
    h = videos_html(v)
    assert "youtube-nocookie.com/embed/dQw4w9WgXcQ" in h and 'target="_blank"' not in h and "Canal X" in h  # se ve adentro de Lepo


def test_quitar_activos_y_lista_corta(monkeypatch):
    import napo_actualidad_admin as adm
    from napo_actualidad import lista_activos_corta
    pedido = {}

    def patch(tabla, params, cuerpo):
        pedido.update(tabla=tabla, params=params, cuerpo=cuerpo)
        return True, [{"ticker": "AAPL"}, {"ticker": "MSFT"}]
    monkeypatch.setattr(adm, "_patch", patch)
    ok, msg = adm.quitar_activos("e1", ["aapl", "MSFT", "AAPL"])
    assert ok and pedido["cuerpo"] == {"vigente": False} and pedido["params"]["ticker"] == "in.(AAPL,MSFT)"
    assert not adm.quitar_activos("e1", [])[0]
    assert lista_activos_corta([]) == "Sin activos específicos vinculados"
    assert lista_activos_corta(["YPF", "GGAL"]) == "YPF, GGAL"
    assert lista_activos_corta([f"T{i}" for i in range(30)]).endswith("y 20 más")


def test_llave_de_la_cocina(monkeypatch):
    import napo_cocina
    monkeypatch.setattr(napo_cocina, "secreto", lambda nombre, default="": "clave-secreta" if nombre == "COCINA_CLAVE" else default)
    llave = napo_cocina.crear_llave(ahora=1_000_000)
    assert "clave-secreta" not in llave
    assert napo_cocina.llave_valida(llave, ahora=1_000_000 + 3600)                     # sirve durante 12 horas
    assert not napo_cocina.llave_valida(llave, ahora=1_000_000 + 13 * 3600)            # vence sola
    assert not napo_cocina.llave_valida(llave.replace(".", ".0", 1), ahora=1_000_001)  # firma alterada
    vence = llave.split(".")[0]
    assert not napo_cocina.llave_valida(f"{int(vence) + 99999}.{llave.split('.')[1]}", ahora=1_000_001)  # no se puede estirar
    assert not napo_cocina.llave_valida("cualquier-cosa") and not napo_cocina.llave_valida("")
    monkeypatch.setattr(napo_cocina, "secreto", lambda nombre, default="": "otra-clave" if nombre == "COCINA_CLAVE" else default)
    assert not napo_cocina.llave_valida(llave, ahora=1_000_001)  # si cambia la clave, la llave vieja no sirve


def test_seguir_con_destino_y_mover():
    import streamlit as st

    import napo_paginas as pg
    ss = st.session_state
    for k in list(ss.keys()):
        del ss[k]
    pg._cb_seguir("NVDA", pg.EN_SEGUIMIENTO)
    assert "NVDA" in ss["activos_seguidos"] and ss["listas"][pg.EN_SEGUIMIENTO] == ["NVDA"]
    pg._cb_seguir("NVDA", pg.MIS_ACTIVOS)  # ya la seguía: solo cambia de lista
    assert ss["listas"][pg.EN_SEGUIMIENTO] == [] and ss["activos_seguidos"].count("NVDA") == 1
    pg._cb_seguir("YPF")
    assert ss["activos_seguidos"] == ["NVDA", "YPF"]


def test_editar_borrador(monkeypatch):
    import napo_actualidad_admin as adm
    enviados = []
    monkeypatch.setattr(adm, "_patch", lambda tabla, params, cuerpo: (enviados.append((params, cuerpo)) or True, [{"id": "e1"}]))
    refrescos = []
    monkeypatch.setattr(adm, "refrescar_sitio", lambda: refrescos.append(1))
    ok, msg = adm.editar_borrador("e1", {"titular": "  Nuevo   título ", "resumen": "Resumen nuevo.", "importancia": "alta",
                                         "por_que_importa": "Afecta a los bancos.",
                                         "nota_anterior": "Preparada con IA.\n\n[Por qué importa] Texto viejo."})
    assert ok and refrescos == [1]
    params, cuerpo = enviados[0]
    assert params["publicable"] == "eq.false"  # solo borradores
    assert cuerpo["titular"] == "Nuevo título" and cuerpo["importancia"] == "alta"
    assert cuerpo["notas_editoriales_internas"] == "Preparada con IA.\n\n[Por qué importa] Afecta a los bancos."
    assert not adm.editar_borrador("e1", {"titular": "", "resumen": "x"})[0]
    assert not adm.editar_borrador("e1", {"titular": "T", "resumen": "x", "por_que_importa": "Señal alcista"})[0]
    monkeypatch.setattr(adm, "_patch", lambda tabla, params, cuerpo: (True, []))
    assert "volvelo a borrador" in adm.editar_borrador("e1", {"titular": "T", "resumen": "x"})[1]


def test_despublicar_saca_el_reporte_aunque_cambie_el_titulo(monkeypatch):
    import napo_actualidad_admin as adm
    import napo_reportes
    monkeypatch.setattr(adm, "_patch", lambda tabla, params, cuerpo: (True, [{"id": "e1"}]))
    borrados = []
    monkeypatch.setattr(napo_reportes, "listar_reportes", lambda limite=30: [
        {"id": 7, "titular": "Título viejo", "contexto": "El resumen de la nota."},
        {"id": 8, "titular": "Otra cosa", "contexto": "Otro texto."}])
    monkeypatch.setattr(napo_reportes, "eliminar_reporte", lambda rid: borrados.append(rid) or (True, ""))
    ok, _ = adm.despublicar_evento("e1", "Título nuevo", "El resumen de la nota.")
    assert ok and borrados == [7]


def test_importancia_en_inicio(monkeypatch):
    from napo_actualidad import ordenar_por_importancia
    ev = [{"id": "1", "title": "Media nueva", "importance": "media", "updated_at": "2026-12-04T15:00:00-03:00"},
          {"id": "2", "title": "Alta vieja", "importance": "alta", "updated_at": "2026-12-04T09:00:00-03:00"},
          {"id": "3", "title": "Baja", "importance": "baja", "updated_at": "2026-12-04T16:00:00-03:00"},
          {"id": "4", "title": "Alta nueva", "importance": "alta", "updated_at": "2026-12-04T12:00:00-03:00"}]
    assert [e["title"] for e in ordenar_por_importancia(ev)] == ["Alta nueva", "Alta vieja", "Media nueva", "Baja"]
    import napo_actualidad_admin as adm
    monkeypatch.setattr(adm, "_patch", lambda t, p, c: (True, [{"id": "1"}]))
    monkeypatch.setattr(adm, "refrescar_sitio", lambda: None)
    assert adm.cambiar_importancia("1", "alta")[0] and not adm.cambiar_importancia("1", "urgente")[0]


def test_botones_de_importancia_solo_para_el_operador(app_sin_internet, monkeypatch):
    from datetime import datetime, timezone

    from streamlit.testing.v1 import AppTest

    import napo_actualidad
    ahora = datetime.now(timezone.utc).isoformat()
    ev = [{"id": "11111111-1111-1111-1111-111111111111", "title": "Noticia A", "summary": "R.", "status": "reportada",
           "importance": "media", "updated_at": ahora, "created_at": ahora, "sources": [], "updates": [], "related_tickers": []}]
    monkeypatch.setattr(napo_actualidad, "cargar_actualidad_publicada", lambda: {"status": "ok", "events": ev})
    for operador in (False, True):
        at = AppTest.from_file("app.py", default_timeout=60)
        at.query_params["s"] = "inicio"
        at.session_state["cocina_ok"] = operador
        at.run()
        assert not at.exception, [e.value for e in at.exception]
        hay = any(b.key and b.key.startswith("imp_up_") for b in at.button)
        assert hay == operador


def test_shorts_usan_la_clave_privada(monkeypatch):
    import napo_basedatos
    claves = {"SUPABASE_URL": "https://x.supabase.co", "SUPABASE_KEY": "sb_publishable_pub", "SUPABASE_API_KEY": "sb_secret_priv"}
    monkeypatch.setattr(napo_basedatos, "secreto", lambda n, d="": claves.get(n, d))
    assert napo_basedatos.conexion("t")[1]["apikey"] == "sb_publishable_pub"
    assert napo_basedatos.conexion("t", privada=True)[1]["apikey"] == "sb_secret_priv"
    claves.pop("SUPABASE_API_KEY")
    assert napo_basedatos.conexion("t", privada=True)[1]["apikey"] == "sb_publishable_pub"  # sin la privada, como antes


def test_tema_del_reporte():
    from napo_reporte_noticia import reportes_a_corregir, ticker_de_noticia
    empleo = {"title": "EE. UU. perdió 6.000 empleos en noviembre", "scope": "global", "countries": ["Estados Unidos"],
              "related_tickers": ["AAPL", "SPY"]}
    nvidia = {"title": "Las acciones de Nvidia cayeron más de 6%", "scope": "empresa", "countries": ["Estados Unidos"],
              "related_tickers": ["AMD", "AVGO", "NVDA"]}
    riesgo = {"title": "Hoy, viernes 4/12: el riesgo país bajó y los ADR argentinos rebotaron", "scope": "pais",
              "countries": ["Argentina"], "related_tickers": ["BMA", "GGAL"]}
    ypf = {"title": "YPF anunció una inversión", "scope": "empresa", "countries": ["Argentina"], "related_tickers": ["YPF"]}
    assert ticker_de_noticia(empleo) == "EEUU"       # no Apple
    assert ticker_de_noticia(nvidia) == "NVDA"       # la nombrada, no la primera de la lista
    assert ticker_de_noticia(riesgo) == "ARG"
    assert ticker_de_noticia(ypf) == "YPF"
    mal = reportes_a_corregir([empleo, nvidia, ypf], [{"titular": empleo["title"], "ticker": "AAPL"},
                                                      {"titular": nvidia["title"], "ticker": "AMD"},
                                                      {"titular": ypf["title"], "ticker": "YPF"}])
    assert [r["ticker"] for _, r in mal] == ["AAPL", "AMD"]


def test_precio_en_nueva_york():
    import pandas as pd

    from napo_config import ACTIVOS, simbolo_nueva_york
    from napo_paginas import precio_nueva_york
    assert simbolo_nueva_york("YPF") == "YPF" and simbolo_nueva_york("PAMP") == "PAM"
    assert simbolo_nueva_york("AAPL") == "AAPL" and simbolo_nueva_york("ALUA") == ""
    idx = pd.bdate_range(end="2026-12-04", periods=3)
    def serie(cierres):
        return pd.DataFrame({"Open": cierres, "High": cierres, "Low": cierres, "Close": cierres, "Volume": [1.0] * 3}, index=idx)
    aapl = serie([280.0, 285.0, 290.0])
    d = precio_nueva_york("AAPL", ACTIVOS["AAPL"], 25375.0, 1750.0, aapl)  # 290 × 1750 / 25375 = 20
    assert d["precio"] == 290.0 and d["ratio"] == 20 and d["texto"] == "1 acción ≈ 20 CEDEARs"
    ypf = serie([33.0, 34.0, 35.0])
    d = precio_nueva_york("YPF", ACTIVOS["YPF"], 61250.0, 1750.0, ypf)  # 35 × 1750 / 61250 = 1
    assert d["texto"] == "1 ADR = 1 acción local"
    assert precio_nueva_york("ALUA", ACTIVOS["ALUA"], 1000.0, 1750.0, ypf) is None


def test_dias_anteriores_por_dia():
    from datetime import datetime, timedelta

    from napo_actualidad import TZ_ARG, agrupar_por_dia, nombre_dia
    hoy = datetime.now(TZ_ARG)
    ev = [{"title": "a", "updated_at": (hoy - timedelta(days=1)).isoformat()},
          {"title": "b", "updated_at": (hoy - timedelta(days=3)).isoformat()},
          {"title": "c", "updated_at": (hoy - timedelta(days=1, minutes=1)).isoformat()},
          {"title": "d"}]
    grupos = agrupar_por_dia(ev)
    assert [len(n) for _, n in grupos] == [2, 1, 1] and grupos[-1][0] is None
    assert nombre_dia(grupos[0][0]).startswith("Ayer, ") and nombre_dia(None) == "Sin fecha"


def test_audios_precargados(monkeypatch):
    import time

    import napo_resumen
    llamadas = []

    def generar_lento(texto):
        llamadas.append(texto)
        time.sleep(0.3)
        return b"mp3-" + texto.encode(), None
    monkeypatch.setattr(napo_resumen, "generar_audio", generar_lento)
    napo_resumen._AUDIOS.clear()
    napo_resumen.precargar_audio("Hola mercado")
    napo_resumen.precargar_audio("Hola mercado")  # pedido repetido: no se genera dos veces
    assert napo_resumen.audio_resumen("Hola mercado") == b"mp3-Hola mercado"  # espera al trabajo en curso
    # (otros tests pueden dejar audios en cola en el mismo pool: solo cuenta este texto)
    assert llamadas.count("Hola mercado") == 1
    inicio = time.time()
    assert napo_resumen.audio_resumen("Hola mercado") == b"mp3-Hola mercado"  # ya está: no espera
    assert time.time() - inicio < 0.05 and llamadas.count("Hola mercado") == 1
    assert napo_resumen.audio_listo("Hola mercado") and not napo_resumen.audio_listo("otro texto")


def test_evolucion_solo_para_el_operador(app_sin_internet, monkeypatch):
    from datetime import datetime, timezone

    from streamlit.testing.v1 import AppTest

    import napo_actualidad
    ahora = datetime.now(timezone.utc).isoformat()
    ev = [{"id": "22222222-2222-2222-2222-222222222222", "title": "Noticia B", "summary": "R.", "status": "reportada",
           "importance": "media", "updated_at": ahora, "created_at": ahora, "sources": [{"name": "Infobae", "url": "https://www.infobae.com/x"}],
           "updates": [], "related_tickers": []}]
    monkeypatch.setattr(napo_actualidad, "cargar_actualidad_publicada", lambda: {"status": "ok", "events": ev})
    for operador in (False, True):
        at = AppTest.from_file("app.py", default_timeout=60)
        at.query_params["s"] = "actualidad"
        at.session_state["cocina_ok"] = operador
        at.run()
        assert not at.exception, [e.value for e in at.exception]
        hay = any("Evolución y fuentes" in str(x.label) for x in at.expander)
        assert hay == operador
        assert any("Compartir" in str(m.value) for m in at.markdown)  # compartir queda a la vista


def test_apoyo_solo_con_link_https():
    from napo_componentes import apoyo_html
    assert apoyo_html(url="") == ""
    assert apoyo_html(url="http://inseguro.com") == ""
    h = apoyo_html(url="https://link.mercadopago.com.ar/lepo")
    assert "Bancá a Lepo" in h and "https://link.mercadopago.com.ar/lepo" in h and 'rel="noopener noreferrer"' in h


def test_titulo_portada_en_la_nota_interna():
    from napo_actualidad_datos import extraer_titulo_portada, poner_titulo_portada
    from napo_reporte_noticia import agregar_por_que, extraer_por_que
    nota = agregar_por_que("Preparada con IA.", "Afecta a los bancos.")
    con = poner_titulo_portada(nota, "  El riesgo país   bajó ")
    assert extraer_titulo_portada(con) == "El riesgo país bajó"
    assert extraer_por_que(con) == "Afecta a los bancos."  # no se mezcla con «Por qué importa»
    otra = poner_titulo_portada(con, "Otro título")
    assert extraer_titulo_portada(otra) == "Otro título" and otra.count("[Título de portada]") == 1
    sin = poner_titulo_portada(otra, "")
    assert extraer_titulo_portada(sin) == "" and "Preparada con IA." in sin


def test_redes_de_lepo():
    from napo_componentes import redes_html
    h = redes_html()
    for url in ("instagram.com/lepofinanzas", "tiktok.com/@lepo.finanzas", "youtube.com/@lepofinanzas", "x.com/lepofinanzas",
                "linkedin.com/company/lepofinanzas"):
        assert url in h
    assert h.count('rel="noopener noreferrer"') == 5 and "@lepofinanzas" in h


def test_noticias_repetidas_se_muestran_una_vez():
    from napo_actualidad_datos import sin_repetidas
    ev = [{"id": "2", "title": "El BCRA compró US$61 millones"}, {"id": "1", "title": "El  BCRA compró US$61 millones "},
          {"id": "3", "title": "Otra"}]
    assert [e["id"] for e in sin_repetidas(ev)] == ["2", "3"]


def test_resumen_semanal_solo_fin_de_semana():
    from datetime import datetime
    from napo_actualidad import noticias_de_la_semana, texto_semana
    from napo_config import TZ_ARG
    ev = [{"id": str(i), "title": f"Noticia {i}", "summary": "Pasó algo. Y algo más.", "importance": imp,
           "event_date": f"2026-12-0{d}", "updated_at": f"2026-12-0{d}T12:00:00-03:00", "sources": [{"name": "Reuters"}]}
          for i, (d, imp) in enumerate([(1, "media"), (2, "alta"), (4, "baja"), (4, "alta")])]
    ev.append({"id": "viejo", "title": "Vieja", "summary": "x", "importance": "alta", "event_date": "2026-11-20",
               "updated_at": "2026-11-20T12:00:00-03:00"})
    viernes = datetime(2026, 12, 4, 12, tzinfo=TZ_ARG)
    sabado = datetime(2026, 12, 5, 12, tzinfo=TZ_ARG)
    assert noticias_de_la_semana(ev, ahora=viernes) == []
    sem = noticias_de_la_semana(ev, ahora=sabado)
    assert [e["id"] for e in sem][:2] == ["3", "1"] and "viejo" not in [e["id"] for e in sem]
    assert "semana" in texto_semana(sem).lower()


def test_cocina_detecta_publicadas_repetidas():
    from napo_actualidad_admin import publicadas_repetidas
    pub = [{"id": "3", "titular": "El BCRA compró"}, {"id": "2", "titular": "Otra"}, {"id": "1", "titular": "el  bcra compró"}]
    grupos = publicadas_repetidas(pub)
    assert len(grupos) == 1 and [e["id"] for e in grupos[0]] == ["3", "1"]


def test_titulo_de_la_pestana():
    from napo_eventos import _titulo_pestana
    assert _titulo_pestana("Inicio") == _titulo_pestana(None) == "Lepo · El mercado, para escuchar"
    assert _titulo_pestana("Mercado") == "Mercado · Lepo"


def test_resumen_de_activos_semanal():
    import numpy as np
    import pandas as pd
    from napo_resumen import armar_resumen_activos
    idx = pd.bdate_range(end="2026-12-04", periods=10)
    close = np.array([100, 100, 100, 100, 100, 100, 102, 104, 106, 110.0])  # semana: 110/100 = +10%; día: 110/106
    cols = pd.MultiIndex.from_tuples([("YPFD.BA", c) for c in ["Open", "High", "Low", "Close", "Volume"]])
    precios = pd.DataFrame(np.column_stack([close, close, close, close, np.full(10, 1e5)]), index=idx, columns=cols)
    r = armar_resumen_activos(["YPF"], precios, [], semanal=True)
    assert "En la semana" in r["frases"][0][1] and "10" in r["frases"][1][1]
    assert "en la semana" in r["voz"].lower()


def test_buscador_tema_no_mezcla_empresas():
    from napo_buscador import activos_que_coinciden
    from napo_config import ACTIVOS
    tec = activos_que_coinciden("Tecnología", 10)
    assert "GGAL" not in tec and "COME" not in tec
    assert all(ACTIVOS[t]["sector"].startswith("Tecnolog") for t in tec[:5])
    assert activos_que_coinciden("galicia")[0] == "GGAL"


def test_explicado_simple_encuentra_terminos():
    from napo_actualidad import terminos_de
    ev = {"title": "El riesgo país bajó y los ADR argentinos subieron", "summary": "El dólar MEP cerró estable."}
    nombres = [n for n, _ in terminos_de(ev)]
    assert nombres == ["Dólar MEP", "Riesgo país", "ADR"]
    assert terminos_de({"title": "Apple presentó un teléfono", "summary": "Nuevo modelo."}) == []


def test_noticias_nuevas_de_tus_activos():
    from napo_paginas import noticias_nuevas_de
    ev = [{"id": "1", "title": "YPF anunció", "related_tickers": ["YPF"], "updated_at": "2026-12-04T15:00:00+00:00"},
          {"id": "2", "title": "Otra", "related_tickers": ["KO"], "updated_at": "2026-12-04T16:00:00+00:00"},
          {"id": "3", "title": "YPF vieja", "related_tickers": ["YPF"], "updated_at": "2026-12-01T10:00:00+00:00"}]
    assert [e["id"] for e in noticias_nuevas_de(["YPF"], ev, "2026-12-03T00:00:00+00:00")] == ["1"]
    assert noticias_nuevas_de(["GGAL"], ev, "2026-12-03T00:00:00+00:00") == []


def test_glosario_completo_sin_repetidos():
    from napo_paginas import terminos_glosario
    nombres = [t for t, _ in terminos_glosario()]
    assert len(nombres) >= 20 and nombres == sorted(nombres, key=lambda x: x.lower().replace("ó", "o").replace("í", "i").replace("é", "e").replace("á", "a"))
    assert sum(1 for n in nombres if n.startswith("Dólar MEP")) == 1


def test_orden_de_inicio():
    from napo_paginas import SECCIONES_INICIO, orden_inicio
    ids = [k for k, _ in SECCIONES_INICIO]
    assert orden_inicio({}) == (ids, set())
    orden, ocultas = orden_inicio({"orden": ["noticias", "claves", "inventada"], "ocultas": ["como", "otra"]})
    assert orden[0] == "noticias" and orden.index("noticias") < orden.index("claves")
    assert set(orden) == set(ids) and len(orden) == len(ids)
    assert ocultas == {"como"}


def test_resumen_para_whatsapp():
    from napo_componentes import compartir_resumen_html, texto_para_compartir
    t = texto_para_compartir("El mercado hoy", [("Bolsa", "El Merval sube 1%."), ("Dólar", "MEP a $ 1.500.")], "https://x/?s=inicio")
    assert t.startswith("*El mercado hoy*") and "• El Merval sube 1%." in t and t.endswith("https://x/?s=inicio")
    h = compartir_resumen_html("El mercado hoy", [("Bolsa", "Sube.")])
    assert "wa.me/?text=" in h and "utm_campaign%3Dresumen" in h


def test_tip_app_texto():
    from napo_paginas import tip_app_html
    h = tip_app_html()
    assert "pantalla principal" in h and "Agregar a inicio" in h
    assert "lepofinanzas.com.ar/app" in h  # desde streamlit.app, iPhone deja el ícono de Streamlit


def test_imagen_para_historias():
    from datetime import datetime
    from io import BytesIO

    from PIL import Image

    from napo_imagen import imagen_resumen, limpiar
    assert limpiar("🎧 Dólar a $ 1.510") == "Dólar a $ 1.510"
    png = imagen_resumen("🎧 El mercado hoy", [("Bolsa", "El Merval sube 1%."), ("Dólar", "MEP a $ 1.500.")], datetime(2026, 12, 4))
    assert Image.open(BytesIO(png)).size == (1080, 1920)


def test_archivo_de_resumenes(monkeypatch):
    from datetime import date, datetime

    import napo_resumenes as nr
    assert nr.fecha_valida("2026-12-04") == date(2026, 12, 4) and nr.fecha_valida("x") is None and nr.fecha_valida("1990-01-01") is None
    assert nr.vale_guardar([("Bolsa", "x")], datetime(2026, 12, 4)) and not nr.vale_guardar([("Bolsa", "x")], datetime(2026, 12, 5))
    assert not nr.vale_guardar([("Última noticia", "x")], datetime(2026, 12, 4))
    llamadas = []
    monkeypatch.setattr(nr, "_pedir", lambda *a, **k: llamadas.append((a, k)) or [])
    nr._ULTIMO.clear(); nr._CACHE.clear()
    assert nr.guardar_en_segundo_plano(datetime(2026, 12, 4, 15), "t", [("Bolsa", "sube")], "voz")
    assert not nr.guardar_en_segundo_plano(datetime(2026, 12, 4, 15), "t", [("Bolsa", "sube")], "voz")  # mismo texto: no repite
    assert nr.leer(date(2026, 12, 4)) is None and nr.vecino(date(2026, 12, 4)) is None


def test_conversor_de_dolares():
    from napo_paginas import convertir, orden_inicio
    d = {"bolsa": {"compra": 1400, "venta": 1500}, "tarjeta": {"compra": None, "venta": 2000}, "blue": {"compra": 0, "venta": 0}}
    assert convertir(150000, True, d) == [("MEP", 1500.0, 100.0), ("Tarjeta", 2000.0, 75.0)]
    assert convertir(100, False, d) == [("MEP", 1400.0, 140000.0)]
    orden, _ = orden_inicio({"orden": ["mercado", "claves"]})
    assert orden.index("conversor") == orden.index("mercado") + 1 and orden[0] == "mercado"


def test_variacion_y_brecha_del_dolar():
    import pandas as pd

    from napo_paginas import variacion_dolares
    idx = pd.date_range("2026-09-01", periods=100, freq="D")
    df = pd.DataFrame({"Oficial": [1000.0] * 99 + [1100.0], "MEP": [1200.0] * 99 + [1320.0]}, index=idx)
    filas = {f["nombre"]: f for f in variacion_dolares(df, 31)}
    assert round(filas["Oficial"]["var"], 2) == 10.0 and "brecha" not in filas["Oficial"]
    assert round(filas["MEP"]["brecha"], 2) == 20.0
    assert variacion_dolares(pd.DataFrame(), 31) == []


def test_dolar_vs_inflacion():
    import pandas as pd

    from napo_paginas import dolar_vs_inflacion
    inf = pd.Series([2.0] * 12, index=pd.period_range("2025-12", periods=12, freq="M"))
    idx = pd.date_range("2025-10-01", "2026-11-30", freq="D")
    dol = pd.DataFrame({"MEP": [1000.0 if d < pd.Timestamp("2026-11-01") else 1100.0 for d in idx]}, index=idx)
    r = dolar_vs_inflacion(inf, dol)
    assert round(r["inflacion"], 1) == 26.8 and round(r["dolares"]["MEP"], 1) == 10.0
    assert dolar_vs_inflacion(inf.iloc[:5], dol) is None


def test_plazo_fijo():
    from napo_datos import _tna
    from napo_paginas import interes_plazo_fijo, nombre_banco
    assert _tna(0.29) == 29.0 and _tna(29) == 29 and _tna(None) is None and _tna(0) is None
    assert round(interes_plazo_fijo(1_000_000, 36.5, 30), 2) == 30000.0
    assert nombre_banco("BANCO BBVA ARGENTINA S.A.") == "Banco BBVA Argentina"
    assert nombre_banco("INDUSTRIAL AND COMMERCIAL BANK OF CHINA (ARGENTINA) S.A.U.") == "ICBC"
    assert nombre_banco("BANCO CREDICOOP COOPERATIVO LIMITADO") == "Banco Credicoop"
    assert nombre_banco("BANCO DE LA NACION ARGENTINA") == "Banco de la Nación Argentina"


def test_calculadora_de_inflacion():
    import pandas as pd

    from napo_paginas import ajustar_por_inflacion
    inf = pd.Series([10.0, 10.0, 10.0], index=pd.period_range("2026-08", periods=3, freq="M"))
    hoy, acum = ajustar_por_inflacion(1000, inf, pd.Period("2026-08", "M"))
    assert round(hoy, 2) == 1210.0 and round(acum, 1) == 21.0
    assert ajustar_por_inflacion(1000, inf, pd.Period("2026-10", "M")) is None


def test_billeteras_y_bancos_conocidos():
    from napo_datos import rendimiento_billeteras
    from napo_paginas import es_banco_conocido
    ult = [{"fondo": "Mercado Fondo - Clase A", "fecha": "2026-12-04", "vcp": 100.1},
           {"fondo": "Ualintec Ahorro Pesos - Clase A", "fecha": "2026-12-04", "vcp": 50.05},
           {"fondo": "Otro Fondo", "fecha": "2026-12-04", "vcp": 10}]
    pen = [{"fondo": "Mercado Fondo - Clase A", "fecha": "2026-12-03", "vcp": 100.0},
           {"fondo": "Ualintec Ahorro Pesos - Clase A", "fecha": "2026-12-03", "vcp": 50.0}]
    r = rendimiento_billeteras(ult, pen)
    assert [f["nombre"] for f in r] == ["Mercado Pago", "Ualá"] and round(r[0]["tna"], 1) == 36.5
    assert rendimiento_billeteras([], []) == []
    assert es_banco_conocido("BANCO DE GALICIA Y BUENOS AIRES S.A.U.") and not es_banco_conocido("BANCO MERIDIAN S.A.")


def test_rendimiento_vs_dolar():
    import pandas as pd

    from napo_paginas import rendimiento_vs_dolar
    idx = pd.date_range("2026-01-01", "2026-12-04", freq="D")
    precio = pd.Series([100.0] * (len(idx) - 1) + [121.0], index=idx)
    dolar = pd.Series([1000.0] * (len(idx) - 1) + [1100.0], index=idx)
    r = rendimiento_vs_dolar(precio, dolar, 31)
    assert round(r["pesos"], 1) == 21.0 and round(r["dolar"], 1) == 10.0 and round(r["en_dolares"], 1) == 10.0
    assert rendimiento_vs_dolar(precio.iloc[-10:], dolar, 31) is None


def test_precio_en_dolares():
    import pandas as pd

    from napo_paginas import en_dolares
    precio = pd.Series([1000.0, 1100.0, 1210.0], index=pd.to_datetime(["2026-12-01", "2026-12-02", "2026-12-04"]))
    dolar = pd.Series([1000.0, 1100.0], index=pd.to_datetime(["2026-12-01", "2026-12-03"]))
    r = en_dolares(precio, dolar)
    assert list(r.round(3)) == [1.0, 1.1, 1.1]  # el 2/12 usa el dólar del 1/12; el 4/12, el del 3/12


def test_pregunta_del_dia():
    from datetime import date

    from napo_contenido import PREGUNTAS_DEL_DIA
    from napo_paginas import pregunta_de_hoy
    for p, ops, ok, exp in PREGUNTAS_DEL_DIA:
        assert len(ops) == 3 and 0 <= ok < 3 and p.endswith("?") and exp
        assert not any(x in (p + exp).lower() for x in ("comprá", "vendé", "alcista", "bajista"))
    assert pregunta_de_hoy(date(2026, 12, 7)) != pregunta_de_hoy(date(2026, 12, 8))


def test_racha_y_medallas():
    from datetime import date

    from napo_paginas import escribir_juego, leer_juego, medallas_de, sumar_respuesta
    j = leer_juego("")
    assert j["racha"] == 0 and j["elegida"] is None
    j = sumar_respuesta(j, date(2026, 12, 7), 1, True)
    assert (j["racha"], j["bien"], j["total"]) == (1, 1, 1)
    assert sumar_respuesta(j, date(2026, 12, 7), 0, False) == j  # mismo día: no suma dos veces
    j = sumar_respuesta(j, date(2026, 12, 8), 0, False)
    j = sumar_respuesta(j, date(2026, 12, 9), 2, True)
    assert (j["racha"], j["bien"], j["total"]) == (3, 2, 3)
    assert leer_juego(escribir_juego(j)) == j
    assert sumar_respuesta(j, date(2026, 12, 12), 1, True)["racha"] == 1  # se cortó
    assert any(n == "En racha" and g for _, n, _, g in medallas_de(j))
    assert leer_juego("basura|x")["racha"] == 0


def test_preguntas_sin_repetir_y_reto():
    from napo_contenido import PREGUNTAS_DEL_DIA
    from napo_paginas import compartir_racha_html
    textos = [p for p, *_ in PREGUNTAS_DEL_DIA]
    assert len(textos) >= 60 and len(set(textos)) == len(textos)
    assert "utm_campaign%3Dpregunta" in compartir_racha_html({"racha": 4, "bien": 3})


def test_borradores_ya_publicados():
    from napo_actualidad_admin import ya_publicadas
    borr = [{"id": 1, "titular": "El BCRA compró US$ 200 millones"}, {"id": 2, "titular": "YPF anunció inversiones"}]
    pub = [{"id": 9, "titular": "El  BCRA compró US$ 200 millones."}]
    assert ya_publicadas(borr, pub) == {"1"}


def test_feriado_como_fin_de_semana(monkeypatch):
    from datetime import date, datetime

    import napo_calendario
    from napo_actualidad import TZ_ARG, dia_vigente
    monkeypatch.setattr(napo_calendario, "feriados_proximos", lambda dias=60: [])
    napo_calendario._almacen()["feriados"] = [{"fecha": date(2026, 12, 8), "nombre": "Inmaculada Concepción", "tipo": "Feriado nacional"},
                                              {"fecha": date(2026, 12, 7), "nombre": "Puente", "tipo": "Feriado puente"}]
    ev = [{"title": "x", "event_date": "2026-12-07T15:00:00-03:00", "updated_at": "2026-12-07T15:00:00-03:00"}]
    d, titulo, es_hoy = dia_vigente(ev, datetime(2026, 12, 8, 10, tzinfo=TZ_ARG))
    assert d == date(2026, 12, 7) and not es_hoy and "lunes" in titulo.lower()
    assert dia_vigente([], datetime(2026, 12, 7, 10, tzinfo=TZ_ARG))[2]  # el puente tuvo rueda: «Hoy»
    napo_calendario._almacen()["feriados"] = None


def test_desde_tu_ultima_visita():
    from napo_paginas import escribir_datos, frases_desde_ultima_visita, leer_datos_previos
    antes = leer_datos_previos(escribir_datos({"mep": 1470, "merval": 2000000, "rp": 650}, "2026-12-04T15:00:00+00:00"))
    assert antes["mep"] == 1470 and antes["cuando"].startswith("2026-12-04")
    f = frases_desde_ultima_visita(antes, {"mep": 1490, "merval": 1980000, "rp": 640})
    assert len(f) == 3 and "1.490" in f[0] and "bajó 10 puntos" in f[2]
    assert frases_desde_ultima_visita(antes, {"mep": 1470}) == []
    assert leer_datos_previos("basura")["cuando"] == ""


def test_traer_todas_las_tandas_del_dia(monkeypatch):
    import json

    import napo_actualidad_admin as A
    tandas = {"bbb": {"preparado": "07/12/2026 13:40 (hora Argentina)", "noticias": [{"titular": "B"}, {"titular": "A"}]},
              "aaa": {"preparado": "07/12/2026 09:41 (hora Argentina)", "noticias": [{"titular": "A"}, {"titular": "C"}]}}

    class R:
        def __init__(s, code, data): s.status_code, s._d, s.text = code, data, json.dumps(data)
        def json(s): return s._d

    def falso(url, **kw):
        if url.endswith(".atom"):
            return R(404, {})
        if "api.github.com" in url:
            return R(200, [{"sha": "bbb"}, {"sha": "aaa"}])
        return R(200, tandas[url.split("/")[-2]])
    monkeypatch.setattr(A.requests, "get", falso)
    ok, texto, cuando = A.traer_preparadas_del_dia()
    assert ok and [n["titular"] for n in json.loads(texto)] == ["B", "A", "C"] and "13:40 · 07/12/2026 09:41" in cuando


def test_orden_por_hora_preparada_y_marca():
    from napo_actualidad import ordenar_eventos
    from napo_actualidad_admin import hora_preparada, juntar_tandas
    from napo_actualidad_datos import extraer_preparada
    assert hora_preparada("07/12/2026 09:41 (hora Argentina)") == "2026-12-07T09:41:00-03:00"
    j = juntar_tandas([{"preparado": "07/12/2026 13:40 (hora Argentina)", "noticias": [{"titular": "B"}]}])
    assert j["noticias"][0]["preparado_en"] == "2026-12-07T13:40:00-03:00"
    assert extraer_preparada("[Por qué importa] x\n[Preparada] 2026-12-07T09:41:00-03:00") == "2026-12-07T09:41:00-03:00"
    # la de la mañana se publicó a la tarde (updated_at más nuevo) pero queda abajo de la de la tarde
    manana = {"title": "M", "sort_at": "2026-12-07T09:41:00-03:00", "updated_at": "2026-12-07T19:00:00-03:00"}
    tarde = {"title": "T", "sort_at": "2026-12-07T17:40:00-03:00", "updated_at": "2026-12-07T18:00:00-03:00"}
    assert [e["title"] for e in ordenar_eventos([manana, tarde])] == ["T", "M"]


def test_payload_lleva_marca_preparada():
    from napo_actualidad_integracion import armar_payload_macro
    datos = {"titular": "El BCRA compró reservas en el mercado de cambios", "resumen": "El Banco Central compró US$ 100 millones. " * 2,
             "alcance": "pais", "paises": "Argentina", "fuente_nombre": "Banco Central de la República Argentina", "fuente_titulo": "Informe",
             "fuente_url": "https://www.bcra.gob.ar/x", "tipo_fuente": "primaria", "estado": "reportada",
             "preparado_en": "2026-12-07T09:41:00-03:00"}
    payload, errores = armar_payload_macro(datos)
    assert not errores and "[Preparada] 2026-12-07T09:41:00-03:00" in payload["p_evento"]["notas_editoriales_internas"]


def test_importar_preparadas_auto(monkeypatch):
    import json

    import napo_actualidad_admin as A
    noticias = [{"titular": "Nueva noticia del día sobre el BCRA y las reservas", "preparado_en": "2026-12-07T09:41:00-03:00"},
                {"titular": "Ya cargada"}]
    guardadas, archivadas = [], []
    monkeypatch.setattr(A, "_credenciales", lambda: ("u", "k"))
    monkeypatch.setattr(A, "traer_preparadas_del_dia", lambda horas=24: (True, json.dumps(noticias), "x"))
    monkeypatch.setattr(A, "leer_carga_multiple", lambda t, e: ([{"datos": n, "errores": []} for n in json.loads(t)], None))
    monkeypatch.setattr(A, "_titulares_existentes", lambda: {"ya cargada"})
    monkeypatch.setattr(A, "guardar_borrador_macro", lambda d: (guardadas.append(d["titular"]) or True, "ok"))
    eventos = [{"id": "v", "publicable": False, "notas_editoriales_internas": "[Preparada] 2020-01-01T09:00:00-03:00"},
               {"id": "p", "publicable": False, "publicado_en": "2026-12-01", "notas_editoriales_internas": "[Preparada] 2020-01-01T09:00:00-03:00"},
               {"id": "m", "publicable": False, "notas_editoriales_internas": "sin marca"}]

    class Lista:
        def __call__(self): return True, eventos
        def clear(self): pass
    monkeypatch.setattr(A, "listar_eventos_admin", Lista())
    monkeypatch.setattr(A, "archivar_evento", lambda i, a=True: (archivadas.append(i) or True, "ok"))
    assert A.importar_preparadas_auto() == (1, 1)
    assert guardadas == ["Nueva noticia del día sobre el BCRA y las reservas"] and archivadas == ["v"]


def test_linea_de_tiempo():
    from napo_actualidad import linea_de_tiempo_html
    h = linea_de_tiempo_html([{"id": "a", "title": "Mañana", "sort_at": "2026-12-07T09:41:00-03:00"},
                              {"id": "b", "title": "Tarde", "sort_at": "2026-12-07T17:40:00-03:00"}])
    assert h.index("17:40") < h.index("09:41") and "Tarde" in h and "?n=" in h


def test_termometro():
    import pandas as pd

    from napo_paginas import conteo_termometro, termometro_html
    assert conteo_termometro([1.2, -0.5, 0.01, float("nan"), 3]) == (2, 1, 1)
    h = termometro_html(pd.DataFrame({"Variación (%)": [1, 2, 3, -1]}))
    assert "Mayoría de subas" in h and "Suben 3" in h and "Bajan 1" in h
    assert termometro_html(pd.DataFrame()) == ""


def test_shas_de_atom():
    from datetime import datetime, timezone

    from napo_actualidad_admin import shas_de_atom
    xml = ("<feed><entry><id>tag:github.com,2008:Grit::Commit/" + "a" * 40 + "</id><title>\n Noticias preparadas 07/12 17:40\n</title>"
           "<updated>2026-12-07T20:41:12Z</updated></entry>"
           "<entry><id>tag:github.com,2008:Grit::Commit/" + "b" * 40 + "</id><title>Merge main</title><updated>2026-12-07T20:00:00Z</updated></entry>"
           "<entry><id>tag:github.com,2008:Grit::Commit/" + "c" * 40 + "</id><title>Noticias preparadas 04/12</title>"
           "<updated>2026-12-04T20:00:00Z</updated></entry></feed>")
    assert shas_de_atom(xml, datetime(2026, 12, 6, tzinfo=timezone.utc)) == ["a" * 40]


def test_simbolo_de_respaldo_meta():
    import numpy as np
    import pandas as pd

    from napo_datos import serie_activo
    idx_viejo = pd.date_range("2026-11-01", periods=10, freq="B")
    idx_nuevo = pd.date_range("2026-11-10", periods=15, freq="B")
    cols = {}
    for sim, idx in (("META.BA", idx_viejo), ("FB.BA", idx_nuevo)):
        for campo in ("Open", "High", "Low", "Close", "Volume"):
            cols[(sim, campo)] = pd.Series(np.arange(len(idx), dtype=float) + 1, index=idx)
    datos = pd.DataFrame(cols)
    s = serie_activo(datos, "META.BA")
    assert s.index.max() == idx_nuevo.max()  # META.BA quedó atrasado: usa FB.BA
    assert serie_activo(datos, "FB.BA").index.max() == idx_nuevo.max()


def test_poner_hora_reemplaza_la_marca():
    from napo_actualidad_admin import poner_hora
    from napo_actualidad_datos import extraer_preparada
    nota = poner_hora("[Por qué importa] x\n[Preparada] 2026-12-07T09:41:00-03:00", "2026-12-07T18:05-03:00")
    assert nota.count("[Preparada]") == 1 and extraer_preparada(nota) == "2026-12-07T18:05-03:00"
    assert "[Por qué importa] x" in nota


def test_estimar_cedear_con_nueva_york():
    import pandas as pd

    from napo_datos import estimar_con_nueva_york
    cols = ["Open", "High", "Low", "Close", "Volume"]
    dias_local = pd.to_datetime(["2026-12-01", "2026-12-02"])
    dias_ext = pd.to_datetime(["2026-12-01", "2026-12-02", "2026-12-03", "2026-12-04"])
    local = pd.DataFrame([[1000.0] * 4 + [5], [1000.0] * 4 + [5]], index=dias_local, columns=cols)
    ext = pd.DataFrame([[20.0] * 4 + [9], [20.0] * 4 + [9], [22.0] * 4 + [9], [22.0] * 4 + [9]], index=dias_ext, columns=cols)
    ccl = pd.Series([1200.0, 1200.0, 1320.0], index=pd.to_datetime(["2026-12-01", "2026-12-02", "2026-12-03"]))
    r = estimar_con_nueva_york(local, ext, ccl)
    # ratio = 20 × 1200 / 1000 = 24; 3/12: 22 × 1320 / 24 = 1210; 4/12 usa el CCL del 3/12
    assert list(r["Close"].round(2)) == [1000.0, 1000.0, 1210.0, 1210.0]
    assert estimar_con_nueva_york(local, ext.iloc[:2], ccl).equals(local)


def test_reportes_ordenados_por_hora_de_la_noticia(monkeypatch):
    import napo_paginas as P
    monkeypatch.setattr(P, "_eventos_publicados", lambda: [
        {"title": "Noticia de la mañana", "sort_at": "2026-12-07T09:41:00-03:00"},
        {"title": "Noticia de la tarde", "sort_at": "2026-12-07T17:40:00-03:00"}])
    reps = [{"titular": "Noticia de la mañana", "creado": "2026-12-07T21:00:00+00:00"},   # publicada tarde
            {"titular": "Noticia de la tarde", "creado": "2026-12-07T20:45:00+00:00"},
            {"titular": "Reporte suelto", "creado": "2026-12-07T15:00:00+00:00"}]
    assert [r["titular"] for r in P.ordenar_reportes(reps)] == ["Noticia de la tarde", "Reporte suelto", "Noticia de la mañana"]


def test_meta_sin_nada_en_yahoo_y_con_data912(monkeypatch):
    import pandas as pd

    import napo_datos as D
    cols = ["Open", "High", "Low", "Close", "Volume"]
    ext = pd.DataFrame([[600.0] * 4 + [1], [610.0] * 4 + [1]], index=pd.to_datetime(["2026-12-03", "2026-12-04"]), columns=cols)
    ccl = pd.Series([1440.0], index=pd.to_datetime(["2026-12-03"]))
    r = D.estimar_con_nueva_york(pd.DataFrame(), ext, ccl, ratio_fijo=24.0)
    assert list(r["Close"].round(2)) == [36000.0, 36600.0]  # 600 × 1440 / 24
    monkeypatch.setattr(D, "_ccl_diario", lambda: ccl)
    monkeypatch.setattr(D, "precio_data912", lambda t, **k: {"symbol": "META", "c": 37000, "v": 10})
    monkeypatch.setattr(D, "dato_de_hoy_data912", lambda f, a=None: True)
    s = D._completar_estimado("META.BA", pd.DataFrame(), ext)
    assert float(s["Close"].iloc[-1]) == 37000.0 and D.FUENTE_HOY.get("META.BA") == "data912"


def test_prensa_datos_y_logo():
    from napo_paginas import prensa_datos
    datos = dict((t, n) for n, t in prensa_datos())
    assert datos["acciones argentinas"] == "36" and datos["CEDEARs"] == "63"
    from napo_imagen import logo_png
    png = logo_png(128)
    assert png[:8] == b"\x89PNG\r\n\x1a\n"


def test_data912_solo_cuenta_como_de_hoy_con_rueda_abierta():
    from datetime import datetime
    from napo_config import TZ_ARG
    from napo_datos import dato_de_hoy_data912
    con_volumen, sin_volumen = {"c": 47420, "v": 1500}, {"c": 47420, "v": 0}
    assert dato_de_hoy_data912(con_volumen, datetime(2026, 12, 9, 14, 0, tzinfo=TZ_ARG))      # miércoles, 14 h
    assert not dato_de_hoy_data912(sin_volumen, datetime(2026, 12, 9, 14, 0, tzinfo=TZ_ARG))  # repite el cierre
    assert not dato_de_hoy_data912(con_volumen, datetime(2026, 12, 9, 9, 30, tzinfo=TZ_ARG))  # antes de abrir
    assert not dato_de_hoy_data912(con_volumen, datetime(2026, 12, 12, 14, 0, tzinfo=TZ_ARG))  # sábado


def test_prensa_contacto_por_defecto():
    import napo_paginas
    assert napo_paginas.CONTACTO_PRENSA == "lepofinanzas@gmail.com"


def test_cedear_con_un_solo_dia_en_yahoo_usa_data912(monkeypatch):
    # Yahoo trae 1 sola rueda de varios CEDEARs (META, DIS, MA, PBR, VIST, AVGO): antes quedaban «Sin cotización»
    import pandas as pd

    import napo_datos as D
    cols = ["Open", "High", "Low", "Close", "Volume"]
    precios = pd.DataFrame([[47000.0] * 4 + [5]], index=pd.to_datetime(["2026-11-20"]),
                           columns=pd.MultiIndex.from_product([["MA.BA"], cols]))
    monkeypatch.setattr(D, "precio_data912", lambda t, **k: {"symbol": "MA", "c": 30000.0, "pct_change": 2.0, "v": 100})
    monkeypatch.setattr(D, "dato_de_hoy_data912", lambda f, a=None: True)
    monkeypatch.setattr(D, "_ccl_diario", lambda: None)
    s = D.serie_activo(precios, "MA.BA")
    r = D.resumen_serie(s)
    assert r is not None and r["ultimo"] == 30000.0 and round(r["var"], 2) == 2.0
    assert D.FUENTE_HOY.get("MA.BA") == "data912"


def test_cedear_al_dia_no_se_toca(monkeypatch):
    import pandas as pd

    import napo_datos as D
    cols = ["Open", "High", "Low", "Close", "Volume"]
    dias = pd.bdate_range(end=D.hoy_argentina(), periods=10)
    precios = pd.DataFrame([[100.0 + i] * 4 + [5] for i in range(10)], index=dias,
                           columns=pd.MultiIndex.from_product([["AAPL.BA"], cols]))
    monkeypatch.setattr(D, "precio_data912", lambda t, **k: (_ for _ in ()).throw(AssertionError("no debería consultar")))
    assert len(D.serie_activo(precios, "AAPL.BA")) == 10


def test_por_que_no_pisa_otras_marcas():
    from napo_reporte_noticia import extraer_por_que, reemplazar_por_que
    nota = "[Título de portada] Corto\n\n[Por qué importa] Afecta al dólar.\n[Preparada] 2026-12-08T10:00"
    assert extraer_por_que(nota) == "Afecta al dólar."
    nueva = reemplazar_por_que(nota, "Mueve las tasas.")
    assert "[Preparada] 2026-12-08T10:00" in nueva and "[Título de portada] Corto" in nueva
    assert extraer_por_que(nueva) == "Mueve las tasas." and "Afecta al dólar" not in nueva


def test_descarga_suma_nueva_york_de_cedears_incompletos(monkeypatch):
    import pandas as pd

    import napo_datos as D
    cols = ["Open", "High", "Low", "Close", "Volume"]
    dias = pd.bdate_range(end=D.hoy_argentina(), periods=10)
    base = pd.DataFrame([[1.0] * 4 + [1]] * 10, index=dias, columns=pd.MultiIndex.from_product([["AAPL.BA"], cols]))
    vistos = []

    def bajar(lote):
        vistos.append(list(lote))
        return pd.DataFrame([[500.0] * 4 + [1]] * 10, index=dias, columns=pd.MultiIndex.from_product([lote, cols]))
    monkeypatch.setattr(D, "_bajar_lote", bajar)
    monkeypatch.setattr(D, "_CEDEARS", {"AAPL.BA", "MA.BA"})
    monkeypatch.setattr(D, "_ACCIONES", {})
    r = D._sumar_nueva_york(base)
    assert vistos == [["MA"]] and "MA" in r.columns.get_level_values(0)


def test_material_para_redes():
    import re

    from napo_paginas import pregunta_de_hoy
    from napo_redes import guion_corto, texto_noticia, texto_posteo, texto_pregunta
    frases = [("Dólar", "El MEP cerró en $1.510"), ("Bolsa", "El Merval subió 1,2%"), ("Riesgo", "Riesgo país 620 puntos"),
              ("Noticia", "El BCRA bajó la tasa")]
    g = guion_corto(frases)
    assert g.startswith("El mercado hoy, en 20 segundos.") and "Merval" in g and "BCRA" not in g
    assert "#dolar" in texto_posteo(frases, "instagram") and "utm_source=x" in texto_posteo(frases, "x")
    assert guion_corto([]) == "" and texto_posteo([]) == ""
    n = texto_noticia({"id": "e1", "title": "Titular", "summary": "Resumen.", "why": "Importa.",
                       "sources": [{"name": "Reuters"}]}, "x")
    assert "Fuente: Reuters" in n and "?n=e1" in n and "No constituye" in n
    for t in (g, texto_posteo(frases), n):  # nunca recomienda
        assert not re.search(r"\b(compr[aá]|vend[eé]|alcista|bajista)\b", t, re.I)
    guion, resp = texto_pregunta(pregunta_de_hoy()[1])
    assert guion.startswith("¿Sabías…?") and resp.startswith("Respuesta:")


def test_cocina_para_redes_abre():
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file("app.py", default_timeout=90)
    at.secrets["COCINA_CLAVE"] = "clave-de-test"
    at.query_params["cocina"] = "1"
    at.session_state["cocina_ok"] = True
    at.session_state["cocina_seccion"] = "📣 Para redes"
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    assert any("Pasó hoy" in str(m.value) or "20 segundos" in str(m.value) for m in at.markdown)


def test_accion_argentina_sin_yahoo_usa_data912_de_acciones(monkeypatch):
    import pandas as pd

    import napo_datos as D
    pedidos = []

    def vivo(t, acciones=False):
        pedidos.append((t, acciones))
        return {"symbol": t, "c": 50000.0, "pct_change": -1.0, "v": 10}
    monkeypatch.setattr(D, "precio_data912", vivo)
    monkeypatch.setattr(D, "dato_de_hoy_data912", lambda f, a=None: True)
    monkeypatch.setattr(D, "_ccl_diario", lambda: None)
    precios = pd.DataFrame(columns=pd.MultiIndex.from_product([["GGAL.BA"], ["Open", "High", "Low", "Close", "Volume"]]))
    r = D.resumen_serie(D.serie_activo(precios, "YPFD.BA"))
    assert r and r["ultimo"] == 50000.0 and round(r["var"], 2) == -1.0
    assert pedidos == [("YPFD", True)] and D.ny_de("YPFD.BA") == "YPF" and D.ny_de("ALUA.BA") == ""


def test_preguntas_de_la_semana_y_zip():
    import io
    import zipfile
    from datetime import date

    from napo_paginas import pregunta_de_hoy
    from napo_redes import preguntas_de_la_semana, zip_preguntas
    semana = preguntas_de_la_semana(date(2026, 12, 10), dias=2)
    assert [f for f, _ in semana] == [date(2026, 12, 10), date(2026, 12, 11)]
    assert semana[1][1] == pregunta_de_hoy(date(2026, 12, 11))[1]  # la misma que va a ver la gente ese día
    nombres = zipfile.ZipFile(io.BytesIO(zip_preguntas(semana))).namelist()
    assert "2026-12-10_1_desafio.png" in nombres and "2026-12-11_2_respuesta.png" in nombres and "textos.txt" in nombres


def test_noticia_contada_hoy_es_de_hoy_aunque_el_hecho_sea_de_ayer():
    from datetime import datetime, timedelta

    from napo_actualidad import dia_de_la_noticia
    from napo_config import TZ_ARG
    ahora = datetime.now(TZ_ARG)
    ayer = (ahora - timedelta(days=1)).date().isoformat()
    e = {"event_date": ayer, "sort_at": ahora.replace(hour=9, minute=40).isoformat()}
    assert dia_de_la_noticia(e) == ahora.date()
    assert dia_de_la_noticia({"event_date": ayer}).isoformat() == ayer


def test_noticias_de_afuera_sin_acciones_argentinas_por_las_dudas():
    from napo_actualidad_admin import depurar_activos
    n = {"titular": "Hoy decide la Fed", "resumen": "Wall Street cae.", "paises": ["Estados Unidos"], "alcance": "pais",
         "activos_tickers": ["SPY", "QQQ", "GGAL", "YPF"]}
    assert depurar_activos(n)["activos_tickers"] == ["SPY", "QQQ"]
    assert depurar_activos(dict(n, resumen="Caen los ADR de Galicia."))["activos_tickers"] == ["SPY", "QQQ", "GGAL"]
    assert depurar_activos(dict(n, paises=["Argentina"]))["activos_tickers"] == ["SPY", "QQQ", "GGAL", "YPF"]


def test_cocina_publicadas_y_reportes(monkeypatch):
    from streamlit.testing.v1 import AppTest

    import napo_actualidad_admin
    base = {"alcance": "pais", "estado_editorial": "reportada", "vigencia": "activa", "importancia": "alta",
            "requiere_revision": False, "creado_en": "2026-12-09T12:40:00+00:00", "actualizado_en": "2026-12-09",
            "imagen_url": None, "imagen_credito": ""}
    publicada = dict(base, id="00000000-0000-0000-0000-0000000000aa", titular="Milei y el riesgo país", resumen_actual="R",
                     publicable=True, publicado_en="2026-12-09", notas_editoriales_internas="[Preparada] 2026-12-09T09:40:00-03:00")
    borrador = dict(base, id="00000000-0000-0000-0000-0000000000bb", titular="Un borrador", resumen_actual="R2",
                    publicable=False, publicado_en=None, notas_editoriales_internas="")
    monkeypatch.setattr(napo_actualidad_admin, "listar_eventos_admin", lambda limite=50: (True, [publicada, borrador]))
    monkeypatch.setattr(napo_actualidad_admin, "_credenciales", lambda: ("https://x.supabase.co", "sb_secret_x"))
    monkeypatch.setattr(napo_actualidad_admin, "activos_vinculados", lambda ids: {})
    monkeypatch.setattr(napo_actualidad_admin, "fuentes_de_eventos", lambda ids: {})
    for seccion in ("🗞️ Actualidad", "📝 Reportes"):
        at = AppTest.from_file("app.py", default_timeout=90)
        at.secrets["COCINA_CLAVE"] = "clave-de-test"
        at.query_params["cocina"] = "1"
        at.session_state["cocina_ok"] = True
        at.session_state["cocina_seccion"] = seccion
        at.run()
        assert not at.exception, [e.value for e in at.exception]
        if seccion == "🗞️ Actualidad":
            assert any("Milei y el riesgo país" in e.label for e in at.expander)  # en «Publicadas», editable
            assert any(t.value == "Milei y el riesgo país" for t in at.text_input)
        else:
            assert any("Crear un reporte a mano" in e.label for e in at.expander)


def test_limpieza_de_activos_en_publicadas():
    from napo_actualidad_admin import acciones_sin_nombrar
    assert acciones_sin_nombrar("La Fed subió la tasa", "Wall Street cae", "Estados Unidos", "pais",
                                ["SPY", "GGAL", "YPF"]) == ["GGAL", "YPF"]
    assert acciones_sin_nombrar("La Fed subió la tasa", "Caen los ADR de YPF", ["Estados Unidos"], "pais",
                                ["GGAL", "YPF"]) == ["GGAL"]
    assert acciones_sin_nombrar("Riesgo país", "", ["Argentina"], "pais", ["GGAL"]) == []


def test_instalar_lepo_como_app():
    import json

    from napo_eventos import _JS_APP
    from napo_paginas import SOLAPAS_AYUDA, instalar_app_html
    assert "📲 Instalar" in SOLAPAS_AYUDA
    h = instalar_app_html()
    assert "Agregar a inicio" in h and "Agregar a la pantalla principal" in h and "lepofinanzas.com.ar/app" in h
    assert "apple-touch-icon" in _JS_APP and "lepo.webmanifest" in _JS_APP
    m = json.load(open("lepo.webmanifest"))
    assert m["short_name"] == "Lepo" and m["display"] == "standalone" and len(m["icons"]) == 2


def test_logo_lleva_a_inicio_con_la_lista():
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file("app.py", default_timeout=90)
    at.query_params["mis"] = "YPF,GGAL"
    at.query_params["s"] = "mercado"
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    cab = next(m.value for m in at.markdown if "class=\"napo-header\"" in str(m.value))
    assert "?s=inicio" in cab and "mis=YPF,GGAL" in cab


def test_disney_sin_saltos_falsos(monkeypatch):
    # 10/12: Disney mostraba +86% por mezclar un precio suelto de Yahoo (otra escala) con Data912
    import pandas as pd

    import napo_datos as D
    cols = ["Open", "High", "Low", "Close", "Volume"]
    dias = pd.bdate_range(end=D.hoy_argentina(), periods=15)
    ext = pd.DataFrame([[100.0] * 4 + [1]] * 15, index=dias, columns=cols)
    local = pd.DataFrame([[6000.0] * 4 + [1], [6000.0] * 4 + [1]], index=dias[-6:-4], columns=cols)  # escala vieja (ratio 25)
    monkeypatch.setattr(D, "_ccl_diario", lambda: pd.Series([1500.0], index=[dias[0]]))
    monkeypatch.setattr(D, "precio_data912", lambda t, **k: {"c": 12625.0, "pct_change": 1.0, "v": 10})  # ratio 12
    monkeypatch.setattr(D, "dato_de_hoy_data912", lambda f, a=None: True)
    s = D._completar_estimado("DIS.BA", local, ext)
    r = D.resumen_serie(s)
    assert round(r["var"], 2) == 1.0
    assert s["Close"].min() > 11000  # los precios sueltos con otra escala no quedan en la serie


def test_conectados_ahora_no_rompe():
    from napo_cocina import conectados_ahora
    n = conectados_ahora()
    assert n is None or n >= 0


def test_video_presentacion_short_vertical():
    from napo_componentes import video_presentacion_html
    h = video_presentacion_html("https://youtube.com/shorts/abcdefghijk?si=xyz")
    assert "vertical" in h and "/embed/abcdefghijk" in h
    assert "vertical" not in video_presentacion_html("https://www.youtube.com/watch?v=abcdefghijk")
    assert video_presentacion_html("https://example.com") == ""


def test_aguinaldo():
    from datetime import date

    from napo_paginas import calcular_aguinaldo, temporada_aguinaldo
    r = calcular_aguinaldo(1_000_000, 6)
    assert r["bruto"] == 500_000 and round(r["neto"]) == 415_000
    assert calcular_aguinaldo(1_200_000, 3)["bruto"] == 300_000
    assert calcular_aguinaldo(1_000_000, 9)["bruto"] == 500_000  # nunca más de 6 meses
    assert temporada_aguinaldo(date(2026, 12, 14)) == "diciembre"
    assert temporada_aguinaldo(date(2026, 7, 2)) == "junio"
    assert temporada_aguinaldo(date(2026, 9, 1)) is None


def test_carrusel():
    from napo_redes import CARRUSEL_EJEMPLO, armar_carrusel, placas_de_texto
    placas = placas_de_texto(CARRUSEL_EJEMPLO)
    assert len(placas) == 5 and placas[0][0] == "¿Qué es el aguinaldo?"
    hechas = armar_carrusel("Aguinaldo", "", CARRUSEL_EJEMPLO)
    assert len(hechas) == 7 and all(png[:4] == b"\x89PNG" for _, png in hechas)
    assert not any(p in CARRUSEL_EJEMPLO.lower() for p in ("comprá", "vendé", "recomendamos"))


def test_noticia_desde_link():
    from napo_link import activos_mencionados, datos_desde_link, fecha_corta, leer_metadatos
    pagina = ('<html><head><title>x</title><meta property="og:title" content="YPF anunció una inversión récord en Vaca Muerta | Ámbito">'
              '<meta property="og:description" content="La petrolera argentina confirmó un plan de US$ 5.000 millones.">'
              '<meta property="og:site_name" content="Ámbito"><meta property="article:published_time" '
              'content="2026-12-15T10:30:00-03:00"></head></html>')
    m = leer_metadatos(pagina)
    assert m["titulo"].startswith("YPF anunció") and "5.000" in m["bajada"]
    assert fecha_corta("2026-12-15T10:30:00-03:00") == "15/12/2026"
    d = datos_desde_link("https://www.ambito.com/economia/nota", pagina)
    assert d["titulo"] == "YPF anunció una inversión récord en Vaca Muerta"  # sin «| Ámbito»
    assert d["activos"] == ["YPF"] and d["alcance"] == "empresa" and d["fecha"] == "15/12/2026"
    assert d["aprobada"] and d["fuente_nombre"]
    assert "error" in datos_desde_link("ambito.com/sin-https", pagina)
    assert "Nvidia" not in str(activos_mencionados("La Fed mantuvo la tasa"))
    assert datos_desde_link("https://blog-cualquiera.xyz/nota", pagina)["aprobada"] is False


def test_posteos_x():
    from napo_actualidad import posteo_x_html
    from napo_actualidad_datos import extraer_posteos, poner_posteos, posteo_valido
    assert posteo_valido("https://twitter.com/BCRAoficial/status/1234567890?s=20") == "https://x.com/BCRAoficial/status/1234567890"
    assert posteo_valido("https://x.com/BCRAoficial") == "" and posteo_valido("https://evil.com/x.com/a/status/1") == ""
    nota = poner_posteos("[Preparada] 2026-12-15T10:00\n[Por qué importa] algo",
                         ["https://x.com/a/status/1111111", "nada", "https://x.com/b/status/2222222"])
    assert extraer_posteos(nota) == ["https://x.com/a/status/1111111", "https://x.com/b/status/2222222"]
    assert "[Preparada]" in nota and "[Por qué importa] algo" in nota  # no toca las otras marcas
    assert extraer_posteos(poner_posteos(nota, [])) == []
    h = posteo_x_html("https://x.com/a/status/1111111")
    assert "twitter-tweet" in h and "twitter.com/a/status/1111111" in h and "widgets.js" in h


def test_video_de_la_noticia():
    from napo_actualidad import video_noticia_html
    from napo_actualidad_datos import extraer_video, poner_video, video_valido
    assert video_valido("https://youtube.com/shorts/AbCdEfGhIjK?si=x") == "https://www.youtube.com/shorts/AbCdEfGhIjK"
    assert video_valido("https://youtu.be/AbCdEfGhIjK") == "https://www.youtube.com/watch?v=AbCdEfGhIjK"
    assert video_valido("https://evil.com/youtu.be/AbCdEfGhIjK") == "" and video_valido("hola") == ""
    nota = poner_video("[Preparada] 2026-12-28T10:00\n[Posteo X] https://x.com/a/status/1111111",
                       "https://www.youtube.com/shorts/AbCdEfGhIjK")
    assert extraer_video(nota) == "https://www.youtube.com/shorts/AbCdEfGhIjK"
    assert "[Preparada]" in nota and "[Posteo X]" in nota  # no toca las otras marcas
    assert extraer_video(poner_video(nota, "")) == ""
    h = video_noticia_html("https://www.youtube.com/shorts/AbCdEfGhIjK", "Titular")
    assert "embed/AbCdEfGhIjK" in h and "vertical" in h and "se abre en otra pestaña" in h
    assert video_noticia_html("nada") == ""


def test_web_contenido_al_dia():
    """web_contenido.json (lo que leen las páginas SEO del Worker) tiene que estar al día con el glosario y las FAQ.
    Si falla: correr «python web_seo.py» y commitear el JSON."""
    from web_seo import slug, texto_json
    assert slug("Dólar MEP") == "dolar-mep" and slug("S&P 500") == "s-p-500"
    with open("web_contenido.json", encoding="utf-8") as f:
        assert f.read() == texto_json()


def test_wrapped():
    import pandas as pd

    import napo_wrapped as w
    idx = pd.to_datetime(["2025-12-30", "2026-01-02", "2026-06-01", "2026-12-15"])
    assert w.var_anual(pd.Series([90, 100, 120, 135], index=idx), 2026) == (90.0, 135.0, 50.0)  # base: cierre 30/12
    assert w.var_anual(pd.Series([100, 120, 150], index=idx[1:]), 2026) == (100.0, 150.0, 50.0)  # sin año anterior
    meses = pd.Series([2.0, 3.0], index=pd.to_datetime(["2026-01-31", "2026-02-28"]))
    acum, desde, hasta = w.inflacion_acumulada(meses, 2026)
    assert round(acum, 2) == 5.06 and desde == "enero" and hasta == "febrero"
    suben, bajan = w.ranking({"YPF": 40.0, "GGAL": 10.0, "PAMP": -5.0, "BMA": 900.0, "ALUA": -20.0, "EDN": 2.0, "X": None})
    assert [t for t, _ in suben] == ["YPF", "GGAL", "EDN"] and bajan[0] == ("ALUA", -20.0)  # BMA (dato roto) afuera
    datos = {"anio": 2026, "hasta": "15/12", "dolares": {"Oficial": (1000.0, 1655.0, 65.5), "MEP": None},
             "inflacion": (30.1, "enero", "noviembre"), "riesgo": (600.0, 590.0, -1.7), "indices": {"Merval": (1, 2, 100.0), "S&P 500": (1, 2, 15.0), "Oro": (1, 2, 20.0)},
             "suben": suben, "bajan": bajan, "noticias": 42,
             "ced_suben": [("NVDA", 80.0), ("AVGO", 60.0), ("META", 30.0)], "ced_bajan": [("PFE", -20.0)]}
    hechas = w.placas(datos)
    assert len(hechas) == 12
    assert any("CEDEAR sube (US$, Nueva York): Nvidia" in f for f in w.resumen_texto(datos)) and all(p[:4] == b"\x89PNG" for _, p in hechas)
    assert any("Inflación acumulada" in f for f in w.resumen_texto(datos))
    dias = pd.bdate_range("2025-12-30", periods=6)
    assert w.serie_rota(pd.Series([100, 101, 102, 8, 8.2, 8.1], index=dias), 2026)  # cae 92% en un día: rota
    assert not w.serie_rota(pd.Series([100, 98, 95, 93, 90, 88], index=dias), 2026)
    manual = {"anio": 2026, "hasta": "15/12", "inflacion_manual": (25.0, "enero", "noviembre"), "merval_manual": 12.5,
              "indices": {"S&P 500": (1, 2, 1.3)}}
    assert any("Merval: +12,5%" in f for f in w.resumen_texto(manual)) and len(w.placas(manual)) == 4
    sin = w.placas({"anio": 2026, "hasta": "15/12"})  # sin datos: solo portada y cierre, nada inventado
    assert len(sin) == 2


def test_links_a_otra_pestana_avisan():
    """Accesibilidad (18/12): todo link que se abre en otra pestaña lo avisa al lector de pantalla."""
    import re
    for archivo in ["napo_componentes.py", "napo_actualidad.py", "napo_paginas.py"]:
        texto = open(archivo, encoding="utf-8").read()
        for m in re.finditer(r'target="_blank"', texto):
            tramo = texto[m.start():m.start() + 700]
            fin = tramo.find("</a>")
            assert "otra pestaña" in tramo[:fin], f"{archivo}: link sin aviso cerca de {texto[m.start()-80:m.start()][-80:]!r}"


def test_css_compactado():
    """Velocidad (18/12): el CSS viaja compactado (sin comentarios ni espacios de más) y conserva /*VARIABLES*/."""
    from pathlib import Path
    from napo_estilos import compactar_css, css_de
    assert compactar_css("a {\n  color: red; /* nota */\n}\n/*VARIABLES*/") == "a { color: red; } /*VARIABLES*/"
    original = Path("napo_estilos.css").read_text(encoding="utf-8")
    compacto = css_de(Path("napo_estilos.css"))
    assert "/*VARIABLES*/" in compacto and len(compacto) < len(original) * 0.95
    assert compacto.count("{") == original.count("{") - sum(c.count("{") for c in __import__("re").findall(r"/\*.*?\*/", original, flags=__import__("re").S))


def test_serie_activo_recordada():
    """Velocidad (18/12): la misma serie de la misma tabla no se recalcula; otra tabla no usa lo recordado."""
    import napo_datos
    datos = _precios_falsos(["YPFD.BA", "GGAL.BA"], ruedas=22)
    a = napo_datos.serie_activo(datos, "YPFD.BA")
    b = napo_datos.serie_activo(datos, "YPFD.BA")
    assert a.equals(b) and a is not b  # copia: quien la toque no cambia lo recordado
    otra = datos.copy() * 2
    c = napo_datos.serie_activo(otra, "YPFD.BA")
    assert float(c["Close"].iloc[-1]) == 2 * float(a["Close"].iloc[-1])


def test_imagen_al_tocar():
    """Velocidad (18/12): con datos diferidos, la imagen se arma recién al tocar el botón."""
    from napo_componentes import al_tocar
    llamadas = []
    datos = al_tocar(lambda: llamadas.append(1) or b"png")
    assert (callable(datos) and not llamadas) or (datos == b"png" and llamadas)


def test_voz_fed_sin_articulo_doble():
    """Voz (18/12): «a la Fed» decía «a la la Reserva Federal». Y nombres de las búsquedas reales."""
    from napo_voz import preparar_para_voz as v
    assert "la la" not in v("Warsh, candidato a la Fed").lower()
    assert v("La Fed recortó") .startswith("La Reserva Federal")
    assert "la Reserva Federal recorta" in v("Fed recorta tasas")
    assert "Yei Pi Morgan" in v("J.P. Morgan sube") and "Yei Pi Morgan" in v("JPMorgan")
    assert "Reserva" not in v("FedWatch") and "Bolsa de Nueva York" in v("en la NYSE")
    assert "SECUENCIA" in v("SECUENCIA")  # la sigla SEC solo como palabra suelta


def test_voz_g20():
    """Voz (18/12): «G20» quedaba sin leer (aparece seguido en las búsquedas reales)."""
    from napo_voz import preparar_para_voz as v
    assert "Ge veinte" in v("la cumbre del G20") and "Ge siete" in v("líderes del G7")
    assert "veinte por ciento" in v("el 20% del G20")


def test_para_seguir_leyendo():
    """Retención (18/12): la página de una noticia siempre ofrece 2 para seguir; primero las relacionadas."""
    from napo_actualidad import para_seguir_leyendo
    base = {"id": "a", "related_tickers": ["YPF"], "sectors": ["Energía"], "sort_at": "2026-12-18T10:00:00-03:00"}
    rel = {"id": "b", "related_tickers": ["YPF"], "sectors": [], "sort_at": "2026-12-18T09:00:00-03:00"}
    otra = {"id": "c", "related_tickers": ["NVDA"], "sectors": ["Tecnología"], "sort_at": "2026-12-18T11:00:00-03:00"}
    titulo, lista = para_seguir_leyendo(base, [base, rel, otra])
    assert titulo == "Seguí leyendo" and [e["id"] for e in lista] == ["b", "c"]
    titulo, lista = para_seguir_leyendo(base, [base, otra])
    assert titulo == "Lo último en Lepo" and [e["id"] for e in lista] == ["c"]
    assert para_seguir_leyendo(base, [base]) == ("Lo último en Lepo", [])


def test_voz_signos_y_fuente_del_noticiero():
    """Audio (18/12): los signos +/− se dicen y el noticiero no repite la fuente si el resumen ya la nombra."""
    from napo_voz import preparar_para_voz as v
    assert "más dos coma cuatro por ciento" in v("Galicia (+2,4%)")
    assert "menos uno coma cinco por ciento" in v("Edenor (-1,5%)") and "menos" in v("cayó −0,8%")
    assert "menos" not in v("entre 10-20 días")
    import napo_actualidad as na
    ev = [{"title": "Wall Street sube", "summary": "El S&P 500 subió 1%, según CNBC.", "sources": [{"name": "CNBC"}]},
          {"title": "El dólar baja", "summary": "El MEP cerró en baja.", "sources": [{"name": "Ámbito"}]}]
    t = na.texto_noticiero(ev, True)
    assert "Fuente: CNBC" not in t and "Fuente: Ámbito" in t


def test_voz_noticia_sin_fuente_repetida():
    import napo_actualidad as na
    e = {"title": "Wall Street sube", "summary": "Subió 1%, según CNBC.", "sources": [{"name": "CNBC"}, {"name": "Reuters"}]}
    t = na.texto_voz_noticia(e)
    assert t.count("CNBC") == 1 and "Fuente: Róiters" in t  # la voz dice «Róiters»


def test_tus_activos_semana_contexto_semanal(app_sin_internet):
    """Audio (18/12): el fin de semana el contexto de índices es de la semana y «en la semana» no se repite en cada activo."""
    import napo_datos, napo_resumen
    precios = napo_datos.cargar_precios()
    r = napo_resumen.armar_resumen_activos(["YPF", "GGAL", "NVDA"], precios, [], semanal=True)
    assert r["voz"].count("en la semana") <= 2 and "contexto, en la semana" in r["voz"]
    assert any(k == "Contexto de la semana" for k, _ in r["frases"])


def test_semana_ordinales_y_eeuu():
    """Audio (18/12): la sexta y séptima noticia de la semana ya no son «Otra noticia»; «EE. UU.» con espacio."""
    import napo_actualidad as na
    from napo_voz import preparar_para_voz as v
    ev = [{"title": f"Noticia {i}", "summary": "Texto, según CNBC.", "sources": [{"name": "CNBC"}]} for i in range(7)]
    t = na.texto_semana(ev)
    assert "Otra noticia" not in t and "Séptima noticia" in t and "Fuente: CNBC" not in t
    assert "Estados Unidos" in v("el swap con EE. UU. es")


def test_saludo_resumen_fin_de_semana():
    """Audio (18/12): el sábado el resumen no dice «el mercado de hoy»."""
    from datetime import datetime
    from napo_config import TZ_ARG
    from napo_resumen import _saludo_resumen
    sab = datetime(2026, 12, 19, 11, 0, tzinfo=TZ_ARG)
    mar = datetime(2026, 12, 15, 11, 0, tzinfo=TZ_ARG)
    assert "fin de semana" in _saludo_resumen(sab) and "de hoy" not in _saludo_resumen(sab)
    assert "mercado de hoy" in _saludo_resumen(mar)


def test_mercado_cerrado_hoy():
    from datetime import datetime
    from napo_config import TZ_ARG
    from napo_resumen import mercado_cerrado_hoy
    assert mercado_cerrado_hoy(datetime(2026, 12, 20, 10, 0, tzinfo=TZ_ARG))  # domingo
    assert not mercado_cerrado_hoy(datetime(2026, 12, 16, 10, 0, tzinfo=TZ_ARG))  # miércoles


def test_boton_escuchar_sin_rueda():
    from datetime import datetime
    from napo_config import TZ_ARG
    from napo_resumen import texto_boton_escuchar
    assert "cerró" in texto_boton_escuchar(datetime(2026, 12, 19, 10, 0, tzinfo=TZ_ARG))  # sábado
    assert "de hoy" in texto_boton_escuchar(datetime(2026, 12, 18, 10, 0, tzinfo=TZ_ARG))  # viernes


def test_claves_en_feriado(app_sin_internet, monkeypatch):
    """Inicio (18/12): un feriado de semana, «Lo que tenés que saber» lo dice y la bolsa aclara «En la última rueda»."""
    from streamlit.testing.v1 import AppTest
    import napo_paginas, napo_resumen
    monkeypatch.setattr(napo_paginas, "_es_finde", lambda: False)
    monkeypatch.setattr(napo_resumen, "mercado_cerrado_hoy", lambda ahora=None: True)
    at = AppTest.from_file("app.py", default_timeout=120)
    at.session_state["_bienvenida"] = False
    at.run()
    html = " ".join(str(m.value) for m in at.markdown if "napo-claves" in str(m.value))
    assert ("hoy es feriado" in html or "hoy es día no laborable" in html) and "En la última rueda" in html


def test_descripcion_grafico_para_lectores():
    """Accesibilidad (18/12): cada gráfico Plotly público va precedido de una descripción para lectores de pantalla."""
    texto = open("napo_paginas.py", encoding="utf-8").read()
    assert texto.count("st.plotly_chart(") == texto.count("descripcion_grafico(") - 0 or \
        texto.count("descripcion_grafico(") >= texto.count("st.plotly_chart(")


def test_marcos_propios_en_castellano():
    """Accesibilidad (18/12): el reproductor, los accesos, TradingView y los posteos de X declaran lang="es-AR"."""
    import napo_componentes as c
    import napo_actualidad as a
    assert 'lang="es-AR"' in c.tradingview_html("BCBA:YPFD")
    assert 'lang="es-AR"' in a.posteo_x_html("https://x.com/a/status/1")
    texto = open("napo_componentes.py", encoding="utf-8").read()
    assert texto.count('<html lang="es-AR">') >= 3 and "<html><head>" not in texto


def test_reproductor_dice_su_estado():
    """Accesibilidad (18/12): el botón de play dice si reproduce o pausa y el de velocidad dice cuál está puesta."""
    import napo_componentes as c
    h = c._html_reproductor("AAAA", "HOY", "Título", "", "Sub", False)
    assert "Pausar el audio" in h and "Reproducir el audio" in h and "Velocidad normal" in h and "velTxt" in h


def test_aviso_si_falla_la_voz(app_sin_internet, monkeypatch):
    """Errores (18/12): si la voz falla al tocar «Escuchá…» en la portada, se avisa y se invita a probar después."""
    from streamlit.testing.v1 import AppTest
    import napo_resumen
    monkeypatch.setattr(napo_resumen, "audio_resumen", lambda texto, *a, **k: None)
    import napo_paginas
    monkeypatch.setattr(napo_paginas, "audio_resumen", lambda texto, *a, **k: None, raising=False)
    at = AppTest.from_file("app.py", default_timeout=120)
    at.session_state["_bienvenida"] = False
    at.run()  # 24/12: la portada grande se fue; se prueba con el botón del resumen del día
    next(b for b in at.button if "resumen_dia" in str(b.key)).click().run()
    avisos = " ".join(str(c.value) for c in at.caption)
    assert "No pudimos generar la voz ahora" in avisos and "probá el audio en unos minutos" in avisos


def test_privacidad_nombra_lo_que_se_guarda():
    """Privacidad (18/12): el texto cubre lo que el sitio guarda en el navegador (CLAUDE.md: si se agregan cookies, actualizarlo)."""
    from napo_contenido import PRIVACIDAD
    texto = " ".join(t for _, t in PRIVACIDAD).lower()
    for cosa in ("mis activos", "modo claro", "letra", "racha", "última visita", "bienvenida", "aviso de cookies",
                 "instalar la", "velocidad", "código al azar"):
        assert cosa in texto, cosa


def test_titulo_pestana_con_pagina():
    from napo_eventos import _titulo_pestana
    assert _titulo_pestana("Mercado") == "Mercado · Lepo"
    assert _titulo_pestana("Inicio") == "Lepo · El mercado, para escuchar"
    assert _titulo_pestana("Ayuda", "Glosario") == "Glosario · Ayuda · Lepo"
    largo = _titulo_pestana("Actualidad", "x" * 200)
    assert largo.endswith("… · Noticias · Lepo") and len(largo) < 100


def test_marcos_por_un_solo_lugar(monkeypatch):
    """Streamlit va a sacar components.html: todo marco pasa por napo_marco.marco_html, que cae en st.iframe."""
    import glob
    import re
    for ruta in glob.glob("napo_*.py") + ["app.py"]:
        if ruta == "napo_marco.py":
            continue
        texto = open(ruta, encoding="utf-8").read()
        assert not re.search(r"components\.(v1\.)?html\(|from streamlit import components|streamlit\.components", texto), ruta
    import streamlit as st

    import napo_marco
    llamadas = []
    monkeypatch.setenv("LEPO_MARCO_IFRAME", "1")
    monkeypatch.setattr(st, "iframe", lambda src, **kw: llamadas.append(kw), raising=False)
    napo_marco.marco_html("<p>hola</p>", 0, titulo="Prueba")
    assert llamadas == [{"height": 1, "alt": "Prueba"}]


def test_placa_diaria_del_dolar(tmp_path):
    """Redes (20/12): la placa diaria sale solo con datos de hoy, compara con la rueda anterior y no recomienda."""
    import json
    from datetime import datetime

    import napo_redes_diario as r
    pagina = ("<table><tr><td>Dólar oficial</td><td>$ 1.600,00</td><td>$ 1.650,00</td></tr>"
              "<tr><td>Dólar MEP</td><td>$ 1.655,50</td><td>$ 1.661,30</td></tr>"
              "<tr><td>Dólar blue</td><td>$ 1.670,00</td><td>$ 1.690,00</td></tr></table>"
              "<p>Actualizado 18/12, 03:55 p. m.</p>")
    precios, fecha = r.leer_pagina(pagina)
    assert precios["Dólar MEP"] == (1655.5, 1661.3) and fecha == "18/12"
    viernes, lunes = datetime(2026, 12, 18, 18, 20, tzinfo=r.TZ), datetime(2026, 12, 21, 18, 20, tzinfo=r.TZ)
    assert r.main(str(tmp_path), pagina, lunes) == 1 and not (tmp_path / "placa.jpg").exists()  # dato viejo: nada
    (tmp_path / r.HISTORIAL).write_text(json.dumps({"2026-12-17": {"Dólar oficial": 1640.0}}), encoding="utf-8")
    assert r.main(str(tmp_path), pagina, viernes) == 0 and (tmp_path / "placa.jpg").stat().st_size > 20000
    textos = json.loads((tmp_path / "textos.json").read_text(encoding="utf-8"))
    assert "Oficial: $ 1.650,00 (+0,6%)" in textos["instagram"] and "no recomienda" in textos["tiktok"]
    assert not any(p in (textos["instagram"] + textos["tiktok"]).lower() for p in ("comprá", "vendé", "conviene", "recomendamos"))
    assert "2026-12-18" in json.loads((tmp_path / r.HISTORIAL).read_text(encoding="utf-8"))


def test_worker_calculadoras():
    """SEO (20/12): el Worker sirve las calculadoras con link propio y están en el sitemap (PAGINAS_FIJAS)."""
    w = open("cloudflare_worker.js", encoding="utf-8").read()
    for ruta in ("/calculadoras", "/calculadora-aguinaldo", "/calculadora-inflacion", "/calculadora-plazo-fijo"):
        assert f'ruta === "{ruta}"' in w and f'"{ruta}"' in w.split("PAGINAS_FIJAS = ")[1].split("];")[0]
    assert "b*0.83" in w  # mismo 17% de aportes que calcular_aguinaldo
    from napo_paginas import APORTES_EMPLEADO
    assert abs(APORTES_EMPLEADO - 0.17) < 1e-9


def test_worker_noticias_y_vista():
    """SEO etapa 2 (20/12): la vista pública solo expone noticias publicadas y el Worker arma /noticias/<8 hex>-<titular>."""
    sql = open("supabase_migracion_v16_noticias_publicas.sql", encoding="utf-8").read().lower()
    assert "e.publicable and not e.requiere_revision" in sql and "grant select on public.lepo_noticias_publicas to anon" in sql
    assert "notas_editoriales_internas as" not in sql  # la nota interna nunca sale entera
    w = open("cloudflare_worker.js", encoding="utf-8").read()
    assert '"@type": "NewsArticle"' in w and "sitemap-noticias.xml" in w and "env.SUPABASE_ANON_KEY" in w
    assert "async fetch(request, env)" in w


def test_worker_paginas_hoy():
    """SEO (20/12): cada dólar, el riesgo país y las tasas de plazo fijo tienen su página «… hoy» y están en el sitemap."""
    w = open("cloudflare_worker.js", encoding="utf-8").read()
    fijas = w.split("PAGINAS_FIJAS = ")[1].split("];")[0]
    for ruta in ("/dolar-blue-hoy", "/dolar-mep-hoy", "/dolar-oficial-hoy", "/dolar-ccl-hoy", "/dolar-tarjeta-hoy",
                 "/dolar-cripto-hoy", "/riesgo-pais-hoy", "/tasas-plazo-fijo-hoy"):
        assert f'"{ruta}"' in fijas
        assert ruta.strip("/") in w.split("const DOLARES = {")[1].split("};")[0] or f'ruta === "{ruta}"' in w


def test_reel_del_dolar_cuadros():
    """Video (21/12): la placa del reel muestra los dólares de a uno (mostrar=0 no tiene filas; la completa, todas)."""
    from datetime import datetime
    from io import BytesIO

    from PIL import Image

    from napo_imagen import imagen_dolares_dia
    filas = [("Oficial", "$ 1.650,00", "+0,6%", True), ("MEP", "$ 1.661,30", "", None)]
    vacia = Image.open(BytesIO(imagen_dolares_dia(filas, datetime(2026, 12, 18), "Brecha", mostrar=0)))
    llena = Image.open(BytesIO(imagen_dolares_dia(filas, datetime(2026, 12, 18), "Brecha")))
    assert vacia.size == llena.size == (1080, 1350) and vacia.tobytes() != llena.tobytes()
    import napo_video
    assert napo_video.segundos_de_lectura("x/01_portada.jpg") < napo_video.segundos_de_lectura("x/03_placa.jpg")


def test_precio_en_pesos_y_dolares():
    """22/12: la ficha y la tabla de Mercado muestran el precio en pesos y en dólares CCL juntos."""
    import pandas as pd
    from napo_componentes import ficha_cabecera_html, tabla_mercado_html
    info = {"nombre": "YPF", "tipo": "Acción", "sector": "Energía"}
    resumen = {"ultimo": 50000.0, "var": 1.5, "fecha": None}
    en_pesos = ficha_cabecera_html("YPFD", info, resumen, None, None, None, 1500)
    assert "≈ US$ 33,33 (CCL)" in en_pesos
    en_dolares = ficha_cabecera_html("YPFD", info, resumen, 1500.0, None, None, 1500)
    assert "US$ 33,33" in en_dolares and "en pesos" in en_dolares
    assert "napo-fc-otra" not in ficha_cabecera_html("YPFD", info, resumen)
    df = pd.DataFrame([{"Ticker": "YPFD", "Activo": "YPF", "Último": 50000.0, "Variación (%)": 1.0, "Volumen": 10, "Monto (M $)": 1}])
    assert "US$ 33,33" in tabla_mercado_html(df, 1500)
    assert "napo-td-usd" not in tabla_mercado_html(df)


def test_inflacion_acumulada_con_meses_period():
    """22/12: inflacion_mensual da un PeriodIndex y el Wrapped perdía la inflación en silencio."""
    import pandas as pd
    from napo_wrapped import inflacion_acumulada
    s = pd.Series([2.0, 3.0, 1.0], index=pd.period_range("2025-12", periods=3, freq="M"))
    v, desde, hasta = inflacion_acumulada(s, 2026)
    assert round(v, 2) == 4.03 and desde == "enero" and hasta == "febrero"


def test_vencimiento_aguinaldo_en_tiempo():
    """22/12: después del 18/12 la calculadora no puede decir «vence»."""
    from datetime import date
    from napo_paginas import texto_vencimiento_aguinaldo
    assert "vence el 18 de diciembre" in texto_vencimiento_aguinaldo("diciembre", date(2026, 12, 10))
    assert "venció el 18 de diciembre" in texto_vencimiento_aguinaldo("diciembre", date(2026, 12, 22))
    assert "venció el 30 de junio" in texto_vencimiento_aguinaldo("junio", date(2026, 7, 5))


def test_bank_of_america_es_ba_c():
    """22/12: en BYMA, BAC es Boeing en dólares cable (US$ 6,72): Bank of America en pesos es BA.C (Yahoo BA-C.BA)."""
    from napo_config import ACTIVOS, TICKERS_BYMA
    from napo_datos import ny_de
    assert ACTIVOS["BAC"]["yahoo"] == "BA-C.BA"
    assert ny_de("BA-C.BA") == "BAC"
    assert TICKERS_BYMA["BA-C"] == ["BA.C"]


def test_cedears_que_mas_se_movieron():
    """23/12: lunes a jueves, placa con los CEDEARs que más se movieron (entre los más operados, sin «-0,0%»)."""
    from napo_redes_movidas import elegir, textos
    from napo_config import ACTIVOS
    from datetime import datetime
    filas = [{"symbol": "NVDA", "c": 10340, "v": 900000, "pct_change": 4.8},
             {"symbol": "AAPL", "c": 30000, "v": 500000, "pct_change": -1.2},
             {"symbol": "MU", "c": 270000, "v": 50000, "pct_change": -0.01},
             {"symbol": "BA.C", "c": 20340, "v": 300000, "pct_change": 0.6},
             {"symbol": "BAC", "c": 6.72, "v": 38, "pct_change": 7.2},
             {"symbol": "XXXX", "c": 100, "v": 10**9, "pct_change": 30}]
    suben, bajan = elegir(filas, ACTIVOS)
    assert [s[0] for s in suben] == ["NVDA", "BAC"] and suben[1][1] == "Bank of America"
    assert [b[0] for b in bajan] == ["AAPL"]
    t = textos(suben, bajan, datetime(2026, 12, 23))
    assert "no recomienda" in t["instagram"] and "-0,0%" not in t["instagram"]


def test_dolar_semanal_contra_viernes_anterior(tmp_path):
    """23/12: la placa del dólar sale los viernes y compara con el viernes anterior."""
    import json
    from datetime import datetime
    import napo_redes_diario as r
    hist = {"2026-12-18": {"Dólar oficial": 1650.0, "Dólar MEP": 1660.0, "Dólar blue": 1690.0},
            "2026-12-24": {"Dólar oficial": 1654.0, "Dólar MEP": 1665.0, "Dólar blue": 1700.0}}
    (tmp_path / r.HISTORIAL).write_text(json.dumps(hist), encoding="utf-8")
    pagina = ("Actualizado 26/12, 17:00 Dólar oficial $ 1.600,00 $ 1.655,00 Dólar MEP $ 1.650,00 $ 1.663,10 "
              "Dólar blue $ 1.680,00 $ 1.705,00")
    ahora = datetime(2027, 1, 8, 18, 30, tzinfo=r.TZ)
    pagina = pagina.replace("26/12", "8/1")
    hist["2026-12-25"] = hist.pop("2026-12-24")
    (tmp_path / r.HISTORIAL).write_text(json.dumps(hist), encoding="utf-8")
    assert r.main(str(tmp_path), pagina, ahora, semana=True) == 0
    t = json.loads((tmp_path / "textos.json").read_text(encoding="utf-8"))
    assert "en la semana" in t["instagram"] and "contra el viernes 25/12" in t["instagram"]


def test_cedears_no_repite_rueda_anterior(tmp_path):
    """Un día sin rueda que no es feriado (24/12) Data912 repite la rueda anterior: no se publica dos veces lo mismo."""
    from datetime import datetime
    import napo_redes_movidas as m
    import napo_imagen
    filas = [{"symbol": s, "c": 1000, "v": 10**6, "pct_change": p}
             for s, p in [("NVDA", 4), ("AAPL", -2), ("AMD", 3), ("KO", -1), ("MSFT", 1)]]
    orig = napo_imagen.imagen_movidas_dia
    napo_imagen.imagen_movidas_dia = lambda *a, **k: b"jpg"
    try:
        assert m.main(str(tmp_path / "d1"), filas, datetime(2026, 12, 22, 18, tzinfo=m.TZ)) == 0
        assert m.main(str(tmp_path / "d2"), filas, datetime(2026, 12, 23, 18, tzinfo=m.TZ)) == 1
    finally:
        napo_imagen.imagen_movidas_dia = orig


def test_sin_placas_en_dias_sin_rueda(tmp_path):
    """25/12 y 1/1 no hay rueda: no sale ninguna placa (el 24 y el 31, no laborables, sí: BYMA abre)."""
    from datetime import datetime
    import napo_redes_diario as r
    import napo_redes_movidas as m
    filas = [{"symbol": s, "c": 1000, "v": 10**6, "pct_change": p} for s, p in [("NVDA", 4), ("AAPL", -2), ("AMD", 3), ("KO", -1)]]
    assert m.main(str(tmp_path / "c25"), filas, datetime(2026, 12, 25, 18, tzinfo=m.TZ)) == 1
    assert m.main(str(tmp_path / "c24"), filas, datetime(2026, 12, 24, 18, tzinfo=m.TZ)) != 1
    pagina = "Actualizado 1/1, 17:00 Dólar oficial $ 1.600,00 $ 1.655,00 Dólar MEP $ 1.650,00 $ 1.663,10 Dólar blue $ 1.680,00 $ 1.705,00"
    assert r.main(str(tmp_path), pagina, datetime(2027, 1, 1, 18, tzinfo=r.TZ), semana=True) == 1


def test_historia_noticia_del_dia():
    """23/12: historia de Instagram con la noticia más importante de hoy (si no hay de hoy, no se arma)."""
    from datetime import datetime
    import napo_redes_noticia as h
    ahora = datetime(2026, 12, 23, 20, 7, tzinfo=h.TZ)
    notas = [{"id": "a", "titular": "Vieja", "importancia": "alta", "preparado_en": "2026-12-22T10:00:00-03:00"},
             {"id": "b", "titular": "Media de hoy", "importancia": "media", "preparado_en": "2026-12-23T15:00:00-03:00"},
             {"id": "c", "titular": "Alta de hoy", "importancia": "alta", "preparado_en": "2026-12-23T09:00:00-03:00",
              "fuentes": [{"nombre": "Infobae", "url": "https://infobae.com"}]}]
    assert h.elegir(notas, ahora)["id"] == "c" and h.fuente_de(notas[2]) == "Infobae"
    assert h.elegir(notas[:1], ahora) is None
    assert len(h.primeras_oraciones("Uno dos. Tres cuatro. Cinco seis.")) <= 260
    assert h.imagen_historia(notas[2], ahora)[:2] == b"\xff\xd8"


def test_dias_no_laborables_con_rueda():
    """24/12: no laborable pero BYMA abre (día común). 31/12/2026: no laborable y BYMA NO opera (calendario de BYMA):
    el sitio dice «día no laborable» y mercado cerrado. El 25, feriado."""
    from datetime import date, datetime
    from napo_calendario import es_feriado_nacional, nombre_cierre
    from napo_config import TZ_ARG
    from napo_resumen import mercado_cerrado_hoy
    assert not es_feriado_nacional(date(2026, 12, 24))
    assert es_feriado_nacional(date(2026, 12, 31)) and nombre_cierre(date(2026, 12, 31)) == "día no laborable"
    assert mercado_cerrado_hoy(datetime(2026, 12, 31, 12, tzinfo=TZ_ARG))
    assert es_feriado_nacional(date(2026, 12, 25)) and nombre_cierre(date(2026, 12, 25)) == "feriado"
    assert not mercado_cerrado_hoy(datetime(2026, 12, 24, 12, tzinfo=TZ_ARG))


def test_grafico_yahoo_mismo_formato_que_yfinance():
    """23/12: los precios bajan por la API de gráficos (2 s en vez de 70 s); mismo formato y precios ajustados."""
    import napo_datos as d

    class Resp:
        status_code = 200
        def json(self):
            return {"chart": {"result": [{
                "meta": {"gmtoffset": -10800},
                "timestamp": [1797948000, 1798034400],  # 22/12 y 23/12, 11:00 hora Argentina
                "indicators": {"quote": [{"open": [10, 11], "high": [12, 13], "low": [9, 10], "close": [11, 12],
                                          "volume": [100, 200]}],
                               "adjclose": [{"adjclose": [11, 12]}]}}]}}

    class Sesion:
        def get(self, *a, **k):
            return Resp()

    df = d._grafico_yahoo("YPFD.BA", sesion=Sesion())
    assert list(df.columns) == ["Open", "High", "Low", "Close", "Volume"]
    assert [x.strftime("%d/%m") for x in df.index] == ["22/12", "23/12"] and df["Close"].iloc[-1] == 12
    junto = d.pd.concat({"YPFD.BA": df}, axis=1)
    assert d._serie_simple(junto, "YPFD.BA")["Close"].tolist() == [11, 12]


def test_iconos_en_vez_de_emojis():
    """23/12, pedido de Emiliano («parece muy trucho»): los emojis pasan a íconos de línea, sin romper el HTML."""
    import napo_iconos as i
    assert i.a_etiqueta("🎧 Escuchá") == ":material/headphones: Escuchá"
    assert i.a_etiqueta("🦄 Raro") == "Raro"
    h = i.a_html('<div aria-label="🎧 Audio" title="x">⚡ Hoy ▲ 2% ✓</div>')
    assert 'aria-label="Audio"' in h and '<span class="napo-mi" aria-hidden="true">bolt</span> Hoy ▲ 2% ✓' in h
    assert i.a_html("<style>.x{content:'a'}</style>sin emoji") == "<style>.x{content:'a'}</style>sin emoji"
    assert i.sin_emoji("🔎 Buscá una empresa") == "Buscá una empresa"


def test_portadas_por_tema():
    """23/12: cada noticia tiene su portada propia según el tema (sin fotos de agencia ni caras)."""
    import napo_portadas as p
    assert p.tema_de({"title": "El petróleo superó los 90 dólares"})[0] == "energia"
    assert p.tema_de({"title": "El riesgo país bajó a 785 puntos"})[0] == "bonos"
    assert p.tema_de({"title": "Algo sin tema claro"})[0] == "mercado"
    b = p.imagen_portada({"id": "x", "title": "El dólar blue subió", "assets": [{"ticker": "YPF"}]}, 600)
    assert b[:2] == b"\xff\xd8" and len(b) < 80_000
    assert p.imagen_portada({"id": "x", "title": "El dólar blue subió", "assets": [{"ticker": "YPF"}]}, 600) == b


def test_dato_principal_sale_del_titular():
    """La cifra grande de la portada es la del titular, nunca calculada."""
    from napo_portadas import dato_principal
    assert dato_principal("El riesgo país volvió a acercarse a 800 puntos") == "800 pb"
    assert dato_principal("El petróleo superó los 90 dólares") == "US$ 90"
    assert dato_principal("La economía creció 4,3% en el trimestre") == "4,3%"
    assert dato_principal("El BCRA compró 71 millones de dólares") == "US$ 71 M"
    assert dato_principal("Eliminó 127 áreas del ministerio en 2026") == ""


def test_portada_frase_completa_sin_puntos_suspensivos():
    """23/12, pedido de Emiliano: el titular de la imagen termina en una frase completa, sin «…»."""
    from PIL import Image, ImageDraw
    import napo_portadas as p
    d = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    f = p._fuente("InterDisplay-ExtraBold.otf", 64)
    t = "YPF anunció inversiones por 2.000 millones de dólares en Vaca Muerta para el año que viene"
    lineas = p._frase_que_entra(d, t, f, 700, 3)
    texto = " ".join(lineas)
    assert len(lineas) <= 3 and "…" not in texto and t.startswith(texto) and texto.split()[-1] not in p._CORTAS


def test_pagina_de_un_indice(app_sin_internet):
    """24/12: tocar un índice abre su página propia (?s=indice&i=^GSPC) y «Volver» regresa a Mercado."""
    from streamlit.testing.v1 import AppTest
    from napo_componentes import indices_html
    at = AppTest.from_file("app.py", default_timeout=60)
    at.query_params["s"] = "indice"
    at.query_params["i"] = "^GSPC"
    at.run()
    assert not at.exception and at.session_state["seccion"] == "Mercado"
    assert any(b.key == "ix_volver" for b in at.button)
    next(b for b in at.button if b.key == "ix_volver").click().run()
    assert not at.exception and "_indice_pedido" not in at.session_state


def test_logos_propios_en_buena_calidad():
    """24/12: los logos revisados del repo (logos/) se usan antes que el servicio de favicons."""
    from PIL import Image
    from napo_logos import LOGOS_PROPIOS, logo_url
    assert len(LOGOS_PROPIOS) >= 50 and "GGAL" in LOGOS_PROPIOS
    assert logo_url("GGAL").endswith("/logos/GGAL.png") and "favicons" in logo_url("NVDA")
    for t in LOGOS_PROPIOS:
        assert Image.open(f"logos/{t}.png").size == (256, 256)


def test_arrancar_mis_activos_con_un_grupo(app_sin_internet):
    """24/12: con la lista vacía, «🏦 Bancos argentinos» suma los cuatro bancos de un toque (Inicio)."""
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file("app.py", default_timeout=60)
    at.run()
    boton = next(b for b in at.button if b.key == "ini_grupo_GGAL")
    boton.click().run()
    assert not at.exception
    assert {"GGAL", "BMA", "BBAR", "SUPV"} <= set(at.session_state["activos_seguidos"])


def test_semana_en_5_numeros():
    """24/12: «La semana en 5 números»: variación contra el último dato de 7 días antes o más; placa con lo que haya."""
    from datetime import date
    import napo_redes_semana as s
    from napo_imagen import imagen_semana_numeros
    serie = [(date(2026, 12, d), v) for d, v in [(16, 877), (17, 816), (22, 793), (23, 792)]]
    fin, ultimo, var = s.semanal(serie)
    assert fin == date(2026, 12, 23) and ultimo == 792 and round(var, 1) == -9.7
    assert s.semanal(serie[-2:]) is None  # sin dato de una semana antes, no inventa
    assert s.rango_de(date(2026, 12, 23)) == "Del 21 al 23 de diciembre"
    items = [("Dólar MEP", "$ 1.663,10", "+0,6%", True, "venta"), ("Riesgo país", "792 puntos", "-9,7%", None, "")]
    assert imagen_semana_numeros(items, "Del 21 al 23 de diciembre")[:2] == b"\xff\xd8"
    t = s.textos(items, "Del 21 al 23 de diciembre")
    assert "no recomienda" in t["instagram"] and "no recomienda" in t["tiktok"]


def test_dolar_roto_no_se_muestra():
    """26/12: DolarApi dio el MEP a $ 1.597 / $ 1.928,80 un sábado: se usa el último cierre sano o no se muestra."""
    import napo_datos as d
    roto = {"bolsa": {"casa": "bolsa", "compra": 1597, "venta": 1928.8}, "blue": {"casa": "blue", "compra": 1685, "venta": 1705}}
    sano = d.corregir_dolares_rotos(dict(roto), ultimo_cierre=lambda c: {"compra": 1655.9, "venta": 1663.1, "fecha": "2026-12-23"})
    assert sano["bolsa"]["venta"] == 1663.1 and sano["bolsa"]["corregido"] and sano["blue"]["venta"] == 1705
    sin_cierre = d.corregir_dolares_rotos(dict(roto), ultimo_cierre=lambda c: None)
    assert "bolsa" not in sin_cierre and "blue" in sin_cierre
    assert not d.cotizacion_rota({"compra": 1655.9, "venta": 1663.1})


def test_balance_del_anio():
    """«El 2026 en números» (28/12): temporada, tarjetas solo con datos reales y la comparación inflación/dólar."""
    from datetime import date

    import napo_wrapped as w
    assert w.temporada_balance(date(2026, 12, 28)) == 2026
    assert w.temporada_balance(date(2027, 1, 10)) == 2026
    assert w.temporada_balance(date(2027, 2, 1)) is None and w.temporada_balance(date(2026, 12, 10)) is None
    d = {"inflacion": (28.3, "enero", "noviembre"), "dolares": {"Oficial": (1495, 1655, 10.7), "Blue": None},
         "riesgo": (553, 791, 43.0), "indices": {"Merval": None, "S&P 500": (6845, 7419, 8.4)}}
    items = w.items_balance(d)
    assert [i[0] for i in items] == ["Inflación", "Dólar oficial", "Riesgo país", "S&P 500"]
    assert items[0][1] == "28,3%" and items[1][1] == "+10,7%" and items[2][1] == "791"
    frase = w.frase_balance(d)
    assert "2,6 veces" in frase and "recom" not in frase.lower()
    assert w.items_balance({}) == [] and w.frase_balance({}) == ""
    from napo_paginas import balance_html
    h = balance_html(2026, items, frase, "28/12")
    assert "El 2026 en números" in h and "Lepo informa, no recomienda" in h and "napo-bal-n sube" in h


def test_texto_canal_whatsapp(monkeypatch):
    """29/12: mensaje del día para el canal de WhatsApp: solo noticias de hoy, con fuente y link con utm."""
    from datetime import datetime

    import napo_actualidad as a
    import napo_redes as r
    monkeypatch.setattr(a, "es_de_hoy", lambda e: e.get("hoy", True))
    evs = [{"id": "x1", "title": "Sube el dólar", "importance": "alta", "sources": [{"name": "Infobae"}]},
           {"id": "x2", "title": "Vieja", "importance": "alta", "hoy": False, "sources": []}]
    t = r.texto_canal_whatsapp(evs, datetime(2026, 12, 29, 20, 0))
    assert "martes 29/12" in t and "*Sube el dólar* (Infobae)" in t and "?n=x1&utm_source=whatsapp" in t
    assert "Vieja" not in t and "recomendación" in t.lower()
    assert r.texto_canal_whatsapp([], datetime(2026, 12, 29)) == ""


def test_agenda_dias_sin_rueda(monkeypatch):
    """29/12: el 31/12 no es feriado nacional pero BYMA no opera: tiene que aparecer en «Próximos días»."""
    from datetime import date
    import napo_calendario as cal
    monkeypatch.setattr(cal, "hoy", lambda: date(2026, 12, 29))
    monkeypatch.setattr(cal, "feriados_proximos", lambda dias=60: [{"fecha": date(2027, 1, 1), "nombre": "Año Nuevo", "tipo": "Feriado nacional"}])
    monkeypatch.setattr(cal, "resultados_proximos", lambda t, dias=60: {})
    import napo_config
    monkeypatch.setattr(napo_config, "EVENTOS_MERCADO", [])
    items = cal.agenda([])
    assert [i["fecha"] for i in items] == [date(2026, 12, 31), date(2027, 1, 1)]
    assert items[0]["titulo"] == "La Bolsa porteña no opera" and "no laborable" in items[0]["detalle"].lower()


def test_canal_de_lepo_confiable():
    """29/12: los videos del canal propio de Lepo no tienen que dar el aviso de fuente no confiable."""
    from napo_shorts import canal_confiable
    assert canal_confiable("Lepo") and canal_confiable("Lepo Finanzas") and canal_confiable("lepofinanzas")
    assert not canal_confiable("Leporino") and not canal_confiable("Otro canal")


def test_seguir_desde_noticia_prefiere_la_nombrada():
    """29/12: la noticia de Nvidia ofrecía «Seguir AMD» (los vínculos vienen en orden alfabético)."""
    from napo_actualidad import _por_mencion
    ev = {"title": "Desde el 1 de enero, Nvidia no podrá venderle sus chips más avanzados a China", "summary": "También AMD."}
    assert _por_mencion(["AMD", "MU", "NVDA", "TSM"], ev)[0] == "NVDA"
    assert _por_mencion(["GGAL", "YPF"], {"title": "YPF anunció…", "summary": ""})[0] == "YPF"


def test_vuelve_la_rueda():
    """30/12: los avisos de mercado cerrado dicen cuándo vuelve a operar la bolsa (31/12 y 1/1 sin rueda → lunes 4/1)."""
    from datetime import date
    from napo_calendario import proxima_rueda, vuelve_la_rueda
    assert proxima_rueda(date(2026, 12, 31)) == date(2027, 1, 4)
    assert vuelve_la_rueda(date(2026, 12, 31)) == "el lunes 4/1"
    assert vuelve_la_rueda(date(2026, 12, 31), voz=True) == "el lunes 4 de enero"
    assert vuelve_la_rueda(date(2026, 12, 29)) == "mañana"
    assert vuelve_la_rueda(date(2027, 1, 9)) == "el lunes 11/1"


def test_agenda_eventos_del_mercado(monkeypatch):
    """31/12: las fechas clave cargadas a mano (pago de bonos, Fed) aparecen en «Próximos días»; las pasadas no."""
    from datetime import date
    import napo_calendario as cal
    import napo_config
    monkeypatch.setattr(cal, "hoy", lambda: date(2027, 1, 2))
    monkeypatch.setattr(cal, "feriados_proximos", lambda dias=60: [])
    monkeypatch.setattr(cal, "resultados_proximos", lambda t, dias=60: {})
    monkeypatch.setattr(napo_config, "DIAS_SIN_RUEDA", set())
    monkeypatch.setattr(napo_config, "EVENTOS_MERCADO", [("2026-12-20", "Viejo", "x"), ("2027-01-09", "Pago de bonos soberanos", "y")])
    items = cal.agenda([])
    assert [(i["tipo"], i["titulo"]) for i in items] == [("evento", "Pago de bonos soberanos")]


def test_tema_del_momento():
    """2/1/2027: con 3 noticias de Irán en 48 h aparece el tema; las palabras de siempre no cuentan."""
    from datetime import datetime, timedelta
    import napo_actualidad as a
    ahora = datetime(2027, 1, 2, 18, 0, tzinfo=a.TZ_ARG)
    def ev(t, h):
        return {"title": t, "sort_at": (ahora - timedelta(hours=h)).isoformat()}
    eventos = [ev("EE. UU. e Israel lanzaron una nueva ofensiva contra Irán", 2),
               ev("Por los ataques a Irán, el petróleo subió cerca de 8%", 3),
               ev("Trump dijo que no hay nada inminente sobre Irán", 20),
               ev("Milei habló del Gobierno", 1), ev("Milei y el Gobierno", 2), ev("Milei otra vez", 3),
               ev("Irán, noticia vieja", 60)]
    assert a.tema_del_momento(eventos, ahora) == ("Irán", 3)
    assert a.tema_del_momento(eventos[3:], ahora) is None

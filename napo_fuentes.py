"""Lista de fuentes aprobadas de Lepo: las únicas de donde se toman noticias.

Regla editorial (dic-2026, decisión de Emiliano): solo fuentes oficiales, agencias de noticias y medios de renombre.
Una noticia cuya fuente principal no está en esta lista no se puede cargar en La Cocina (ni a mano ni en «Cargar varias»).

Para sumar o sacar una fuente: editá FUENTES (nombre, dominio, categoría). El dominio vale también para sus
subdominios (por ejemplo «reuters.com» acepta «www.reuters.com»). Los sitios oficiales de las empresas que sigue
Lepo (los de napo_logos.DOMINIOS) también cuentan como fuente oficial: son la fuente primaria de sus propios anuncios.
"""
from __future__ import annotations

from urllib.parse import urlparse

CATEGORIAS = {
    "oficial_ar": "Organismos oficiales y mercados de Argentina",
    "oficial_int": "Organismos oficiales y mercados internacionales",
    "agencia": "Agencias de noticias",
    "medio_ar": "Medios argentinos",
    "medio_int": "Medios internacionales de economía y finanzas",
    "empresa": "Sitios oficiales de las empresas",
}

# (nombre, dominio, categoría)
FUENTES: list[tuple[str, str, str]] = [
    # Oficiales y mercados — Argentina
    ("Banco Central (BCRA)", "bcra.gob.ar", "oficial_ar"),
    ("INDEC", "indec.gob.ar", "oficial_ar"),
    ("Gobierno nacional (Ministerio de Economía y otros)", "argentina.gob.ar", "oficial_ar"),
    ("Casa Rosada", "casarosada.gob.ar", "oficial_ar"),
    ("Boletín Oficial", "boletinoficial.gob.ar", "oficial_ar"),
    ("CNV", "cnv.gov.ar", "oficial_ar"),
    ("ARCA (ex AFIP)", "arca.gob.ar", "oficial_ar"),
    ("ARCA (ex AFIP)", "afip.gob.ar", "oficial_ar"),
    ("BYMA", "byma.com.ar", "oficial_ar"),
    ("A3 Mercados", "a3mercados.com.ar", "oficial_ar"),
    # Oficiales y mercados — internacionales
    ("Casa Blanca", "whitehouse.gov", "oficial_int"),
    ("Reserva Federal (Fed)", "federalreserve.gov", "oficial_int"),
    ("SEC", "sec.gov", "oficial_int"),
    ("Departamento del Tesoro de EE. UU.", "treasury.gov", "oficial_int"),
    ("Oficina de Estadísticas Laborales (BLS)", "bls.gov", "oficial_int"),
    ("Oficina de Análisis Económico (BEA)", "bea.gov", "oficial_int"),
    ("Administración de Información Energética (EIA)", "eia.gov", "oficial_int"),
    ("FMI", "imf.org", "oficial_int"),
    ("Banco Mundial", "worldbank.org", "oficial_int"),
    ("BID", "iadb.org", "oficial_int"),
    ("Banco Central Europeo", "ecb.europa.eu", "oficial_int"),
    ("OPEP", "opec.org", "oficial_int"),
    ("NYSE", "nyse.com", "oficial_int"),
    ("Nasdaq", "nasdaq.com", "oficial_int"),
    ("CME Group", "cmegroup.com", "oficial_int"),
    # Agencias de noticias
    ("Reuters", "reuters.com", "agencia"),
    ("Associated Press (AP)", "apnews.com", "agencia"),
    ("AFP", "afp.com", "agencia"),
    ("EFE", "efe.com", "agencia"),
    ("Europa Press", "europapress.es", "agencia"),
    ("Noticias Argentinas (NA)", "noticiasargentinas.com", "agencia"),
    # Medios argentinos
    ("Infobae", "infobae.com", "medio_ar"),
    ("La Nación", "lanacion.com.ar", "medio_ar"),
    ("Ámbito", "ambito.com", "medio_ar"),
    ("Clarín", "clarin.com", "medio_ar"),
    ("El Cronista", "cronista.com", "medio_ar"),
    ("iProfesional", "iprofesional.com", "medio_ar"),
    ("Perfil", "perfil.com", "medio_ar"),
    # Medios internacionales de economía y finanzas
    ("Bloomberg", "bloomberg.com", "medio_int"),
    ("Bloomberg Línea", "bloomberglinea.com", "medio_int"),
    ("Financial Times", "ft.com", "medio_int"),
    ("The Wall Street Journal", "wsj.com", "medio_int"),
    ("CNBC", "cnbc.com", "medio_int"),
    ("The Economist", "economist.com", "medio_int"),
    ("MarketWatch", "marketwatch.com", "medio_int"),
    ("Barron's", "barrons.com", "medio_int"),
    ("The New York Times", "nytimes.com", "medio_int"),
    ("BBC", "bbc.com", "medio_int"),
    ("El País / Cinco Días", "elpais.com", "medio_int"),
    ("Expansión", "expansion.com", "medio_int"),
]


def dominio(url: str) -> str:
    """Dominio de una URL, sin «www.»; vacío si la URL no es válida."""
    p = urlparse(str(url or "").strip())
    if p.scheme not in {"http", "https"} or not p.netloc:
        return ""
    return p.netloc.lower().split(":")[0].removeprefix("www.")


def _empresas() -> dict[str, str]:
    try:
        from napo_logos import DOMINIOS
    except Exception:
        return {}
    return {d.lower(): t for t, d in DOMINIOS.items() if d}


def _coincide(host: str, base: str) -> bool:
    return host == base or host.endswith("." + base)


def fuente_aprobada(url: str) -> dict | None:
    """{"nombre", "dominio", "categoria"} si la URL es de una fuente aprobada; None si no."""
    host = dominio(url)
    if not host:
        return None
    for nombre, base, cat in FUENTES:
        if _coincide(host, base):
            return {"nombre": nombre, "dominio": base, "categoria": cat}
    for base, ticker in _empresas().items():
        if _coincide(host, base):
            return {"nombre": f"Sitio oficial ({ticker})", "dominio": base, "categoria": "empresa"}
    return None


def error_fuente(url: str) -> str:
    """Mensaje para el operador si la fuente no está aprobada; vacío si está bien (o si la URL ya falla por otro lado)."""
    host = dominio(url)
    if not host or fuente_aprobada(url):
        return ""
    return (f"La fuente «{host}» no está en la lista de fuentes aprobadas de Lepo. Buscá el mismo hecho en una fuente "
            "de la lista (organismo oficial, agencia o medio de renombre) o pedí que la sumen a napo_fuentes.py.")


def por_categoria() -> list[tuple[str, list[str]]]:
    """[(categoría legible, [nombres sin repetir])] para mostrar la lista en pantalla."""
    salida = []
    for cat, titulo in CATEGORIAS.items():
        if cat == "empresa":
            continue
        nombres = list(dict.fromkeys(n for n, _, c in FUENTES if c == cat))
        salida.append((titulo, nombres))
    salida.append((CATEGORIAS["empresa"], ["Los sitios de las empresas que sigue Lepo, para sus propios anuncios"]))
    return salida


def lista_para_buscar() -> str:
    """Texto con los dominios aprobados, para pegar en las instrucciones de búsqueda automática."""
    return "\n".join(f"- {titulo}: " + ", ".join(dict.fromkeys(d for _, d, c in FUENTES if c == cat))
                     for cat, titulo in CATEGORIAS.items() if cat != "empresa")

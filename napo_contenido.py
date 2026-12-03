"""Textos y contenido editorial de NAPO (lo que se edita sin tocar la lógica)."""

# Links oficiales por activo: ticker -> (url, etiqueta del botón).
# Solo van los que están verificados; sumá más a medida que los confirmes.
LINKS_OFICIALES = {
    "YPF": ("https://www.ypf.com", "Sitio oficial"),
    "PAMP": ("https://ri.pampa.com", "Relaciones con Inversores"),
}

# Academia NAPO: glosario
GLOSARIO = {
    "CEDEAR": "Certificado de Depósito Argentino que representa acciones de empresas extranjeras, "
              "operable en pesos dentro de ByMA.",
    "Dólar MEP": "Tipo de cambio que surge de comprar un bono en pesos y venderlo en dólares dentro "
                 "del mercado local, de forma legal y sin cepo operativo.",
    "Dólar CCL (Contado con Liqui)": "Similar al MEP, pero permite sacar los dólares fuera del país "
                                      "al liquidarse la operación en una cuenta en el exterior.",
    "Riesgo País": "Indicador (en puntos básicos) que mide el sobrecosto que paga un país para "
                   "financiarse en el mercado internacional respecto a EE.UU.",
    "EBITDA": "Ganancias antes de intereses, impuestos, depreciaciones y amortizaciones. Mide la "
              "rentabilidad operativa pura de una empresa.",
    "RIGI": "Régimen de Incentivo para Grandes Inversiones: otorga estabilidad fiscal, cambiaria y "
            "aduanera a 30 años para proyectos superiores a US$200 millones en Argentina.",
    "Arbitraje CCL": "Estrategia de comprar un activo en pesos y venderlo en dólares (o viceversa) "
                      "aprovechando diferencias de precio entre mercados.",
    "Renta Variable": "Instrumentos financieros (como acciones) cuyo rendimiento no está garantizado "
                       "y depende de la evolución del mercado.",
}

# Textos fijos de la interfaz
TEXTO_BANNER = (
    "Versión beta · Datos reales con posible demora. Contenido informativo: no constituye asesoramiento financiero."
)
TEXTO_PIE = (
    "Dólares y riesgo país: DolarApi y ArgentinaDatos. Precios: Yahoo Finance (pueden tener demora). "
    "Los reportes son análisis informativos y no constituyen asesoramiento financiero. "
    "Medimos el uso de la página de forma anónima, sin datos personales."
)
DISCLAIMER_CARTERA = (
    "Herramienta de seguimiento con precios de ByMA que pueden tener demora. "
    "No constituye asesoramiento financiero ni una recomendación de compra o venta."
)
DISCLAIMER_REPORTES = (
    "Contenido informativo. No constituye asesoramiento financiero ni una recomendación de compra o venta. "
    "Las fuentes de cada reporte están indicadas al pie."
)


PASOS_COMO_FUNCIONA = [
    ("1", "🔎", "Mirá lo verificado", "Cada noticia muestra su fuente, su fecha y si está confirmada o todavía en verificación."),
    ("2", "📌", "Armá tu lista", "Elegí las empresas y ETF que te interesan. No hace falta cargar cuánto tenés ni cuánto pagaste."),
    ("3", "🎧", "Escuchá el resumen", "Los reportes tienen audio en castellano rioplatense, para entender el mercado en un minuto."),
]

FAQ = [
    ("¿Qué es NAPO?",
     "NAPO es un panel informativo del mercado argentino: noticias con fuentes a la vista, cotizaciones, un mapa del mercado "
     "y reportes con audio. Separamos los hechos de la interpretación para que cada persona decida con información."),
    ("¿Para qué sirve?",
     "Para enterarte rápido de qué pasó con las empresas y activos que te importan, ver cómo se movió el mercado en el día "
     "y entender el contexto sin tener que recorrer muchos sitios."),
    ("¿NAPO es un broker o me dice qué comprar?",
     "No. NAPO no opera, no custodia dinero y no da recomendaciones de compra o venta. Es una herramienta de información y educación."),
    ("¿De dónde salen los datos?",
     "Las cotizaciones vienen de Yahoo Finance (pueden tener demora); los dólares, de DolarApi; el riesgo país, de ArgentinaDatos. "
     "Las noticias las cargamos y verificamos nosotros, y cada una indica sus fuentes."),
    ("¿Qué significa Confirmada, Reportada o En verificación?",
     "Confirmada: hay una fuente primaria u oficial. Reportada: la informan medios, pero aún sin confirmación oficial. "
     "En verificación: la estamos chequeando. Si una noticia cambia, el historial queda a la vista."),
    ("¿Los precios están en tiempo real?",
     "No siempre. Pueden tener demora respecto del mercado. Antes de operar, consultá siempre tu plataforma o broker."),
    ("¿Tengo que registrarme o dar mis datos?",
     "No. Tu lista de «Mis activos» no se guarda en nuestros servidores. Medimos el uso de la página de forma anónima, sin datos personales."),
    ("¿Cómo me comunico con ustedes?",
     "Estamos en etapa beta y tu opinión nos ayuda mucho. Si ves un error o querés sugerir algo, usá la solapa «Tu opinión» cuando esté disponible."),
]

DISCLAIMER_LARGO = (
    "NAPO es contenido informativo y educativo. No constituye asesoramiento financiero, legal ni impositivo, ni una "
    "recomendación u oferta de compra o venta de ningún instrumento. Invertir implica riesgos, incluida la pérdida del capital. "
    "Los precios pueden tener demora y las fuentes externas pueden contener errores. Las decisiones son responsabilidad de cada persona; "
    "consultá a un profesional matriculado antes de invertir. Los logos y marcas pertenecen a sus titulares y se usan solo para identificar a las empresas."
)

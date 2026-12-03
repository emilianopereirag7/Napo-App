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
     "No. Tu lista de «Mis activos» no se guarda en nuestros servidores: queda en el link de la página, así que para "
     "conservarla alcanza con guardarlo en favoritos. Medimos el uso de la página de forma anónima, sin datos personales."),
    ("¿Cómo me comunico con ustedes?",
     "Estamos en etapa beta y tu opinión nos ayuda mucho. Si ves un error o querés sugerir algo, usá la solapa «Tu opinión» cuando esté disponible."),
]

DISCLAIMER_LARGO = (
    "NAPO es contenido informativo y educativo. No constituye asesoramiento financiero, legal ni impositivo, ni una "
    "recomendación u oferta de compra o venta de ningún instrumento. Invertir implica riesgos, incluida la pérdida del capital. "
    "Los precios pueden tener demora y las fuentes externas pueden contener errores. Las decisiones son responsabilidad de cada persona; "
    "consultá a un profesional matriculado antes de invertir. Los logos y marcas pertenecen a sus titulares y se usan solo para identificar a las empresas."
)


# ================================================================ Metodología y Quiénes somos (sección Ayuda)
# Solo describimos lo que la app realmente hace (por ejemplo: la base no acepta una noticia sin fuente con link,
# y La Cocina no deja publicar algo «En verificación»). Si cambia el proceso, actualizá estos textos.

METODO_PASOS = [
    ("1", "Partimos de la fuente",
     "Comunicados oficiales, presentaciones de las empresas, organismos y medios especializados. "
     "Una noticia no se puede cargar sin una fuente con nombre, título original y link a la publicación."),
    ("2", "Le damos un estado",
     "Cada noticia dice qué tan confirmada está (ver abajo). El estado se ve siempre, arriba de la noticia."),
    ("3", "La revisa una persona",
     "Nada se publica solo. Una noticia «En verificación» no se puede publicar hasta que se corrobora con otra fuente."),
    ("4", "Seguimos el hecho",
     "Si aparece información nueva, se suma al historial con su propia fuente y fecha. Lo anterior no se reescribe."),
]

ESTADOS_EXPLICADOS = [
    ("ok", "Confirmada", "Hay una fuente primaria u oficial (la empresa, un organismo, un documento) que la respalda."),
    ("info", "Reportada", "La publican medios, pero todavía no hay confirmación oficial."),
    ("warn", "En verificación", "La estamos chequeando. Mientras tanto no se publica."),
    ("info", "En desarrollo", "El hecho sigue abierto y puede cambiar en las próximas horas."),
    ("ok", "Actualizada", "Se sumó información nueva; el historial muestra qué cambió."),
    ("bad", "Desmentida", "Una fuente oficial la negó. La dejamos a la vista con la desmentida, para que se entienda qué pasó."),
    ("bad", "Retirada", "Dejó de sostenerse. Queda registrada, pero ya no se presenta como un hecho."),
]

METODO_BLOQUES = [
    ("🧭", "Hecho, por un lado; interpretación, por el otro",
     "El titular y el resumen cuentan qué pasó. En los reportes, el «efecto en la acción» y el «impacto potencial» son "
     "interpretación y van marcados como tal. No anticipan precios ni son una recomendación."),
    ("✎", "Cómo corregimos",
     "Si nos equivocamos, publicamos la corrección con fecha y hora. La noticia muestra la etiqueta «Corregida» y, en su "
     "detalle, el registro de correcciones: qué cambió y cuándo. Si una fuente deja de ser confiable, la marcamos como retirada."),
    ("🤖", "Uso de inteligencia artificial",
     "Usamos asistentes de IA para ordenar la investigación y escribir borradores. Todo lo que sale de una IA entra como "
     "«En verificación» y una persona lo revisa, abriendo las fuentes originales, antes de publicarlo. "
     "El audio de los reportes se genera con una voz sintética en castellano rioplatense."),
    ("📈", "Datos de mercado",
     "Cotizaciones: Yahoo Finance (pueden tener demora). Dólares: DolarApi. Riesgo país: ArgentinaDatos. "
     "Los indicadores del Explorador (medias, RSI, volatilidad, caída máxima) los calculamos sobre precios de cierre "
     "diarios: describen lo que ya pasó, no lo que va a pasar."),
    ("🚫", "Lo que no hacemos",
     "No recomendamos comprar ni vender. No operamos ni custodiamos dinero. No pedimos registrarte ni datos personales, "
     "y tu lista de «Mis activos» no se guarda en nuestros servidores: vive en el link de tu página."),
]

QUIENES_SOMOS = (
    "NAPO es un proyecto independiente, creado y editado por Emiliano Pereira García: periodista especializado en "
    "contenido digital y SEO, con un posgrado en finanzas en curso. Nació de una idea simple: que entender el mercado "
    "argentino no debería requerir abrir veinte pestañas ni creerle a cualquiera."
)
QUIENES_SOMOS_BETA = (
    "Estamos en beta y lo construimos a la vista. Si ves un error, una fuente que falta o algo que no se entiende, "
    "avisanos: cada comentario cambia el producto."
)

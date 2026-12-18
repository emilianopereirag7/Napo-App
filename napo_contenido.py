"""Textos y contenido editorial de Lepo (lo que se edita sin tocar la lógica)."""

# Links oficiales por activo: ticker -> (url, etiqueta del botón).
# Solo van los que están verificados; sumá más a medida que los confirmes.
LINKS_OFICIALES = {
    "YPF": ("https://www.ypf.com", "Sitio oficial"),
    "PAMP": ("https://ri.pampa.com", "Relaciones con Inversores"),
}

# Academia Lepo: glosario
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

# Cómo se usa «Mis activos» (14/12: nadie lo había usado; pedido de Emiliano: «explicar cómo funciona»)
PASOS_MIS_ACTIVOS = [
    ("1", "⭐", "Elegí tus empresas", "Tocá «+» en las más seguidas o buscá cualquiera: YPF, Galicia, Nvidia, Apple…"),
    ("2", "🎧", "Escuchá cómo les fue", "«Tus activos hoy» te cuenta en un audio cuánto se movió cada una y sus noticias."),
    ("3", "📈", "Mirá tu lista en números", "Cuánto rindió en pesos o en dólares. Sin cargar montos ni registrarte: queda guardada en tu navegador."),
]

FAQ = [
    ("¿Qué es Lepo?",
     "Lepo es un panel informativo del mercado argentino: noticias con fuentes a la vista, cotizaciones, un mapa del mercado "
     "y reportes con audio. Separamos los hechos de la interpretación para que cada persona decida con información."),
    ("¿Para qué sirve?",
     "Para enterarte rápido de qué pasó con las empresas y activos que te importan, ver cómo se movió el mercado en el día "
     "y entender el contexto sin tener que recorrer muchos sitios."),
    ("¿Lepo es un broker o me dice qué comprar?",
     "No. Lepo no opera, no custodia dinero y no da recomendaciones de compra o venta. Es una herramienta de información y educación."),
    ("¿De dónde salen los datos?",
     "Las cotizaciones vienen de Yahoo Finance y de Data912, que toma los precios de BYMA (pueden tener demora; si a un CEDEAR "
     "le falta un dato, lo estimamos con su precio en Nueva York y el dólar contado con liquidación, y lo avisamos). Los dólares "
     "vienen de DolarApi; el riesgo país, la inflación (INDEC), las tasas de plazo fijo (BCRA) y los fondos de las billeteras (CNV), "
     "de ArgentinaDatos. Las noticias las cargamos y verificamos nosotros, y cada una indica sus fuentes."),
    ("¿Cómo sé si una noticia está confirmada?",
     "Cada noticia tiene su fuente con link, para que puedas ir al original. Internamente le damos un estado (confirmada, "
     "reportada por medios, en verificación) y nada «En verificación» se publica. En la página marcamos los casos que cambian "
     "cómo leerla: «En desarrollo», «Desmentida» o «Retirada». Si corregimos una noticia, lo dice: «Corregida», con la fecha."),
    ("¿Los precios están en tiempo real?",
     "No siempre. Pueden tener demora respecto del mercado. Antes de operar, consultá siempre tu plataforma o broker."),
    ("¿Tengo que registrarme o dar mis datos?",
     "No. Tu lista de «Mis activos» no se guarda en nuestros servidores: queda en tu navegador y en el link de la página "
     "(si cambiás de celular o de compu, abrí ese link y la recuperás). Medimos el uso de la página de forma anónima: para saber si la gente "
     "vuelve, tu navegador guarda un código al azar que no te identifica (podés borrarlo cuando quieras borrando las cookies)."),
    ("¿Cómo me comunico con ustedes?",
     "Estamos en etapa beta y tu opinión nos ayuda mucho. Si ves un error o querés sugerir algo, escribinos a "
     "lepofinanzas@gmail.com o por nuestras redes (@lepofinanzas)."),
]

DISCLAIMER_LARGO = (
    "Lepo es contenido informativo y educativo. No constituye asesoramiento financiero, legal ni impositivo, ni una "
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
     "Cada noticia tiene un estado según qué tan confirmada está (ver abajo). En la página mostramos los que cambian "
     "cómo leerla: «En desarrollo», «Desmentida» o «Retirada»."),
    ("3", "La revisa una persona",
     "Nada se publica solo. Una noticia «En verificación» no se puede publicar hasta que se corrobora con otra fuente."),
    ("4", "Seguimos el hecho",
     "Si aparece información nueva, se suma con su propia fuente y fecha. Lo anterior no se reescribe: si corregimos, la "
     "noticia lo dice."),
]

ESTADOS_EXPLICADOS = [
    ("ok", "Confirmada", "Hay una fuente primaria u oficial (la empresa, un organismo, un documento) que la respalda."),
    ("info", "Reportada", "La publican medios, pero todavía no hay confirmación oficial."),
    ("warn", "En verificación", "La estamos chequeando. Mientras tanto no se publica."),
    ("info", "En desarrollo", "El hecho sigue abierto y puede cambiar en las próximas horas."),
    ("ok", "Actualizada", "Se sumó información nueva, con su fuente y su fecha."),
    ("bad", "Desmentida", "Una fuente oficial la negó. La dejamos a la vista con la desmentida, para que se entienda qué pasó."),
    ("bad", "Retirada", "Dejó de sostenerse. Queda registrada, pero ya no se presenta como un hecho."),
]

METODO_BLOQUES = [
    ("🧭", "Hecho, por un lado; interpretación, por el otro",
     "El titular y el resumen cuentan qué pasó. En los reportes, el «efecto en la acción» y «por qué importa» son "
     "interpretación y van marcados como tal. No calificamos activos: nunca decimos si algo es «alcista» o «bajista», "
     "ni anticipamos precios."),
    ("✎", "Cómo corregimos",
     "Si nos equivocamos, corregimos la noticia y lo decimos: muestra la etiqueta «Corregida» con la fecha y la hora. "
     "Guardamos el registro de cada cambio. Si una fuente deja de ser confiable, la retiramos."),
    ("🤖", "Uso de inteligencia artificial",
     "Usamos asistentes de IA para ordenar la investigación y escribir borradores. Todo lo que sale de una IA entra como "
     "borrador y una persona lo revisa, abriendo las fuentes originales, antes de publicarlo. "
     "El audio de los reportes se genera con una voz sintética en castellano rioplatense."),
    ("📈", "Datos de mercado",
     "Cotizaciones: Yahoo Finance y Data912 (precios de BYMA; pueden tener demora). Dólares: DolarApi. Riesgo país, "
     "inflación (INDEC), plazos fijos (BCRA) y fondos de las billeteras (CNV): ArgentinaDatos. "
     "Los indicadores del Explorador (medias, RSI, volatilidad, caída máxima) los calculamos sobre precios de cierre "
     "diarios: describen lo que ya pasó, no lo que va a pasar."),
    ("♿", "Para todas las personas",
     "Lepo se puede escuchar entero: el resumen del día, el de tus activos y cada reporte tienen audio. Y todo lo que se "
     "escucha también está escrito, para quien no puede oír. Cuidamos el contraste, el tamaño de letra y que la página se "
     "pueda recorrer con lectores de pantalla. Si algo no te resulta accesible, avisanos."),
    ("🚫", "Lo que no hacemos",
     "No recomendamos comprar ni vender. No operamos ni custodiamos dinero. No pedimos registrarte ni datos personales, "
     "y tu lista de «Mis activos» no se guarda en nuestros servidores: vive en tu navegador y en el link de tu página."),
]

QUIENES_SOMOS = (
    "Lepo lleva el nombre de mis abuelos, Leli y Pole. Con mi abuelo miraba fútbol, íbamos al club del barrio y me enseñó "
    "a jugar al ajedrez. Mi abuela tenía una discapacidad visual muy grande, que con los años se fue agravando: con ella "
    "jugábamos a la sopa de letras, le hacía las compras y me cocinaba las mejores tartas. Pensando en ella, Lepo está hecho para escucharse: el mercado contado en audio, en castellano "
    "rioplatense, para que cualquiera pueda entenderlo, también quien no puede leer una pantalla. Y todo lo que se escucha "
    "también está escrito, para quien no puede oírlo. "
    "Lepo es un proyecto independiente, creado y editado por Emiliano Pereira García: periodista especializado en "
    "contenido digital y SEO, con un posgrado en finanzas en curso."
)
QUIENES_SOMOS_BETA = (
    "Estamos en beta y lo construimos a la vista. Si ves un error, una fuente que falta o algo que no se entiende, "
    "avisanos: cada comentario cambia el producto."
)


# ================================================================ Glosario en contexto (para principiantes)
# Explicaciones cortas que aparecen al lado de cada dato. Lenguaje llano: describen, no recomiendan.

GLOSARIO_INDICADORES = [
    ("Volumen", "Cuántos papeles (acciones o CEDEARs) cambiaron de mano en el día. Si está muy por encima de su promedio, "
                "ese día hubo más interés de lo habitual."),
    ("Monto operado", "Plata que se movió con ese activo en el día (precio × volumen). Sirve para comparar qué tan operado es."),
    ("Rendimiento", "Cuánto subió o bajó el precio en cada período. Es historia: no dice nada de lo que va a pasar."),
    ("Rango de 52 semanas", "El precio más bajo y el más alto del último año, y dónde está hoy entre esos dos extremos."),
    ("Media de 20, 50 y 200 ruedas", "El precio promedio de las últimas 20, 50 o 200 jornadas. Si el precio está por encima de la "
                                     "media, en ese plazo viene más alto que su promedio; por debajo, más bajo."),
    ("RSI (14)", "Índice de fuerza relativa, de 0 a 100: compara las subas y las bajas de las últimas 14 ruedas. Arriba de 70 "
                 "suele leerse como que subió mucho y rápido; abajo de 30, que bajó mucho y rápido. No es una señal de compra o venta."),
    ("Volatilidad", "Cuánto se mueve el precio de un día a otro, expresado en un año. Más volatilidad = movimientos más bruscos, "
                    "para arriba y para abajo."),
    ("Caída máxima", "La peor baja desde un máximo dentro del período. Da una idea de cuánto puede llegar a caer en una mala racha."),
    ("Ruedas en suba", "De las últimas 30 jornadas, en cuántas cerró más alto que el día anterior."),
]

GLOSARIO_DOLARES = [
    ("Dólar Oficial", "El que se opera en los bancos y en el mercado de cambios regulado. Es la referencia para el comercio exterior."),
    ("Dólar MEP", "Se obtiene comprando un bono en pesos y vendiéndolo en dólares en el mercado local. Es legal y los dólares "
                  "quedan en una cuenta en Argentina."),
    ("Dólar CCL", "Contado con liquidación: como el MEP, pero los dólares se reciben en una cuenta del exterior. Es la referencia "
                  "de precio de los CEDEARs."),
    ("Dólar Blue", "El del mercado informal. Se informa como referencia; no es una operación regulada."),
    ("Riesgo País", "Cuánto más interés que Estados Unidos le piden a la Argentina para prestarle, medido en puntos básicos "
                    "(100 pb = 1%). Más bajo = el mercado ve menos riesgo."),
]


# «Aprendé en un minuto» (Inicio): conceptos básicos, en dos o tres oraciones. Informativo, sin recomendar.
APRENDE = [
    ("💵", "Dólar MEP", "Comprás un bono en pesos y lo vendés en dólares, dentro del mercado argentino. Es legal y los dólares quedan en una cuenta en el país."),
    ("🌎", "Dólar CCL", "Como el MEP, pero los dólares terminan en una cuenta del exterior. Por eso suele cotizar un poco más caro."),
    ("📉", "Riesgo país", "Cuánto más interés que Estados Unidos le pide el mercado a la Argentina para prestarle. Se mide en puntos básicos: 100 puntos son un 1%."),
    ("🧾", "CEDEAR", "Un certificado que se compra en pesos en la bolsa argentina y representa acciones de empresas de afuera, como Apple o Nvidia."),
    ("🏛️", "Merval", "El índice de las acciones argentinas más importantes. Si sube, en promedio esas empresas valen más que el día anterior."),
    ("〰️", "Volatilidad", "Cuánto se mueve un precio para arriba y para abajo. Más volatilidad no es ni bueno ni malo: es más movimiento."),
    ("🏦", "Plazo fijo", "Le prestás plata a un banco por un tiempo y te devuelve más. La tasa se conoce de antemano."),
    ("🧩", "Acción", "Una pequeña parte de una empresa. Si a la empresa le va mejor o peor, eso suele reflejarse en su precio."),
]


# Términos que se explican debajo de cada noticia de Actualidad cuando aparecen en el texto (dic-2026).
# (nombre, patrones que lo encuentran sin acentos ni mayúsculas, explicación simple). Informativo: nunca consejos.
TERMINOS_NOTICIAS = [
    ("Dólar MEP", [r"\bmep\b", r"dolar bolsa"], dict((t, d) for _, t, d in APRENDE)["Dólar MEP"]),
    ("Dólar CCL", [r"\bccl\b", r"contado con liquidacion"], dict((t, d) for _, t, d in APRENDE)["Dólar CCL"]),
    ("Riesgo país", [r"riesgo pais"], dict((t, d) for _, t, d in APRENDE)["Riesgo país"]),
    ("CEDEAR", [r"\bcedears?\b"], dict((t, d) for _, t, d in APRENDE)["CEDEAR"]),
    ("Merval", [r"\bmerval\b"], dict((t, d) for _, t, d in APRENDE)["Merval"]),
    ("ADR", [r"\badrs?\b"], "Un certificado que se opera en Nueva York y representa acciones de una empresa de otro país, "
                             "como YPF o Galicia. Su precio en dólares se mueve junto con el de la acción en Buenos Aires."),
    ("Bonos", [r"\bbonos?\b"], "Un préstamo que se puede comprar y vender: el que lo emite (un país o una empresa) promete "
                                "devolver la plata con intereses en fechas fijas."),
    ("BCRA", [r"\bbcra\b", r"banco central"], "El Banco Central de la República Argentina: emite los pesos, maneja las "
                                               "reservas en dólares y fija algunas tasas de interés."),
    ("Reservas", [r"\breservas\b"], "Los dólares y otros activos que guarda el Banco Central. Sirven, entre otras cosas, "
                                     "para pagar deudas y para intervenir en el mercado de cambios."),
    ("Wall Street", [r"wall street"], "Así se le dice a la bolsa de Nueva York y, en general, al mercado financiero de Estados Unidos."),
    ("S&P 500", [r"s&p ?500", r"\bs ?& ?p\b"], "Un índice con las 500 empresas más grandes de Estados Unidos. Se usa para medir "
                                               "cómo le va a la bolsa estadounidense en general."),
    ("Nasdaq", [r"\bnasdaq\b"], "La bolsa de Estados Unidos donde cotizan muchas tecnológicas, y también el índice que la resume."),
    ("Inflación", [r"\binflacion\b", r"\bipc\b"], "Cuánto suben los precios en general en un período. En Argentina la mide "
                                                      "el INDEC todos los meses con el Índice de Precios al Consumidor (IPC)."),
    ("Tasa de interés", [r"\btasas?\b"], "Lo que se paga por usar plata prestada (o lo que se cobra por prestarla), en "
                                         "porcentaje. Cuando suben, endeudarse sale más caro."),
]


# «🧠 La pregunta del día» (Inicio): una por día, rota sola. (pregunta, [opciones], índice correcto, explicación)
# Educativo: conceptos, nunca qué comprar o vender.
PREGUNTAS_DEL_DIA = [
    ("¿Qué mide el riesgo país?",
     ["Cuántos dólares tiene el Banco Central", "Cuánto más interés que EE.UU. le pide el mercado a la Argentina", "La inflación del mes"],
     1, "Es la diferencia de tasa entre los bonos argentinos en dólares y los del Tesoro de EE.UU. 100 puntos básicos = 1%."),
    ("Si un plazo fijo paga 36,5% de TNA, ¿cuánto rinde aproximadamente en 30 días?",
     ["Cerca de 3%", "36,5%", "Cerca de 12%"],
     0, "La TNA es anual: en 30 días rinde más o menos 36,5% × 30 / 365, o sea alrededor de 3%."),
    ("¿Qué es un CEDEAR?",
     ["Un bono del Estado", "Un certificado que se compra en pesos y representa acciones de empresas de afuera", "Una cuenta en dólares"],
     1, "Se compra en la bolsa argentina, en pesos, y representa acciones como Apple o Nvidia. Su precio sigue al de la acción y al dólar CCL."),
    ("¿Qué es el dólar MEP?",
     ["El dólar que se compra en una cueva", "El que se obtiene comprando y vendiendo un bono en la bolsa local", "El dólar del Banco Nación"],
     1, "Se compra un bono en pesos y se vende en dólares. Es legal y los dólares quedan en una cuenta en la Argentina."),
    ("¿En qué se diferencian el MEP y el CCL?",
     ["En nada", "Con el CCL los dólares terminan en una cuenta del exterior", "El CCL solo existe para empresas"],
     1, "Los dos se hacen con bonos o acciones. Con el contado con liquidación, los dólares quedan afuera; por eso suele cotizar un poco más caro."),
    ("¿Qué es el Merval?",
     ["Un banco", "El índice de las acciones argentinas más importantes", "Una moneda"],
     1, "Junta las acciones más operadas de la bolsa porteña. Si sube, en promedio esas empresas valen más que el día anterior."),
    ("Si la inflación del mes es 3% y tu plata rindió 2%, ¿qué pasó con lo que podés comprar?",
     ["Aumentó", "Quedó igual", "Bajó un poco"],
     2, "Los precios subieron más que tu plata: con lo que tenés podés comprar un poco menos. A eso se le dice «rendimiento real negativo»."),
    ("¿Qué significa que una acción reparta dividendos?",
     ["Que se divide en dos", "Que la empresa le paga a sus accionistas parte de sus ganancias", "Que deja de cotizar"],
     1, "Es una parte de las ganancias que la empresa reparte entre quienes tienen sus acciones. No todas las empresas lo hacen."),
    ("¿Qué es la brecha cambiaria?",
     ["La diferencia entre un dólar paralelo (MEP, CCL o blue) y el oficial", "Lo que cobra el banco por cambiar", "La diferencia entre compra y venta"],
     0, "Se mide en %: cuánto más caro está un dólar alternativo que el oficial."),
    ("¿Qué es un fondo común de dinero (money market)?",
     ["Una cuenta que paga en dólares", "Un fondo que invierte en colocaciones muy cortas y se puede rescatar en el día", "Un plazo fijo a un año"],
     1, "Es lo que usan muchas billeteras virtuales para que tu saldo rinda. El rendimiento no es fijo: cambia día a día."),
    ("¿Qué es la volatilidad?",
     ["Cuánto se mueve un precio para arriba y para abajo", "Cuánto gana una empresa", "La cantidad de acciones que se operan"],
     0, "Más volatilidad no es ni bueno ni malo: es más movimiento. Un activo muy volátil puede subir o bajar mucho en poco tiempo."),
    ("¿Qué es el S&P 500?",
     ["Un índice con 500 grandes empresas de EE.UU.", "Una calificadora de bonos argentinos", "Una billetera virtual"],
     0, "Agrupa a unas 500 de las empresas más grandes que cotizan en EE.UU. Se usa mucho como termómetro de esa bolsa."),
    ("Si un activo sube 50% y después baja 50%, ¿cómo queda?",
     ["Igual que al principio", "25% abajo de donde empezó", "25% arriba"],
     1, "100 sube 50% → 150. 150 baja 50% → 75. Las subas y bajas en % no se compensan: por eso el orden importa."),
    ("¿Qué quiere decir «diversificar»?",
     ["Poner todo en un solo activo", "Repartir entre distintos activos para no depender de uno solo", "Cambiar de banco"],
     1, "Si un activo cae, los otros pueden compensar. No elimina el riesgo, pero lo reparte."),
    ("¿Qué es un bono?",
     ["Una parte de una empresa", "Una deuda: le prestás plata a un Estado o empresa y te devuelve con intereses", "Un premio de la bolsa"],
     1, "Quien emite el bono se compromete a pagar intereses y devolver el capital en fechas fijadas."),
    ("¿Qué es la TEA?",
     ["La tasa anual que considera reinvertir los intereses", "Un impuesto", "La tasa de un solo mes"],
     0, "La tasa efectiva anual suma el efecto de reinvertir los intereses; por eso es un poco más alta que la TNA."),
    ("¿Qué significa que una acción tenga «mucho volumen»?",
     ["Que es cara", "Que se operó mucho en el día", "Que la empresa es grande"],
     1, "Volumen es cuántas acciones (o cuánta plata) se movieron. Con mucho volumen es más fácil comprar o vender sin mover el precio."),
    ("¿Qué es la inflación?",
     ["La suba general de los precios", "La suba del dólar", "La baja de los sueldos"],
     0, "En la Argentina la mide el INDEC con el IPC: cuánto subió en promedio una canasta de bienes y servicios."),
    ("¿Qué es un ADR?",
     ["Una acción argentina que cotiza en Nueva York, en dólares", "Un impuesto a los dólares", "Un fondo de inversión"],
     0, "YPF, Galicia o Pampa, por ejemplo, tienen ADR en Wall Street. Comparando su precio con el local se calcula el dólar CCL."),
    ("¿Qué significa «rendimientos pasados no garantizan rendimientos futuros»?",
     ["Que lo que subió va a seguir subiendo", "Que lo que pasó antes no asegura lo que va a pasar", "Que hay que vender"],
     1, "Un activo que subió mucho puede bajar, y al revés. Por eso los datos de Lepo describen lo que pasó, no lo que va a pasar."),
]

PREGUNTAS_DEL_DIA += [
    ("¿Qué es el dólar blue?",
     ["El dólar oficial del Banco Central", "El que se compra y vende en el mercado informal", "El dólar para pagar con tarjeta"],
     1, "Es el dólar del mercado informal (las «cuevas»). No está regulado y su precio lo publican medios y sitios de referencia."),
    ("¿Qué incluye el dólar tarjeta?",
     ["Solo el precio oficial", "El oficial más percepciones e impuestos", "El precio del blue"],
     1, "Es el dólar oficial más las percepciones e impuestos que se cobran al pagar en el exterior con tarjeta."),
    ("¿Qué es la TNA de un plazo fijo?",
     ["La tasa nominal anual: lo que rinde en un año sin reinvertir", "Lo que rinde en un mes", "Un impuesto"],
     0, "Es la tasa expresada por año. Para saber cuánto da en 30 días se hace TNA × 30 / 365."),
    ("¿Qué es el IPC?",
     ["El Índice de Precios al Consumidor", "Un impuesto a las compras", "Una cuenta bancaria"],
     0, "Lo publica el INDEC todos los meses y es la forma oficial de medir la inflación."),
    ("¿Quién publica el dato oficial de inflación en la Argentina?",
     ["El Banco Central", "El INDEC", "La CNV"],
     1, "El INDEC (Instituto Nacional de Estadística y Censos) publica el IPC a mediados de cada mes."),
    ("¿Qué hace la CNV?",
     ["Imprime billetes", "Regula y controla el mercado de capitales", "Cobra impuestos"],
     1, "La Comisión Nacional de Valores supervisa a quienes operan en la bolsa: ALyCs, fondos, empresas que cotizan."),
    ("¿Qué es una ALyC?",
     ["Un banco extranjero", "Un agente autorizado para operar en la bolsa por cuenta de sus clientes", "Un tipo de bono"],
     1, "Son los «brokers» argentinos: Agentes de Liquidación y Compensación, registrados en la CNV."),
    ("¿Qué es ByMA?",
     ["La bolsa de Buenos Aires donde cotizan acciones, bonos y CEDEARs", "Un banco público", "Una billetera virtual"],
     0, "Bolsas y Mercados Argentinos es el mercado donde se operan los activos locales."),
    ("¿Qué es una ON (obligación negociable)?",
     ["Un bono emitido por una empresa", "Una acción", "Un plazo fijo"],
     0, "Es deuda de empresas: le prestás plata a la compañía y te paga intereses. Muchas son en dólares."),
    ("¿Qué es una LECAP?",
     ["Una letra del Tesoro en pesos que paga tasa fija", "Una acción de un banco", "Un tipo de dólar"],
     0, "Son letras de corto plazo del Tesoro Nacional que se compran en pesos y capitalizan una tasa fija."),
    ("¿Qué significa que un bono esté «ajustado por CER»?",
     ["Que su capital se actualiza por inflación", "Que paga en dólares", "Que no paga intereses"],
     0, "El CER sigue a la inflación: el capital del bono se ajusta para no perder contra los precios."),
    ("¿Qué es una caución bursátil?",
     ["Un préstamo de muy corto plazo con garantía, que se hace en la bolsa", "Un seguro de vida", "Un tipo de acción"],
     0, "Quien coloca presta plata por pocos días a cambio de una tasa; el mercado garantiza la operación."),
    ("¿Qué es la capitalización de mercado de una empresa?",
     ["Lo que vale en la bolsa: precio de la acción × cantidad de acciones", "Lo que ganó en el año", "Lo que debe"],
     0, "Sirve para comparar el tamaño de las empresas que cotizan."),
    ("¿Qué mide la relación precio/ganancias (P/E)?",
     ["Cuántos años de ganancias «paga» el precio de la acción", "Cuánto subió la acción en el año", "El dividendo"],
     0, "Se calcula dividiendo el precio por la ganancia por acción. Sirve para comparar empresas parecidas."),
    ("¿Qué es un split de acciones?",
     ["Que la empresa divide cada acción en varias más baratas", "Que la empresa quiebra", "Que reparte dividendos"],
     0, "Por ejemplo, 1 acción de $100 pasa a ser 2 de $50. El valor total no cambia."),
    ("¿Qué es un ETF?",
     ["Un fondo que cotiza en bolsa y replica un índice o una canasta", "Una empresa tecnológica", "Un impuesto"],
     0, "Con una sola compra tenés una canasta: por ejemplo, SPY replica al S&P 500."),
    ("¿Qué es el ratio de un CEDEAR?",
     ["Cuántos CEDEARs equivalen a una acción del exterior", "Su comisión", "Su dividendo"],
     0, "Si el ratio es 10:1, hacen falta 10 CEDEARs para tener una acción completa."),
    ("¿Por qué el precio de un CEDEAR puede subir aunque la acción en EE.UU. no se mueva?",
     ["Porque subió el dólar CCL", "Porque es un error", "Porque bajó la inflación"],
     0, "El CEDEAR cotiza en pesos: su precio sigue a la acción en dólares y al dólar CCL."),
    ("¿Qué es el Nasdaq?",
     ["Una bolsa de EE.UU. con muchas empresas tecnológicas", "Un banco argentino", "Un índice de bonos"],
     0, "El índice Nasdaq Composite agrupa a las empresas que cotizan allí, con mucho peso de tecnológicas."),
    ("¿Qué es el Dow Jones?",
     ["Un índice con 30 grandes empresas de EE.UU.", "El precio del oro", "Una calificadora"],
     0, "Es uno de los índices más antiguos. Tiene solo 30 empresas, por eso es menos amplio que el S&P 500."),
    ("¿Qué es el VIX?",
     ["Un índice que mide la volatilidad esperada en la bolsa de EE.UU.", "Una acción", "Un tipo de dólar"],
     0, "Lo apodan «índice del miedo»: suele subir cuando el mercado espera movimientos bruscos."),
    ("¿Qué es el WTI?",
     ["Una referencia del precio del petróleo", "Un índice de acciones", "Una moneda"],
     0, "West Texas Intermediate: el precio de referencia del petróleo en EE.UU. Influye en empresas como YPF."),
    ("¿Qué son las reservas del Banco Central?",
     ["Los activos en moneda extranjera y oro que tiene el BCRA", "Los billetes en la calle", "Los depósitos en pesos"],
     0, "Sirven, entre otras cosas, para intervenir en el mercado de cambios y pagar deuda."),
    ("¿Qué es la base monetaria?",
     ["Los pesos que emitió el Banco Central (en la calle y en los bancos)", "Los dólares del país", "El presupuesto nacional"],
     0, "Incluye el efectivo en circulación y los depósitos de los bancos en el BCRA."),
    ("¿Qué es el superávit fiscal?",
     ["Cuando el Estado gasta menos de lo que recauda", "Cuando sube el dólar", "Cuando baja la inflación"],
     0, "Lo contrario es el déficit: gastar más de lo que entra."),
    ("¿Qué es la tasa de política monetaria?",
     ["La tasa de referencia que fija el Banco Central", "La tasa de los préstamos personales", "Un impuesto"],
     0, "Sirve de guía para las demás tasas de la economía, como las de plazo fijo."),
    ("¿Qué es un FCI?",
     ["Un fondo común de inversión", "Un banco", "Un impuesto"],
     0, "Junta la plata de muchas personas y la invierte en una cartera. Hay de dinero, renta fija, acciones y más."),
    ("¿Qué es la cuotaparte de un fondo?",
     ["Cada «porción» del fondo; su valor cambia todos los días", "La comisión del fondo", "El nombre del fondo"],
     0, "Cuando ponés plata en un fondo, recibís cuotapartes. Si su valor sube, tu inversión vale más."),
    ("¿Qué quiere decir «liquidez»?",
     ["Qué tan rápido podés convertir algo en efectivo sin perder valor", "Cuánta plata ganás", "Cuánto vale el dólar"],
     0, "Un fondo de dinero tiene mucha liquidez; una casa, poca."),
    ("¿Qué es el horizonte de inversión?",
     ["El tiempo que pensás dejar la plata invertida", "El precio máximo de una acción", "El horario de la bolsa"],
     0, "No es lo mismo invertir para dentro de un mes que para dentro de 10 años: cambia qué riesgos tiene sentido tomar."),
    ("¿Qué es el «perfil de inversor»?",
     ["Cuánto riesgo está dispuesta a tomar una persona", "Una red social", "Una calificación del banco"],
     0, "Los brokers lo preguntan al abrir una cuenta: conservador, moderado o agresivo."),
    ("¿Qué significa que un bono «cotiza bajo la par»?",
     ["Que su precio es menor que su valor nominal", "Que no paga", "Que vence hoy"],
     0, "Un bono de valor nominal 100 que cotiza a 80 está bajo la par."),
    ("¿Qué es la TIR de un bono?",
     ["El rendimiento anual que da si lo tenés hasta el vencimiento y cobra todo", "Su precio", "Su fecha de pago"],
     0, "La tasa interna de retorno resume en un número lo que rinde un bono, según su precio de hoy."),
    ("¿Qué es el «carry trade»?",
     ["Pasarse a pesos para ganar tasa y volver al dólar después", "Comprar autos", "Un tipo de acción"],
     0, "Sale bien si la tasa en pesos le gana a la suba del dólar en ese período; si el dólar sube más, sale mal."),
    ("Si el dólar sube 10% y tus pesos rinden 5%, medido en dólares, ¿qué pasó?",
     ["Ganaste", "Quedaste igual", "Perdiste"],
     2, "Tus pesos crecieron menos que el dólar: con lo que tenés podés comprar menos dólares que antes."),
    ("¿Qué es un «rescate» en un fondo común?",
     ["Sacar la plata del fondo", "Un préstamo del banco", "Una suba de precio"],
     0, "Rescatar es vender tus cuotapartes. En los fondos de dinero el rescate suele ser en el día."),
    ("¿Qué es la apertura y el cierre de una rueda?",
     ["El primer y el último precio del día en la bolsa", "Las horas del banco", "Un tipo de orden"],
     0, "La rueda es la sesión de operaciones. En ByMA va, en general, de 11 a 17 hs."),
    ("¿Qué es la «amplitud» de una rueda?",
     ["La diferencia entre el precio más alto y el más bajo del día", "La cantidad de operaciones", "La suba del índice"],
     0, "Muestra cuánto se movió un activo dentro del día, sin importar si cerró arriba o abajo."),
    ("¿Qué es el «interés compuesto»?",
     ["Ganar intereses sobre los intereses que ya ganaste", "Un interés más bajo", "Un impuesto"],
     0, "Si reinvertís lo que ganás, el capital crece cada vez más rápido. Por eso la TEA es mayor que la TNA."),
    ("¿Qué significa «rendimiento real»?",
     ["Lo que ganás descontando la inflación", "Lo que ganás en pesos", "Lo que gana el banco"],
     0, "Si ganaste 4% y la inflación fue 3%, tu rendimiento real fue cerca de 1%."),
]


# Ayuda › Privacidad (dic-2026). Lenguaje simple; describe lo que el sitio hace de verdad.
PRIVACIDAD = [
    ("No te pedimos datos personales",
     "Lepo no tiene registro: no pedimos nombre, mail, teléfono ni documento. No vendemos ni cedemos datos."),
    ("Cookies propias, anónimas",
     "Para que el sitio se acuerde de vos sin pedirte nada, tu navegador guarda pequeñas cookies propias: tu lista de «Mis "
     "activos», el modo claro u oscuro, el tamaño de letra, tu racha de «La pregunta del día», los datos públicos del mercado de "
     "tu última visita (para contarte qué cambió), si ya viste la bienvenida, el aviso de cookies o el consejo para instalar la "
     "app (para no repetírtelos) y un código al azar que sirve para saber si volvés. El reproductor también recuerda la "
     "velocidad de audio que elegiste. Ninguna tiene tu nombre ni datos de contacto, y duran hasta un año."),
    ("Medición de uso",
     "Contamos cosas como cuántas visitas hubo, qué secciones se usan o cuántos audios se escuchan, para saber qué mejorar. "
     "Se guarda sin datos que te identifiquen y sin tu dirección IP."),
    ("Servicios de terceros",
     "Al usar Lepo, tu navegador se conecta con servicios que hacen funcionar el sitio: Streamlit (donde está alojado), Google "
     "(los íconos de las empresas), TradingView (el gráfico interactivo) y YouTube (los videos). Pueden recibir datos técnicos, "
     "como el navegador o la dirección IP, según sus propias políticas."),
    ("Cómo borrar todo",
     "Borrá las cookies de lepofinanzas.com.ar y lepofinanzas.streamlit.app desde la configuración de tu navegador: Lepo vuelve a "
     "empezar de cero. Tu lista de activos también puede estar en el link (?mis=…): si lo compartís, compartís esa lista."),
    ("Tus derechos",
     "Podés pedir acceso, corrección o eliminación de tus datos según la Ley 25.326 de Protección de Datos Personales, "
     "escribiéndonos por mensaje directo a @lepofinanzas. El órgano de control es la Agencia de Acceso a la Información Pública."),
]


# ================================================================ Prensa (dic-2026)
# Para periodistas, programas y brokers: qué es Lepo en dos líneas, datos clave y el logo para descargar.
PRENSA_RESUMEN = (
    "Lepo cuenta el mercado argentino en audio, en castellano rioplatense: el dólar, el riesgo país, las acciones "
    "argentinas, los CEDEARs y las noticias que los mueven, cada una verificada y con su fuente. Es gratis, no pide "
    "registrarse y todo lo que se escucha también está escrito."
)
PRENSA_ORIGEN = (
    "Se llama Lepo por los abuelos de su creador, Leli y Pole. El logo es un peón, por las partidas de ajedrez con su "
    "abuelo. Y pensando en su abuela, que tenía una discapacidad visual muy grande, todo lo importante se puede escuchar."
)
PRENSA_AUTOR = (
    "Creado y editado por Emiliano Pereira García, periodista especializado en contenido digital y SEO, "
    "con un posgrado en finanzas en curso."
)


# ================================================================ Lepo como app (dic-2026)
# No hay tienda ni descarga: el navegador crea un acceso directo con el ícono de Lepo. (dispositivo, [pasos])
INSTALAR_APP = [
    ("📱 Android (Chrome)", ["Abrí lepofinanzas.com.ar/app en Chrome.",
                             "Tocá el menú ⋮ (arriba a la derecha).",
                             "Elegí «Agregar a la pantalla principal» o «Instalar app».",
                             "Listo: aparece el peón azul de Lepo entre tus apps."]),
    ("🍎 iPhone (Safari)", ["Abrí lepofinanzas.com.ar/app en Safari (con el /app al final: así queda el ícono de Lepo).",
                           "Tocá el botón Compartir (el cuadrado con la flecha hacia arriba).",
                           "Bajá y elegí «Agregar a inicio».",
                           "Si el nombre no dice «Lepo», tocalo y escribí Lepo.",
                           "Tocá «Agregar»: Lepo queda en tu pantalla de inicio."]),
    ("💻 Compu (Chrome o Edge)", ["Abrí lepofinanzas.com.ar/app.",
                                 "En la barra de direcciones, tocá el ícono de instalar (una pantallita con una flecha), si aparece.",
                                 "Si no aparece: menú ⋮ › «Transmitir, guardar y compartir» › «Crear acceso directo» y marcá «Abrir como ventana».",
                                 "En Mac con Safari: menú Archivo › «Agregar al Dock»."]),
]
INSTALAR_APP_NOTA = ("No se descarga nada ni ocupa lugar: es un acceso directo con el ícono de Lepo que lo abre con un "
                     "toque, siempre actualizado. Tu lista de «Mis activos» queda guardada como siempre.")

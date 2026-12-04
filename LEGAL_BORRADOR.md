# NAPO — Borrador legal para revisión profesional

> **Esto es un borrador, no asesoramiento legal.** Lo preparó una IA a partir de cómo funciona hoy la app, para ahorrarle tiempo a la persona abogada que lo revise. **No publicar nada de este documento sin esa revisión.** Donde dice **[A REVISAR]**, hace falta su criterio.

Contenido:
1. Puntos de riesgo detectados en la app (lo más importante)
2. Borrador de Términos y condiciones de uso
3. Borrador de Política de privacidad
4. Aviso de riesgo (versión extendida)
5. Dónde está cada texto en el código

---

## 1. Puntos de riesgo detectados (para charlar con la persona abogada)

Ordenados de mayor a menor prioridad, según lo que hace hoy el código.

| # | Tema | Qué hace hoy NAPO | Por qué revisarlo |
|---|---|---|---|
| 1 | **Regulación CNV / asesoramiento** | ✅ **Resuelto (dic-2026):** NAPO dejó de calificar activos. Los reportes ya no dicen «alcista / bajista / neutral»; en su lugar explican «por qué importa» la noticia, rotulado como interpretación. Los audios viejos se regeneran desde La Cocina › Sistema. | **[A REVISAR]** Si el resto del contenido (por ejemplo, «efecto en la acción») está bien encuadrado como información y no como recomendación. |
| 2 | **Datos de Yahoo Finance** | Las cotizaciones se bajan con la librería `yfinance`, que usa servicios de Yahoo no pensados para terceros. | **[A REVISAR]** Los términos de uso de Yahoo pueden restringir el uso y la redistribución de sus datos, sobre todo si NAPO se monetiza. Alternativa: un proveedor con licencia (el backlog lo prevé en el punto 13). |
| 3 | **Datos de BYMA** | Se muestran precios de acciones y CEDEARs que cotizan en BYMA (obtenidos vía Yahoo). | **[A REVISAR]** La redistribución de datos de mercado, aun con demora, puede requerir licencia del mercado de origen. |
| 4 | **Voz sintética** | El audio se genera con `edge-tts` (usa el servicio de lectura en voz alta de Microsoft Edge, no una API contratada) y, como respaldo, con `gTTS` (Google Translate). | **[A REVISAR]** Ninguno de los dos es un servicio contratado para uso comercial. Alternativa: una API de voz con licencia comercial (Azure Speech, Google Cloud TTS, ElevenLabs u otra). |
| 5 | **Logos y marcas** | Se muestran logos de empresas, que el navegador pide al servicio de íconos de Google (`google.com/s2/favicons`). Se pueden apagar con el Secret `LOGOS = "0"`. | **[A REVISAR]** El uso de marcas de terceros con fin identificatorio, y si conviene un aviso más visible. El aviso legal actual ya dice que «los logos y marcas pertenecen a sus titulares». |
| 6 | **TradingView** | El gráfico del Explorador es el widget gratuito de TradingView, con su atribución («Ver en TradingView»). | Verificar que se cumplan las condiciones del widget gratuito (atribución visible, sin quitar el logo) y si cambian en caso de monetizar. |
| 7 | **Nombre y marca «NAPO»** | — | **[A REVISAR]** Búsqueda de antecedentes y eventual registro en el INPI antes de invertir en difusión. |
| 8 | **Datos personales** | Hoy no se piden datos. Se mide el uso con un código aleatorio por visita y una cookie propia («napo_v», un año) con un código de visitante al azar, para medir cuánta gente vuelve. La lista de «Mis activos» viaja en el link. El canal de retorno manda a WhatsApp, Telegram o un newsletter externo. | Si en el futuro se guardan emails o se hace login: Ley 25.326, inscripción de la base de datos ante la AAIP, consentimiento y política de privacidad publicada. |
| 9 | **Uso de IA** | La IA se usa para borradores; todo pasa por revisión humana antes de publicarse, y eso está explicado en «Cómo trabajamos». | Confirmar que el aviso es suficiente. |
| 10 | **Contenido de medios** | Las noticias citan titular, medio y link a la fuente original; los Shorts se embeben desde YouTube. | **[A REVISAR]** Límites de cita y del embebido según los términos de YouTube. |

---

## 2. Borrador — Términos y condiciones de uso

**Última actualización:** [fecha]

**1. Qué es NAPO.** NAPO («el Sitio») es un panel informativo y educativo sobre el mercado financiero argentino, editado por [nombre o razón social del titular], con domicilio en [domicilio] («el Editor»). Es gratuito y no requiere registro.

**2. Qué NO es NAPO.** El Sitio no es un agente de liquidación y compensación, ni un agente de negociación, ni un asesor de inversiones, ni ningún otro sujeto registrado ante la Comisión Nacional de Valores. No ejecuta operaciones, no custodia fondos ni valores, y no ofrece ni recomienda la compra o venta de ningún instrumento. **[A REVISAR: redacción según normativa CNV vigente]**

**3. Carácter informativo.** Los contenidos —noticias, reportes, audios, resúmenes, indicadores y gráficos— tienen fines exclusivamente informativos y educativos. No constituyen asesoramiento financiero, legal, contable ni impositivo, ni tienen en cuenta la situación particular de quien los lee. Toda decisión de inversión es responsabilidad exclusiva de cada persona, que debería consultar a un profesional habilitado.

**4. Datos de terceros y demoras.** Las cotizaciones, tipos de cambio e indicadores provienen de fuentes de terceros (entre otras, Yahoo Finance, DolarApi, ArgentinaDatos y TradingView) y pueden tener demoras, interrupciones o errores. El Editor no garantiza su exactitud, integridad ni actualidad. Antes de operar, la persona debe consultar las cotizaciones en su plataforma o con su intermediario.

**5. Indicadores calculados.** Los indicadores que calcula NAPO (medias móviles, RSI, volatilidad, caída máxima, entre otros) se basan en precios de cierre históricos. Describen lo ocurrido y no anticipan comportamientos futuros. Rendimientos pasados no garantizan rendimientos futuros.

**6. Proceso editorial y correcciones.** El Editor procura publicar información verificada, con indicación de fuente y estado de verificación, según el método descripto en la sección «Cómo trabajamos». Cuando detecta un error, lo corrige y deja constancia visible de la corrección. Esto no implica garantía de exactitud.

**7. Inteligencia artificial y voz sintética.** Parte de los borradores se elabora con asistencia de herramientas de inteligencia artificial, y todo contenido se revisa antes de su publicación. Los audios se generan con voz sintética.

**8. Propiedad intelectual.** El diseño, los textos propios, los reportes y los audios de NAPO pertenecen al Editor. Las marcas, logos y nombres comerciales de terceros pertenecen a sus titulares y se usan solo para identificar a las empresas e instrumentos mencionados, sin implicar relación ni respaldo. **[A REVISAR]**

**9. Enlaces y servicios de terceros.** El Sitio enlaza o embebe contenidos de terceros (medios, YouTube, TradingView, canales de mensajería). El Editor no es responsable por esos contenidos ni por sus políticas.

**10. Limitación de responsabilidad.** En la máxima medida permitida por la ley, el Editor no será responsable por daños o pérdidas derivados del uso del Sitio o de decisiones tomadas en base a su contenido. **[A REVISAR: compatibilidad con la Ley 24.240 de Defensa del Consumidor si el Sitio se monetiza]**

**11. Cambios.** El Editor puede modificar estos términos y el contenido del Sitio en cualquier momento. La versión vigente es la publicada.

**12. Ley aplicable y jurisdicción.** Ley de la República Argentina. Tribunales ordinarios de [jurisdicción]. **[A REVISAR]**

**13. Contacto.** [email de contacto]

---

## 3. Borrador — Política de privacidad

**Última actualización:** [fecha]

**1. Responsable.** [Nombre o razón social], [domicilio], [email de contacto].

**2. Qué datos tratamos.**
- **No pedimos registro ni datos personales** (nombre, email, teléfono ni documento).
- **Cookie de visitante:** guardamos en tu navegador una cookie propia («napo_v») con un código al azar, durante un año, solo para saber si volvés. No contiene ni se asocia a datos personales; se borra borrando las cookies del navegador. **[A REVISAR: si requiere aviso o consentimiento de cookies]**
- **Medición de uso anónima:** para entender qué secciones sirven, registramos eventos como «visita», «escuchó un audio» o «cambió de sección», asociados a un código aleatorio que dura lo que dura la visita. No guardamos la dirección IP ni datos que identifiquen a la persona: los eventos se envían a la base de datos desde el servidor de NAPO, no desde el navegador, y la tabla no tiene campos de identificación. **[A REVISAR: si alcanza con esta descripción]**
- **Lista «Mis activos»:** se guarda en el link de la página (por ejemplo, `?mis=YPF,GGAL`), en el dispositivo de cada persona. No queda en nuestros servidores. Si la persona comparte el link, comparte su lista.
- **Canal de retorno:** si alguien se suma a nuestro canal de WhatsApp, Telegram o newsletter, lo hace en esa plataforma, que trata sus datos según su propia política.

**3. Servicios de terceros que intervienen al usar NAPO.** El navegador de quien visita se conecta con: Streamlit Community Cloud (alojamiento del Sitio), Google (íconos de las empresas), TradingView (gráfico interactivo) y YouTube (videos embebidos). Estos servicios pueden recibir datos técnicos, como la dirección IP o el navegador, y usar sus propias cookies. **[A REVISAR: si hace falta un aviso de cookies]**

**4. Finalidad.** Mejorar el Sitio y su contenido. No vendemos ni cedemos datos.

**5. Derechos.** La persona titular de los datos puede ejercer los derechos de acceso, rectificación y supresión que prevé la Ley 25.326 escribiendo a [email]. La Agencia de Acceso a la Información Pública es el órgano de control de esa ley. **[A REVISAR: texto legal obligatorio exacto]**

---

## 4. Aviso de riesgo (versión extendida)

> Invertir en instrumentos financieros implica riesgos, incluida la pérdida parcial o total del capital invertido. Los precios pueden variar bruscamente y los rendimientos pasados no garantizan rendimientos futuros. Los instrumentos en moneda extranjera, como los CEDEARs, además están expuestos al riesgo cambiario. NAPO ofrece información y herramientas de seguimiento, no recomendaciones: antes de invertir, informate y consultá a un profesional habilitado.

---

## 5. Dónde está cada texto en el código

| Texto | Archivo | Variable |
|---|---|---|
| Franja «Versión beta» de arriba | `napo_contenido.py` | `TEXTO_BANNER` |
| Pie de página | `napo_contenido.py` | `TEXTO_PIE` |
| Aviso legal (Ayuda › Aviso legal) | `napo_contenido.py` | `DISCLAIMER_LARGO` |
| Aviso en Mis activos | `napo_contenido.py` | `DISCLAIMER_CARTERA` |
| Aviso en Reportes | `napo_contenido.py` | `DISCLAIMER_REPORTES` |
| Cómo trabajamos / Quiénes somos | `napo_contenido.py` | `METODO_*`, `QUIENES_SOMOS` |

Cuando la persona abogada apruebe los textos, se suman como solapas «Términos» y «Privacidad» en Ayuda (es un cambio de minutos).

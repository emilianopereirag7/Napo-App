# Lepo (ex NAPO) | Panel del mercado argentino — guía para Claude Code

## Quién es el dueño y cómo trabajar con él
- Emiliano Pereira García (Argentina). Periodista y especialista en contenido/SEO, cursando un posgrado en finanzas. NAPO es su proyecto propio y su carta de presentación para entrar al sector financiero. **No es desarrollador**: explicá en castellano rioplatense (voseo), simple, sin jerga innecesaria.
- Trabajá con autonomía: él da el visto bueno general y corrige después. Igual, **frená y preguntá** antes de algo irreversible (borrar datos, cambiar tablas de Supabase, rotar claves, publicar cosas legales).
- Entregá incrementos chicos que funcionen. Al terminar, resumí en 3–5 líneas qué cambió y qué tiene que probar él.
- **Nunca subas secretos al repositorio** (claves de Supabase, COCINA_CLAVE, etc.). Viven en los Secrets de Streamlit Cloud.

## Qué es el producto
**Nombre: Lepo** (dic-2026), por Leli y Pole, los abuelos de Emiliano; su abuela era no vidente, por eso el audio y la accesibilidad son parte de la misión. El nombre de marca vive en `napo_config.MARCA`; los archivos `napo_*.py`, las clases `napo-*` y la cookie `napo_v` son nombres internos y no se renombran.
Panel informativo y educativo del mercado argentino, en Streamlit Community Cloud (`lepofinanzas.streamlit.app`), con Supabase y GitHub. Panel operador oculto en `?cocina=1` ("La Cocina").
Principios innegociables:
- **Accesible:** todo lo que se escucha también está escrito; todo lo importante se puede escuchar; contraste y lectores de pantalla.
0. **Lepo no califica activos:** nada de «alcista / bajista / neutral» ni dirección de precio en reportes, audios o textos. En su lugar, «Por qué importa» (rotulado como interpretación).
1. **Informa, no recomienda.** Nada de "comprá/vendé". NAPO no es broker ni asesor (regulación CNV). Mantener los disclaimers.
2. **Verificabilidad primero:** cada noticia con fuente, fecha, link y estado (Confirmada / Reportada / En verificación…). Separar hecho de interpretación.
3. **Audio en castellano rioplatense** como diferencial.
4. Datos reales con posible demora; nunca inventar cifras ni noticias. Los datos de demostración solo se ven con `MOSTRAR_EXTRAS=1`.

## Stack y archivos (todos en la raíz, sin subcarpetas)
- `app.py`: punto de entrada. Menú propio con `st.pills` dentro de `st.container(key="navprincipal")` (NO usar `st.tabs`: sus estilos fallaron en la versión desplegada). Solo se ejecuta la sección elegida.
- `napo_config.py` (paleta, activos `ACTIVOS`, URLs) · `napo_contenido.py` (textos, FAQ, disclaimers) · `napo_secretos.py` (`secreto()`) · `napo_formatos.py` (formato argentino)
- `napo_datos.py` (DolarApi, ArgentinaDatos, Yahoo Finance, `estadisticas_activo`) · `napo_basedatos.py` (Supabase) · `napo_reportes.py` (reportes + voz) · `napo_shorts.py` · `napo_seguimiento.py` (Mis activos)
- `napo_actualidad*.py` (noticias: feed, datos, admin, integración) · `napo_componentes.py` (piezas HTML) · `napo_paginas.py` (secciones) · `napo_graficos.py` · `napo_logos.py` · `napo_cocina.py`
- `napo_voz.py`: texto para la voz (números en palabras, fechas, tickers → nombre de la empresa, siglas como se dicen). Todo audio pasa por `preparar_para_voz`. Voz `es-AR-ElenaNeural` a `+8%`.
- `napo_resumen.py`: «El mercado hoy, en un minuto» (frases solo con datos reales; si falta un dato, se omite la frase).
- `napo_calendario.py`: «Próximos días» en Inicio (feriados de ArgentinaDatos + resultados estimados de Yahoo para CEDEARs) y fecha de resultados en la ficha del Explorador. Todo se busca en segundo plano: nunca hace esperar; si una fuente falla, esa parte no aparece.
- `napo_buscador.py`: buscador general debajo del menú (`bloque_buscador` en `napo_paginas.py`): sugerencias precargadas (temas + activos), acepta texto libre, busca en activos, noticias y reportes sin acentos. Mis activos: buscador que agrega al elegir y «Los más seguidos» siempre visibles; los ya seguidos no se ofrecen (no hay duplicados).
- `napo_bienvenida.py`: pantalla de bienvenida solo en la primera visita (cookie `napo_bienvenida`); nunca aparece con links directos (`?s=`, `?n=`, `?r=`, `?mis=`) ni para el operador. Muestra un dato real del día (MEP o riesgo país); sin datos, no inventa.
- `napo_borradores.py`: cola de borradores de La Cocina (tabla `cocina_borradores`, migración `supabase_migracion_v11_borradores.sql`; usa `SUPABASE_API_KEY`, RLS sin políticas). Sin la migración corrida, La Cocina avisa y el resto sigue andando.
- `napo_fuentes.py`: **lista de fuentes aprobadas** (dic-2026): oficiales, agencias y medios de renombre + sitios de las empresas de `napo_logos.DOMINIOS`. Una noticia manual o de «Cargar varias» con fuente fuera de la lista no se puede cargar (`armar_payload_macro`). Se muestra en Ayuda › Cómo trabajamos y en La Cocina. Para sumar/sacar una fuente, editar `FUENTES`.
- `napo_reporte_noticia.py`: **cada noticia lleva su reporte en audio**. Al publicar en La Cocina se crea el reporte (titular + resumen como contexto + fuente, impacto «neutral» oculto); sin activo vinculado va al tema `ARG` (Economía argentina) o `GLOBAL`. Botón «Crear los reportes que faltan» en Revisar y publicar. **«¿Por qué importa?»** (`por_que_importa`, ≤500, interpretación; se rechazan «alcista/bajista/comprar/vender/recomendar») se carga con la noticia, se guarda en la nota interna tras la marca `[Por qué importa]` y va al reporte como `justificacion`. Además, cada noticia de Actualidad tiene «🎧 Escuchar esta noticia».
- **Todo de hoy (dic-2026):** `es_de_hoy` (napo_actualidad: fecha del hecho; si no, última actualización) decide qué es «Hoy» en Actualidad (Hoy / Días anteriores), en el noticiero (solo hoy), en la última noticia del resumen y en «Última hora verificada». `frescura_precios` (napo_datos) muestra «Actualizado HH:MM · hasta 20 min de demora» o «Cierre del …» con un punto verde/gris.
- **Sectores (dic-2026):** filtrar por sector incluye las noticias de sus empresas; la ficha del Explorador suma «Del sector X» (`noticias_del_sector`, rotuladas aparte). En La Cocina, «🏷️ Activos vinculados» suma empresas a una noticia (atajo por sector; `vincular_activos`, sin duplicar). Tesla está en Tecnología.
- **Noticiero (dic-2026):** arriba de Actualidad, «🎧 Las noticias de hoy, en audio»: hasta 5 noticias del día (hora Argentina; si no hay, las últimas) en un solo audio a pedido (`_noticiero`, `texto_noticiero` en `napo_actualidad.py`; resumen en oraciones completas, con su fuente; se guarda 30 min con `audio_resumen`).
- **Estados tipo WordPress en La Cocina › Revisar y publicar (dic-2026):** cada borrador tiene «🚀 Publicar ahora», «📅 Programar» (columna `publicar_programado_en`; `publicar_programadas` corre en segundo plano al abrir el sitio, cada 5 min como mucho, y nunca publica algo «En verificación») y «🗑️ Eliminar» (RPC `actualidad_eliminar_borrador`: solo lo que nunca se publicó). Lo publicado tiene «↩️ Volver a borrador» (saca también su reporte automático). Requiere `supabase_migracion_v13_borrar_y_programar.sql`; sin ella, La Cocina avisa.
- `BUSQUEDA_NOTICIAS.md`: instrucciones para la búsqueda (manual o programada) de las noticias más importantes; deja `noticias_preparadas.json` en la rama `noticias`, que La Cocina trae con «📥 Traer las noticias preparadas».
- **Menú (dic-2026):** íconos en cada sección (`ETIQUETAS_MENU` en `app.py`, solo cambia cómo se ve; Streamlit separa el emoji como `stIconEmoji`). En celular (≤640 px) el menú es una **barra fija abajo** con ícono arriba y nombre abajo (`CSS_NAV_INFERIOR` en `napo_estilos.py`; se apaga con el Secret `NAV_INFERIOR = "0"`). Al cambiar de sección la página vuelve arriba (`_subir_arriba` → `ajustes_del_navegador`).
- `napo_estilos.py` (**cargador**, no tocar) ≠ `napo_estilos.css` (**estilos**). Son archivos distintos.
- Secrets: `SUPABASE_URL`, `SUPABASE_API_KEY`, `COCINA_CLAVE`; opcionales `FEEDBACK_URL`, `NAV_INFERIOR`, `LOGOS` ("0" apaga logos), `MOSTRAR_EXTRAS` ("1" muestra Academia/Shorts/demo), `VIDEO_URL` (video de YouTube en Inicio), canal de retorno `CANAL_WHATSAPP`, `CANAL_TELEGRAM`, `NEWSLETTER_URL`, `CANAL_INSTAGRAM` (links https; la tarjeta solo aparece si hay alguno). `APP_URL` (dirección pública para los links de «Compartir»; por defecto `https://lepofinanzas.streamlit.app`). `VIDEOS_APRENDER`: videos de YouTube para «▶️ Videos para aprender» en Inicio, un renglón por video: `Título | link | canal` (`leer_videos`; sin el Secret, la sección no aparece).
- Zona horaria fija Argentina (UTC-3, `TZ_ARG`).
- Links a contenido puntual (botones «Compartir»): `?n=<id de noticia>` abre Actualidad con esa noticia arriba; `?r=<id de reporte>` abre Reportes con ese reporte arriba.
- **Activos clickeables (dic-2026):** todo activo (filas, mosaico, tabla, movimientos, tarjetas de Mis activos, logos de noticias, cabecera de reportes) es un link `?s=explorador&a=TICKER&ref=lepo` + `mis`/`listas` (`href_activo`/`_abrir` en `napo_componentes.py`); `app.py` abre la ficha. `ref=lepo` = link interno: no cuenta como entrada en las métricas.
- Links directos a secciones (para redes): `?s=` + `inicio`, `actualidad`, `explorador`, `mercado`, `mis-activos`, `reportes`, `ayuda`, `faq`, `metodologia`, `nosotros`, `legal` (tabla `ENLACES` en `app.py`).

## Diseño (sistema visual)
- **Dos temas (dic-2026):** claro con degradé (por defecto) y oscuro. `napo_tema.py` decide (sesión → cookie `napo_tema` → claro); el claro es `napo_estilos_claro.css` cargado ENCIMA de `napo_estilos.css` (solo pisa colores). Todo color nuevo: definirlo en los dos (o usar las variables `--bg`, `--card`, `--text`, `--text-2`, `--border`, `--klein*`). Gráficos, reproductor y TradingView piden `napo_tema.colores()`; `st.plotly_chart(..., theme=None)`. Propuesta visual de referencia: `LEPO_propuesta_visual.jpg` (paleta azul Lepo #4058F2/#1E2FB8, niebla #EEF1FF, noche #0B1030, durazno #F6B99A).
- **Tipografía (dic-2026):** **Manrope** en títulos, marca, menú y números grandes (RONDA 25 en `napo_estilos.css`); **Inter** en textos y cifras chicas. Segunda opción elegida: Plus Jakarta Sans.
- Tema oscuro, azul Klein `#2563EB`, fuente **Inter** (números tabulares; no usar tipografía monoespaciada). Verde/rojo solo para variación.
- Escala: títulos de sección 20 px, texto 15,5 px, aclaraciones 13,5 px, etiquetas en mayúsculas 12 px. Cápsulas redondeadas (`st.pills`) para filtros; tarjetas con borde `--border` y radio 18–22 px.
- Títulos custom con `<div>`, **no** `<h1–h3>` (Streamlit les agrega ícono de ancla y su propia fuente).
- Estilos con clases `napo-*` en `napo_estilos.css`; agregar al final, por bloques con comentario.
- **Movimiento (dic-2026):** portada `hero_html(dolares, riesgo_pais)` con escena animada (tarjeta tipo celular, línea que se dibuja, barras de audio, etiquetas flotantes con datos reales: si falta un dato no aparece). Tarjetas con entrada suave (`napo-subir`) y aparición al deslizar (`animation-timeline: view()`, donde el navegador lo soporte). Todo se apaga con `prefers-reduced-motion`.
- **Ideas de apps de inversión (dic-2026, referencias de Cocos):** Inicio con «Destacados de hoy» (`grilla_logos_html`, solapas Suben/Bajan/Volumen entre las 40 más operadas), «Próximos resultados» en tarjetas (`resultados_html`) y feriados aparte, «🎓 Aprendé en un minuto» (`aprende_html` + `APRENDE` en napo_contenido; informativo, nunca consejos). En celular la barra de abajo flota (redondeada, esmerilada).
- Reportes: siempre del más nuevo al más viejo y separados en Hoy / Días anteriores. «Tus activos hoy» suma «Contexto» (Merval, S&P 500, Nasdaq) y solo noticias de hoy. Fondo: tres manchas en movimiento (la tercera en `stAppViewContainer::before`). Ojo: no darle `position` a `stHeader` (ocupa 60 px y empuja la página).
- **Movimiento, tanda 2 (dic-2026):** fondo con dos manchas de color que se mueven lento (`.stApp::before/::after`), barra de lectura arriba (`.napo-progreso`, usa `scroll-timeline: --napo-scroll` en `stMain`, que es el que se desliza), botones que se hunden al tocarlos, entradas escalonadas en mosaico/grillas, brillo en las tarjetas del dólar. Cartelitos de ayuda (`stTooltipContent`): fondo oscuro y texto blanco forzados en los dos temas (antes el texto quedaba oscuro sobre oscuro).
- **Mis activos (dic-2026):** dos listas fijas, «💼 Mis activos» (todo lo que seguís menos lo de «En seguimiento») y «👀 En seguimiento» (lista guardada en `?listas=En seguimiento:…`), más las propias, todas en una fila con «➕ Nueva lista». Al lado del buscador se elige «Agregar a» (`seg_destino`); `_cb_seguir(ticker, destino)`. Mercado: la tabla completa tiene buscador (ticker, nombre o sector) y encabezado claro en el tema claro.
- **Índices del día (dic-2026):** Mercado arranca con tarjetas de Merval, S&P 500, Nasdaq, Dow Jones, WTI y oro (`indices_html`, minigráfico del mes); Nasdaq (^IXIC) y Dow (^DJI) se sumaron a `INDICES_MARQUESINA` (también salen en la cinta).
- **Logo de Lepo: un peón** (por las partidas de ajedrez con el abuelo Pole), `LOGO_SVG` en `napo_componentes.py` y `favicon.png`. Bajada: «El mercado, para escuchar».
- **Accesibilidad:** `ajustes_del_navegador()` (napo_eventos) pone `lang="es-AR"` en cada carga; cada iframe propio se titula con `window.frameElement.title`; la cinta tiene `aria-hidden` y un texto `.napo-sr` para lectores; zonas que se deslizan con `tabindex="0"` y `role="region"`. Auditar con axe-core (0 fallas en dic-2026).
- Logos por CSS `background-image` desde el servicio de favicons con whitelist `DOMINIOS` en `napo_logos.py`; si falla, círculo con iniciales.

## Trampas conocidas
- Las versiones de Streamlit cambian el HTML interno: **evitar selectores `data-baseweb`**; preferir `st.container(key=...)` (clase `.st-key-<key>`), `role=`, y `[data-testid="stButtonGroup"]`.
- `st.markdown(unsafe_allow_html=True)` sanea HTML: sin JS ni eventos. Los iframes (`components.html`) no pueden hacer clic en el resto de la página.
- TradingView: usar el iframe `widgetembed` de tamaño fijo (el script autosize se rompía).
- El sandbox de pruebas puede no tener red ni Streamlit: se probó con stubs (`FakeSt`) y mockups HTML + Playwright. Si tenés entorno con Streamlit, **corré la app de verdad** antes de dar algo por hecho.
- El menú fijo (`sticky`) va en el `[data-testid="stLayoutWrapper"]` que envuelve a `.st-key-navprincipal`: Streamlit agrega ese envoltorio y sin eso el menú se va con el scroll.
- `st.pills` deja desmarcar la opción activa: `app.py` la vuelve a marcar con `on_change`.
- Subir archivos a GitHub por la web: mismo nombre = reemplaza. Con Claude Code esto ya no hace falta: se commitea y Streamlit Cloud redeploya.

## Backlog priorizado (salió de un análisis desde marketing, CEO y usuario final)
**P0 — contenido y confianza (lo más urgente)**
1. Flujo editorial sostenible en La Cocina: cargar noticia + reporte + audio en pocos pasos, con plantilla, y **cola de borradores**. Meta: publicar todos los días. — *Hecho (dic-2026): cola de borradores de reportes, plantilla en blanco y lista de control antes de publicar. Falta: correr la migración v11 en Supabase.*
2. **Registro visible de correcciones** (qué cambió y cuándo) en cada noticia, para cuidar la reputación. — *Hecho: etiqueta «Corregida» + registro en el detalle (actualizaciones `tipo_cambio = correccion` y fuentes retiradas).*
3. Dominio propio y página de "Quiénes somos / Metodología" (cómo verificamos, cómo corregimos, fuentes). — *Página hecha (Ayuda › Cómo trabajamos / Quiénes somos, textos en `napo_contenido.py`). Falta: dominio propio.*
4. **Canal de retorno**: captura de email o link a canal de WhatsApp/Telegram (sin pedir datos sensibles). — *Hecho: tarjeta en Inicio, Actualidad, Reportes y Quiénes somos, activada por Secrets. NAPO no guarda emails. Falta: que Emiliano cree el canal y cargue el link.*
5. Métricas de validación en `napo_eventos`: retorno a 7 días, reproducciones de audio, noticias abiertas, uso de Mis activos. Panel simple en La Cocina. — *Hecho en parte: % que interactúa / escucha audio / usa Mis activos, secciones, filtros y origen (`?utm_source=`). Retorno a 7 días hecho (dic-2026): cookie anónima `napo_v` (código al azar, un año), visita registrada como `v:<código>`; La Cocina › Uso muestra visitantes, recurrentes y retorno a 7 días. Falta: «noticias abiertas» (los desplegables de Streamlit no avisan cuando se abren).*
6. Revisión legal (la hace una persona abogada, no Claude): disclaimers, uso de logos/marcas, términos de uso de Yahoo Finance y TradingView. Dejar el texto preparado. — *Borrador listo en `LEGAL_BORRADOR.md` (riesgos detectados + términos + privacidad). No publicar sin revisión.*

**P1 — producto**
7. **Persistir «Mis activos»** entre sesiones/dispositivos (ID anónimo o login simple con Supabase), sin pedir cantidades ni montos. — *Hecho (versión sin login): la lista vive en el link `?mis=YPF,GGAL` (`guardar_lista_en_link` al final de `app.py`); sobrevive a recargas y favoritos, y se comparte con el link. Pendiente si hace falta: login para sincronizar entre dispositivos sin compartir el link.* Listas con nombre (dic-2026): `?listas=Energía:YPF,PAMP|Para mirar:NVDA` (hasta 10, solo con activos que se siguen; `leer_listas`/`escribir_listas` en `napo_seguimiento.py`). «Tu lista en números»: rendimiento base 100 (pesos iguales) y distribución por sector/tipo.*
8. QA completo en celular (menú, mosaico, ficha, estadísticas). — *Hecho (dic-2026): recorrida de las 7 secciones a 320–390 px; Inicio más corto en celular, botones y listas sin cortes.*
9. Estados vacíos útiles (activo sin noticias → sugerir ver Explorador/seguir). — *Hecho: «⭐ Seguir» y «Noticias de X» en el Explorador, accesos rápidos en Mis activos vacío, botones para salir de filtros sin resultados (`boton_ir` en `napo_componentes.py`).*
10. Camino para principiantes: glosario inline (RSI, volatilidad, amplitud) y "Resumen del día en 2 minutos" con audio como pieza central. — *Glosario hecho: desplegables «Explicado simple» en estadísticas del Explorador y panel de dólares (`GLOSARIO_INDICADORES`, `GLOSARIO_DOLARES`). «Resumen del día» hecho: `napo_resumen.py`, arriba en Inicio, con audio a pedido (se guarda 30 min; los fallos no se guardan).*
11. Texto del reporte dentro de la misma caja del reproductor de audio. — *Hecho: `render_reportes` arma una caja (`st.container(key="repcaja_...")`) con titular, audio y texto; «Efecto» e «Impacto» marcados como interpretación.*
12. Campo `image_url` en noticias (Supabase + La Cocina) para portada propia/licenciada. No usar caras de personas reales generadas por IA. — *Hecho en código: migración `supabase_migracion_v12_imagen_portada.sql` (columnas `imagen_url` + `imagen_credito`, sin correr), editor «🖼️ Imagen de portada» en Revisar y publicar, crédito sobre la imagen. Sin la migración la app lee como antes.*

**P2 — crecimiento y robustez**
13. Datos de capitalización/P/E/dividendos desde una fuente licenciada, para dimensionar el mosaico por market cap.
14. Pasar de Streamlit Community Cloud a un hosting que no se duerma si el tráfico lo justifica.
15. Tests automáticos básicos (formatos, filtros de actualidad, estadísticas) y CI en GitHub. — *Hecho: `test_napo.py` (20 tests) + GitHub Actions.*
16. Video de presentación (el dueño lo graba/narra; entregar guion y textos en pantalla). — *Guion entregado en `GUION_VIDEO.md` (60 s + corte de 15 s, texto de publicación y links con utm).*

## Antes de cada commit
- `python -m pytest -q` (tests en `test_napo.py`, sin internet; incluye abrir cada sección con `AppTest`) y `python -m pyflakes app.py napo_*.py` (no debe haber «undefined name»). GitHub los corre solo en cada push (`.github/workflows/tests.yml`).
- Si cambiás algo visual, además mirá la app corriendo en computadora y celular.

## Cómo arrancar cada tarea
1. Leé los archivos involucrados antes de tocar nada. 2. Proponé el cambio en pocas líneas. 3. Implementá. 4. Verificá (app corriendo si se puede). 5. Commit con mensaje claro en castellano. 6. Resumen para Emiliano.

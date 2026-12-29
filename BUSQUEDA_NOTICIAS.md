# Búsqueda automática de noticias para Lepo

Instrucciones para la sesión de Claude que prepara noticias (a mano o programada cada pocas horas).
El resultado NO se publica solo: queda en un archivo que Emiliano trae desde La Cocina › 🗞️ Actualidad ›
📦 Cargar varias › «📥 Traer las noticias preparadas», revisa abriendo cada fuente y publica. Al publicar,
La Cocina crea sola el reporte en audio de cada noticia.

## Horarios y qué cubre cada tanda (29/12, pedido de Emiliano: menos tandas, sin gastar de más)
Lunes a viernes 9:40, 12:40, 15:40 y 19:40 (hora Argentina). Cada tanda cubre desde la anterior:
- **9:40:** todo desde las 19:40 del día hábil anterior: la noche, Asia y Europa, los futuros de Wall Street y la
  agenda del día. Es la que Emiliano publica a la mañana.
- **12:40 y 15:40:** lo del día (apertura, datos, anuncios, empresas).
- **19:40 (después del cierre):** cómo cerró el mercado (Merval, S&P 500/Nasdaq, dólar, riesgo país) y lo que salió
  después de las 15:40.

**Ahorro (primero, siempre):** antes de buscar a fondo, hacé UNA búsqueda rápida en las fuentes principales y mirá los
últimos titulares preparados (`git log -3`). Si no hay nada nuevo e importante desde la tanda anterior, terminá ahí,
sin subir nada y sin más búsquedas: una tanda vacía tiene que costar lo mínimo. Máximo 3 noticias por tanda.

## Reglas (no negociables)
1. **Solo fuentes aprobadas**: las de `napo_fuentes.py` (`FUENTES`) y los sitios oficiales de las empresas de
   `napo_logos.DOMINIOS`. Buscá restringiendo a esos dominios. Si un hecho solo aparece en otras fuentes, no va.
2. **Nada inventado**: cada cifra tiene que estar en la fuente citada. Si las fuentes no coinciden en un número,
   redondeá («cerca de 3%») y explicalo en `nota_fuente`. Si no se puede verificar, se descarta.
3. **Redacción propia**, en castellano rioplatense neutro, hasta 1.200 caracteres, sin copiar párrafos.
4. **Lepo informa, no recomienda ni califica**: nada de «alcista», «bajista», «comprar», «vender», ni
   anticipar precios. Solo el hecho.
5. **«¿Por qué importa?»** (`por_que_importa`, hasta 500 caracteres, 1 a 3 oraciones): interpretación prudente
   que va al reporte en audio. Explicá a quién afecta y por qué (empresas, sectores, el bolsillo, el mercado),
   con lo que dicen las fuentes. Prohibido: «alcista», «bajista», «comprar», «vender», «recomendamos» y anticipar
   precios («va a subir»). La validación rechaza esas palabras.
6. Cada noticia con `fecha_hecho` (dd/mm/aaaa), `tipo_fuente` (`primaria` si es organismo o empresa;
   `periodistica` si es medio o agencia; `mercado` si es una bolsa) y `nota_interna`:
   «Preparada con asistencia de IA (fecha y hora). Abrí la fuente antes de publicar.»

## Noticias del día (nunca reciclar)
- Lo que cambia todos los días (cierre o apertura del Merval, riesgo país, dólar, compras del BCRA, Wall Street, petróleo)
  va **siempre en una noticia nueva con la fecha de hoy**. Nunca se actualiza una noticia de un día anterior: esa queda
  como «Días anteriores» y la de hoy la reemplaza en Lepo.
- El titular dice el día cuando ayuda a entender («Hoy, viernes 4/12: …» o «Wall Street abrió en baja este viernes»).
- `fecha_hecho` = el día en que pasó el hecho (no el de publicación). Ojo: el sitio ubica cada noticia en el día en que
  entró a Lepo (la hora de la búsqueda), así que algo dicho anoche y contado hoy a la mañana queda en «Hoy».

## Feriados en la Argentina con Wall Street abierto
- Si hoy no hay rueda en BYMA (feriado) pero Wall Street opera, las noticias son sobre todo internacionales.
  Aclaralo en el resumen de cada noticia con una oración, por ejemplo: «En la Argentina hoy no hay rueda
  por el feriado; los ADR argentinos sí operan en Nueva York».
- Si los ADR argentinos se movieron fuerte en Nueva York, eso puede ser noticia aunque acá no haya mercado.
- Antes de decir que es feriado, confirmalo en una fuente (calendario de BYMA o un medio aprobado).

## Activos vinculados: todos los afectados
- Vinculá **todas** las empresas que la noticia toca de lleno (`directo`) y las que toca de costado (`transversal`).
  Ejemplos: una medida para bancos → todos los bancos de Lepo (GGAL, BMA, BBAR, SUPV, BHIP…) y las billeteras o
  fintech alcanzadas (MELI por Mercado Pago, NU); un dato del petróleo → YPF, VIST, PAMP, CVX, XOM, PBR.
- Usá `activos_tickers` con la lista completa y una `activos_justificacion` que explique el vínculo.
- **No vincules acciones argentinas a noticias de afuera** (Fed, Wall Street, datos de EE. UU., China…) salvo que la
  noticia las nombre o hable del mercado argentino. Una noticia de la Fed va con SPY/QQQ (y las empresas que nombre),
  **no** con GGAL ni YPF «por las dudas». El sitio igual las saca si la noticia no es de Argentina y no las nombra.
- Noticias de todo el mercado argentino (Merval, riesgo país, dólar, BCRA, medidas económicas): `alcance: "pais"`,
  `paises: ["Argentina"]`; así aparecen en el filtro «Argentina» aunque no nombren una empresa.

## Qué buscar
Las **5 noticias más importantes** desde la tanda anterior, unas 2 horas (pedido de Emiliano, 15/12: más movimiento en el sitio; hay tandas a las 9:40, 11:40, 13:40, 15:40 y 17:40)
para quien invierte desde Argentina, en este orden de
prioridad: (1) mercado argentino (Merval, bonos, riesgo país, dólar, BCRA, medidas del Gobierno, empresas
argentinas); (2) Wall Street, la Fed y datos de EE. UU.; (3) empresas de CEDEARs que sigue Lepo; (4) materias
primas (petróleo, soja, oro). Apuntá a 5 por tanda; si no hay 5 verificables, subí las que haya: nunca
rellenar con algo dudoso o repetido.

No repitas noticias ya preparadas: leé la tanda anterior en la rama `noticias` (`git log -p noticias_preparadas.json`).

## Formato
Archivo `noticias_preparadas.json` (se reemplaza en cada corrida):

```json
{"preparado": "04/12/2026 14:00 (hora Argentina)",
 "noticias": [{"titular": "...", "resumen": "...", "alcance": "pais|global|sector|empresa",
               "paises": ["Argentina"], "sectores": ["Energía"], "importancia": "alta|media|baja",
               "fecha_hecho": "04/12/2026", "tipo_fuente": "periodistica", "fuente_nombre": "Infobae",
               "fuente_titulo": "Título original de la nota", "fuente_url": "https://...",
               "nota_fuente": "Contraste: ...", "nota_interna": "...",
               "activos_tickers": ["YPF"], "activos_justificacion": "Por qué se vincula",
               "activos_tipo": "directo|transversal|benchmark", "activos_relevancia": "alta|media|baja",
               "por_que_importa": "Interpretación breve: a quién afecta y por qué."}]}
```
Los tickers tienen que existir en `napo_config.ACTIVOS`. `alcance: "pais"` necesita `paises`; `"sector"` necesita
`sectores`; `"empresa"` necesita `activos_tickers`.

## Antes de guardar: validar
```bash
python -c "from napo_actualidad_admin import leer_carga_multiple as l; n,e=l(open('noticias_preparadas.json').read()); print(e); [print(x['errores']) for x in n]"
```
Tiene que imprimir `None` y listas vacías. Si alguna noticia tiene errores, corregila o sacala.

## Dónde se guarda
En la rama **`noticias`** (nunca en `main`, que es el sitio publicado): commit con el mensaje
«Noticias preparadas dd/mm hh:mm» y `git push origin noticias`. Si no hubo nada importante y verificable,
no subas nada.

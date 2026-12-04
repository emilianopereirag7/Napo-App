# Búsqueda automática de noticias para Lepo

Instrucciones para la sesión de Claude que prepara noticias (a mano o programada cada pocas horas).
El resultado NO se publica solo: queda en un archivo que Emiliano trae desde La Cocina › 🗞️ Actualidad ›
📦 Cargar varias › «📥 Traer las noticias preparadas», revisa abriendo cada fuente y publica. Al publicar,
La Cocina crea sola el reporte en audio de cada noticia.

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

## Qué buscar
Las **3 noticias más importantes** de las últimas ~4 horas para quien invierte desde Argentina, en este orden de
prioridad: (1) mercado argentino (Merval, bonos, riesgo país, dólar, BCRA, medidas del Gobierno, empresas
argentinas); (2) Wall Street, la Fed y datos de EE. UU.; (3) empresas de CEDEARs que sigue Lepo; (4) materias
primas (petróleo, soja, oro). Mejor pocas y firmes que muchas.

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

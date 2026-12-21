# Para hacer en la compu (unos 15 minutos)

Esto activa en **lepofinanzas.com.ar** las **calculadoras** (aguinaldo, inflación, plazo fijo), una página «hoy» por cada
dólar, el riesgo país y las tasas de plazo fijo, y una **página propia por cada noticia** (`/noticias/…`), para que Google las encuentre. Todo ya está escrito y probado: solo hay que pegarlo.

## 1. Supabase — ✅ ya lo hiciste el 20/12 (solo falta copiar la URL y la clave del punto 4)
1. Entrá a supabase.com → tu proyecto → **SQL Editor** → **New query**.
2. Pegá todo el contenido de `supabase_migracion_v16_noticias_publicas.sql` y tocá **Run**.
3. Abajo tiene que aparecer una tabla con las últimas 5 noticias publicadas. Si aparece, listo.
   (No cambia ninguna tabla: crea una «vista» que solo muestra lo que ya está publicado en el sitio.)
4. Andá a **Project Settings → API Keys** y copiá la clave **publishable** (empieza con `sb_publishable_`; si tu
   proyecto es viejo, la que dice **anon public**). Es la clave pública: no es secreta, pero no la pegues en el chat.
   Copiá también la **Project URL** (`https://xxxx.supabase.co`).

## 2. Cloudflare (10 minutos) — actualiza el Worker
1. Entrá a dash.cloudflare.com → **Workers & Pages** → **lepo-vista-previa** → **Edit code**.
2. Borrá todo y pegá el contenido completo de `cloudflare_worker.js` (del repositorio, rama main). Tocá **Deploy**.
3. Volvé al Worker → **Settings → Variables and Secrets** → **Add**:
   - `SUPABASE_URL` = la Project URL
   - `SUPABASE_ANON_KEY` = la clave publishable (podés marcarla como «Secret»)
   Guardá y volvé a tocar **Deploy** si lo pide.

## 3. Probá
- lepofinanzas.com.ar/calculadora-aguinaldo · /calculadora-inflacion · /calculadora-plazo-fijo · /calculadoras
- lepofinanzas.com.ar/noticias (la lista; cada titular abre su página)
- lepofinanzas.com.ar/dolar-blue-hoy · /dolar-mep-hoy · /riesgo-pais-hoy · /tasas-plazo-fijo-hoy

## 4. Google Search Console (2 minutos)
**Sitemaps** → agregá `sitemap-noticias.xml` (el `sitemap.xml` ya estaba: ahora incluye calculadoras y noticias).

Si algo falla, el sitio sigue funcionando como hoy: estas páginas simplemente no aparecen.

# Vista previa de Lepo al compartir el link (Cloudflare)

**Problema:** Streamlit no deja poner las etiquetas que usan WhatsApp, LinkedIn y X para la vista previa. Al compartir
`lepofinanzas.com.ar`, la tarjeta dice «Streamlit» o sale vacía.

**Solución:** un Worker de Cloudflare (gratis: 100.000 visitas por día). A los robots de las redes les responde con el
título, la descripción y la imagen de Lepo (`lepo_og.png`, 1200×630). A las personas las manda al sitio igual que la
redirección de ahora, con el mismo link (`?s=`, `?a=`, `?n=`, `utm_source`…).

## Pasos (10 minutos, en dash.cloudflare.com)

1. **Crear el Worker:** menú de la izquierda › **Workers & Pages** (o **Compute**) › **Create** › **Create Worker**.
   Nombre: `lepo-vista-previa` › **Deploy**.
2. **Pegar el código:** en el Worker, **Edit code**. Borrá lo que hay, pegá todo el contenido de `cloudflare_worker.js`
   (está en el repo) y tocá **Deploy**.
3. **Conectarlo al dominio:** en el Worker › **Settings** › **Domains & Routes** › **Add** › **Route**.
   Zona: `lepofinanzas.com.ar` · Ruta: `lepofinanzas.com.ar/*`. Si también usás `www`, agregá otra: `www.lepofinanzas.com.ar/*`.
4. **Apagar la redirección vieja:** entrá al dominio `lepofinanzas.com.ar` › **Rules** › **Redirect Rules** (o **Page Rules**)
   y **desactivá** (no hace falta borrarla) la regla que manda a `lepofinanzas.streamlit.app`. Esa regla corre antes que
   el Worker: si queda prendida, el Worker no se usa.
5. **Probar:**
   - Entrá a `lepofinanzas.com.ar` desde el navegador: tiene que abrir Lepo como siempre.
   - Pegá `https://lepofinanzas.com.ar/?v=1` en https://www.opengraph.xyz : tiene que salir la imagen de Lepo.
   - Mandátelo por WhatsApp (WhatsApp guarda las vistas previas viejas: probá con `?v=2`, `?v=3`…).

**Para volver atrás:** prendé de nuevo la regla de redirección y borrá la ruta del Worker.

**Si cambia la imagen:** se regenera con `napo_imagen.imagen_vista_previa()` y se guarda como `lepo_og.png` en `main`.

## Lepo como app (lepofinanzas.com.ar/app)
El mismo Worker sirve `/app` (la app con el ícono de Lepo), `/manifest.webmanifest` y los íconos. Si actualizás el
código del Worker, pegá el contenido completo de `cloudflare_worker.js` y tocá Deploy. No hace falta otra ruta: la de
`lepofinanzas.com.ar/*` ya cubre `/app`.

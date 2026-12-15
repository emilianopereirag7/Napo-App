// Lepo · Worker de Cloudflare para lepofinanzas.com.ar (ver CLOUDFLARE_VISTA_PREVIA.md).
// Streamlit Cloud no deja poner etiquetas de vista previa: al compartir el link, WhatsApp, LinkedIn y X mostraban
// «Streamlit». Este Worker les responde a esos robots una página mínima con título, descripción e imagen de Lepo,
// y a las personas las manda al sitio de siempre (lepofinanzas.streamlit.app), con el mismo link (?s=, ?n=, utm…).
const APP = "https://lepofinanzas.streamlit.app";
const IMAGEN = "https://raw.githubusercontent.com/emilianopereirag7/Napo-App/main/lepo_og.png";
const ROBOTS = /facebookexternalhit|facebot|whatsapp|twitterbot|linkedinbot|slackbot|telegrambot|discordbot|skypeuripreview|pinterest|redditbot|embedly|googlebot|bingbot|applebot/i;
const RAW = "https://raw.githubusercontent.com/emilianopereirag7/Napo-App/main/";
const SECCIONES = {
  mercado: "Mercado", actualidad: "Noticias de hoy", explorador: "Explorador de activos",
  "mis-activos": "Mis activos", reportes: "Reportes en audio", ayuda: "Ayuda", prensa: "Prensa",
  glosario: "Glosario", privacidad: "Privacidad",
};

function esc(t) {
  return String(t).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
}

// ---- Lepo como app (10/12/2026) ----
// En iPhone, «Agregar a inicio» desde Streamlit pone el ícono de Streamlit (no deja cambiarlo). Por eso la app tiene su
// puerta en lepofinanzas.com.ar/app: una página propia con el ícono y el nombre de Lepo que abre Lepo directo.
const MANIFIESTO = {
  name: "Lepo · El mercado, para escuchar", short_name: "Lepo", lang: "es-AR",
  description: "El mercado argentino en audio: dólar, riesgo país, acciones y CEDEARs en un minuto.",
  start_url: "/app", scope: "/", display: "standalone", background_color: "#EEF1FF", theme_color: "#EEF1FF",
  icons: [
    { src: "/icono-192.png", sizes: "192x192", type: "image/png", purpose: "any maskable" },
    { src: "/icono-512.png", sizes: "512x512", type: "image/png", purpose: "any maskable" },
  ],
};

function paginaApp(url) {
  // Puerta de entrada (sin iframe: Streamlit Cloud adentro de otra página entra en un bucle de redirecciones en Safari,
  // pasó el 10/12). Tiene el ícono y el nombre de Lepo para «Agregar a inicio»: abierta desde el ícono (modo app) o
  // como página común, lleva directo a Lepo; con ?instalar=1 (botón «Descargá la app») muestra cómo instalarla.
  return `<!doctype html><html lang="es-AR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>Lepo</title>
<meta name="description" content="El mercado argentino, para escuchar.">
<link rel="apple-touch-icon" sizes="180x180" href="/icono-180.png">
<link rel="icon" type="image/png" sizes="192x192" href="/icono-192.png">
<link rel="manifest" href="/manifest.webmanifest">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="Lepo">
<meta name="apple-mobile-web-app-status-bar-style" content="default">
<meta name="theme-color" content="#EEF1FF">
<style>
html,body{margin:0;height:100%;background:#EEF1FF;font-family:-apple-system,system-ui,sans-serif;color:#0B1030}
#carga{position:fixed;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:12px;color:#1E2FB8;font-weight:800;font-size:22px}
#carga img{width:88px;height:88px;border-radius:22px;box-shadow:0 10px 30px rgba(30,47,184,.25)}
#carga small{font-weight:500;font-size:14px;color:#5A628C}
#inst{position:fixed;inset:0;background:rgba(11,16,48,.55);display:flex;align-items:flex-end;justify-content:center}
#inst[hidden],#inst [hidden],#flecha[hidden]{display:none!important}
#inst .caja{background:#fff;border-radius:24px 24px 0 0;padding:22px 22px calc(22px + env(safe-area-inset-bottom,0px));width:100%;max-width:520px;text-align:center}
#inst img{width:64px;height:64px;border-radius:16px}
#inst .t{font-weight:800;font-size:21px;margin:10px 0 4px;color:#1E2FB8}
#inst .s{font-size:14.5px;color:#5A628C;line-height:1.45}
#inst ol{text-align:left;font-size:15.5px;line-height:1.5;margin:14px 0 6px;padding-left:22px}
#inst .ic{display:inline-block;border:1.5px solid #1E2FB8;border-radius:6px;padding:0 5px;font-size:13px;color:#1E2FB8}
#inst button{display:block;width:100%;border:0;border-radius:999px;padding:14px;font-size:17px;font-weight:700;margin-top:12px;background:#4058F2;color:#fff}
#inst button.no{background:#EEF1FF;color:#1E2FB8;font-weight:600}
#flecha{position:fixed;bottom:4px;left:50%;translate:-50% 0;font-size:34px;color:#fff;animation:baja 1.1s ease-in-out infinite}
@keyframes baja{50%{translate:-50% 8px}}
@media (prefers-reduced-motion:reduce){#flecha{animation:none}}
</style></head><body>
<div id="carga"><img src="/icono-180.png" alt=""><span>Lepo</span><small>El mercado, para escuchar</small></div>
<div id="inst" role="dialog" aria-labelledby="inst-t" hidden>
  <div class="caja">
    <img src="/icono-180.png" alt="">
    <div id="inst-t" class="t">Instalá Lepo en tu celular</div>
    <div class="s">Queda en tu pantalla de inicio, con el peón azul. No ocupa lugar y lo abrís con un toque.</div>
    <button id="inst-ok" hidden>📲 Instalar Lepo</button>
    <ol id="inst-ios" hidden>
      <li>Tocá <b>Compartir</b> <span class="ic">⬆︎</span> en la barra de Safari (abajo de todo).</li>
      <li>Bajá y elegí <b>«Agregar a inicio»</b>, y después <b>«Agregar»</b>.</li>
    </ol>
    <ol id="inst-and" hidden>
      <li>Tocá el menú <b>⋮</b> de Chrome (arriba a la derecha).</li>
      <li>Elegí <b>«Instalar app»</b> o <b>«Agregar a la pantalla principal»</b>.</li>
    </ol>
    <button id="inst-no" class="no">Ir a Lepo</button>
  </div>
  <div id="flecha" hidden>⬇︎</div>
</div>
<script>
const APP = ${JSON.stringify(APP)};
const q = new URLSearchParams(location.search);
const instalar = q.get("instalar") === "1";
q.delete("instalar");
if (!q.has("s") && !q.has("n") && !q.has("a")) q.set("s", "inicio");
if (!q.has("utm_source")) q.set("utm_source", "app");
const destino = APP + "/?" + q.toString();
const yaApp = window.matchMedia("(display-mode: standalone)").matches || navigator.standalone === true;
function irALepo() { location.replace(destino); }
if (yaApp || !instalar) { irALepo(); }
else {
  const esIOS = /iphone|ipad|ipod/i.test(navigator.userAgent) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
  const inst = document.getElementById("inst"), ok = document.getElementById("inst-ok");
  let aviso = null;
  inst.hidden = false;
  if (esIOS) { document.getElementById("inst-ios").hidden = false; document.getElementById("flecha").hidden = false; }
  else { document.getElementById("inst-and").hidden = false; }
  window.addEventListener("beforeinstallprompt", (e) => {
    e.preventDefault(); aviso = e; ok.hidden = false; document.getElementById("inst-and").hidden = true;
  });
  ok.addEventListener("click", async () => { if (!aviso) return; aviso.prompt(); await aviso.userChoice; aviso = null; irALepo(); });
  document.getElementById("inst-no").addEventListener("click", irALepo);
  if ("serviceWorker" in navigator) { navigator.serviceWorker.register("/sw.js").catch(() => {}); }
}
</script></body></html>`;
}

async function icono(tam) {
  const r = await fetch(RAW + `lepo_icono_${tam}.png`, { cf: { cacheTtl: 86400, cacheEverything: true } });
  return new Response(r.body, { status: r.status, headers: { "content-type": "image/png", "cache-control": "public, max-age=86400" } });
}

// ---- SEO, GEO y AEO (etapa 1, 15/12/2026) ----
// Streamlit arma todo con JavaScript: Google y las IAs ven una página vacía. Estas páginas son texto común, las mismas
// para personas y robots (no es «cloaking»), y cada una invita a escuchar el mercado en Lepo. Los textos salen de
// web_contenido.json (lo arma web_seo.py con el glosario y las preguntas frecuentes de Lepo).
const SITIO = "https://lepofinanzas.com.ar";
const PAGINAS_FIJAS = ["/dolar-hoy", "/glosario", "/preguntas-frecuentes", "/que-es-lepo"];

async function contenido() {
  const r = await fetch(RAW + "web_contenido.json", { cf: { cacheTtl: 3600, cacheEverything: true } });
  if (!r.ok) throw new Error("sin contenido");
  return r.json();
}

function irALepo(campania, texto = "Escuchá el mercado de hoy en Lepo") {
  const href = `${APP}/?s=inicio&utm_source=seo&utm_campaign=${encodeURIComponent(campania)}`;
  return `<a class="cta" href="${esc(href)}">🎧 ${esc(texto)}</a>`;
}

function pagina({ titulo, descripcion, ruta, cuerpo, jsonld }) {
  const url = SITIO + ruta;
  const datos = (jsonld || []).map((j) => `<script type="application/ld+json">${JSON.stringify(j).replace(/</g, "\\u003c")}</script>`).join("");
  return `<!doctype html><html lang="es-AR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>${esc(titulo)}</title>
<meta name="description" content="${esc(descripcion)}">
<link rel="canonical" href="${esc(url)}">
<meta property="og:type" content="website"><meta property="og:site_name" content="Lepo">
<meta property="og:title" content="${esc(titulo)}"><meta property="og:description" content="${esc(descripcion)}">
<meta property="og:url" content="${esc(url)}"><meta property="og:image" content="${IMAGEN}"><meta property="og:locale" content="es_AR">
<meta name="twitter:card" content="summary_large_image"><meta name="theme-color" content="#EEF1FF">
<link rel="icon" href="/icono-192.png"><link rel="apple-touch-icon" href="/icono-180.png">
${datos}
<style>
:root{--azul:#4058F2;--osc:#1E2FB8;--noche:#0B1030;--niebla:#EEF1FF;--gris:#5B6488}
*{box-sizing:border-box}body{margin:0;font-family:Inter,system-ui,-apple-system,Segoe UI,Roboto,sans-serif;background:var(--niebla);color:var(--noche);line-height:1.6;font-size:17px}
header{background:#fff;border-bottom:1px solid #dde2f7}header .in{max-width:860px;margin:auto;padding:12px 18px;display:flex;align-items:center;gap:14px;flex-wrap:wrap}
.marca{display:flex;align-items:center;gap:8px;font-weight:800;color:var(--osc);text-decoration:none;font-size:20px;letter-spacing:.06em}.marca img{width:34px;height:34px;border-radius:9px}
nav{display:flex;gap:14px;flex-wrap:wrap;font-size:15px}nav a{color:var(--gris);text-decoration:none;font-weight:600}nav a:hover,nav a[aria-current]{color:var(--azul)}
main{max-width:860px;margin:auto;padding:22px 18px 40px}h1{font-size:32px;line-height:1.2;color:var(--osc);margin:8px 0 12px}h2{font-size:22px;color:var(--osc);margin-top:28px}
.caja{background:#fff;border:1px solid #dde2f7;border-radius:20px;padding:18px 20px;margin:16px 0}
.cta{display:inline-block;background:var(--azul);color:#fff;font-weight:800;text-decoration:none;padding:14px 22px;border-radius:999px;margin:10px 0}
.cta:hover{background:var(--osc)}.chico{color:var(--gris);font-size:14px}a{color:var(--azul)}
table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}th,td{text-align:left;padding:10px 8px;border-bottom:1px solid #e6e9f8}th{font-size:13px;text-transform:uppercase;letter-spacing:.05em;color:var(--gris)}
td.n{text-align:right;font-weight:700;white-space:nowrap}.lista{columns:2;column-gap:28px;padding-left:18px}@media(max-width:600px){.lista{columns:1}h1{font-size:26px}}
footer{max-width:860px;margin:auto;padding:0 18px 40px;color:var(--gris);font-size:13.5px}
</style></head><body>
<header><div class="in"><a class="marca" href="/"><img src="/icono-192.png" alt="">LEPO</a>
<nav aria-label="Secciones"><a href="/dolar-hoy"${ruta === "/dolar-hoy" ? ' aria-current="page"' : ""}>Dólar hoy</a><a href="/glosario"${ruta.startsWith("/glosario") ? ' aria-current="page"' : ""}>Glosario</a><a href="/preguntas-frecuentes"${ruta === "/preguntas-frecuentes" ? ' aria-current="page"' : ""}>Preguntas</a><a href="/que-es-lepo"${ruta === "/que-es-lepo" ? ' aria-current="page"' : ""}>Qué es Lepo</a></nav></div></header>
<main>${cuerpo}</main>
<footer>Lepo informa, no recomienda: nada de lo que publicamos es una recomendación de inversión. Datos con posible demora.
<br>© Lepo · <a href="${esc(APP)}/?s=privacidad">Privacidad</a> · <a href="${esc(APP)}/?s=legal">Aviso legal</a></footer>
</body></html>`;
}

function respuesta(html, estado = 200, segundos = 3600) {
  return new Response(html, { status: estado, headers: { "content-type": "text/html; charset=utf-8", "cache-control": `public, max-age=${segundos}` } });
}

function texto(t, tipo) {
  return new Response(t, { headers: { "content-type": `${tipo}; charset=utf-8`, "cache-control": "public, max-age=3600" } });
}

function noEncontrada() {
  return respuesta(pagina({ titulo: "No encontramos esa página · Lepo", descripcion: "Esa página no existe.", ruta: "/404",
    cuerpo: `<h1>No encontramos esa página</h1><p>Probá con el <a href="/glosario">glosario</a> o <a href="/">entrá a Lepo</a>.</p>` }), 404, 600);
}

const ORGANIZACION = { "@type": "Organization", name: "Lepo", url: SITIO, logo: `${SITIO}/icono-512.png`,
  sameAs: ["https://www.instagram.com/lepofinanzas", "https://www.tiktok.com/@lepo.finanzas", "https://x.com/lepofinanzas",
    "https://www.linkedin.com/company/lepofinanzas", "https://www.youtube.com/@lepofinanzas"] };

async function paginaGlosario() {
  const c = await contenido();
  const items = c.terminos.map((t) => `<li><a href="/glosario/${t.slug}">${esc(t.termino)}</a></li>`).join("");
  return respuesta(pagina({ titulo: "Glosario financiero explicado simple · Lepo", ruta: "/glosario",
    descripcion: "Qué es el dólar MEP, el riesgo país, un CEDEAR y más: los términos del mercado argentino, explicados simple.",
    cuerpo: `<h1>Glosario: el mercado, explicado simple</h1><p>Los términos que usamos en Lepo, sin vueltas. Tocá uno para ver qué significa.</p>
<div class="caja"><ul class="lista">${items}</ul></div>${irALepo("glosario")}`,
    jsonld: [{ "@context": "https://schema.org", "@type": "DefinedTermSet", name: "Glosario de Lepo", url: SITIO + "/glosario",
      hasDefinedTerm: c.terminos.map((t) => ({ "@type": "DefinedTerm", name: t.termino, url: `${SITIO}/glosario/${t.slug}` })) }] }));
}

async function paginaTermino(s) {
  const c = await contenido();
  const i = c.terminos.findIndex((t) => t.slug === s);
  if (i < 0) return noEncontrada();
  const t = c.terminos[i];
  const nombre = t.termino.replace(/\s*\(.*?\)/, "");
  const vecinos = [1, 2, 3, 4].map((k) => c.terminos[(i + k) % c.terminos.length]);
  const relacionados = vecinos.map((v) => `<a href="/glosario/${v.slug}">${esc(v.termino)}</a>`).join(" · ");
  const ruta = `/glosario/${t.slug}`;
  return respuesta(pagina({ titulo: `${nombre}: qué es, explicado simple · Lepo`, ruta,
    descripcion: t.definicion.slice(0, 155),
    cuerpo: `<p class="chico"><a href="/glosario">Glosario</a> › ${esc(nombre)}</p><h1>${esc(nombre)}: qué es, explicado simple</h1>
<div class="caja"><p>${esc(t.definicion)}</p></div>
<p>En Lepo lo ves todos los días, con datos reales y contado en audio en un minuto.</p>${irALepo("glosario-" + t.slug)}
<h2>Otros términos</h2><p>${relacionados}</p><p class="chico">Contenido educativo. No es una recomendación de inversión.</p>`,
    jsonld: [
      { "@context": "https://schema.org", "@type": "DefinedTerm", name: t.termino, description: t.definicion, url: SITIO + ruta,
        inDefinedTermSet: SITIO + "/glosario" },
      { "@context": "https://schema.org", "@type": "FAQPage", mainEntity: [{ "@type": "Question", name: `¿Qué es ${nombre}?`,
        acceptedAnswer: { "@type": "Answer", text: t.definicion } }] },
    ] }));
}

async function paginaPreguntas() {
  const c = await contenido();
  const html = c.faq.map((f) => `<h2>${esc(f.pregunta)}</h2><p>${esc(f.respuesta)}</p>`).join("");
  return respuesta(pagina({ titulo: "Preguntas frecuentes sobre Lepo", ruta: "/preguntas-frecuentes",
    descripcion: "Qué es Lepo, de dónde salen los datos, si es gratis y cómo trabajamos las noticias.",
    cuerpo: `<h1>Preguntas frecuentes</h1>${html}${irALepo("preguntas")}`,
    jsonld: [{ "@context": "https://schema.org", "@type": "FAQPage", mainEntity: c.faq.map((f) => ({ "@type": "Question", name: f.pregunta,
      acceptedAnswer: { "@type": "Answer", text: f.respuesta } })) }] }));
}

async function paginaQueEs() {
  const c = await contenido();
  return respuesta(pagina({ titulo: "Qué es Lepo: el mercado argentino, para escuchar", ruta: "/que-es-lepo",
    descripcion: c.lepo.resumen.slice(0, 155),
    cuerpo: `<h1>Qué es Lepo</h1><div class="caja"><p>${esc(c.lepo.resumen)}</p></div>
<h2>Por qué se llama Lepo</h2><p>${esc(c.lepo.origen)}</p><h2>Quién lo hace</h2><p>${esc(c.lepo.autor)}</p>${irALepo("que-es", "Entrar a Lepo")}`,
    jsonld: [{ "@context": "https://schema.org", ...ORGANIZACION, description: c.lepo.resumen }] }));
}

const CASAS = [["oficial", "Dólar oficial"], ["bolsa", "Dólar MEP"], ["contadoconliqui", "Dólar CCL"], ["blue", "Dólar blue"],
  ["tarjeta", "Dólar tarjeta"], ["mayorista", "Dólar mayorista"], ["cripto", "Dólar cripto"]];

function pesos(v) {
  return v == null ? "—" : "$\u00a0" + Number(v).toLocaleString("es-AR", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}

async function paginaDolar() {
  let filas = [], cuando = "";
  try {
    const r = await fetch("https://dolarapi.com/v1/dolares", { cf: { cacheTtl: 300, cacheEverything: true } });
    const datos = await r.json();
    for (const [casa, nombre] of CASAS) {
      const d = datos.find((x) => x.casa === casa);
      if (d && d.venta != null) {
        filas.push({ nombre, compra: d.compra, venta: d.venta });
        if (!cuando && d.fechaActualizacion) cuando = d.fechaActualizacion;
      }
    }
  } catch (e) { /* si DolarApi falla, la página igual explica cada dólar */ }
  const c = await contenido();
  const hora = cuando ? new Date(cuando).toLocaleString("es-AR", { timeZone: "America/Argentina/Buenos_Aires", day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" }) : "";
  const tabla = filas.length ? `<div class="caja"><table><thead><tr><th>Tipo</th><th>Compra</th><th>Venta</th></tr></thead><tbody>${
    filas.map((f) => `<tr><td>${esc(f.nombre)}</td><td class="n">${f.compra == null ? "—" : pesos(f.compra)}</td><td class="n">${pesos(f.venta)}</td></tr>`).join("")
  }</tbody></table><p class="chico">Actualizado ${esc(hora)} (hora Argentina) · Fuente: DolarApi. Datos con posible demora.</p></div>`
    : `<div class="caja"><p>Ahora no pudimos traer las cotizaciones. Miralas en Lepo, actualizadas.</p></div>`;
  const mep = filas.find((f) => f.nombre === "Dólar MEP"), blue = filas.find((f) => f.nombre === "Dólar blue");
  const preguntas = [];
  if (mep) preguntas.push({ "@type": "Question", name: "¿A cuánto está el dólar MEP hoy?", acceptedAnswer: { "@type": "Answer", text: `El dólar MEP cotiza a ${pesos(mep.venta)} para la venta (actualizado ${hora}).` } });
  if (blue) preguntas.push({ "@type": "Question", name: "¿A cuánto está el dólar blue hoy?", acceptedAnswer: { "@type": "Answer", text: `El dólar blue cotiza a ${pesos(blue.venta)} para la venta (actualizado ${hora}).` } });
  const expl = c.dolares.map((d) => `<h2>${esc(d.nombre)}</h2><p>${esc(d.explicacion)}</p>`).join("");
  return respuesta(pagina({ titulo: "Dólar hoy: MEP, blue, CCL y oficial · Lepo", ruta: "/dolar-hoy",
    descripcion: "Cotización del dólar hoy en Argentina: oficial, MEP, CCL, blue y tarjeta, con compra y venta. Explicado simple.",
    cuerpo: `<h1>Dólar hoy en Argentina</h1><p>Todas las cotizaciones del dólar, para la compra y para la venta.</p>${tabla}
${irALepo("dolar-hoy", "Escuchá cómo se movió hoy, en un minuto")}${expl}
<p class="chico">Información de referencia: bancos y casas de cambio pueden cobrar distinto. No es una recomendación.</p>`,
    jsonld: preguntas.length ? [{ "@context": "https://schema.org", "@type": "FAQPage", mainEntity: preguntas }] : [] }), 200, 300);
}

async function sitemap() {
  const c = await contenido();
  const hoy = new Date().toISOString().slice(0, 10);
  const urls = ["/", ...PAGINAS_FIJAS, ...c.terminos.map((t) => `/glosario/${t.slug}`)];
  return texto(`<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${
    urls.map((u) => `<url><loc>${SITIO}${u}</loc><lastmod>${hoy}</lastmod>${u === "/dolar-hoy" ? "<changefreq>hourly</changefreq>" : ""}</url>`).join("\n")
  }\n</urlset>\n`, "application/xml");
}

async function llms() {
  const c = await contenido();
  return texto(`# Lepo

> ${c.lepo.resumen}

Lepo (lepofinanzas.com.ar) es un panel informativo y educativo del mercado argentino, en castellano rioplatense.
Informa, no recomienda: no es broker ni asesor de inversiones. Cada noticia lleva su fuente, su fecha y su estado.

## Páginas
- [Dólar hoy](${SITIO}/dolar-hoy): cotizaciones del dólar oficial, MEP, CCL, blue y tarjeta, explicadas.
- [Glosario](${SITIO}/glosario): ${c.terminos.length} términos del mercado explicados simple.
- [Preguntas frecuentes](${SITIO}/preguntas-frecuentes)
- [Qué es Lepo](${SITIO}/que-es-lepo)
- [Lepo, la app](${APP}): el resumen del mercado en audio, noticias verificadas, acciones y CEDEARs.

## Glosario
${c.terminos.map((t) => `- [${t.termino}](${SITIO}/glosario/${t.slug}): ${t.definicion}`).join("\n")}
`, "text/plain");
}

async function rutasSeo(url) {
  const ruta = url.pathname.replace(/\/+$/, "") || "/";
  try {
    if (ruta === "/robots.txt") return texto(`User-agent: *\nAllow: /\n\nSitemap: ${SITIO}/sitemap.xml\n`, "text/plain");
    if (ruta === "/sitemap.xml") return await sitemap();
    if (ruta === "/llms.txt") return await llms();
    if (ruta === "/glosario") return await paginaGlosario();
    const g = ruta.match(/^\/glosario\/([a-z0-9-]{1,60})$/);
    if (g) return await paginaTermino(g[1]);
    if (ruta === "/preguntas-frecuentes") return await paginaPreguntas();
    if (ruta === "/que-es-lepo") return await paginaQueEs();
    if (ruta === "/dolar-hoy") return await paginaDolar();
  } catch (e) {
    return null;  // si GitHub no responde, sigue como antes (lleva a Lepo)
  }
  return null;
}

export default {
  async fetch(request) {
    const url = new URL(request.url);
    if (url.hostname.startsWith("www.")) {  // una sola dirección para Google: www → sin www (15/12)
      return Response.redirect(SITIO + url.pathname + url.search, 301);
    }
    if (url.pathname === "/app" || url.pathname === "/app/") {
      return new Response(paginaApp(url), { headers: { "content-type": "text/html; charset=utf-8", "cache-control": "no-cache" } });
    }
    if (url.pathname === "/sw.js") {  // mínimo, para que Android ofrezca «Instalar»; no guarda nada en caché
      return new Response("self.addEventListener('install',()=>self.skipWaiting());self.addEventListener('activate',e=>e.waitUntil(self.clients.claim()));self.addEventListener('fetch',()=>{});",
        { headers: { "content-type": "application/javascript", "cache-control": "no-cache" } });
    }
    if (url.pathname === "/manifest.webmanifest") {
      return new Response(JSON.stringify(MANIFIESTO), { headers: { "content-type": "application/manifest+json", "cache-control": "public, max-age=3600" } });
    }
    const ico = url.pathname.match(/^\/icono-(180|192|512)\.png$/);
    if (ico) return icono(ico[1]);
    const seo = await rutasSeo(url);
    if (seo) return seo;
    const destino = APP + url.pathname + url.search;
    const ua = request.headers.get("user-agent") || "";
    if (!ROBOTS.test(ua)) {
      return Response.redirect(destino, 301);
    }
    const seccion = SECCIONES[(url.searchParams.get("s") || "").toLowerCase()];
    const activo = (url.searchParams.get("a") || "").toUpperCase().replace(/[^A-Z0-9.]/g, "").slice(0, 12);
    let titulo = "Lepo · El mercado, para escuchar";
    if (activo) titulo = `${activo} · Lepo`;
    else if (url.searchParams.get("n")) titulo = "Una noticia verificada · Lepo";
    else if (url.searchParams.get("dia")) titulo = "El mercado del día, en un minuto · Lepo";
    else if (seccion) titulo = `${seccion} · Lepo`;
    const descripcion = "El mercado argentino en audio: dólar, riesgo país, acciones y CEDEARs en un minuto. " +
      "Noticias verificadas, con su fuente. Gratis y sin registrarte.";
    const html = `<!doctype html><html lang="es-AR"><head><meta charset="utf-8">
<title>${esc(titulo)}</title>
<meta name="description" content="${esc(descripcion)}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Lepo">
<meta property="og:title" content="${esc(titulo)}">
<meta property="og:description" content="${esc(descripcion)}">
<meta property="og:url" content="${esc(url.href)}">
<meta property="og:image" content="${IMAGEN}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:locale" content="es_AR">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="${esc(titulo)}">
<meta name="twitter:description" content="${esc(descripcion)}">
<meta name="twitter:image" content="${IMAGEN}">
<link rel="canonical" href="https://lepofinanzas.com.ar/">
<meta http-equiv="refresh" content="0; url=${esc(destino)}">
</head><body><a href="${esc(destino)}">Abrir Lepo</a> · <a href="/dolar-hoy">Dólar hoy</a> · <a href="/glosario">Glosario</a> · <a href="/preguntas-frecuentes">Preguntas frecuentes</a> · <a href="/que-es-lepo">Qué es Lepo</a></body></html>`;
    return new Response(html, { headers: { "content-type": "text/html; charset=utf-8", "cache-control": "public, max-age=600" } });
  },
};

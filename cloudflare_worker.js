// Lepo · Worker de Cloudflare para lepofinanzas.com.ar (ver CLOUDFLARE_VISTA_PREVIA.md).
// Streamlit Cloud no deja poner etiquetas de vista previa: al compartir el link, WhatsApp, LinkedIn y X mostraban
// «Streamlit». Este Worker les responde a esos robots una página mínima con título, descripción e imagen de Lepo,
// y a las personas las manda al sitio de siempre (lepofinanzas.streamlit.app), con el mismo link (?s=, ?n=, utm…).
const APP = "https://lepofinanzas.streamlit.app";
const IMAGEN = "https://raw.githubusercontent.com/emilianopereirag7/Napo-App/main/lepo_og.png";
const ROBOTS = /facebookexternalhit|facebot|whatsapp|twitterbot|linkedinbot|slackbot|telegrambot|discordbot|skypeuripreview|pinterest|redditbot|embedly|googlebot|google-|googleother|bingbot|applebot/i;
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
const PAGINAS_FIJAS = ["/dolar-hoy", "/dolar-blue-hoy", "/dolar-mep-hoy", "/dolar-oficial-hoy", "/dolar-ccl-hoy",
  "/dolar-tarjeta-hoy", "/dolar-cripto-hoy", "/riesgo-pais-hoy", "/tasas-plazo-fijo-hoy", "/calculadoras", "/calculadora-aguinaldo", "/calculadora-inflacion", "/calculadora-plazo-fijo",
  "/glosario", "/preguntas-frecuentes", "/que-es-lepo"];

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
.sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}td.n{text-align:right;font-weight:700;white-space:nowrap}.lista{columns:2;column-gap:28px;padding-left:18px}@media(max-width:600px){.lista{columns:1}h1{font-size:26px}td.n{white-space:normal}th,td{padding:9px 5px}}
footer{max-width:860px;margin:auto;padding:0 18px 40px;color:var(--gris);font-size:13.5px}
form.calc{display:grid;gap:14px}form.calc label{font-weight:700;font-size:15px;display:grid;gap:6px}
form.calc input,form.calc select{font:inherit;padding:12px 14px;border:1px solid #c9d0f2;border-radius:14px;background:#fff;color:var(--noche)}
form.calc input:focus,form.calc select:focus{outline:3px solid var(--osc);outline-offset:1px}
.res{background:var(--niebla);border-radius:16px;padding:14px 16px;margin-top:6px}.res b{font-size:26px;color:var(--osc)}
.grilla{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:14px}.grilla a.caja{text-decoration:none;color:inherit;display:block;margin:0}
.grilla a.caja b{color:var(--osc);font-size:18px}
</style></head><body>
<header><div class="in"><a class="marca" href="/"><img src="/icono-192.png" alt="">LEPO</a>
<nav aria-label="Secciones"><a href="/dolar-hoy"${ruta === "/dolar-hoy" ? ' aria-current="page"' : ""}>Dólar hoy</a><a href="/calculadoras"${ruta.startsWith("/calculadora") ? ' aria-current="page"' : ""}>Calculadoras</a><a href="/glosario"${ruta.startsWith("/glosario") ? ' aria-current="page"' : ""}>Glosario</a><a href="/preguntas-frecuentes"${ruta === "/preguntas-frecuentes" ? ' aria-current="page"' : ""}>Preguntas</a><a href="/que-es-lepo"${ruta === "/que-es-lepo" ? ' aria-current="page"' : ""}>Qué es Lepo</a></nav></div></header>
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

// 26/12: DolarApi dio el MEP a $ 1.597 / $ 1.928,80 un sábado (20% entre compra y venta, imposible en MEP o CCL).
// Si pasa, se usa el último cierre sano de ArgentinaDatos; si tampoco hay, ese dólar no se muestra (nunca un dato falso).
function cotizacionRota(d) {
  return d && d.compra > 0 && d.venta > 0 && Math.abs(d.venta / d.compra - 1) > 0.08;
}

async function dolaresSanos() {
  const r = await fetch("https://dolarapi.com/v1/dolares", { cf: { cacheTtl: 300, cacheEverything: true } });
  const datos = await r.json();
  for (const casa of ["bolsa", "contadoconliqui"]) {
    const i = datos.findIndex((x) => x.casa === casa);
    if (i < 0 || !cotizacionRota(datos[i])) continue;
    try {
      const h = await (await fetch(`https://api.argentinadatos.com/v1/cotizaciones/dolares/${casa}`, { cf: { cacheTtl: 3600, cacheEverything: true } })).json();
      const sano = h.filter((x) => !cotizacionRota(x)).pop();
      if (sano) datos[i] = { ...datos[i], compra: sano.compra, venta: sano.venta, fechaActualizacion: sano.fecha + "T21:00:00Z" };
      else datos.splice(i, 1);
    } catch (e) { datos.splice(i, 1); }
  }
  return datos;
}

async function paginaDolar() {
  let filas = [], cuando = "";
  try {
    const datos = await dolaresSanos();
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
${irALepo("dolar-hoy", "Escuchá cómo se movió hoy, en un minuto")}<h2>Cada dólar, con su conversor</h2>${enlacesDolares("")}${expl}
<p class="chico">Información de referencia: bancos y casas de cambio pueden cobrar distinto. No es una recomendación.</p>`,
    jsonld: preguntas.length ? [{ "@context": "https://schema.org", "@type": "FAQPage", mainEntity: preguntas }] : [] }), 200, 300);
}


// ---- Calculadoras (20/12/2026, pedido de Emiliano: link propio para que Google las encuentre) ----
// Cuentas de referencia hechas en el navegador: no guardan nada. Las mismas fórmulas que en la app.
const INFLACION_URL = "https://api.argentinadatos.com/v1/finanzas/indices/inflacion";
const MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"];
const FMT_JS = `const $=(id)=>document.getElementById(id);const num=(v)=>Number(String(v).replace(/\\./g,"").replace(",","."))||0;
const pesos=(v)=>"$\u00a0"+v.toLocaleString("es-AR",{minimumFractionDigits:2,maximumFractionDigits:2});
const pct=(v)=>v.toLocaleString("es-AR",{minimumFractionDigits:1,maximumFractionDigits:1})+"%";`;

function json(datos) { return JSON.stringify(datos).replace(/</g, "\\u003c"); }

function faq(preguntas) {
  return { "@context": "https://schema.org", "@type": "FAQPage",
    mainEntity: preguntas.map(([p, r]) => ({ "@type": "Question", name: p, acceptedAnswer: { "@type": "Answer", text: r } })) };
}

function app(nombre, ruta, descripcion) {
  return { "@context": "https://schema.org", "@type": "WebApplication", name: nombre, url: SITIO + ruta, description: descripcion,
    applicationCategory: "FinanceApplication", operatingSystem: "Web", inLanguage: "es-AR",
    offers: { "@type": "Offer", price: "0", priceCurrency: "ARS" }, publisher: ORGANIZACION };
}

function preguntasHtml(preguntas) {
  return `<h2>Preguntas frecuentes</h2>` + preguntas.map(([p, r]) => `<h3>${esc(p)}</h3><p>${esc(r)}</p>`).join("");
}

const CALCULADORAS = [
  ["/calculadora-aguinaldo", "💰 Calculadora de aguinaldo", "Cuánto cobrás de medio aguinaldo (SAC), en bruto y en mano."],
  ["/calculadora-inflacion", "📈 Calculadora de inflación", "Cuánto valen hoy tus pesos de antes, con la inflación oficial del INDEC."],
  ["/calculadora-plazo-fijo", "🏦 Calculadora de plazo fijo", "Cuánto ganás en un plazo fijo según la TNA y los días."],
];

function otrasCalculadoras(actual) {
  return `<h2>Otras calculadoras</h2><div class="grilla">${CALCULADORAS.filter(([r]) => r !== actual)
    .map(([r, t, d]) => `<a class="caja" href="${r}"><b>${esc(t)}</b><br><span class="chico">${esc(d)}</span></a>`).join("")}</div>`;
}

function paginaCalculadoras() {
  return respuesta(pagina({ titulo: "Calculadoras financieras: aguinaldo, inflación y plazo fijo · Lepo", ruta: "/calculadoras",
    descripcion: "Calculadoras gratis para Argentina: aguinaldo (SAC), inflación del INDEC y plazo fijo. Explicadas simple, sin registrarte.",
    cuerpo: `<h1>Calculadoras</h1><p>Cuentas rápidas para el día a día, con datos oficiales y explicadas simple. Gratis y sin registrarte.</p>
<div class="grilla">${CALCULADORAS.map(([r, t, d]) => `<a class="caja" href="${r}"><b>${esc(t)}</b><br><span class="chico">${esc(d)}</span></a>`).join("")}</div>
${irALepo("calculadoras")}<p class="chico">Son cuentas de referencia: no son asesoramiento financiero ni contable.</p>`,
    jsonld: [{ "@context": "https://schema.org", "@type": "CollectionPage", name: "Calculadoras de Lepo", url: SITIO + "/calculadoras", inLanguage: "es-AR" }] }), 200, 86400);
}

function paginaAguinaldo() {
  const preguntas = [
    ["¿Cómo se calcula el aguinaldo?", "Cada cuota del aguinaldo (SAC) es la mitad del mejor sueldo bruto mensual del semestre. Si trabajaste menos de seis meses, se paga en proporción a los meses trabajados."],
    ["¿Cuándo se paga el aguinaldo?", "En dos cuotas: la primera hasta el 30 de junio y la segunda hasta el 18 de diciembre."],
    ["¿Cuánto cobro en mano?", "Al aguinaldo bruto se le descuentan los aportes del empleado: 11% de jubilación, 3% de PAMI y 3% de obra social, en total 17%. Según el caso, también puede haber retención de Ganancias, que esta cuenta no incluye."],
    ["¿Qué sueldo se toma?", "El mejor sueldo bruto mensual del semestre, con los conceptos remunerativos (básico, horas extra, comisiones, adicionales). No se cuentan los conceptos no remunerativos."],
  ];
  const script = `<script>${FMT_JS}
function calc(e){if(e)e.preventDefault();const s=num($("sueldo").value),m=Math.max(0,Math.min(6,num($("meses").value)));
const b=s/2*m/6,n=b*0.83;$("res").hidden=!s;$("bruto").textContent=pesos(b);$("neto").textContent=pesos(n);}
$("f").addEventListener("input",calc);$("f").addEventListener("submit",calc);</script>`;
  return respuesta(pagina({ titulo: `Calculadora de aguinaldo ${new Date().getFullYear()}: cuánto cobrás en bruto y en mano · Lepo`, ruta: "/calculadora-aguinaldo",
    descripcion: "Calculá tu medio aguinaldo (SAC) de junio o diciembre: la mitad del mejor sueldo del semestre, en bruto y en mano. Gratis.",
    cuerpo: `<h1>Calculadora de aguinaldo</h1><p>Poné tu mejor sueldo bruto del semestre y cuántos meses trabajaste: te mostramos el medio aguinaldo (SAC) en bruto y lo que cobrás en mano, aproximado.</p>
<div class="caja"><form class="calc" id="f"><label>Mejor sueldo bruto del semestre ($)<input id="sueldo" inputmode="decimal" autocomplete="off" placeholder="Por ejemplo: 1.200.000"></label>
<label>Meses trabajados en el semestre<select id="meses">${[6, 5, 4, 3, 2, 1].map((m) => `<option value="${m}">${m} ${m === 1 ? "mes" : "meses"}</option>`).join("")}</select></label>
<div class="res" id="res" hidden aria-live="polite">Aguinaldo bruto: <b id="bruto"></b><br>En mano (menos 17% de aportes): <b id="neto"></b></div></form></div>
<p class="chico">Cuenta de referencia: no incluye Ganancias ni otros descuentos de tu recibo. No es asesoramiento contable.</p>
${irALepo("calculadora-aguinaldo", "Mirá en Lepo cuánto es tu aguinaldo en dólares")}
${preguntasHtml(preguntas)}${otrasCalculadoras("/calculadora-aguinaldo")}${script}`,
    jsonld: [app("Calculadora de aguinaldo", "/calculadora-aguinaldo", "Calcula el medio aguinaldo (SAC) en bruto y en mano."), faq(preguntas)] }), 200, 86400);
}

async function inflacionMensual() {
  const r = await fetch(INFLACION_URL, { cf: { cacheTtl: 21600, cacheEverything: true } });
  if (!r.ok) throw new Error("sin inflación");
  const filas = (await r.json()).filter((x) => x && x.fecha && x.valor != null)
    .map((x) => ({ mes: String(x.fecha).slice(0, 7), valor: Number(x.valor) })).filter((x) => isFinite(x.valor));
  const porMes = {};
  for (const f of filas) porMes[f.mes] = f.valor;  // el último dato de cada mes
  return Object.keys(porMes).sort().map((mes) => ({ mes, valor: porMes[mes] }));
}

function nombreMes(mes) { const [a, m] = mes.split("-"); return `${MESES[Number(m) - 1]} de ${a}`; }

function pctAr(v) { return v.toLocaleString("es-AR", { minimumFractionDigits: 1, maximumFractionDigits: 1 }) + "%"; }

async function paginaInflacion() {
  let datos = [];
  try { datos = await inflacionMensual(); } catch (e) { /* sin datos: la página explica y manda a Lepo */ }
  const ult = datos[datos.length - 1];
  const ultimos12 = datos.slice(-12), anio = ult ? datos.filter((d) => d.mes.startsWith(ult.mes.slice(0, 4))) : [];
  const acum = (lista) => (lista.reduce((f, d) => f * (1 + d.valor / 100), 1) - 1) * 100;
  const interanual = ultimos12.length === 12 ? acum(ultimos12) : null, delAnio = anio.length ? acum(anio) : null;
  const preguntas = [];
  if (ult) {
    preguntas.push([`¿Cuánto fue la inflación de ${nombreMes(ult.mes)}?`, `Según el INDEC, la inflación de ${nombreMes(ult.mes)} fue de ${pctAr(ult.valor)}.`]);
    if (interanual != null) preguntas.push(["¿Cuánto es la inflación interanual?", `En los últimos 12 meses con dato (hasta ${nombreMes(ult.mes)}), los precios subieron ${pctAr(interanual)}.`]);
    if (delAnio != null) preguntas.push([`¿Cuánto acumula la inflación en ${ult.mes.slice(0, 4)}?`, `De enero a ${MESES[Number(ult.mes.slice(5)) - 1]} de ${ult.mes.slice(0, 4)}, la inflación acumulada fue de ${pctAr(delAnio)}.`]);
  }
  preguntas.push(["¿Cómo se actualiza un monto por inflación?", "Se multiplica el monto por (1 + inflación de cada mes) desde el mes siguiente al de origen hasta el último dato. Así se obtiene cuánto hacen falta hoy para comprar lo mismo."]);
  const resumen = ult ? `<div class="caja"><table><tbody><tr><td>Inflación de ${esc(nombreMes(ult.mes))}</td><td class="n">${pctAr(ult.valor)}</td></tr>${
    interanual != null ? `<tr><td>Últimos 12 meses (interanual)</td><td class="n">${pctAr(interanual)}</td></tr>` : ""}${
    delAnio != null ? `<tr><td>Acumulada en ${ult.mes.slice(0, 4)}</td><td class="n">${pctAr(delAnio)}</td></tr>` : ""}</tbody></table>
<p class="chico">Fuente: INDEC, vía ArgentinaDatos. Se actualiza cuando el INDEC publica el dato del mes.</p></div>` : "";
  const historia = datos.length ? `<h2>Inflación mes a mes</h2><div class="caja"><table><thead><tr><th>Mes</th><th>Inflación</th></tr></thead><tbody>${
    datos.slice(-13).reverse().map((d) => `<tr><td>${esc(nombreMes(d.mes))}</td><td class="n">${pctAr(d.valor)}</td></tr>`).join("")}</tbody></table></div>` : "";
  const opciones = datos.slice(-61, -1).reverse().map((d) => `<option value="${d.mes}">${esc(nombreMes(d.mes))}</option>`).join("");
  const calc = datos.length > 2 ? `<div class="caja"><form class="calc" id="f"><label>Monto en pesos<input id="monto" inputmode="decimal" autocomplete="off" placeholder="Por ejemplo: 100.000"></label>
<label>De fin de<select id="desde">${opciones}</select></label>
<div class="res" id="res" hidden aria-live="polite">Hoy equivalen a <b id="hoy"></b><br>Inflación en ese período: <b id="acum"></b></div></form></div>
<script>${FMT_JS}const D=${json(datos)};
function calc(e){if(e)e.preventDefault();const m=num($("monto").value),d=$("desde").value;let f=1;for(const x of D){if(x.mes>d)f*=1+x.valor/100;}
$("res").hidden=!m;$("hoy").textContent=pesos(m*f);$("acum").textContent=pct((f-1)*100);}
$("f").addEventListener("input",calc);$("f").addEventListener("submit",calc);</script>` : "";
  return respuesta(pagina({ titulo: `Calculadora de inflación${ult ? ` · inflación de ${nombreMes(ult.mes)}: ${pctAr(ult.valor)}` : ""} · Lepo`, ruta: "/calculadora-inflacion",
    descripcion: ult ? `La inflación de ${nombreMes(ult.mes)} fue de ${pctAr(ult.valor)} (INDEC). Calculá cuánto valen hoy tus pesos de antes, mes a mes.`
      : "Calculá cuánto valen hoy tus pesos de antes con la inflación oficial del INDEC, mes a mes.",
    cuerpo: `<h1>Calculadora de inflación</h1><p>¿Cuánto valen hoy tus pesos de antes? Poné un monto y el mes: lo actualizamos con la inflación oficial del INDEC.</p>
${resumen}${calc}${irALepo("calculadora-inflacion", "Mirá en Lepo la inflación contra el dólar")}${historia}
${preguntasHtml(preguntas)}${otrasCalculadoras("/calculadora-inflacion")}`,
    jsonld: [app("Calculadora de inflación", "/calculadora-inflacion", "Actualiza montos en pesos por la inflación del INDEC."), faq(preguntas)] }), 200, 21600);
}

function paginaPlazoFijo() {
  const preguntas = [
    ["¿Cómo se calcula lo que gana un plazo fijo?", "Con la TNA (tasa nominal anual): interés = monto × TNA × días ÷ 365. Por ejemplo, $100.000 al 36,5% de TNA durante 30 días ganan unos $3.000."],
    ["¿Qué diferencia hay entre TNA y TEA?", "La TNA no cuenta la reinversión de los intereses. La TEA (tasa efectiva anual) muestra cuánto rendiría en un año si renovaras el plazo fijo con los intereses incluidos, por eso es un poco más alta."],
    ["¿Cuál es el plazo mínimo?", "El plazo fijo tradicional en pesos se arma desde 30 días, en el home banking o en la app del banco."],
    ["¿Le gana a la inflación?", "Depende de la tasa y de la inflación de esos meses. Para compararlas se usa la tasa mensual (TNA × 30 ÷ 365) contra la inflación mensual."],
  ];
  const script = `<script>${FMT_JS}
function calc(e){if(e)e.preventDefault();const m=num($("monto").value),t=num($("tna").value)/100,d=Math.max(1,num($("dias").value));
const i=m*t*d/365,tea=(Math.pow(1+t*d/365,365/d)-1)*100;$("res").hidden=!(m&&t);$("int").textContent=pesos(i);$("tot").textContent=pesos(m+i);
$("tem").textContent=pct(t*30/365*100);$("tea").textContent=pct(tea);}
$("f").addEventListener("input",calc);$("f").addEventListener("submit",calc);</script>`;
  return respuesta(pagina({ titulo: "Calculadora de plazo fijo: cuánto ganás según la TNA · Lepo", ruta: "/calculadora-plazo-fijo",
    descripcion: "Calculá cuánto ganás en un plazo fijo en pesos: interés, total al vencimiento, tasa mensual y TEA. Gratis y simple.",
    cuerpo: `<h1>Calculadora de plazo fijo</h1><p>Poné cuánto querés depositar, la TNA que te ofrece tu banco y los días: te mostramos cuánto ganás.</p>
<div class="caja"><form class="calc" id="f"><label>Monto a depositar ($)<input id="monto" inputmode="decimal" autocomplete="off" placeholder="Por ejemplo: 500.000"></label>
<label>TNA del banco (%)<input id="tna" inputmode="decimal" autocomplete="off" placeholder="Por ejemplo: 30"></label>
<label>Plazo (días)<input id="dias" inputmode="numeric" value="30"></label>
<div class="res" id="res" hidden aria-live="polite">Ganás: <b id="int"></b><br>Al vencimiento cobrás: <b id="tot"></b><br><span class="chico">Tasa mensual: <span id="tem"></span> · TEA: <span id="tea"></span></span></div></form></div>
<p class="chico">Cuenta de referencia, sin impuestos. La tasa la fija cada banco. No es una recomendación de inversión.</p>
${irALepo("calculadora-plazo-fijo", "Mirá en Lepo las tasas de los bancos y billeteras")}
${preguntasHtml(preguntas)}${otrasCalculadoras("/calculadora-plazo-fijo")}${script}`,
    jsonld: [app("Calculadora de plazo fijo", "/calculadora-plazo-fijo", "Calcula el interés de un plazo fijo en pesos según la TNA."), faq(preguntas)] }), 200, 86400);
}


// ---- SEO etapa 2 (20/12/2026): una página por noticia ----
// Lee la vista pública «lepo_noticias_publicas» (supabase_migracion_v16) con la clave pública de Supabase, guardada en
// Cloudflare como variables del Worker: SUPABASE_URL y SUPABASE_ANON_KEY. Sin esas variables, estas páginas no existen
// y todo sigue como antes.
function slugNota(t) {
  return String(t || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "").slice(0, 80).replace(/-+$/, "");
}

function idCorto(n) { return String(n.id).replace(/-/g, "").slice(0, 8).toLowerCase(); }

function rutaNota(n) { return `/noticias/${idCorto(n)}-${slugNota(n.titular)}`; }

function cuandoNota(n) { return n.preparado_en || n.publicado_en || n.actualizado_en; }

async function noticias(env, limite = 200) {
  if (!env || !env.SUPABASE_URL || !env.SUPABASE_ANON_KEY) return null;
  const u = `${env.SUPABASE_URL.replace(/\/+$/, "")}/rest/v1/lepo_noticias_publicas?select=*&order=publicado_en.desc&limit=${limite}`;
  const r = await fetch(u, { headers: { apikey: env.SUPABASE_ANON_KEY, Authorization: `Bearer ${env.SUPABASE_ANON_KEY}` },
    cf: { cacheTtl: 600, cacheEverything: true } });
  if (!r.ok) return null;
  const lista = await r.json();
  return Array.isArray(lista) ? lista.sort((a, b) => String(cuandoNota(b)).localeCompare(String(cuandoNota(a)))) : null;
}

function fechaNota(n) {
  const c = cuandoNota(n);
  return c ? new Date(c).toLocaleString("es-AR", { timeZone: "America/Argentina/Buenos_Aires", day: "numeric", month: "long", year: "numeric", hour: "2-digit", minute: "2-digit" }) : "";
}

async function paginaNoticias(env) {
  const lista = await noticias(env, 60);
  if (!lista) return null;
  const items = lista.map((n) => `<div class="caja"><a href="${rutaNota(n)}"><b>${esc(n.titular)}</b></a><br><span class="chico">${esc(fechaNota(n))}${
    (n.fuentes || [])[0] ? ` · ${esc(n.fuentes[0].nombre)}` : ""}</span></div>`).join("");
  return respuesta(pagina({ titulo: "Noticias del mercado argentino, verificadas · Lepo", ruta: "/noticias",
    descripcion: "Las noticias del dólar, el riesgo país, la bolsa y la economía argentina, cada una con su fuente. Para leer y escuchar.",
    cuerpo: `<h1>Noticias del mercado</h1><p>Lo más importante de la economía y el mercado, cada noticia con su fuente.</p>${irALepo("noticias", "Escuchá las noticias de hoy en Lepo")}${items}`,
    jsonld: [{ "@context": "https://schema.org", "@type": "CollectionPage", name: "Noticias de Lepo", url: SITIO + "/noticias", inLanguage: "es-AR" }] }), 200, 600);
}

async function paginaNota(env, id, slug) {
  const lista = await noticias(env);
  if (!lista) return null;
  const n = lista.find((x) => idCorto(x) === String(id).toLowerCase());
  if (!n) return noEncontrada();
  const ruta = rutaNota(n);
  if (slug !== ruta.split("/").pop()) return Response.redirect(SITIO + ruta, 301);  // una sola dirección por noticia
  const fuentes = (n.fuentes || []).filter((f) => f && f.nombre);
  const relacionadas = lista.filter((x) => x.id !== n.id).slice(0, 4);
  const cuerpo = `<p class="chico">${esc(fechaNota(n))}</p><h1>${esc(n.titular)}</h1>
<div class="caja"><p>${esc(n.resumen || "")}</p>${fuentes.length ? `<p class="chico">Fuente${fuentes.length > 1 ? "s" : ""}: ${fuentes.map((f) =>
    f.url ? `<a href="${esc(f.url)}" rel="noopener" target="_blank">${esc(f.nombre)}<span class="sr"> (se abre en otra pestaña)</span></a>` : esc(f.nombre)).join(" · ")}</p>` : ""}</div>
${n.por_que ? `<h2>¿Por qué importa?</h2><p>${esc(n.por_que)}</p><p class="chico">Interpretación de Lepo. No es una recomendación de inversión.</p>` : ""}
<a class="cta" href="${esc(`${APP}/?n=${encodeURIComponent(n.id)}&utm_source=seo&utm_campaign=noticia`)}">🎧 Escuchá esta noticia en Lepo</a>
${relacionadas.length ? `<h2>Más noticias</h2>${relacionadas.map((x) => `<p><a href="${rutaNota(x)}">${esc(x.titular)}</a></p>`).join("")}<p><a href="/noticias">Todas las noticias →</a></p>` : ""}`;
  return respuesta(pagina({ titulo: `${n.titular} · Lepo`, ruta, descripcion: String(n.resumen || n.titular).slice(0, 155), cuerpo,
    jsonld: [{ "@context": "https://schema.org", "@type": "NewsArticle", headline: String(n.titular).slice(0, 110), description: String(n.resumen || "").slice(0, 300),
      datePublished: n.publicado_en || cuandoNota(n), dateModified: n.actualizado_en || n.publicado_en, inLanguage: "es-AR", image: [IMAGEN],
      mainEntityOfPage: SITIO + ruta, author: ORGANIZACION, publisher: ORGANIZACION,
      isBasedOn: fuentes.filter((f) => f.url).map((f) => f.url) }] }), 200, 600);
}

async function sitemapNoticias(env) {
  const lista = await noticias(env);
  if (!lista) return null;
  const hace2dias = Date.now() - 2 * 86400000;
  const recientes = lista.filter((n) => new Date(n.publicado_en || cuandoNota(n)).getTime() > hace2dias);
  return texto(`<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:news="http://www.google.com/schemas/sitemap-news/0.9">\n${
    recientes.map((n) => `<url><loc>${SITIO}${rutaNota(n)}</loc><news:news><news:publication><news:name>Lepo</news:name><news:language>es</news:language></news:publication><news:publication_date>${esc(new Date(n.publicado_en || cuandoNota(n)).toISOString())}</news:publication_date><news:title>${esc(n.titular)}</news:title></news:news></url>`).join("\n")
  }\n</urlset>\n`, "application/xml");
}


// ---- Páginas «… hoy» (20/12/2026): las búsquedas más grandes de Argentina, cada una con su link y datos en vivo ----
const DOLARES = {
  "dolar-blue-hoy": ["blue", "Dólar blue", "el dólar del mercado informal"],
  "dolar-mep-hoy": ["bolsa", "Dólar MEP", "el dólar bolsa, que se consigue comprando bonos"],
  "dolar-oficial-hoy": ["oficial", "Dólar oficial", "el dólar de los bancos"],
  "dolar-ccl-hoy": ["contadoconliqui", "Dólar CCL", "el contado con liquidación"],
  "dolar-tarjeta-hoy": ["tarjeta", "Dólar tarjeta", "el dólar para compras en el exterior con tarjeta"],
  "dolar-cripto-hoy": ["cripto", "Dólar cripto", "el dólar de las monedas digitales"],
};
const ARGDATOS = "https://api.argentinadatos.com/v1/finanzas";

function horaAr(iso) {
  return iso ? new Date(iso).toLocaleString("es-AR", { timeZone: "America/Argentina/Buenos_Aires", day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" }) : "";
}

function enlacesDolares(actual) {
  return `<p>${Object.entries(DOLARES).filter(([s]) => s !== actual).map(([s, [, n]]) => `<a href="/${s}">${esc(n)} hoy</a>`).join(" · ")} · <a href="/dolar-hoy">Todos los dólares</a></p>`;
}

async function paginaUnDolar(slug) {
  const [casa, nombre, bajada] = DOLARES[slug];
  const dolarTxt = nombre.replace(/^Dólar/, "dólar");  // «el dólar MEP», en medio de una oración
  let d = null, oficial = null;
  try {
    const datos = await dolaresSanos();
    d = datos.find((x) => x.casa === casa); oficial = datos.find((x) => x.casa === "oficial");
  } catch (e) { /* sin datos: la página igual explica */ }
  const c = await contenido();
  const expl = (c.dolares.find((x) => x.nombre.toLowerCase() === nombre.toLowerCase()) || {}).explicacion || "";
  const hora = d ? horaAr(d.fechaActualizacion) : "";
  const brecha = d && oficial && casa !== "oficial" && oficial.venta ? (d.venta / oficial.venta - 1) * 100 : null;
  const cotiz = d && d.venta != null ? `<div class="caja"><table><tbody>${d.compra != null ? `<tr><td>Compra</td><td class="n">${pesos(d.compra)}</td></tr>` : ""}
<tr><td>Venta</td><td class="n">${pesos(d.venta)}</td></tr>${brecha != null ? `<tr><td>Brecha con el oficial</td><td class="n">${pctAr(brecha)}</td></tr>` : ""}</tbody></table>
<p class="chico">Actualizado ${esc(hora)} (hora Argentina) · Fuente: DolarApi. Datos con posible demora.</p></div>
<h2>Conversor</h2><div class="caja"><form class="calc" id="f"><label>Pesos argentinos<input id="ars" inputmode="decimal" autocomplete="off" placeholder="Por ejemplo: 100.000"></label>
<label>Dólares<input id="usd" inputmode="decimal" autocomplete="off" placeholder="Por ejemplo: 100"></label>
<p class="chico">Pesos → dólares con el precio de venta; dólares → pesos con el de compra${d.compra == null ? " (si no hay compra, con el de venta)" : ""}.</p></form></div>
<script>${FMT_JS}const V=${json(Number(d.venta))},C=${json(Number(d.compra != null ? d.compra : d.venta))};
$("ars").addEventListener("input",()=>{const v=num($("ars").value);$("usd").value=v?(v/V).toLocaleString("es-AR",{maximumFractionDigits:2}):"";});
$("usd").addEventListener("input",()=>{const v=num($("usd").value);$("ars").value=v?(v*C).toLocaleString("es-AR",{maximumFractionDigits:2}):"";});</script>`
    : `<div class="caja"><p>Ahora no pudimos traer la cotización. Mirala en Lepo, actualizada.</p></div>`;
  const preguntas = [];
  if (d && d.venta != null) preguntas.push([`¿A cuánto está el ${dolarTxt} hoy?`, `El ${dolarTxt} cotiza a ${pesos(d.venta)} para la venta${d.compra != null ? ` y ${pesos(d.compra)} para la compra` : ""} (actualizado ${hora}, hora Argentina).`]);
  if (expl) preguntas.push([`¿Qué es el ${dolarTxt}?`, expl]);
  if (brecha != null) preguntas.push([`¿Cuánta brecha hay entre el ${dolarTxt} y el oficial?`, `Hoy el ${dolarTxt} está ${pctAr(Math.abs(brecha))} ${brecha >= 0 ? "por encima" : "por debajo"} del dólar oficial.`]);
  return respuesta(pagina({ titulo: `${nombre} hoy${d && d.venta != null ? `: ${pesos(d.venta)}` : ""} · cotización y conversor · Lepo`, ruta: "/" + slug,
    descripcion: `${nombre} hoy en Argentina${d && d.venta != null ? `: venta ${pesos(d.venta)}` : ""}. Compra, venta, brecha con el oficial y conversor a pesos, actualizado.`,
    cuerpo: `<h1>${esc(nombre)} hoy</h1><p>La cotización de ${esc(bajada)}, para la compra y para la venta.</p>${cotiz}
${irALepo(slug, "Escuchá cómo se movió el dólar hoy, en un minuto")}${expl ? `<h2>¿Qué es el ${esc(dolarTxt)}?</h2><p>${esc(expl)}</p>` : ""}
<h2>Otros dólares</h2>${enlacesDolares(slug)}${preguntasHtml(preguntas)}
<p class="chico">Información de referencia: bancos y casas de cambio pueden cobrar distinto. No es una recomendación.</p>`,
    jsonld: [faq(preguntas)] }), 200, 300);
}

async function paginaRiesgoPais() {
  let serie = [];
  try {
    const r = await fetch(`${ARGDATOS}/indices/riesgo-pais`, { cf: { cacheTtl: 3600, cacheEverything: true } });
    serie = (await r.json()).filter((x) => x && x.fecha && x.valor != null).map((x) => ({ f: String(x.fecha).slice(0, 10), v: Number(x.valor) }))
      .filter((x) => isFinite(x.v)).sort((a, b) => a.f.localeCompare(b.f));
  } catch (e) { /* sin datos */ }
  const ult = serie[serie.length - 1], ant = serie[serie.length - 2];
  const hace = (dias) => { if (!ult) return null; const lim = new Date(Date.parse(ult.f) - dias * 86400000).toISOString().slice(0, 10);
    const previos = serie.filter((x) => x.f <= lim); return previos[previos.length - 1] || null; };
  const m30 = hace(30), anio = ult ? serie.filter((x) => x.f >= new Date(Date.parse(ult.f) - 365 * 86400000).toISOString().slice(0, 10)) : [];
  const min = anio.length ? anio.reduce((a, b) => (b.v < a.v ? b : a)) : null, max = anio.length ? anio.reduce((a, b) => (b.v > a.v ? b : a)) : null;
  const fechaCorta = (f) => f.split("-").reverse().join("/");
  const pb = (v) => `${Math.round(v).toLocaleString("es-AR")} puntos`;
  const dif = (a, b) => { const d = a - b; return `${d > 0 ? "+" : ""}${Math.round(d).toLocaleString("es-AR")} puntos (${d > 0 ? "+" : ""}${pctAr((a / b - 1) * 100)})`; };
  const tabla = ult ? `<div class="caja"><table><tbody><tr><td>Riesgo país (${fechaCorta(ult.f)})</td><td class="n">${pb(ult.v)}</td></tr>
${ant ? `<tr><td>Contra el día anterior</td><td class="n">${dif(ult.v, ant.v)}</td></tr>` : ""}${m30 ? `<tr><td>Contra hace un mes</td><td class="n">${dif(ult.v, m30.v)}</td></tr>` : ""}
${min ? `<tr><td>Mínimo del último año</td><td class="n">${pb(min.v)} (${fechaCorta(min.f)})</td></tr><tr><td>Máximo del último año</td><td class="n">${pb(max.v)} (${fechaCorta(max.f)})</td></tr>` : ""}</tbody></table>
<p class="chico">Índice EMBI de J.P. Morgan, vía ArgentinaDatos. Datos con posible demora.</p></div>` : `<div class="caja"><p>Ahora no pudimos traer el dato. Miralo en Lepo, actualizado.</p></div>`;
  const preguntas = [];
  if (ult) preguntas.push(["¿Cuánto está el riesgo país hoy?", `El riesgo país de la Argentina está en ${pb(ult.v)} básicos (dato del ${fechaCorta(ult.f)}).`]);
  preguntas.push(["¿Qué es el riesgo país?", "Es cuánto más interés que Estados Unidos le pide el mercado a la Argentina para prestarle. Se mide en puntos básicos: 100 puntos equivalen a 1%."],
    ["¿Quién calcula el riesgo país?", "El banco J.P. Morgan, con su índice EMBI: compara la tasa de los bonos argentinos en dólares con la de los bonos del Tesoro de Estados Unidos."],
    ["¿Qué pasa si baja el riesgo país?", "El mercado ve menos riesgo: al país y a sus empresas les cuesta menos conseguir financiamiento. Si sube, pasa lo contrario."]);
  return respuesta(pagina({ titulo: `Riesgo país hoy${ult ? `: ${pb(ult.v)}` : ""} · Lepo`, ruta: "/riesgo-pais-hoy",
    descripcion: `Riesgo país de la Argentina hoy${ult ? `: ${pb(ult.v)}` : ""}. Cómo se movió en el día, en el mes y en el año, explicado simple.`,
    cuerpo: `<h1>Riesgo país hoy</h1><p>El riesgo país de la Argentina, actualizado, y cómo se movió.</p>${tabla}
${irALepo("riesgo-pais-hoy", "Escuchá el mercado de hoy en un minuto")}${preguntasHtml(preguntas)}<p><a href="/glosario/riesgo-pais">Riesgo país en el glosario →</a></p>`,
    jsonld: [faq(preguntas)] }), 200, 3600);
}

function nombreEntidad(t) {
  const chicas = new Set(["de", "del", "la", "las", "los", "y", "e"]), siglas = new Set(["BBVA", "ICBC", "HSBC", "BICA", "CMF", "BNA"]);
  return String(t || "").replace(/\bS\.?A\.?U?\.?(?=\s|$)/gi, "").trim().split(/\s+/).map((p, i) => {
    const u = p.toUpperCase(); if (siglas.has(u)) return u; const l = p.toLowerCase(); return i && chicas.has(l) ? l : l.charAt(0).toUpperCase() + l.slice(1);
  }).join(" ").replace(/\bNacion\b/g, "Nación").replace(/\bCordoba\b/g, "Córdoba").replace(/\bCredito\b/g, "Crédito");
}

async function paginaTasas() {
  let filas = [];
  try {
    const r = await fetch(`${ARGDATOS}/tasas/plazoFijo`, { cf: { cacheTtl: 10800, cacheEverything: true } });
    filas = (await r.json()).map((x) => ({ e: nombreEntidad(x.entidad), t: Number(x.tnaClientes), n: Number(x.tnaNoClientes) }))
      .filter((x) => x.e && x.t > 0).map((x) => ({ ...x, t: x.t < 1.5 ? x.t * 100 : x.t, n: x.n > 0 ? (x.n < 1.5 ? x.n * 100 : x.n) : null }))
      .sort((a, b) => b.t - a.t);
  } catch (e) { /* sin datos */ }
  const tabla = filas.length ? `<div class="caja"><table><thead><tr><th>Banco</th><th>TNA clientes</th><th>Por mes</th></tr></thead><tbody>${
    filas.map((f) => `<tr><td>${esc(f.e)}</td><td class="n">${pctAr(f.t)}</td><td class="n">${pctAr(f.t * 30 / 365)}</td></tr>`).join("")}</tbody></table>
<p class="chico">TNA para clientes, plazo fijo tradicional a 30 días. Fuente: BCRA, vía ArgentinaDatos. Pueden cambiar en cualquier momento: confirmalas con tu banco.</p></div>`
    : `<div class="caja"><p>Ahora no pudimos traer las tasas. Miralas en Lepo › Mercado.</p></div>`;
  const preguntas = [];
  if (filas.length) preguntas.push(["¿Cuánto paga un plazo fijo hoy?", `Según el BCRA, las tasas (TNA) para clientes van de ${pctAr(filas[filas.length - 1].t)} a ${pctAr(filas[0].t)} anual, según el banco.`]);
  preguntas.push(["¿Cómo se calcula lo que gano?", "Interés = monto × TNA × días ÷ 365. Con la calculadora de plazo fijo de Lepo lo hacés en un segundo."],
    ["¿Qué es la TNA?", "La tasa nominal anual: lo que rinde una inversión en un año sin reinvertir los intereses."]);
  return respuesta(pagina({ titulo: "Tasas de plazo fijo hoy, banco por banco · Lepo", ruta: "/tasas-plazo-fijo-hoy",
    descripcion: "Cuánto paga hoy el plazo fijo en cada banco: TNA para clientes y tasa por mes, con datos del BCRA. Y una calculadora para tu monto.",
    cuerpo: `<h1>Tasas de plazo fijo hoy</h1><p>Lo que paga cada banco por un plazo fijo tradicional, según el BCRA.</p>${tabla}
<a class="cta" href="/calculadora-plazo-fijo">🏦 Calculá cuánto ganás</a> ${irALepo("tasas-plazo-fijo-hoy", "Compará con las billeteras en Lepo")}
${preguntasHtml(preguntas)}<p class="chico">Información, no recomendación: elegí según tu situación.</p>`,
    jsonld: [faq(preguntas)] }), 200, 10800);
}

async function sitemap(env) {
  const c = await contenido();
  const hoy = new Date().toISOString().slice(0, 10);
  let notas = [];
  try { notas = (await noticias(env)) || []; } catch (e) { /* sin noticias: el resto del sitemap igual */ }
  const urls = ["/", ...PAGINAS_FIJAS, ...c.terminos.map((t) => `/glosario/${t.slug}`), ...(notas.length ? ["/noticias"] : []),
    ...notas.map(rutaNota)];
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
- Cotización de cada dólar: [blue](${SITIO}/dolar-blue-hoy), [MEP](${SITIO}/dolar-mep-hoy), [oficial](${SITIO}/dolar-oficial-hoy), [CCL](${SITIO}/dolar-ccl-hoy), [tarjeta](${SITIO}/dolar-tarjeta-hoy), [cripto](${SITIO}/dolar-cripto-hoy).
- [Riesgo país hoy](${SITIO}/riesgo-pais-hoy) y [tasas de plazo fijo hoy](${SITIO}/tasas-plazo-fijo-hoy).
- [Calculadora de aguinaldo](${SITIO}/calculadora-aguinaldo): medio aguinaldo (SAC) en bruto y en mano.
- [Calculadora de inflación](${SITIO}/calculadora-inflacion): la inflación del INDEC mes a mes y cuánto valen hoy los pesos de antes.
- [Calculadora de plazo fijo](${SITIO}/calculadora-plazo-fijo): interés según la TNA y los días.
- [Glosario](${SITIO}/glosario): ${c.terminos.length} términos del mercado explicados simple.
- [Preguntas frecuentes](${SITIO}/preguntas-frecuentes)
- [Qué es Lepo](${SITIO}/que-es-lepo)
- [Lepo, la app](${APP}): el resumen del mercado en audio, noticias verificadas, acciones y CEDEARs.

## Glosario
${c.terminos.map((t) => `- [${t.termino}](${SITIO}/glosario/${t.slug}): ${t.definicion}`).join("\n")}
`, "text/plain");
}

async function rutasSeo(url, env) {
  const ruta = url.pathname.replace(/\/+$/, "") || "/";
  try {
    if (ruta === "/robots.txt") return texto(`User-agent: *\nAllow: /\n\nSitemap: ${SITIO}/sitemap.xml\nSitemap: ${SITIO}/sitemap-noticias.xml\n`, "text/plain");
    if (ruta === "/sitemap.xml") return await sitemap(env);
    if (ruta === "/sitemap-noticias.xml") return await sitemapNoticias(env);
    if (ruta === "/noticias") return await paginaNoticias(env);
    const nota = ruta.match(/^\/noticias\/([0-9a-f]{8})(?:-[a-z0-9-]*)?$/);
    if (nota) return await paginaNota(env, nota[1], ruta.split("/").pop());
    if (ruta === "/llms.txt") return await llms();
    if (ruta === "/glosario") return await paginaGlosario();
    const g = ruta.match(/^\/glosario\/([a-z0-9-]{1,60})$/);
    if (g) return await paginaTermino(g[1]);
    if (ruta === "/preguntas-frecuentes") return await paginaPreguntas();
    if (ruta === "/que-es-lepo") return await paginaQueEs();
    if (ruta === "/dolar-hoy") return await paginaDolar();
    const dolar = ruta.slice(1);
    if (DOLARES[dolar]) return await paginaUnDolar(dolar);
    if (ruta === "/riesgo-pais-hoy") return await paginaRiesgoPais();
    if (ruta === "/tasas-plazo-fijo-hoy") return await paginaTasas();
    if (ruta === "/calculadoras") return paginaCalculadoras();
    if (ruta === "/calculadora-aguinaldo") return paginaAguinaldo();
    if (ruta === "/calculadora-inflacion") return await paginaInflacion();
    if (ruta === "/calculadora-plazo-fijo") return paginaPlazoFijo();
  } catch (e) {
    return null;  // si GitHub no responde, sigue como antes (lleva a Lepo)
  }
  return null;
}

export default {
  async fetch(request, env) {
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
    // 24/12: el logo de Lepo en los resultados de Google (Google lo busca en /favicon.ico y en el <link rel="icon">)
    if (url.pathname === "/favicon.ico" || url.pathname === "/favicon.png") return icono("192");
    const seo = await rutasSeo(url, env);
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
<link rel="icon" type="image/png" sizes="192x192" href="/icono-192.png"><link rel="shortcut icon" href="/favicon.ico">
<link rel="apple-touch-icon" href="/icono-180.png">
<script type="application/ld+json">${JSON.stringify({ "@context": "https://schema.org", ...ORGANIZACION })}</script>
<meta http-equiv="refresh" content="0; url=${esc(destino)}">
</head><body><a href="${esc(destino)}">Abrir Lepo</a> · <a href="/dolar-hoy">Dólar hoy</a> · <a href="/glosario">Glosario</a> · <a href="/preguntas-frecuentes">Preguntas frecuentes</a> · <a href="/que-es-lepo">Qué es Lepo</a></body></html>`;
    return new Response(html, { headers: { "content-type": "text/html; charset=utf-8", "cache-control": "public, max-age=600" } });
  },
};

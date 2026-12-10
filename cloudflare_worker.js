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
// En iPhone, «Agregar a inicio» desde Streamlit pone el ícono de Streamlit (no deja cambiarlo). Por eso la app vive en
// lepofinanzas.com.ar/app: una página propia con el ícono y el nombre de Lepo que muestra Lepo adentro a pantalla
// completa. Como adentro el iPhone no deja guardar cookies, la lista de «Mis activos» la guarda esta página (Lepo se
// la manda con postMessage) y se la devuelve en el link al abrir.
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
html,body{margin:0;height:100%;background:#EEF1FF;overflow:hidden;font-family:-apple-system,system-ui,sans-serif}
iframe{position:fixed;top:env(safe-area-inset-top,0);left:0;right:0;bottom:0;width:100%;height:calc(100% - env(safe-area-inset-top,0px));border:0}
#carga{position:fixed;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:14px;color:#1E2FB8;font-weight:800;font-size:22px;z-index:2;background:#EEF1FF}
#carga img{width:84px;height:84px;border-radius:20px}
#carga small{font-weight:500;font-size:14px;color:#5A628C}
</style></head><body>
<div id="carga"><img src="/icono-180.png" alt=""><span>Lepo</span><small>El mercado, para escuchar</small></div>
<iframe id="lepo" title="Lepo" allow="autoplay; clipboard-write; web-share; fullscreen"></iframe>
<script>
const APP = ${JSON.stringify(APP)};
const q = new URLSearchParams(location.search);
q.set("embed", "true");
if (!q.has("s") && !q.has("n") && !q.has("a")) q.set("s", "inicio");
if (!q.has("utm_source")) q.set("utm_source", "app");
try {
  const mis = localStorage.getItem("lepo_mis"), listas = localStorage.getItem("lepo_listas");
  if (mis && !q.has("mis")) q.set("mis", mis);
  if (listas && !q.has("listas")) q.set("listas", listas);
  if (localStorage.getItem("lepo_cookies") === "1") q.set("ck", "1");  // ya tocó «Entendido» en el aviso de cookies
} catch (e) {}
const f = document.getElementById("lepo");
f.src = APP + "/?" + q.toString();
f.addEventListener("load", () => setTimeout(() => { document.getElementById("carga").style.display = "none"; }, 600));
setTimeout(() => { document.getElementById("carga").style.display = "none"; }, 12000);
window.addEventListener("message", (ev) => {
  if (ev.origin !== APP && ev.origin !== "null") return;
  const d = ev.data && ev.data.lepo;
  if (!d || typeof d !== "object") return;
  for (const [k, dst] of [["napo_mis", "lepo_mis"], ["napo_listas", "lepo_listas"], ["napo_cookies", "lepo_cookies"]]) {
    if (typeof d[k] === "string" && d[k].length < 1500) {
      try { d[k] ? localStorage.setItem(dst, d[k]) : localStorage.removeItem(dst); } catch (e) {}
    }
  }
});
</script></body></html>`;
}

async function icono(tam) {
  const r = await fetch(RAW + `lepo_icono_${tam}.png`, { cf: { cacheTtl: 86400, cacheEverything: true } });
  return new Response(r.body, { status: r.status, headers: { "content-type": "image/png", "cache-control": "public, max-age=86400" } });
}

export default {
  async fetch(request) {
    const url = new URL(request.url);
    if (url.pathname === "/app" || url.pathname === "/app/") {
      return new Response(paginaApp(url), { headers: { "content-type": "text/html; charset=utf-8", "cache-control": "no-cache" } });
    }
    if (url.pathname === "/manifest.webmanifest") {
      return new Response(JSON.stringify(MANIFIESTO), { headers: { "content-type": "application/manifest+json", "cache-control": "public, max-age=3600" } });
    }
    const ico = url.pathname.match(/^\/icono-(180|192|512)\.png$/);
    if (ico) return icono(ico[1]);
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
</head><body><a href="${esc(destino)}">Abrir Lepo</a></body></html>`;
    return new Response(html, { headers: { "content-type": "text/html; charset=utf-8", "cache-control": "public, max-age=600" } });
  },
};

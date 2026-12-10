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

export default {
  async fetch(request) {
    const url = new URL(request.url);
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

// Lepo · Worker de Cloudflare para lepofinanzas.com.ar (ver CLOUDFLARE_VISTA_PREVIA.md).
// Streamlit Cloud no deja poner etiquetas de vista previa: al compartir el link, WhatsApp, LinkedIn y X mostraban
// «Streamlit». Este Worker les responde a esos robots una página mínima con título, descripción e imagen de Lepo,
// y a las personas las manda al sitio de siempre (lepofinanzas.streamlit.app), con el mismo link (?s=, ?n=, utm…).
const APP = "https://lepofinanzas.streamlit.app";
const IMAGEN = "https://raw.githubusercontent.com/emilianopereirag7/Napo-App/main/lepo_og.png";
const ROBOTS = /facebookexternalhit|facebot|whatsapp|twitterbot|linkedinbot|slackbot|telegrambot|discordbot|skypeuripreview|pinterest|redditbot|embedly|googlebot|bingbot|applebot/i;
const SECCIONES = {
  mercado: "Mercado", actualidad: "Noticias de hoy", explorador: "Explorador de activos",
  "mis-activos": "Mis activos", reportes: "Reportes en audio", ayuda: "Ayuda", prensa: "Prensa",
  glosario: "Glosario", privacidad: "Privacidad",
};

function esc(t) {
  return String(t).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
}

export default {
  async fetch(request) {
    const url = new URL(request.url);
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

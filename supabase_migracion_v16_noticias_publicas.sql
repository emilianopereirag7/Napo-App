-- Lepo · SEO etapa 2 (20/12/2026): una página por noticia en lepofinanzas.com.ar/noticias/…
-- Crea una VISTA de solo lectura con las noticias YA PUBLICADAS y nada más: titular, resumen, «¿Por qué importa?»,
-- fechas y fuentes. No muestra borradores, notas internas, ni nada que no se vea hoy en el sitio.
-- El Worker de Cloudflare la lee con la clave pública (anon / sb_publishable_), que solo puede ver esta vista.
-- Pegar en Supabase > SQL Editor > New query > Run. No cambia ninguna tabla.

create or replace view public.lepo_noticias_publicas as
select
  e.id,
  e.titular,
  e.resumen_actual as resumen,
  e.alcance,
  e.importancia,
  e.fecha_acontecimiento,
  e.publicado_en,
  e.actualizado_en,
  substring(e.notas_editoriales_internas from '\[Preparada\] (\S+)') as preparado_en,
  substring(e.notas_editoriales_internas from '\[Por qué importa\] ([^\n]*)') as por_que,
  coalesce((
    select json_agg(json_build_object('nombre', f.nombre_fuente, 'url', f.url) order by f.publicado_en)
    from public.actualidad_evento_fuentes ef
    join public.actualidad_fuentes f on f.id = ef.fuente_id
    where ef.evento_id = e.id and ef.vigente
  ), '[]'::json) as fuentes
from public.actualidad_eventos e
where e.publicable and not e.requiere_revision
  and coalesce(e.vigencia, '') not in ('archivada', 'retirada');

revoke all on public.lepo_noticias_publicas from anon, authenticated;
grant select on public.lepo_noticias_publicas to anon;

-- Verificación: debería mostrar las últimas noticias publicadas (y solo esas columnas).
select id, titular, publicado_en, fuentes from public.lepo_noticias_publicas order by publicado_en desc limit 5;

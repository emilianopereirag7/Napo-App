-- =============================================================================
-- Lepo · Migración v13: eliminar borradores y programar publicaciones (dic-2026)
-- =============================================================================
-- Qué hace:
--   1. Agrega la columna «publicar_programado_en» a actualidad_eventos: fecha y hora en que
--      La Cocina publica sola un borrador (se publica en la primera visita al sitio después de esa hora).
--   2. Crea la función actualidad_eliminar_borrador(evento): borra un acontecimiento que NUNCA se
--      publicó, junto con sus fuentes, actualizaciones y activos vinculados, todo junto o nada.
--      Lo publicado no se puede borrar (se corrige o se retira, así queda registro).
-- Qué NO hace: no borra nada al correrla, no toca reportes ni noticias publicadas.
-- Se puede correr más de una vez sin problema.
-- =============================================================================

alter table public.actualidad_eventos
    add column if not exists publicar_programado_en timestamptz;

create or replace function public.actualidad_eliminar_borrador(p_evento_id uuid)
returns jsonb
language plpgsql
security definer
set search_path = public
as $$
declare
    v_evento public.actualidad_eventos%rowtype;
    v_fuentes uuid[];
begin
    select * into v_evento from public.actualidad_eventos where id = p_evento_id for update;
    if not found then
        raise exception 'No existe el acontecimiento %.', p_evento_id;
    end if;
    if v_evento.publicable or v_evento.publicado_en is not null then
        raise exception 'Solo se pueden eliminar borradores. Lo publicado se corrige o se retira para que quede registro.';
    end if;

    -- fuentes usadas por este borrador (para borrar las que no use ningún otro)
    select coalesce(array_agg(distinct fuente_id), array[]::uuid[]) into v_fuentes from (
        select fuente_id from public.actualidad_evento_fuentes where evento_id = p_evento_id
        union
        select af.fuente_id from public.actualidad_actualizacion_fuentes af
            join public.actualidad_actualizaciones a on a.id = af.actualizacion_id
         where a.evento_id = p_evento_id
    ) f;

    delete from public.actualidad_actualizacion_fuentes
     where actualizacion_id in (select id from public.actualidad_actualizaciones where evento_id = p_evento_id);
    delete from public.actualidad_actualizaciones where evento_id = p_evento_id;
    delete from public.actualidad_evento_fuentes where evento_id = p_evento_id;
    delete from public.actualidad_evento_activos where evento_id = p_evento_id;
    delete from public.actualidad_evento_relaciones
     where evento_id = p_evento_id or evento_relacionado_id = p_evento_id;
    delete from public.actualidad_eventos where id = p_evento_id;

    delete from public.actualidad_fuentes f
     where f.id = any(v_fuentes)
       and not exists (select 1 from public.actualidad_evento_fuentes x where x.fuente_id = f.id)
       and not exists (select 1 from public.actualidad_actualizacion_fuentes y where y.fuente_id = f.id);

    return jsonb_build_object('evento_id', p_evento_id, 'eliminado', true);
end;
$$;

revoke all on function public.actualidad_eliminar_borrador(uuid) from public, anon, authenticated;
grant execute on function public.actualidad_eliminar_borrador(uuid) to service_role;

-- Para que la API vea la columna y la función nuevas enseguida
notify pgrst, 'reload schema';

-- ============================================================================
-- NAPO | Migración v11: cola de borradores de La Cocina
--
-- Qué hace: crea UNA tabla nueva (cocina_borradores). No modifica ni borra
-- ninguna tabla existente. Se puede correr más de una vez sin romper nada.
--
-- Para qué: guardar un reporte a medio hacer (texto, fuente y datos de
-- Actualidad) y retomarlo después o desde otro dispositivo.
--
-- Seguridad:
--   - RLS activado y SIN políticas: la clave pública (anon) no puede leer
--     ni escribir borradores. Solo la clave privada de backend
--     (SUPABASE_API_KEY, service_role / sb_secret_) puede usarlos.
--   - El audio no se guarda acá; se genera al publicar.
--
-- Cómo correrla: Supabase > SQL Editor > pegar todo > Run.
-- Para deshacerla:  drop table if exists public.cocina_borradores;
-- ============================================================================

begin;

create table if not exists public.cocina_borradores (
    id bigint generated always as identity primary key,
    tipo text not null default 'reporte' check (tipo in ('reporte')),
    ticker text not null default '',
    titular text not null default '',
    datos jsonb not null default '{}'::jsonb check (jsonb_typeof(datos) = 'object'),
    creado_en timestamptz not null default now(),
    actualizado_en timestamptz not null default now()
);

create index if not exists cocina_borradores_actualizado_idx
    on public.cocina_borradores (actualizado_en desc);

create or replace function public.cocina_borradores_tocar()
returns trigger
language plpgsql
set search_path = ''
as $function$
begin
    new.actualizado_en := now();
    return new;
end;
$function$;

drop trigger if exists cocina_borradores_tocar on public.cocina_borradores;
create trigger cocina_borradores_tocar
    before update on public.cocina_borradores
    for each row execute function public.cocina_borradores_tocar();

alter table public.cocina_borradores enable row level security;
revoke all on public.cocina_borradores from anon, authenticated;
grant select, insert, update, delete on public.cocina_borradores to service_role;
grant usage, select on sequence public.cocina_borradores_id_seq to service_role;

commit;

-- Verificación (opcional): debería devolver rls = true y 0 políticas.
-- select relrowsecurity as rls,
--        (select count(*) from pg_policies where tablename = 'cocina_borradores') as politicas
--   from pg_class where relname = 'cocina_borradores';

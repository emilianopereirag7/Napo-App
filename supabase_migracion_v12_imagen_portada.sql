-- ============================================================================
-- NAPO | Migración v12: imagen de portada en las noticias de Actualidad
--
-- Qué hace: suma DOS columnas opcionales a actualidad_eventos:
--   imagen_url      link https a la imagen (propia o con licencia)
--   imagen_credito  crédito que pide la licencia (por ejemplo, «Foto: Unsplash / Autor»)
-- No borra ni cambia datos existentes. Se puede correr más de una vez.
--
-- Cómo correrla: Supabase > SQL Editor > pegar todo > Run.
-- Para deshacerla:
--   alter table public.actualidad_eventos drop column if exists imagen_url, drop column if exists imagen_credito;
-- ============================================================================

begin;

alter table public.actualidad_eventos
    add column if not exists imagen_url text,
    add column if not exists imagen_credito text not null default '';

do $$
begin
    if not exists (
        select 1 from pg_constraint where conname = 'actualidad_eventos_imagen_url_https'
    ) then
        alter table public.actualidad_eventos
            add constraint actualidad_eventos_imagen_url_https
            check (imagen_url is null or imagen_url ~* '^https://');
    end if;
end
$$;

commit;

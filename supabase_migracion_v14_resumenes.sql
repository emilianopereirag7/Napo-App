-- ============================================================================
-- Lepo | Migración v14: archivo de resúmenes del día
--
-- Qué hace: crea UNA tabla nueva (lepo_resumenes). No modifica ni borra
-- ninguna tabla existente. Se puede correr más de una vez sin romper nada.
--
-- Para qué: guardar «El mercado hoy, en un minuto» de cada día hábil, así cada
-- día tiene su link fijo (?dia=2026-12-04) y en Inicio aparece «Ver el de ayer».
-- Solo se guarda el texto que ya se mostró en el sitio (datos públicos).
--
-- Seguridad:
--   - RLS activado y SIN políticas: la clave pública (anon) no puede leer
--     ni escribir. Solo la clave privada de backend (SUPABASE_API_KEY) la usa,
--     igual que los borradores de La Cocina.
--
-- Cómo correrla: Supabase > SQL Editor > pegar todo > Run.
-- Para deshacerla:  drop table if exists public.lepo_resumenes;
-- ============================================================================

begin;

create table if not exists public.lepo_resumenes (
    fecha date primary key,
    titulo text not null default '',
    frases jsonb not null default '[]'::jsonb check (jsonb_typeof(frases) = 'array'),
    voz text not null default '',
    actualizado_en timestamptz not null default now()
);

alter table public.lepo_resumenes enable row level security;
revoke all on public.lepo_resumenes from anon, authenticated;

commit;

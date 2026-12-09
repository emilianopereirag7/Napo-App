-- Lepo · seguridad: activa la protección por filas (RLS) en la tabla de reportes.
-- Supabase avisó (6/12/2026, «rls_disabled_in_public») que la tabla «reportes» se podía leer, editar y borrar
-- con solo conocer la dirección del proyecto. Las demás tablas ya la tenían.
-- El sitio usa la clave privada del servidor, que no se ve afectada: nada deja de funcionar.
-- Pegar en Supabase > SQL Editor > New query > Run.

alter table public.reportes enable row level security;

-- Verificación: todas las tablas de «public» deberían decir true.
select tablename, rowsecurity
from pg_tables
where schemaname = 'public'
order by tablename;

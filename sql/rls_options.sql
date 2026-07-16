-- Elige UNA de estas dos opciones y ejecutala en el SQL Editor de Supabase,
-- despues de haber creado la tabla con create_table.sql.
-- No se aplica ninguna automaticamente: es tu decision de seguridad.

-- ============================================================
-- OPCION A (mas simple, recomendada solo para un proyecto de curso):
-- Desactivar RLS por completo en esta tabla. Cualquiera con la anon key
-- (que queda visible si publicas el codigo, aunque este en variables de
-- entorno) podra leer e insertar filas en conteo_pernos sin restriccion.
-- ============================================================
-- alter table conteo_pernos disable row level security;


-- ============================================================
-- OPCION B (mas segura): mantener RLS activo y crear una politica
-- explicita que solo permita, con la anon key, INSERT y SELECT
-- (no permite UPDATE ni DELETE desde la app).
-- ============================================================
-- alter table conteo_pernos enable row level security;
--
-- create policy "anon puede insertar" on conteo_pernos
--     for insert
--     to anon
--     with check (true);
--
-- create policy "anon puede leer" on conteo_pernos
--     for select
--     to anon
--     using (true);

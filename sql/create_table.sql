-- Ejecutar esto en Supabase: panel del proyecto -> SQL Editor -> New query -> pegar y "Run".

create table if not exists conteo_pernos (
    id bigint generated always as identity primary key,
    fecha timestamptz not null default now(),
    imagen text not null,
    "tamaño" text not null check ("tamaño" in ('corto', 'mediano', 'largo')),
    cantidad integer not null check (cantidad >= 0)
);

-- IMPORTANTE: Supabase activa Row Level Security (RLS) por defecto en las
-- tablas nuevas. Con RLS activo y sin ninguna politica, la "anon key" que usa
-- esta app NO podra insertar ni leer filas hasta que definas una politica.
-- Elige UNA de las dos opciones de abajo (revisa sql/rls_options.sql) y
-- ejecutala tambien en el SQL Editor.

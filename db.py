"""Conexion a Supabase para guardar los resultados del conteo de pernos.

Las credenciales se leen, en este orden:
1. st.secrets (cuando la app corre desplegada en Streamlit Community Cloud)
2. Variables de entorno / archivo .env (para desarrollo local)

Nunca hardcodear la URL ni la key aqui: van en .env (local, ignorado por git)
o en la seccion "Secrets" del panel de Streamlit Cloud (produccion).
"""

import os
from datetime import datetime, timezone

from dotenv import load_dotenv
from supabase import create_client

load_dotenv()

TABLE_NAME = "conteo_pernos"


def _get_secret(name):
    try:
        import streamlit as st
        if name in st.secrets:
            return st.secrets[name]
    except Exception:
        pass
    return os.environ.get(name)


def get_client():
    url = _get_secret("SUPABASE_URL")
    key = _get_secret("SUPABASE_KEY")
    if not url or not key:
        raise RuntimeError(
            "Faltan las credenciales de Supabase. Define SUPABASE_URL y "
            "SUPABASE_KEY en un archivo .env (local) o en Secrets (Streamlit Cloud)."
        )
    return create_client(url, key)


def save_counts(imagen, counts, fecha=None):
    """Inserta una fila por cada tamano (corto/mediano/largo) en conteo_pernos.

    counts: dict como {"corto": 2, "mediano": 3, "largo": 1}
    """
    client = get_client()
    fecha = fecha or datetime.now(timezone.utc).isoformat()
    rows = [
        {"fecha": fecha, "imagen": imagen, "tamaño": tamano, "cantidad": cantidad}
        for tamano, cantidad in counts.items()
    ]
    return client.table(TABLE_NAME).insert(rows).execute()


def fetch_all_counts(limit=200):
    """Trae el historial de conteos guardados, mas recientes primero."""
    client = get_client()
    response = (
        client.table(TABLE_NAME)
        .select("*")
        .order("fecha", desc=True)
        .limit(limit)
        .execute()
    )
    return response.data


def delete_records(ids):
    """Elimina de conteo_pernos las filas cuyo id este en `ids`."""
    if not ids:
        return None
    client = get_client()
    return client.table(TABLE_NAME).delete().in_("id", ids).execute()

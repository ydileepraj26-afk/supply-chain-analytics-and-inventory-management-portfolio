import os
from contextlib import contextmanager
from pathlib import Path

import psycopg2
from psycopg2.extras import RealDictCursor
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

def get_database_url():
    url = os.getenv("DATABASE_URL")
    if not url:
        raise RuntimeError(
            "DATABASE_URL is missing. Copy .env.example to .env and set your PostgreSQL password."
        )
    return url

@contextmanager
def get_connection():
    conn = psycopg2.connect(get_database_url())
    try:
        yield conn
    finally:
        conn.close()

def query_df(sql, params=None):
    import pandas as pd
    with get_connection() as conn:
        return pd.read_sql_query(sql, conn, params=params)

def fetch_all(sql, params=None):
    with get_connection() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(sql, params or ())
            return [dict(row) for row in cur.fetchall()]

def execute(sql, params=None):
    with get_connection() as conn:
        with conn:
            with conn.cursor() as cur:
                cur.execute(sql, params or ())
                return cur.rowcount

def execute_returning(sql, params=None):
    with get_connection() as conn:
        with conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute(sql, params or ())
                row = cur.fetchone()
                return dict(row) if row else None

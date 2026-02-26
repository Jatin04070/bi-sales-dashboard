"""
database.py — SQLite connection manager and query helpers.
"""

import sqlite3
import pandas as pd
from pathlib import Path

DB_PATH = Path(__file__).parent / "sales.db"
SCHEMA_PATH = Path(__file__).parent / "schema.sql"


def get_connection() -> sqlite3.Connection:
    """Return a SQLite connection with row_factory set for dict-like access."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")   # better concurrent read performance
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db() -> None:
    """Create tables from schema.sql if they don't already exist."""
    with get_connection() as conn:
        schema = SCHEMA_PATH.read_text()
        conn.executescript(schema)


def query_df(sql: str, params: tuple = ()) -> pd.DataFrame:
    """Execute a SQL query and return the result as a Pandas DataFrame."""
    with get_connection() as conn:
        return pd.read_sql_query(sql, conn, params=params)


def execute(sql: str, params: tuple = ()) -> None:
    """Execute a write statement (INSERT / UPDATE / DELETE)."""
    with get_connection() as conn:
        conn.execute(sql, params)
        conn.commit()


def executemany(sql: str, data: list) -> None:
    """Batch-insert a list of rows."""
    with get_connection() as conn:
        conn.executemany(sql, data)
        conn.commit()

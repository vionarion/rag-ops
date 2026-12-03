from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path

import psycopg

from .config import settings

SCHEMA_PATH = Path(__file__).resolve().parents[2] / "sql" / "schema.sql"


@contextmanager
def connect():
    conn = psycopg.connect(settings.dsn, autocommit=True)
    try:
        yield conn
    finally:
        conn.close()


def init_schema() -> None:
    with connect() as conn, conn.cursor() as cur:
        cur.execute(SCHEMA_PATH.read_text())


def clear_chunks() -> None:
    with connect() as conn, conn.cursor() as cur:
        cur.execute("TRUNCATE chunks RESTART IDENTITY")


def insert_chunks(rows: list[dict]) -> None:
    with connect() as conn, conn.cursor() as cur:
        cur.executemany(
            """
            INSERT INTO chunks (source, doc_path, doc_title, section, chunk_index, text, embedding)
            VALUES (%(source)s, %(doc_path)s, %(doc_title)s, %(section)s, %(chunk_index)s, %(text)s, %(embedding)s::vector)
            """,
            [
                {**r, "embedding": "[" + ",".join(f"{x:.6f}" for x in r["embedding"]) + "]"}
                for r in rows
            ],
        )


def count_chunks() -> int:
    with connect() as conn, conn.cursor() as cur:
        cur.execute("SELECT count(*) FROM chunks")
        return cur.fetchone()[0]

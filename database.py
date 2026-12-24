"""Accès aux données et migrations transactionnelles de PlayBed."""
from contextlib import contextmanager, closing
from pathlib import Path
import os
import sqlite3
from threading import Lock

ROOT = Path(__file__).resolve().parent
MIGRATIONS = sorted((ROOT / "migrations").glob("[0-9]*.sql"))
DATABASE_URL = os.getenv("DATABASE_URL")
USE_POSTGRES = bool(DATABASE_URL)
DB_PATH = Path(os.getenv("PLAYBED_SQLITE_PATH", ROOT / "playbed.db"))
_pool = None
_lock = Lock()


def pool():
    global _pool
    with _lock:
        if _pool is None:
            from psycopg.rows import dict_row
            from psycopg_pool import ConnectionPool
            _pool = ConnectionPool(
                DATABASE_URL, min_size=1, max_size=int(os.getenv("PLAYBED_POOL_SIZE", "5")),
                kwargs={"row_factory": dict_row, "connect_timeout": 5},
                timeout=6, open=True, check=ConnectionPool.check_connection,
            )
    return _pool


class DatabaseAdapter:
    def __init__(self, connection):
        self.connection = connection
        self.postgres = USE_POSTGRES

    def execute(self, query, params=()):
        if self.postgres:
            query = query.replace("?", "%s")
        return self.connection.execute(query, params)

    def commit(self):
        self.connection.commit()


@contextmanager
def db_connection():
    if USE_POSTGRES:
        with pool().connection() as connection:
            yield DatabaseAdapter(connection)
    else:
        with closing(sqlite3.connect(DB_PATH, timeout=10)) as connection, connection:
            connection.row_factory = sqlite3.Row
            yield DatabaseAdapter(connection)


def check_schema(conn):
    latest = conn.execute("SELECT MAX(version) AS version FROM playbed_migrations").fetchone()
    if latest["version"] != MIGRATIONS[-1].name:
        raise RuntimeError("Schéma PlayBed incompatible")
    conn.execute("""SELECT s.points, a.value, w.expires_at, q.question
                    FROM scores s, admin_settings a, web_sessions w, admin_questions q
                    WHERE 1=0""")


def init_db():
    if not MIGRATIONS:
        raise RuntimeError("Migrations PlayBed absentes")
    with db_connection() as conn:
        if USE_POSTGRES:
            conn.execute("SELECT pg_advisory_xact_lock(703102)")
        else:
            conn.execute("BEGIN IMMEDIATE")
        conn.execute("CREATE TABLE IF NOT EXISTS playbed_migrations (version TEXT PRIMARY KEY)")
        applied = {row["version"] for row in conn.execute("SELECT version FROM playbed_migrations")}
        for path in MIGRATIONS:
            if path.name in applied:
                continue
            # Chaque migration contient uniquement des instructions SQL simples.
            for statement in path.read_text(encoding="utf-8").split(";"):
                if statement.strip():
                    conn.execute(statement)
            conn.execute("INSERT INTO playbed_migrations (version) VALUES (?)", (path.name,))
        check_schema(conn)


if __name__ == "__main__":
    init_db()

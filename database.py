"""Accès aux données et migrations transactionnelles de PlayBed."""
from contextlib import contextmanager, closing, ExitStack
from pathlib import Path
import os
import sqlite3
from threading import Lock
from time import monotonic
import logging

ROOT = Path(__file__).resolve().parent
MIGRATIONS = sorted((ROOT / "migrations").glob("[0-9]*.sql"))
DATABASE_URL = os.getenv("DATABASE_URL")
USE_POSTGRES = bool(DATABASE_URL)
DB_PATH = Path(os.getenv("PLAYBED_SQLITE_PATH", ROOT / "playbed.db"))
_pool = None
_lock = Lock()
_last_pool_reset = float("-inf")
_logger = logging.getLogger(__name__)


def _new_pool():
    from psycopg.rows import dict_row
    from psycopg_pool import ConnectionPool
    return ConnectionPool(
        DATABASE_URL, min_size=1, max_size=int(os.getenv("PLAYBED_POOL_SIZE", "5")),
        kwargs={"row_factory": dict_row, "connect_timeout": 5},
        timeout=6, open=True, check=ConnectionPool.check_connection,
    )


def pool():
    global _pool
    with _lock:
        if _pool is None:
            _pool = _new_pool()
        return _pool


def _recover_pool(failed):
    """Replace a stuck pool once, without interrupting checked-out transactions."""
    global _pool, _last_pool_reset
    with _lock:
        if _pool is not failed:
            return _pool
        now = monotonic()
        if now - _last_pool_reset < 30:
            return None
        _pool = _new_pool()
        _last_pool_reset = now
        replacement = _pool
    # psycopg closes checked-out connections only when returned. Do not wait
    # for old workers that might be blocked on a dead network connection.
    failed.close(timeout=0)
    _logger.warning("Pool PostgreSQL renouvelé après un échec de connexion")
    return replacement


class DatabaseAdapter:
    def __init__(self, connection):
        self.connection = connection
        self.postgres = USE_POSTGRES
        self._player_guarded = False

    def _guard_player(self, query):
        # The request-level authentication check alone cannot protect a write
        # that was already queued before account erasure on another device.
        # Hold a shared account-row lock for each PostgreSQL transaction,
        # before any game/room lock. SQLite's writer transaction provides the
        # equivalent protection for its mutating statements. No extra pooled
        # connection is held. Admin access stays independent of player identity.
        if self._player_guarded:
            return
        from flask import g, has_request_context, request, session
        if not has_request_context():
            return
        endpoint = request.endpoint or ""
        if endpoint.startswith("admin_") or endpoint == "social.request_deletion":
            return
        verified = getattr(g, "playbed_player_auth", None)
        if not verified or verified[0] != session.get("handle"):
            return
        if not self.postgres:
            operation = query.lstrip().split(None, 1)[0].upper() if query.strip() else ""
            if operation not in {"INSERT", "UPDATE", "DELETE", "REPLACE"}:
                return
            if not self.connection.in_transaction:
                self.connection.execute("BEGIN IMMEDIATE")
        row = self.connection.execute(
            "SELECT auth_version FROM player_accounts WHERE handle=" +
            ("%s FOR KEY SHARE" if self.postgres else "?"), (verified[0],),
        ).fetchone()
        if not row or row["auth_version"] != verified[1]:
            from werkzeug.exceptions import Forbidden
            raise Forbidden("La connexion au compte joueur a expiré.")
        self._player_guarded = True

    def execute(self, query, params=()):
        self._guard_player(query)
        if self.postgres:
            query = query.replace("?", "%s")
        return self.connection.execute(query, params)

    def commit(self):
        self.connection.commit()
        self._player_guarded = False


@contextmanager
def db_connection():
    if USE_POSTGRES:
        from psycopg_pool import PoolClosed, PoolTimeout
        current = pool()
        with ExitStack() as stack:
            try:
                connection = stack.enter_context(current.connection())
            except (PoolTimeout, PoolClosed):
                replacement = _recover_pool(current)
                if replacement is None:
                    raise
                connection = stack.enter_context(replacement.connection())
            # Never retry any query or transaction, only acquiring the connection.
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

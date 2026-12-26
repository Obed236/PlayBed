"""One-way migration of the historic primary administrator secret."""
import hmac
import os

from werkzeug.security import check_password_hash, generate_password_hash


def _username():
    return os.environ.get("PLAYBED_ADMIN_USERNAME", "").strip()


def _explicit_hash():
    return os.environ.get("PLAYBED_ADMIN_PASSWORD_HASH", "").strip()


def _read_hash(conn, username):
    row = conn.execute(
        "SELECT password_hash FROM primary_admin_credential WHERE slot=1 AND username=?",
        (username,),
    ).fetchone()
    return row["password_hash"] if row else ""


def _matches(password_hash, password):
    if not password_hash:
        return False
    try:
        return check_password_hash(password_hash, password)
    except (ValueError, TypeError):
        return False


def initialize_primary_admin(db_connection, logger=None):
    """Persist only a salted hash, without returning or logging the old secret."""
    username = _username()
    raw = os.environ.get("PLAYBED_ADMIN_PASSWORD", "")
    explicit = _explicit_hash()
    if not username:
        return ""
    if explicit:
        return explicit
    with db_connection() as conn:
        if conn.postgres:
            conn.execute("SELECT pg_advisory_xact_lock(703104)")
        else:
            conn.execute("BEGIN IMMEDIATE")
        stored = _read_hash(conn, username)
        if raw and not _matches(stored, raw):
            stored = generate_password_hash(raw, method="scrypt")
            conn.execute("""
                INSERT INTO primary_admin_credential(slot,username,password_hash)
                VALUES (1,?,?)
                ON CONFLICT(slot) DO UPDATE SET username=excluded.username,
                    password_hash=excluded.password_hash
            """, (username, stored))
        if raw and not _matches(stored, raw):
            raise RuntimeError("Échec de la migration du compte principal")
    # Emit only a boolean-style operational signal, after the commit succeeds.
    if logger and stored:
        logger.warning("PRIMARY_ADMIN_CREDENTIAL_READY source=database_scrypt legacy_env=%s",
                       "present" if raw else "absent")
    return stored


def primary_hash(db_connection):
    username = _username()
    if not username:
        return ""
    explicit = _explicit_hash()
    if explicit:
        return explicit
    with db_connection() as conn:
        stored = _read_hash(conn, username)
    if stored:
        return stored
    # Supports the legacy setup, including tests that configure credentials
    # after app initialization. Only the derived hash is ever authenticated.
    if os.environ.get("PLAYBED_ADMIN_PASSWORD", ""):
        return initialize_primary_admin(db_connection)
    return ""


def primary_configured(db_connection):
    return bool(_username() and primary_hash(db_connection))


def primary_credentials_valid(db_connection, identifier, password):
    username = _username()
    if not username or not hmac.compare_digest(identifier, username):
        return False
    return _matches(primary_hash(db_connection), password)

"""Temporary, proof-based player identity. A displayed nickname is never a credential."""
from datetime import datetime, timezone
import hashlib
import re
import secrets
import time

from flask import current_app, g, has_request_context, request, session
from werkzeug.exceptions import Conflict, TooManyRequests

from database import db_connection

TOKEN_KEY = "guest_token"
TOKEN_RE = re.compile(r"[A-Za-z0-9_-]{43}")
NAME_RE = re.compile(r"[a-z0-9_]{3,18}")
LEGACY_AUTO_NAME_RE = re.compile(r"invite_[0-9a-f]{8}")
RESULT_RE = re.compile(r"[0-9a-f]{32}")
MAX_GUEST_RESULTS = 5000
CREATION_LIMIT = 30
RATE_WINDOW = 3600
RETENTION_GRACE = 7 * 86400
CLEANUP_LIMIT = 50
SUGGESTION_ATTEMPTS = 8
SCORED_SESSION_KEYS = ("current_game", "extra_calcul", "extra_melange", "extra_suite", "extra_pair", "extra_chrono")


class GuestError(ValueError):
    """A visible, recoverable guest identity error."""


class GuestNameUnavailable(GuestError):
    """A generic moderation refusal, without account-existence information."""


def _now():
    return int(time.time())


def _token_id():
    raw = session.get(TOKEN_KEY)
    if not isinstance(raw, str) or not TOKEN_RE.fullmatch(raw):
        return None
    return hashlib.sha256(raw.encode("ascii")).hexdigest()


def _blocked(conn, alias):
    return bool(conn.execute(
        "SELECT 1 FROM admin_blocked_pseudos WHERE LOWER(pseudo) IN (?,?)",
        (alias, "@" + alias),
    ).fetchone())


def _read_guest(conn, guest_id, lock=False):
    if not guest_id:
        return None
    suffix = " FOR UPDATE" if lock and conn.postgres else ""
    row = conn.execute("SELECT id,pseudo,expires_at,claimed_handle,alias_chosen FROM guest_players WHERE id = ?" + suffix,
                       (guest_id,)).fetchone()
    if not row or row["claimed_handle"] is not None or int(row["expires_at"]) <= _now():
        return None
    if not NAME_RE.fullmatch(row["pseudo"]) or _blocked(conn, row["pseudo"]):
        return None
    return dict(row)


def current_guest():
    """Read and validate the session's opaque proof; never create from a name."""
    if session.get("handle"):
        return None
    guest_id = _token_id()
    if not guest_id:
        return None
    cached = g.get("verified_guest_cache")
    if cached and cached[0] == guest_id:
        return cached[1]
    with db_connection() as conn:
        guest = _read_guest(conn, guest_id)
    g.verified_guest_cache = (guest_id, guest)
    return guest


def alias_required(guest=None):
    """Historical generated aliases need confirmation; chosen or renamed aliases do not."""
    guest = current_guest() if guest is None else guest
    if not guest:
        return True
    chosen = guest.get("alias_chosen")
    return not bool(chosen) if chosen is not None else bool(LEGACY_AUTO_NAME_RE.fullmatch(guest["pseudo"]))


def guest_pseudo():
    guest = current_guest()
    return guest["pseudo"] if guest else None


def display_alias(alias):
    """Presentation only: the suffix is never stored as an alias or credential."""
    return f"{alias} (invité)"


def local_player_label(player, key, mode):
    """Only the verified guest's own native seat, never a robot or other player."""
    if (mode in ("solo", "local") and player["id"] == key
            and has_request_context() and current_guest()):
        return display_alias(player["name"])
    return player["name"]


def _begin_write(conn):
    if not conn.postgres:
        conn.execute("BEGIN IMMEDIATE")


def _limit(conn, label):
    """Bound guest creation/alias churn across workers without storing raw IP."""
    now = _now()
    key = hashlib.sha256(f"{label}|{(request.remote_addr or 'unknown')[:128]}".encode("utf-8", "ignore")).hexdigest()
    cutoff = now - RATE_WINDOW
    row = conn.execute("""
        INSERT INTO security_rate_limits(bucket_key,window_start,hits) VALUES (?,?,1)
        ON CONFLICT(bucket_key) DO UPDATE SET
            window_start=CASE WHEN security_rate_limits.window_start<=? THEN excluded.window_start ELSE security_rate_limits.window_start END,
            hits=CASE WHEN security_rate_limits.window_start<=? THEN 1 WHEN security_rate_limits.hits>=? THEN security_rate_limits.hits ELSE security_rate_limits.hits+1 END
        RETURNING window_start,hits
    """, (key, now, cutoff, cutoff, CREATION_LIMIT + 1)).fetchone()
    if int(row["hits"]) > CREATION_LIMIT:
        raise TooManyRequests(description="Trop de sessions invitées. Réessaie plus tard.",
                              retry_after=max(1, RATE_WINDOW - (now - int(row["window_start"]))))


def _validate_name(conn, value):
    alias = value.strip().lower() if isinstance(value, str) else ""
    if not NAME_RE.fullmatch(alias):
        raise GuestError("Choisis 3 à 18 lettres sans accent, chiffres ou _, sans @.")
    if _blocked(conn, alias):
        raise GuestNameUnavailable("Ce pseudo n’est pas disponible en mode invité. Choisis un autre pseudo pour jouer sans compte.")
    return alias


def suggest_alias(excluded=None):
    """A read-only, bounded suggestion, not a reservation or identity proof."""
    with db_connection() as conn:
        for _ in range(SUGGESTION_ATTEMPTS):
            candidate = f"joueur_{secrets.randbelow(10000):04d}"
            if candidate == excluded:
                continue
            try:
                _validate_name(conn, candidate)
            except GuestNameUnavailable:
                continue
            # Keep generated alternatives neutral, rather than deliberately
            # suggesting an existing account name. Manual choices need no
            # account-name lookup and never establish account ownership.
            if not conn.execute("SELECT 1 FROM player_accounts WHERE handle=?", ("@" + candidate,)).fetchone():
                return candidate
    return None


def _cleanup_expired(conn, now):
    # Only new temporary guest data, never historical/account scores. Lock each
    # expired row before deleting its private results so claim and cleanup
    # cannot overlap. Claimed receipts can also expire after the grace period.
    lock = " FOR UPDATE SKIP LOCKED" if conn.postgres else ""
    rows = conn.execute("SELECT id FROM guest_players WHERE expires_at < ? ORDER BY expires_at LIMIT ?" + lock,
                        (now - RETENTION_GRACE, CLEANUP_LIMIT)).fetchall()
    for row in rows:
        conn.execute("DELETE FROM guest_scores WHERE guest_id=?", (row["id"],))
        conn.execute("DELETE FROM guest_players WHERE id=? AND expires_at<?", (row["id"], now - RETENTION_GRACE))


def restartable_guest():
    """Only a stale proof can be replaced; an active blocked identity cannot evade moderation."""
    if session.get("handle") or TOKEN_KEY not in session:
        return False
    guest_id = _token_id()
    if not guest_id:
        return True
    with db_connection() as conn:
        row = conn.execute("SELECT expires_at,claimed_handle FROM guest_players WHERE id=?",
                           (guest_id,)).fetchone()
    return not row or row["claimed_handle"] is not None or int(row["expires_at"]) <= _now()


def _clear_stale_guest_session():
    # The new guest must not inherit stale game/membership/CSRF tokens. Keep
    # independent browser support and legacy score proofs; an authenticated
    # administrator in the same browser is not logged out by a guest restart.
    independent = ("support_owner", "support_csrf", "public_report_csrf", "pseudo", "guest_progress")
    if session.get("playbed_admin"):
        independent += ("playbed_admin", "admin_csrf", "admin_role", "admin_permissions",
                        "admin_account_id", "admin_source", "admin_authenticated_at",
                        "admin_credential_version", "_permanent")
    kept = {key: session[key] for key in independent if key in session}
    session.clear()
    session.update(kept)


def ensure_guest(alias=None, *, explicit=False, restart=False):
    """Create a fresh guest only after deliberate, validated alias submission."""
    if session.get("handle"):
        return None
    if restart:
        if not explicit or not restartable_guest():
            raise GuestError("Cette session invitée ne peut pas être remplacée ainsi.")
    elif TOKEN_KEY in session:
        # Never replace expired, blocked or already-claimed proof silently.
        return current_guest()
    if not explicit:
        return None
    if not isinstance(alias, str) or not alias.strip():
        raise GuestError("Choisis ton pseudo pour jouer en invité.")
    raw = secrets.token_urlsafe(32)
    guest_id = hashlib.sha256(raw.encode("ascii")).hexdigest()
    now = _now()
    ttl = max(1, int(current_app.config.get("SESSION_SERVER_TTL_HOURS", 24))) * 3600
    old_sid = getattr(session, "sid", None)
    with db_connection() as conn:
        _begin_write(conn)
        # A CSRF-protected form always has a persisted source SID. Consume
        # it once, atomically with the new guest row, also for fresh forms.
        if not old_sid or conn.execute("DELETE FROM web_sessions WHERE sid=?", (old_sid,)).rowcount != 1:
            raise GuestError("Cette session a déjà été renouvelée. Recharge la page.")
        _limit(conn, "guest-create")
        name = _validate_name(conn, alias)
        conn.execute("INSERT INTO guest_players(id,pseudo,created_at,expires_at,alias_chosen) VALUES (?,?,?,?,1)",
                     (guest_id, name, now, now + ttl))
        _cleanup_expired(conn, now)
    if restart:
        _clear_stale_guest_session()
    else:
        for key in SCORED_SESSION_KEYS:
            session.pop(key, None)
    session[TOKEN_KEY] = raw
    session.rotate_id()
    guest = dict(id=guest_id, pseudo=name, expires_at=now + ttl, claimed_handle=None, alias_chosen=1)
    g.verified_guest_cache = (guest_id, guest)
    return guest


def rename_guest(alias):
    guest_id = _token_id()
    with db_connection() as conn:
        _begin_write(conn)
        guest = _read_guest(conn, guest_id, lock=True)
        if not guest:
            raise GuestError("Ta session invitée n’est plus disponible.")
        _limit(conn, "guest-alias")
        name = _validate_name(conn, alias)
        conn.execute("UPDATE guest_players SET pseudo=?, alias_chosen=1 WHERE id=? AND claimed_handle IS NULL",
                     (name, guest_id))
    guest["pseudo"] = name
    guest["alias_chosen"] = 1
    g.verified_guest_cache = (guest_id, guest)
    return guest


def lock_guest_for_claim(conn):
    """Call inside the registration transaction, before account insertion."""
    if session.get("handle"):
        return None
    _begin_write(conn)
    return _read_guest(conn, _token_id(), lock=True)


def claim_guest_scores(conn, guest, handle):
    """Move only proof-owned results. Account insert, claim, move and SID deletion commit together."""
    now = _now()
    claimed = conn.execute("UPDATE guest_players SET claimed_handle=?,claimed_at=? WHERE id=? AND claimed_handle IS NULL AND expires_at>?",
                           (handle, now, guest["id"], now))
    if claimed.rowcount != 1:
        raise GuestError("Cette progression invitée a déjà été rattachée.")
    conn.execute("""INSERT INTO scores(pseudo,game,points,created_at,guest_owner)
                    SELECT ?,game,points,created_at,NULL FROM guest_scores WHERE guest_id=?""",
                 (handle, guest["id"]))
    conn.execute("DELETE FROM guest_scores WHERE guest_id=?", (guest["id"],))


def submit_result(save_score, game, points, state):
    """Keep the established account/legacy callback signature unchanged."""
    if TOKEN_KEY in session and not session.get("handle"):
        return save_score(game, points, result_id=state.get("result_id"))
    return save_score(game, points)


def record_score(game, points, result_id):
    """A server-generated result ID is idempotent even on concurrent terminal requests."""
    if not isinstance(result_id, str) or not RESULT_RE.fullmatch(result_id):
        raise Conflict(description="Cette manche invitée ne peut pas être enregistrée. Recommence une partie.")
    guest_id = _token_id()
    with db_connection() as conn:
        _begin_write(conn)
        guest = _read_guest(conn, guest_id, lock=True)
        if not guest:
            raise Conflict(description="Cette session invitée n’est plus disponible. Reviens à ton profil.")
        prior = conn.execute("SELECT 1 FROM guest_scores WHERE guest_id=? AND result_id=?",
                             (guest_id, result_id)).fetchone()
        if prior:
            return True
        count = conn.execute("SELECT COUNT(*) AS n FROM guest_scores WHERE guest_id=?", (guest_id,)).fetchone()["n"]
        if int(count) >= MAX_GUEST_RESULTS:
            raise TooManyRequests(description="Ta progression invitée est pleine. Crée un compte pour conserver tes résultats.")
        conn.execute("""INSERT INTO guest_scores(guest_id,result_id,game,points,created_at) VALUES (?,?,?,?,?)
                        ON CONFLICT(guest_id,result_id) DO NOTHING""",
                     (guest_id, result_id, game, max(0, min(int(points), 10000)), datetime.now(timezone.utc).isoformat()))
    return True

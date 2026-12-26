"""Transactional erasure of the holder's *authenticated* player account.

Only the password-confirmed account itself is accepted. A bare nickname is
never an account identifier or evidence of ownership of historical scores.
"""
from datetime import datetime, timezone
import hashlib
import hmac
import json
import re
import secrets

from flask.json.tag import TaggedJSONSerializer
from werkzeug.security import check_password_hash


HANDLE = re.compile(r"@[a-z0-9_]{3,18}")
DELETED = "Compte supprimé"
SERIALIZER = TaggedJSONSerializer()


class DeletionDenied(Exception):
    """The account or its current password/version could not be verified."""


def now_iso():
    return datetime.now(timezone.utc).isoformat()


def handle_digest(conn, handle):
    # The dedicated secret persists independently of the session-signing key.
    # This keyed digest is pseudonymous, not anonymous, and reserves the retired
    # name without retaining it in readable form. The key is never logged.
    row = conn.execute("SELECT key_value FROM account_erasure_key WHERE slot=1").fetchone()
    if not row:
        conn.execute("INSERT INTO account_erasure_key(slot,key_value) VALUES (1,?) ON CONFLICT DO NOTHING",
                     (secrets.token_hex(32),))
        row = conn.execute("SELECT key_value FROM account_erasure_key WHERE slot=1").fetchone()
    return hmac.new(bytes.fromhex(row["key_value"]), ("playbed-deleted-handle:" + handle).encode(), hashlib.sha256).hexdigest()


def lock_account_name(conn, handle):
    """Serialize a signup and deletion of the same handle in one transaction."""
    if conn.postgres:
        conn.execute("SELECT pg_advisory_xact_lock(hashtext(?), 703106)", (handle,))
    else:
        conn.execute("BEGIN IMMEDIATE")


def retired_handle(conn, handle):
    return conn.execute("SELECT 1 FROM deleted_player_handles WHERE handle_digest=?",
                        (handle_digest(conn, handle),)).fetchone() is not None


def _sessions(conn, handle):
    # Parse server-issued sessions, rather than matching arbitrary strings in
    # JSON. Other players' sessions and old guest nicknames are untouched.
    owned, party_ids = [], set()
    for row in conn.execute("SELECT sid,data FROM web_sessions").fetchall():
        try:
            state = SERIALIZER.loads(row["data"])
        except (ValueError, TypeError):
            continue
        if not isinstance(state, dict) or state.get("handle") != handle:
            continue
        owned.append(row["sid"])
        if isinstance(state.get("party_id"), str):
            party_ids.add(state["party_id"])
    return owned, party_ids


def _close_relational_rooms(conn, handle):
    closed_av = set()
    for room_table, player_table, children in (
        ("av_rooms", "av_players", ("av_answers", "av_preferences", "av_used_prompts", "av_players")),
        ("im_rooms", "im_players", ("im_clues", "im_votes", "im_messages", "im_players")),
    ):
        # Online membership names beginning with @ are server-assigned account
        # handles; local/guest names cannot contain that marker.
        codes = [row["room_code"] for row in conn.execute(
            f"SELECT DISTINCT room_code FROM {player_table} WHERE name=?", (handle,)).fetchall()]
        for code in codes:
            conn.execute(f"SELECT code FROM {room_table} WHERE code=?" +
                         (" FOR UPDATE" if conn.postgres else ""), (code,)).fetchone()
            for table in children:
                conn.execute(f"DELETE FROM {table} WHERE room_code=?", (code,))
            conn.execute(f"DELETE FROM {room_table} WHERE code=?", (code,))
            if room_table == "av_rooms":
                closed_av.add(code)
    return closed_av


def _close_json_rooms(conn, handle, party_ids, av_codes):
    # Ludo and board/card engines use an authenticated account ID in players.
    # Party also has session-owned hosts and server-assigned @handle members.
    account_id = "account:" + handle
    for table in ("ludo_rooms", "strategy_rooms", "classics_rooms", "party_rooms"):
        # Room TTL bounds the active set in normal operation. Lock candidate
        # rows only once their parsed member identities match.
        for row in conn.execute(f"SELECT code,state FROM {table}").fetchall():
            try:
                state = json.loads(row["state"])
            except (TypeError, ValueError):
                continue
            if not isinstance(state, dict):
                continue
            players = state.get("players", [])
            if table == "party_rooms":
                members = players.values() if isinstance(players, dict) else []
                related = (
                    (isinstance(state.get("host"), str) and state["host"] in party_ids)
                    or (isinstance(state.get("classroom"), str) and state["classroom"] in av_codes)
                    or any(isinstance(p, dict) and p.get("name") == handle for p in members)
                )
            else:
                related = isinstance(players, list) and any(
                    isinstance(p, dict) and p.get("id") == account_id for p in players
                )
            if not related:
                continue
            code = row["code"]
            conn.execute(f"SELECT code FROM {table} WHERE code=?" +
                         (" FOR UPDATE" if conn.postgres else ""), (code,)).fetchone()
            if table == "ludo_rooms":
                conn.execute("DELETE FROM ludo_chat WHERE code=?", (code,))
            elif table == "party_rooms":
                conn.execute("DELETE FROM party_invites WHERE code=?", (code,))
            conn.execute(f"DELETE FROM {table} WHERE code=?", (code,))


def _erase_wallets(conn, handle, now):
    tokens = {row["player_token"] for row in conn.execute(
        "SELECT player_token FROM account_wallets WHERE handle=? UNION SELECT player_token FROM versus_wallets WHERE pseudo=?",
        (handle, handle)).fetchall()}
    matches = {}
    for token in tokens:
        for raw in conn.execute("SELECT * FROM versus_matches WHERE creator_token=? OR opponent_token=?",
                                (token, token)).fetchall():
            matches[raw["id"]] = dict(raw)
    for match_id in sorted(matches):
        row = conn.execute("SELECT * FROM versus_matches WHERE id=?" +
                           (" FOR UPDATE" if conn.postgres else ""), (match_id,)).fetchone()
        if not row:
            continue
        match = dict(row)
        creator_gone = match["creator_token"] in tokens
        opponent_gone = match["opponent_token"] in tokens
        if not creator_gone and not opponent_gone:
            continue
        other = match["opponent_token"] if creator_gone else match["creator_token"]
        if (creator_gone and opponent_gone) or not other or other.startswith("deleted:"):
            conn.execute("DELETE FROM versus_matches WHERE id=?", (match_id,))
            continue
        # The opponent keeps the match outcome, but not a reusable identifier
        # of the erased player. Cancel unfinished matches and reimburse just
        # the surviving wallet's stake in the same locked transaction.
        status = match["status"]
        if status == "playing":
            conn.execute("UPDATE versus_wallets SET balance=balance+?,updated_at=? WHERE player_token=?",
                         (match["stake"], now, other))
        if status in {"waiting", "playing"}:
            status = "cancelled"
            winner = None
            finished = now
        else:
            winner = DELETED if match["winner_name"] == handle else match["winner_name"]
            finished = match["finished_at"]
        conn.execute(
            """UPDATE versus_matches SET creator_token=?,creator_name=?,opponent_token=?,
               opponent_name=?,status=?,winner_name=?,updated_at=?,finished_at=? WHERE id=?""",
            ("deleted:" + secrets.token_hex(16) if creator_gone else match["creator_token"],
             DELETED if creator_gone else match["creator_name"],
             "deleted:" + secrets.token_hex(16) if opponent_gone else match["opponent_token"],
             DELETED if opponent_gone else match["opponent_name"],
             status, winner, now, finished, match_id))
    # No account wallet or balance is reassigned by nickname.
    conn.execute("DELETE FROM account_wallets WHERE handle=?", (handle,))
    for token in tokens:
        conn.execute("DELETE FROM versus_wallets WHERE player_token=?", (token,))


def _erase_reports(conn, handle, now):
    owner = "account:" + handle
    own = conn.execute("SELECT id,target_type FROM admin_reports WHERE owner_key=? OR reporter_pseudo=?",
                       (owner, handle)).fetchall()
    # Keep one neutral acknowledgement if this account had an old deletion
    # request. All report text, requester links and replies are otherwise erased.
    request_id = next((r["id"] for r in own if r["target_type"] == "account-deletion"), None)
    for row in own:
        report_id = row["id"]
        conn.execute("DELETE FROM admin_report_decisions WHERE report_id=?", (report_id,))
        if report_id == request_id:
            conn.execute("""UPDATE admin_reports SET reporter_pseudo=NULL,owner_key=NULL,
                target_value='Compte supprimé',reason='Suppression exécutée après vérification du mot de passe.',
                status='resolved',resolved_at=? WHERE id=?""", (now, report_id))
        else:
            conn.execute("DELETE FROM admin_reports WHERE id=?", (report_id,))
    # A report by another player is still their report. Keep only the generic
    # fact/decision; discard free text that might identify the erased account.
    targets = conn.execute("SELECT id FROM admin_reports WHERE target_type='player' AND target_value=?",
                           (handle,)).fetchall()
    for row in targets:
        report_id = row["id"]
        conn.execute("""UPDATE admin_reports SET target_value='Compte supprimé',
             reason='Détails retirés lors de la suppression du compte signalé.',
             status='resolved',resolved_at=? WHERE id=?""", (now, report_id))
        conn.execute("DELETE FROM admin_report_decisions WHERE report_id=?", (report_id,))


def _redact_admin_logs(conn, handle):
    # Keep who performed an administrative action, its kind and date. Only
    # the exact account mention is removed (not another longer nickname).
    marker = re.compile(re.escape(handle) + r"(?![A-Za-z0-9_])", re.IGNORECASE)
    for row in conn.execute("SELECT id,details FROM admin_logs WHERE details IS NOT NULL").fetchall():
        details = marker.sub(DELETED, row["details"])
        if details != row["details"]:
            conn.execute("UPDATE admin_logs SET details=? WHERE id=?", (details, row["id"]))


def erase_account(db_connection, handle, auth_version, password):
    if not isinstance(handle, str) or not HANDLE.fullmatch(handle):
        raise DeletionDenied()
    if not isinstance(password, str) or not 8 <= len(password) <= 128:
        raise DeletionDenied()
    now = now_iso()
    with db_connection() as conn:
        lock_account_name(conn, handle)
        account = conn.execute("SELECT password_hash,auth_version FROM player_accounts WHERE handle=?" +
                               (" FOR UPDATE" if conn.postgres else ""), (handle,)).fetchone()
        try:
            verified = bool(account and account["auth_version"] == auth_version and
                            check_password_hash(account["password_hash"], password))
        except (TypeError, ValueError):
            verified = False
        if not verified:
            raise DeletionDenied()

        # Preserve only anonymous game-total statistics (no per-account rows,
        # dates, aliases or links). Other players and unclaimed bare nicknames
        # are not included even if their spelling happens to match.
        for row in conn.execute("SELECT game,COUNT(*) AS n,COALESCE(SUM(points),0) AS total FROM scores WHERE pseudo=? GROUP BY game",
                                (handle,)).fetchall():
            conn.execute("""INSERT INTO deleted_game_totals(game,games_played,total_points)
                 VALUES (?,?,?) ON CONFLICT(game) DO UPDATE SET
                 games_played=deleted_game_totals.games_played+excluded.games_played,
                 total_points=deleted_game_totals.total_points+excluded.total_points""",
                         (row["game"], row["n"], row["total"]))
        conn.execute("DELETE FROM scores WHERE pseudo=?", (handle,))
        conn.execute("DELETE FROM legacy_score_transfers WHERE target_handle=?", (handle,))

        session_ids, party_ids = _sessions(conn, handle)
        av_codes = _close_relational_rooms(conn, handle)
        _close_json_rooms(conn, handle, party_ids, av_codes)
        _erase_wallets(conn, handle, now)
        _erase_reports(conn, handle, now)
        _redact_admin_logs(conn, handle)
        for sql in (
            "DELETE FROM friendships WHERE first_handle=? OR second_handle=? OR sender=?",
            "DELETE FROM party_invites WHERE recipient=? OR sender=?",
            "DELETE FROM player_blocks WHERE blocker=? OR blocked=?",
            "DELETE FROM mobile_pairings WHERE handle=?",
            "DELETE FROM admin_player_links WHERE player_pseudo=?",
            "DELETE FROM admin_player_notes WHERE LOWER(pseudo)=LOWER(?)",
            "DELETE FROM admin_blocked_pseudos WHERE LOWER(pseudo)=LOWER(?)",
        ):
            conn.execute(sql, tuple(handle for _ in range(sql.count("?"))))
        for sid in session_ids:
            conn.execute("DELETE FROM web_sessions WHERE sid=?", (sid,))
        conn.execute("INSERT INTO deleted_player_handles(handle_digest,completed_day) VALUES (?,?)",
                     (handle_digest(conn, handle), now[:10]))
        conn.execute("DELETE FROM player_accounts WHERE handle=?", (handle,))
        conn.execute("INSERT INTO admin_logs(id,actor,action,details,created_at) VALUES (?,?,?,?,?)",
                     (secrets.token_hex(16), "system", "player_account_erased",
                      "Suppression authentifiée; compte et liens retirés.", now))
    # Context manager committed successfully. No plaintext secrets or player
    # names enter the new receipt or audit event.

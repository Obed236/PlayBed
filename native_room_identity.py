"""Private native room seats: only a verified browser proof or account owns a seat."""
from flask import abort, session
from database import db_connection

import guest_identity

PREFIX = "guest-proof:"


def identity(legacy_key):
    if session.get("handle"):
        return "account:" + session["handle"]
    guest = guest_identity.current_guest()
    if guest:
        return PREFIX + guest["id"]
    abort(401)


def begin_sqlite_write(conn):
    """Acquire the SQLite write lock once; PostgreSQL uses row locks."""
    if not conn.postgres and not conn.connection.in_transaction:
        conn.execute("BEGIN IMMEDIATE")


def fence_write(conn, key):
    """Serialize a guest mutation against claim/logout before the room lock.

    Match Party's existing guest→SID order on PostgreSQL; SQLite acquires its
    single write lock before reading either row. Account and test-only
    historical identities retain their established transactions.
    """
    if not key.startswith(PREFIX):
        return
    from party import guest_proof
    cached=guest_identity.current_guest()
    begin_sqlite_write(conn)
    live=guest_proof(conn)
    if (not cached or not live or key != PREFIX+live["id"]
            or cached["pseudo"] != live["pseudo"]):
        abort(403)


def member_index(room, key, legacy_key):
    for index, player in enumerate(room["players"]):
        if player["id"] == key:
            if key.startswith(PREFIX):
                guest = guest_identity.current_guest()
                if not guest or key != PREFIX + guest["id"]:
                    return None
                # Renaming the profile does not bypass moderation of the
                # original alias frozen at admission in an active room.
                if player["name"].casefold() != guest["pseudo"].casefold():
                    with db_connection() as conn:
                        if guest_identity._blocked(conn, player["name"].casefold()):
                            abort(403)
            return index
    # Preserve pre-release solo/local matches only in their original session.
    # A guest restart clears this session and the old random seat token.
    if room["mode"] in ("solo", "local") and key.startswith(PREFIX):
        old = session.get(legacy_key)
        if isinstance(old, str) and old:
            return next((i for i, p in enumerate(room["players"]) if p["id"] == "guest:" + old), None)
    return None


def label(player, key=None, mode=None):
    if player["id"].startswith(PREFIX):
        return guest_identity.display_alias(player["name"])
    # Historic private offline seats keep their previous own-player label.
    if key and mode in ("solo", "local") and key.startswith(PREFIX) and player["id"].startswith("guest:"):
        return guest_identity.display_alias(player["name"])
    return guest_identity.local_player_label(player, key, mode)


def playable_name(fallback):
    return session.get("handle") or guest_identity.guest_pseudo() or fallback



def duplicate_guest_alias(room, name, key):
    # Two distinct guest proofs may own the same alias on the platform, but
    # identical labels at the same table make the turn/role ambiguous.
    return key.startswith(PREFIX) and any(
        p["id"].startswith(PREFIX) and p["name"].casefold() == name.casefold()
        for p in room["players"]
    )

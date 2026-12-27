"""Class mutations share guest proof -> SID -> room lock ordering."""
from flask import abort, request, session
import guest_identity
from party import guest_proof


def begin(conn):
    if not conn.postgres and not conn.connection.in_transaction:
        conn.execute("BEGIN IMMEDIATE")
    if guest_identity.TOKEN_KEY in session and not session.get("handle"):
        cached=guest_identity.current_guest()
        live=guest_proof(conn)
        if not cached or not live or cached["id"]!=live["id"] or cached["pseudo"]!=live["pseudo"]:
            abort(403)


def room_lock(conn,code):
    begin(conn)
    suffix=" FOR UPDATE" if conn.postgres else ""
    return conn.execute("SELECT * FROM av_rooms WHERE code=?"+suffix,(code,)).fetchone()


def member_token(code):
    memberships=session.get("av_memberships",{})
    return memberships.get(code) if isinstance(memberships,dict) else None


def members(conn,code):
    return conn.execute("SELECT * FROM av_players WHERE room_code=? ORDER BY player_order",(code,)).fetchall()


def authorized_member(conn,code,players):
    token=member_token(code)
    member=next((p for p in players if p["player_token"]==token),None)
    if not member:
        abort(403)
    if guest_identity.TOKEN_KEY in session and not session.get("handle"):
        old=member["name"].casefold().removeprefix("@").removesuffix(" (invité)")
        if guest_identity._blocked(conn,old):
            abort(403)
    return member


def fresh_turn(room):
    """A submitted action belongs to the prompt/turn shown in its form."""
    if session.get("handle") or guest_identity.TOKEN_KEY in session:
        return request.form.get("av_turn")==room["updated_at"]
    # Only the historical engine fixture has neither real identity.
    return True


def requested_level(mode):
    return {"classic":0,"daring":1,"very_daring":2}.get(mode,-1)


def save_preference(conn,code,token,level,now):
    conn.execute("DELETE FROM av_preferences WHERE player_token=?",(token,))
    conn.execute("INSERT INTO av_preferences(player_token,room_code,daring,created_at) VALUES (?,?,?,?)",(token,code,max(0,min(2,level)),now))

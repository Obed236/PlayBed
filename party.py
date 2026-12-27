"""Solo ou zéro, un écran commun et une manette par session."""
from party_games import begin, snapshot, ALL_GAMES, PARTY_GAMES
from party_social_games import valid_strokes, settle_social
from party_group_games import group_action, group_review_remaining
from party_extra_games import extra_action
import hashlib
import hmac
import json
import re
import secrets
import time
from datetime import datetime, timezone

from flask import Blueprint, abort, current_app, jsonify, redirect, render_template, request, session, url_for
from werkzeug.exceptions import TooManyRequests
import guest_identity
import identity_policy
import qrcode
from io import BytesIO
from qrcode.image.svg import SvgPathFillImage

from core import clean_pseudo, current_pseudo
from database import db_connection

party = Blueprint("party", __name__, url_prefix="/party")
CAPACITY = 25
GUEST_GAMES = frozenset(PARTY_GAMES)
CODE_RE = re.compile(r"[ABCDEFGHJKLMNPQRSTUVWXYZ23456789]{6}")
CLASS_RE = re.compile(r"C[0-9]{4}")


def csrf_token():
    if "party_csrf" not in session:
        session["party_csrf"] = secrets.token_urlsafe(24)
    return session["party_csrf"]


def require_csrf():
    expected = session.get("party_csrf")
    supplied = request.headers.get("X-Party-Token") or request.form.get("party_token", "")
    if not expected or not hmac.compare_digest(expected.encode(), supplied.encode()):
        abort(403)


def guest_open(room):
    return ("classroom" not in room and room.get("game") in GUEST_GAMES
            and isinstance(room.get("guest_nonce"), str) and len(room["guest_nonce"]) == 43)


def guest_key(room, guest):
    if not guest or not guest_open(room):
        return None
    # Stable for the verified proof and room generation, never sent to client.
    secret = current_app.secret_key
    if isinstance(secret, str):
        secret = secret.encode()
    return "guest:" + hmac.new(secret, ("party-seat-v1|" + room["guest_nonce"] + "|" + guest["id"]).encode(), hashlib.sha256).hexdigest()


def guest_proof(conn, lock=True):
    guest = guest_identity._read_guest(conn, guest_identity._token_id(), lock=lock)
    if guest and lock:
        # Same lock order as registration: guest proof, then server SID.
        suffix = " FOR UPDATE" if conn.postgres else ""
        row = conn.execute("SELECT expires_at FROM web_sessions WHERE sid=?" + suffix, (session.sid,)).fetchone()
        if not row or datetime.fromisoformat(row["expires_at"]) <= datetime.now(timezone.utc):
            return None
    return guest


def limit_guest(guest, action):
    # Commit attempts before looking up a code; fail closed on DB error.
    now = int(time.time())
    ip = (request.remote_addr or "unknown")[:128]
    buckets = [("proof|"+guest["id"], 10 if action == "join" else 240)]
    if action != "read":
        # Shared-IP bounds for attempts and mutations; read quota per proof
        # avoids penalizing a classroom-sized group behind the same NAT.
        buckets.insert(0, ("ip|"+ip, 30 if action == "join" else 3000))
    limited = False
    with db_connection() as conn:
        for subject, limit in buckets:
            digest = hashlib.sha256(("party-guest-"+action+"|"+subject).encode()).hexdigest()
            row = conn.execute("""INSERT INTO security_rate_limits(bucket_key,window_start,hits) VALUES (?,?,1)
                ON CONFLICT(bucket_key) DO UPDATE SET
                window_start=CASE WHEN security_rate_limits.window_start<=? THEN excluded.window_start ELSE security_rate_limits.window_start END,
                hits=CASE WHEN security_rate_limits.window_start<=? THEN 1 WHEN security_rate_limits.hits>=? THEN security_rate_limits.hits ELSE security_rate_limits.hits+1 END
                RETURNING hits""", (digest, now, now-60, now-60, limit+1)).fetchone()
            limited |= int(row["hits"]) > limit
    if limited:
        raise TooManyRequests(retry_after=60)


def invite_page(code, error="", status=200):
    # This generic page does not load any room; code knowledge is not membership.
    guest = guest_identity.current_guest()
    fresh = not session.get("handle") and guest_identity.TOKEN_KEY not in session
    needs_alias = bool(guest and guest_identity.alias_required(guest))
    if fresh or needs_alias:
        session.setdefault("social_token", secrets.token_urlsafe(24))
    return render_template("party_invite.html", code=code, guest=guest and guest["pseudo"], fresh=fresh,
                           needs_alias=needs_alias, error=error, party_token=csrf_token()), status



@party.app_context_processor
def guest_title_context():
    return {"guest_party_slugs": frozenset("party-" + slug for slug in GUEST_GAMES)}


@party.after_request
def private(response):
    response.headers["Cache-Control"] = "private, no-store"
    response.headers["X-Robots-Tag"] = "noindex, nofollow"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response


def page(code="", role="", error="", status=200, room=None):
    return render_template("party.html", code=code, role=role, error=error,
                           pseudo=current_pseudo(), party_games=PARTY_GAMES, classroom=code[1:] if len(code)==5 else "",
                           guest_games=GUEST_GAMES, guest_invites=bool(room and guest_open(room)), party_token=csrf_token()), status


def identity():
    if "party_id" not in session:
        session["party_id"] = secrets.token_urlsafe(24)
    return session["party_id"]


def load(conn, code, write=False, lock_existing=False):
    if write and not conn.postgres:
        conn.execute("BEGIN IMMEDIATE")
    lock = " FOR UPDATE" if (write or lock_existing) and conn.postgres else ""
    row = conn.execute("SELECT state, expires_at FROM party_rooms WHERE code = ?" + lock,
                       (code,)).fetchone()
    if not row or row["expires_at"] <= time.time():
        return None
    return json.loads(row["state"])


def save(conn, code, room):
    conn.execute("UPDATE party_rooms SET state = ? WHERE code = ?", (json.dumps(room), code))


def member_key(room, guest=None):
    if guest_open(room):
        return "account:" + session["handle"] if session.get("handle") else guest_key(room, guest or guest_identity.current_guest())
    if "classroom" in room:
        # Classes retain their separate random seat tokens and creator rights.
        if guest_identity.TOKEN_KEY in session and not session.get("handle") and not (guest or guest_identity.current_guest()):
            return None
        return session.get("av_memberships", {}).get(room["classroom"])
    if guest_identity.TOKEN_KEY in session and not session.get("handle"):
        return None
    return session.get("party_id")


def role_of(room, guest=None):
    key = member_key(room, guest)
    if not key:
        return ""
    if key == room["host"]:
        return "captain" if "classroom" in room else "host"
    return "player" if key in room["players"] else ""


@party.get("")
def home():
    return page()


@party.post("/create")
def create():
    game = request.form.get("game", "solo")
    if game not in ALL_GAMES:
        abort(400)
    guest=guest_identity.current_guest()
    verified=bool(session.get("handle") or guest)
    # Older rooms keep their original admission policy until expiry. Every
    # newly created public room by a real player has proof-scoped admission.
    if verified:
        require_csrf()
    elif request.form.get("guest_invites") == "1":
        abort(403)
    if guest:
        limit_guest(guest,"join")
    room = dict(game=game, host=identity(), players={}, turn=0, deadline=0, votes={}, match=1)
    if verified and game not in PARTY_GAMES:
        return page(error="Ce jeu Party n’est plus disponible.", status=400)
    if verified:
        room.update(guest_nonce=secrets.token_urlsafe(32), started_once=False)
    now = int(time.time())
    with db_connection() as conn:
        if guest:
            guest_identity._begin_write(conn)
            guest=guest_proof(conn)
            if not guest or guest_identity.alias_required(guest):
                abort(403)
            room.update(host=guest_key(room,guest), guest_host_name=guest["pseudo"])
        elif session.get("handle"):
            room["host"]="account:"+session["handle"]
        conn.execute("DELETE FROM party_invites WHERE code IN (SELECT code FROM party_rooms WHERE expires_at <= ?)", (now,))
        conn.execute("DELETE FROM party_rooms WHERE expires_at <= ?", (now,))
        for _ in range(5):
            code = "".join(secrets.choice("ABCDEFGHJKLMNPQRSTUVWXYZ23456789") for _ in range(6))
            result = conn.execute(
                "INSERT INTO party_rooms(code,state,expires_at) VALUES (?,?,?) ON CONFLICT DO NOTHING",
                (code, json.dumps(room), now + 7200))
            if result.rowcount:
                return redirect(url_for("party.room_page", code=code))
    abort(503)


@party.get("/invite/<code>")
def invite(code):
    if not CODE_RE.fullmatch(code):
        abort(404)
    return invite_page(code)


@party.post("/invite/join")
def guest_join():
    require_csrf()
    code = request.form.get("code", "").strip().upper()
    guest = guest_identity.current_guest()
    if not guest or not CODE_RE.fullmatch(code):
        abort(403)
    limit_guest(guest, "join")
    with db_connection() as conn:
        guest_identity._begin_write(conn)
        guest = guest_proof(conn)
        if not guest:
            abort(403)
        room = load(conn, code, lock_existing=True)
        if not room or not guest_open(room):
            return invite_page(code, "Salon indisponible.", 409)
        key = guest_key(room, guest)
        if key == room["host"]:
            return redirect(url_for("party.room_page", code=code))
        if key in room["players"] and guest_identity._blocked(conn, room["players"][key]["name"]):
            abort(403)
        if key not in room["players"]:
            if guest_identity.alias_required(guest):
                return invite_page(code, "Choisis ton pseudo avant de rejoindre un nouveau salon.", 409)
            if room.get("started_once") or room["turn"] or len(room["players"]) >= CAPACITY:
                return invite_page(code, "Salon indisponible.", 409)
            if any(p["name"].casefold().removeprefix("@") == guest["pseudo"] for p in room["players"].values()):
                return invite_page(code, "Ce pseudo est déjà utilisé. Choisis un autre pseudo dans ton profil invité.", 409)
            room["players"][key] = dict(name=guest["pseudo"], score=0, avatar=None)
            save(conn, code, room)
    return redirect(url_for("party.room_page", code=code))


@party.get("/<code>")
def room_page(code):
    if len(code) != 6:
        abort(404)
    with db_connection() as conn:
        room = load(conn, code)
    if identity_policy.is_guest():
        if not room or not guest_open(room) or role_of(room) not in {"player","host"}:
            return redirect(url_for("party.invite", code=code)) if CODE_RE.fullmatch(code) else abort(404)
    if not room:
        return page(error="Salon introuvable ou expiré.", status=404)
    return page(code, role_of(room), room=room)


@party.post("/join")
def join():
    code = request.form.get("code", "").strip().upper()
    if len(code) != 6:
        abort(404)
    if identity_policy.is_guest():
        return guest_join()
    name = session.get("handle") or clean_pseudo(request.form.get("name"))
    with db_connection() as conn:
        room = load(conn, code, True)
        if not room:
            return page(error="Vérifie le code du salon.", status=404)
        if guest_open(room):
            require_csrf()
            if not session.get("handle"):
                abort(403)
        players = room["players"]
        if not role_of(room):
            if room.get("started_once") or room["turn"] or len(players) >= CAPACITY:
                return page(error="La partie a commencé ou le salon est complet.", status=409)
            if not name or conn.execute(
                "SELECT 1 FROM admin_blocked_pseudos WHERE LOWER(pseudo) = LOWER(?)", (name,)
            ).fetchone():
                return page(code, error="Choisis un autre pseudo.", status=400)
            if any((p["name"].casefold().removeprefix("@") == name.casefold().removeprefix("@") if guest_open(room) else p["name"].casefold() == name.casefold()) for p in players.values()):
                return page(code, error="Ce pseudo est déjà pris.", status=409)
            players[member_key(room) if guest_open(room) else identity()] = dict(name=name, score=0, avatar=session.get("avatar"))
            save(conn, code, room)
    return redirect(url_for("party.room_page", code=code))


@party.get("/<code>/qr")
def qr(code):
    with db_connection() as conn:
        room = load(conn, code)
    if not room or role_of(room) != "host":
        abort(403)
    image = qrcode.make(url_for("party.invite" if guest_open(room) else "party.room_page", code=code, _external=True),
                        image_factory=SvgPathFillImage)
    buffer = BytesIO()
    image.save(buffer)
    return buffer.getvalue(), 200, {"Content-Type": "image/svg+xml"}


@party.route("/<code>/state", methods=["GET", "POST"])
def state(code):
    write = request.method == "POST"
    is_guest = identity_policy.is_guest()
    guest = guest_identity.current_guest() if is_guest else None
    if is_guest:
        if not guest or not (CODE_RE.fullmatch(code) or CLASS_RE.fullmatch(code)):
            abort(403)
        if write:
            require_csrf()
        limit_guest(guest, "state" if write else "read")
    with db_connection() as conn:
        if is_guest:
            if write:
                guest_identity._begin_write(conn)
            guest = guest_proof(conn, lock=write)
            if not guest:
                abort(403)
        room = load(conn, code, write and not is_guest, lock_existing=is_guest and write)
        if not room or (is_guest and not guest_open(room) and not (CLASS_RE.fullmatch(code) and room.get("classroom")==code[1:])):
            abort(404)
        if write and guest_open(room):
            require_csrf()
        role = role_of(room, guest)
        if not role:
            abort(404 if is_guest else 403)
        now = time.time()
        room.setdefault("game", "solo")
        key = member_key(room, guest)
        if is_guest:
            seat=room["players"].get(key)
            name=(seat["name"] if seat else room.get("guest_host_name","")).removesuffix(" (invité)")
            if not name or guest_identity._blocked(conn,name):
                abort(403)
        view = snapshot(room, now, key)
        if guest_open(room):
            view["admission_closed"] = bool(room.get("started_once"))
        if not write:
            return jsonify(view)
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            abort(400)
        if (data.get("match"), data.get("turn")) != (room["match"], room["turn"]):
            return jsonify(view), 409
        action = data.get("action")
        players = room["players"]
        group_status = group_action(room, view, key, role, action, data, now)
        if group_status is None:
            group_status = extra_action(room, view, key, role, action, data, now)
        if group_status is not None:
            if group_status == 400:
                abort(400)
            if group_status != 200:
                return jsonify(view), group_status
        elif action == "draw" and role == "player":
            if room["game"] != "dessin" or view["phase"] != "vote" or not view.get("can_draw"):
                return jsonify(view), 409
            strokes = data.get("strokes")
            if not valid_strokes(strokes):
                abort(400)
            room["social"]["strokes"] = strokes
            room["votes"][key] = 0
            room["deadline"] = now + 25
        elif action == "vote" and role in ("player", "captain"):
            number = data.get("number")
            if type(number) is not int or not 1 <= number <= len(view["options"]) or number == view["banned"]:
                abort(400)
            if view["phase"] != "vote" or view["mine"] or not view["can_vote"]:
                return jsonify(view), 409
            room["votes"][key] = number
            if room["game"] == "indices":
                room["social"]["times"][key] = max(0, room["deadline"] - now)
            if room["game"] in ("feu", "pile"):
                challenge = room["challenge"]
                challenge["times"][key] = now - challenge["start"] - challenge["signal"]
        elif action == "next" and role in ("host", "captain"):
            if view["phase"] == "vote" or len(players) < view["minimum"] or group_review_remaining(room, now) > 0:
                return jsonify(view), 409
            # Le score de la manche reste calculé à la lecture jusqu'au tour suivant.
            replay = view["phase"] == "end"
            for player, row in zip(players.values(), view["players"]):
                player["out"] = False if replay else row.get("out", False)
                player["score"] = 0 if replay else row["score"]
            if room["turn"]:
                settle_social(room)
            room.update(turn=0 if replay else room["turn"] + 1,
                        match=room["match"] + int(replay), votes={}, deadline=0)
            if not replay:
                if guest_open(room):
                    room["started_once"] = True
                begin(room, now)
                conn.execute("DELETE FROM party_invites WHERE code=?", (code,))
        else:
            abort(403)
        save(conn, code, room)
        result = snapshot(room, now, key)
        if guest_open(room):
            result["admission_closed"] = bool(room.get("started_once"))
        return jsonify(result)

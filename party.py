"""Solo ou zéro, un écran commun et une manette par session."""
from party_games import begin, snapshot, ALL_GAMES, PARTY_GAMES
from party_social_games import valid_strokes, settle_social
from party_group_games import group_action
from party_extra_games import extra_action
import json
import secrets
import time

from flask import Blueprint, abort, jsonify, redirect, render_template, request, session, url_for
import qrcode
from io import BytesIO
from qrcode.image.svg import SvgPathFillImage

from core import clean_pseudo, current_pseudo
from database import db_connection
import room_moderation as moderation
from party_moderation import participants, moderated_view

party = Blueprint("party", __name__, url_prefix="/party")
CAPACITY = 25


@party.after_request
def private(response):
    response.headers["Cache-Control"] = "private, no-store"
    response.headers["X-Robots-Tag"] = "noindex"
    return response


def page(code="", role="", error="", status=200):
    return render_template("party.html", code=code, role=role, error=error,
                           pseudo=current_pseudo(), party_games=PARTY_GAMES,
                           moderation_csrf=moderation.csrf_token() if role else "",
                           classroom=code[1:] if len(code)==5 else ""), status


def identity():
    if "party_id" not in session:
        session["party_id"] = secrets.token_urlsafe(24)
    return session["party_id"]


def load(conn, code, write=False):
    if write and not conn.postgres:
        conn.execute("BEGIN IMMEDIATE")
    lock = " FOR UPDATE" if write and conn.postgres else ""
    row = conn.execute("SELECT state, expires_at FROM party_rooms WHERE code = ?" + lock,
                       (code,)).fetchone()
    if not row or row["expires_at"] <= time.time():
        return None
    return json.loads(row["state"])


def save(conn, code, room):
    conn.execute("UPDATE party_rooms SET state = ? WHERE code = ?", (json.dumps(room), code))


def member_key(room):
    if "classroom" in room:
        return session.get("av_memberships", {}).get(room["classroom"])
    return session.get("party_id")


def role_of(room):
    key = member_key(room)
    if key == room["host"]:
        return "captain" if "classroom" in room else "host"
    return "player" if key in room["players"] else ""


@party.app_context_processor
def evidence_helpers():
    return {"moderation_drawing": moderation.drawing_evidence,
            "moderation_drawing_prefix": moderation.DRAWING_PREFIX}


@party.get("")
def home():
    return page()


@party.post("/create")
def create():
    game = request.form.get("game", "solo")
    if game not in ALL_GAMES:
        abort(400)
    room = dict(game=game, host=identity(), host_name=session.get("handle"), players={}, turn=0, deadline=0, votes={}, match=1)
    now = int(time.time())
    with db_connection() as conn:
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


@party.get("/<code>")
def room_page(code):
    if len(code) != 6:
        abort(404)
    with db_connection() as conn:
        room = load(conn, code)
    if not room:
        return page(error="Salon introuvable ou expiré.", status=404)
    return page(code, role_of(room))


@party.post("/join")
def join():
    code = request.form.get("code", "").strip().upper()
    if len(code) != 6:
        abort(404)
    name = session.get("handle") or clean_pseudo(request.form.get("name"))
    with db_connection() as conn:
        room = load(conn, code, True)
        if not room:
            return page(error="Vérifie le code du salon.", status=404)
        players = room["players"]
        if not role_of(room):
            if room["turn"] or len(players) >= CAPACITY:
                return page(error="La partie a commencé ou le salon est complet.", status=409)
            if not name or conn.execute(
                "SELECT 1 FROM admin_blocked_pseudos WHERE LOWER(pseudo) = LOWER(?)", (name,)
            ).fetchone():
                return page(code, error="Choisis un autre pseudo.", status=400)
            if any(moderation.blocked_pair(conn,name,other) for other in participants(room)):
                return page(error="Impossible de rejoindre ce salon.",status=409)
            if any(p["name"].casefold() == name.casefold() for p in players.values()):
                return page(code, error="Ce pseudo est déjà pris.", status=409)
            players[identity()] = dict(name=name, score=0, avatar=session.get("avatar"))
            save(conn, code, room)
    return redirect(url_for("party.room_page", code=code))


@party.get("/<code>/qr")
def qr(code):
    with db_connection() as conn:
        room = load(conn, code)
    if not room or role_of(room) != "host":
        abort(403)
    image = qrcode.make(url_for("mobile_links.invitation", game="party", code=code, _external=True, _scheme="https"),
                        image_factory=SvgPathFillImage)
    buffer = BytesIO()
    image.save(buffer)
    return buffer.getvalue(), 200, {"Content-Type": "image/svg+xml"}


@party.route("/<code>/state", methods=["GET", "POST"])
def state(code):
    write = request.method == "POST"
    with db_connection() as conn:
        room = load(conn, code, write)
        if not room:
            abort(404)
        role = role_of(room)
        if not role:
            abort(403)
        now = time.time()
        room.setdefault("game", "solo")
        key=member_key(room)
        me=session.get("handle")
        view = snapshot(room, now, key)
        public, reportable = moderated_view(conn,room,view,key,me)
        if not write:
            return jsonify(public)
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            abort(400)
        if (data.get("match"), data.get("turn")) != (room["match"], room["turn"]):
            return jsonify(public), 409
        action = data.get("action")
        if action=="moderate":
            moderation.require_csrf(data.get("csrf"))
            operation=data.get("operation")
            other=data.get("target")
            if other not in participants(room) or not moderation.account(me) or other==me:
                abort(400)
            event=data.get("content_id")
            if event is not None:
                if operation!="report" or not isinstance(event,str) or event not in reportable or reportable[event]["name"]!=other:
                    abort(400)
                reason=reportable[event]["reason"]
                fingerprint=f"{room['match']}:{room['turn']}:{room.get('extra_party',{}).get('stage',0)}:{event}"
            else:
                reason=moderation.report_reason("PlayBed Party","Comportement d’un joueur")
                fingerprint="behavior"
            message=moderation.action(conn,me,other,operation,"party:"+code+":"+room["host"],fingerprint,reason)
            public,_=moderated_view(conn,room,view,key,me)
            public["moderation_message"]=message
            return jsonify(public)
        players = room["players"]
        group_status = group_action(room, view, member_key(room), role, action, data, now)
        if group_status is None:
            group_status = extra_action(room, view, member_key(room), role, action, data, now)
        if group_status is not None:
            if group_status == 400:
                abort(400)
            if group_status != 200:
                return jsonify(public), group_status
        elif action == "draw" and role == "player":
            if room["game"] != "dessin" or view["phase"] != "vote" or not view.get("can_draw"):
                return jsonify(public), 409
            strokes = data.get("strokes")
            if not valid_strokes(strokes):
                abort(400)
            room["social"]["strokes"] = strokes
            room["votes"][member_key(room)] = 0
            room["deadline"] = now + 25
        elif action == "vote" and role in ("player", "captain"):
            number = data.get("number")
            if type(number) is not int or not 1 <= number <= len(view["options"]) or number == view["banned"]:
                abort(400)
            if view["phase"] != "vote" or view["mine"] or not view["can_vote"]:
                return jsonify(public), 409
            key = member_key(room)
            room["votes"][key] = number
            if room["game"] == "indices":
                room["social"]["times"][key] = max(0, room["deadline"] - now)
            if room["game"] in ("feu", "pile"):
                challenge = room["challenge"]
                challenge["times"][key] = now - challenge["start"] - challenge["signal"]
        elif action == "next" and role in ("host", "captain"):
            if view["phase"] == "vote" or len(players) < view["minimum"]:
                return jsonify(public), 409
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
                begin(room, now)
                conn.execute("DELETE FROM party_invites WHERE code=?", (code,))
        else:
            abort(403)
        save(conn, code, room)
        public,_=moderated_view(conn,room,snapshot(room,now,key),key,me)
        return jsonify(public)

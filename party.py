"""Solo ou zéro, un écran commun et une manette par session."""
from collections import Counter
import json
import secrets
import time

from flask import Blueprint, abort, jsonify, redirect, render_template, request, session, url_for
import qrcode
from io import BytesIO
from qrcode.image.svg import SvgPathFillImage

from core import clean_pseudo, current_pseudo
from database import db_connection

party = Blueprint("party", __name__, url_prefix="/party")
ROUNDS = 5
DURATION = 20
CAPACITY = 12


@party.after_request
def private(response):
    response.headers["Cache-Control"] = "private, no-store"
    response.headers["X-Robots-Tag"] = "noindex"
    return response


def page(code="", role="", error="", status=200):
    return render_template("party.html", code=code, role=role, error=error,
                           pseudo=current_pseudo()), status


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


def role_of(room):
    key = session.get("party_id")
    if key == room["host"]:
        return "host"
    return "player" if key in room["players"] else ""


@party.get("")
def home():
    return page()


@party.post("/create")
def create():
    room = dict(host=identity(), players={}, turn=0, deadline=0, votes={}, match=1)
    now = int(time.time())
    with db_connection() as conn:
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
    with db_connection() as conn:
        room = load(conn, code)
    if not room:
        return page(error="Salon introuvable ou expiré.", status=404)
    return page(code, role_of(room))


@party.post("/join")
def join():
    code = request.form.get("code", "").strip().upper()
    name = clean_pseudo(request.form.get("name"))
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
            if any(p["name"].casefold() == name.casefold() for p in players.values()):
                return page(code, error="Ce pseudo est déjà pris.", status=409)
            players[identity()] = dict(name=name, score=0)
            save(conn, code, room)
    return redirect(url_for("party.room_page", code=code))


@party.get("/<code>/qr")
def qr(code):
    with db_connection() as conn:
        room = load(conn, code)
    if not room or role_of(room) != "host":
        abort(403)
    image = qrcode.make(url_for("party.room_page", code=code, _external=True),
                        image_factory=SvgPathFillImage)
    buffer = BytesIO()
    image.save(buffer)
    return buffer.getvalue(), 200, {"Content-Type": "image/svg+xml"}


def snapshot(room, now):
    players, votes = room["players"], room["votes"]
    turn = room["turn"]
    phase = "lobby"
    if turn:
        phase = "vote"
        if now >= room["deadline"] or len(votes) == len(players):
            phase = "end" if turn == ROUNDS else "reveal"
    counts = Counter(votes.values())
    rows = []
    for key, player in players.items():
        row = dict(player, ready=key in votes, me=key == session.get("party_id"))
        if phase in ("reveal", "end"):
            number = votes.get(key)
            gain = number if number and counts[number] == 1 else 0
            row.update(number=number, gain=gain, score=player["score"] + gain)
        rows.append(row)
    return dict(phase=phase, turn=turn, rounds=ROUNDS, match=room["match"],
                left=max(0, room["deadline"] - now), players=rows,
                maximum=9 if len(players) > 6 else 6,
                mine=votes.get(session.get("party_id")))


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
        view = snapshot(room, now)
        if not write:
            return jsonify(view)
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            abort(400)
        if (data.get("match"), data.get("turn")) != (room["match"], room["turn"]):
            return jsonify(view), 409
        action = data.get("action")
        players = room["players"]
        if action == "vote" and role == "player":
            number = data.get("number")
            if type(number) is not int or not 1 <= number <= view["maximum"]:
                abort(400)
            if view["phase"] != "vote" or view["mine"]:
                return jsonify(view), 409
            room["votes"][session["party_id"]] = number
        elif action == "next" and role == "host":
            if view["phase"] == "vote" or len(players) < 2:
                return jsonify(view), 409
            # Le score de la manche reste calculé à la lecture jusqu'au tour suivant.
            replay = view["phase"] == "end"
            for player, row in zip(players.values(), view["players"]):
                player["score"] = 0 if replay else row["score"]
            room.update(turn=0 if replay else room["turn"] + 1,
                        match=room["match"] + int(replay), votes={}, deadline=now + DURATION)
        else:
            abort(403)
        save(conn, code, room)
        return jsonify(snapshot(room, now))

"""Private, server-authoritative Ludo rooms."""
import hmac
from itertools import permutations
import json
import re
import secrets
import time

from flask import Blueprint, abort, g, jsonify, redirect, render_template, request, session, url_for

import identity_policy
import guest_identity
from core import clean_pseudo, current_pseudo
from database import db_connection
from ludo_engine import Ludo, FINISH, TRACK_STEPS, RULES_VERSION

ludo = Blueprint("ludo", __name__, url_prefix="/ludo")
ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
LIFETIME = 8 * 3600
START_DELAY = 3
PALETTES = tuple(permutations(range(4)))


def identity():
    if session.get("handle"):
        return "account:" + session["handle"]
    if "ludo_id" not in session:
        session["ludo_id"] = secrets.token_urlsafe(24)
    return "guest:" + session["ludo_id"]


def token():
    if "ludo_token" not in session:
        session["ludo_token"] = secrets.token_urlsafe(24)
    return session["ludo_token"]


@ludo.before_request
def csrf():
    if request.method == "POST":
        expected = session.get("ludo_token")
        supplied = request.headers.get("X-Ludo-Token") or request.form.get("token", "")
        if not expected or not hmac.compare_digest(expected.encode(), supplied.encode()):
            abort(403)


@ludo.after_request
def private(response):
    response.headers["Cache-Control"] = "private, no-store"
    response.headers["X-Robots-Tag"] = "noindex, nofollow"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response


def valid_code(value):
    return isinstance(value, str) and re.fullmatch(r"[0-9]{5}|[" + ALPHABET + "]{8}", value) is not None


def load(conn, code, write=False):
    if not valid_code(code):
        return None
    if write and not conn.postgres:
        conn.execute("BEGIN IMMEDIATE")
    lock = " FOR UPDATE" if write and conn.postgres else ""
    row = conn.execute("SELECT state,expires_at FROM ludo_rooms WHERE code=?" + lock, (code,)).fetchone()
    return json.loads(row["state"]) if row and row["expires_at"] > time.time() else None


def save(conn, code, room):
    conn.execute("UPDATE ludo_rooms SET state=?,expires_at=? WHERE code=?",
                 (json.dumps(room), int(time.time()) + LIFETIME, code))


def engine(room):
    data = room["game"]
    game = Ludo(len(room["players"]), rules_version=room.get("rules_version", 1))
    for key in ("pieces", "turn", "die", "winner"):
        setattr(game, key, data[key])
    game.ranking = data.get("ranking", [game.winner] if game.winner is not None else [])
    return game


def save_engine(room, game):
    room["game"] = dict(pieces=game.pieces, turn=game.turn, die=game.die, winner=game.winner, ranking=game.ranking)


def start(room):
    # Keep active games unchanged; new games and rematches use the latest rules.
    room["rules_version"] = RULES_VERSION
    room["events"] = []
    if room["rules_version"] >= 2:
        previous = room.get("palette")
        options = [p for p in PALETTES if not previous or all(a != b for a,b in zip(p,previous))]
        room["palette"] = list(secrets.choice(options))
    save_engine(room, Ludo(len(room["players"]), rules_version=room["rules_version"]))
    room.update(last_die=0, message="La partie commence.", wins=room.get("wins", [0] * len(room["players"])),
                start_at=time.time()+START_DELAY if room["mode"] == "online" else 0)


def perform_move(room, game, index, name):
    event = game.move(index)
    room["message"] = f"{name} avance son pion {index + 1}."
    if event["captured"]:
        room["message"] = f"{name} capture {len(event['captured'])} pion(s) et rejoue."
    if game.rules_version >= 3 and event["target"] == game.finish and game.turn == event["seat"] and not event.get("rank"):
        room["message"] = f"{name} amène un pion au centre et rejoue."
    if event.get("rank"):
        room["message"] = f"{name} termine à la place {event['rank']}."
    if game.winner is not None:
        room["wins"][game.winner] += 1
        room["message"] = f"{room['players'][game.winner]['name']} remporte la partie !"
    return event


def member(room, key):
    return next((i for i, p in enumerate(room["players"]) if p["id"] == key), None)


def view(room, key):
    index = member(room, key)
    if index is None:
        abort(403)
    game = engine(room) if room["game"] else None
    host = index == 0
    remaining_ms = max(0, int((room.get("start_at", 0) - time.time()) * 1000))
    starting = bool(game and remaining_ms > 0)
    playable = game and game.winner is None and not starting
    bot_turn = bool(playable and room["players"][game.turn]["bot"])
    can_play = bool(playable and not bot_turn and
                    (room["mode"] == "local" and host or game.turn == index))
    labels = [guest_identity.local_player_label(p, key, room["mode"]) for p in room["players"]]
    message = room["message"]
    for raw, label in zip(room["players"], labels):
        if label != raw["name"] and message.startswith(raw["name"] + " "):
            message = label + message[len(raw["name"]):]
            break
    return dict(mode=room["mode"], capacity=room["capacity"], revision=room["revision"],
                players=[dict(name=label, bot=p["bot"], avatar=p.get("avatar")) for p,label in zip(room["players"], labels)],
                you=index, host=host, started=game is not None, starting=starting, start_remaining_ms=remaining_ms,
                pieces=game.pieces if game else [],
                turn=game.turn if game else None, die=game.die if game else 0,
                last_die=room["last_die"], winner=game.winner if game else None,
                legal=game.legal() if can_play else [], can_play=can_play,
                can_bot=bool(host and bot_turn), message=message,
                wins=room.get("wins", []), finish=game.finish if game else FINISH,
                track_steps=game.track_steps if game else TRACK_STEPS,
                slots=[game.slot(i) for i in range(len(room["players"]))] if game else [],
                palette=room.get("palette", [0,1,2,3]), ranking=game.ranking if game else [], events=room.get("events", []))


def page(error="", status=200, code="", room=None, resume=False, fresh_local_launch=False):
    return render_template("ludo.html", pseudo=current_pseudo(), token=token(),
                           code=code, room=room, error=error, resume=resume,
                           fresh_local_launch=fresh_local_launch), status


def player_name():
    return session.get("handle") or identity_policy.guest_identity() or clean_pseudo(request.form.get("name")) or clean_pseudo(current_pseudo())


def player(key, name, bot=False):
    return dict(id=key, name=name, bot=bot, avatar=session.get("avatar") if not bot else None)


def guest_name_allowed(conn, name):
    return not conn.execute("SELECT 1 FROM admin_blocked_pseudos WHERE LOWER(pseudo)=LOWER(?)", (name,)).fetchone()


def unfinished_online(room):
    return room["mode"] == "online" and (room["game"] is None or room["game"]["winner"] is None)


def resumable_code(include_lobby=False):
    code = session.get("ludo_last_room")
    if not valid_code(code):
        return None
    with db_connection() as conn:
        room = load(conn, code)
    seat = member(room, identity()) if room and room["mode"] == "online" else None
    if seat is not None:
        # A player who has finished their own pawns is a spectator, even if
        # other seats are still playing for positions. Retain the room pointer
        # for a future rematch, and preserve explicit lobby access.
        if room["game"] is None:
            return code if include_lobby else None
        game = engine(room)
        finished = seat in game.ranking or all(piece == game.finish for piece in game.pieces[seat])
        return code if game.winner is None and not finished else None
    session.pop("ludo_last_room", None)
    return None


@ludo.get("")
def home():
    return page(resume=not identity_policy.is_guest() and bool(resumable_code()))


@ludo.get("/reprendre")
def resume():
    code = resumable_code(include_lobby=True)
    return redirect(url_for("ludo.room", code=code) if code else url_for("ludo.home"))


@ludo.post("/create")
def create():
    mode = request.form.get("mode")
    capacity = request.form.get("capacity", type=int)
    if mode not in ("solo", "local", "online") or capacity not in (2, 3, 4):
        abort(400)
    if identity_policy.is_guest() and mode == "online":
        return identity_policy.account_required()
    name = player_name() or ("Joueur 1" if mode != "online" else None)
    if not name:
        return page("Choisis un pseudo pour le salon.", 400)
    room = dict(mode=mode, capacity=capacity, rules_version=RULES_VERSION, players=[player(identity(), name)],
                revision=0, game=None, last_die=0, message="En attente des joueurs.")
    if mode != "online":
        for i in range(1, capacity):
            bot = mode == "solo"
            room["players"].append(player("bot:" + str(i) if bot else "local:" + str(i),
                                          ("Robot " if bot else "Joueur ") + str(i if bot else i + 1), bot))
        start(room)
        # One decorative launch for this new private local room. No identity data.
        room["launch_pending"] = True
    now = int(time.time())
    with db_connection() as conn:
        if not guest_name_allowed(conn, name):
            abort(403)
        conn.execute("DELETE FROM ludo_rooms WHERE expires_at<=?", (now,))
        # Parent rows are deleted first, the same lock order as chat/game
        # requests. SQLite may not have foreign-key cascades enabled.
        conn.execute("DELETE FROM ludo_chat WHERE expires_at<=? OR NOT EXISTS (SELECT 1 FROM ludo_rooms WHERE ludo_rooms.code=ludo_chat.code)", (now,))
        for _ in range(12):
            code = (f"{secrets.randbelow(100000):05d}" if mode == "online" else
                    "".join(secrets.choice(ALPHABET) for _ in range(8)))
            result = conn.execute("INSERT INTO ludo_rooms(code,state,expires_at) VALUES (?,?,?) ON CONFLICT DO NOTHING",
                                  (code, json.dumps(room), now + LIFETIME))
            if result.rowcount:
                if mode == "online":
                    session["ludo_last_room"] = code
                else:
                    session.pop("ludo_last_room", None)
                return redirect(url_for("ludo.room", code=code))
    abort(503)


@ludo.get("/<code>")
def room(code):
    guest = identity_policy.is_guest()
    if guest and re.fullmatch(r"[0-9]{5}", code):
        return identity_policy.account_required()
    with db_connection() as conn:
        data = load(conn, code)
    if guest and (not data or data["mode"] not in ("solo", "local") or member(data, identity()) is None):
        return identity_policy.account_required()
    if not data:
        # A guessed five-digit link does not reveal whether the room exists.
        if re.fullmatch(r"[0-9]{5}", code):
            return page(code=code)
        return page("Salon introuvable ou expiré.", 404)
    key = identity()
    if member(data, key) is None:
        if data["mode"] != "online":
            abort(404)
        return page(code=code)
    g.ludo_voice_allowed = data["mode"] == "online"
    if unfinished_online(data) and session.get("ludo_last_room") != code:
        session["ludo_last_room"] = code
    fresh_local_launch = False
    if request.method == "GET" and data["mode"] in ("solo", "local") and data.get("launch_pending") is True:
        # Consume only for the already-authorized member, under the same row
        # lock used by game actions. Two tabs cannot consume the same marker.
        # Do not change the game revision, expiry, scores or session.
        with db_connection() as conn:
            current = load(conn, code, write=True)
            if not current or current["mode"] not in ("solo", "local") or member(current, key) is None:
                return identity_policy.account_required() if guest else abort(404)
            pending_launch = current.pop("launch_pending", False) is True
            if pending_launch:
                conn.execute("UPDATE ludo_rooms SET state=? WHERE code=?", (json.dumps(current), code))
                fresh_local_launch = current["revision"] == 0
            data = current
    return page(code=code, room=view(data, key), fresh_local_launch=fresh_local_launch)


@ludo.post("/join")
def join():
    code = request.form.get("code", "").strip().upper()
    name = player_name()
    key = identity()
    with db_connection() as conn:
        room = load(conn, code, True)
        if not room or room["mode"] != "online":
            return page("Salon introuvable ou expiré.", 404)
        if member(room, key) is not None:
            if unfinished_online(room):
                session["ludo_last_room"] = code
            return redirect(url_for("ludo.room", code=code))
        if room["game"] or len(room["players"]) >= room["capacity"]:
            return page("Le salon est complet ou la partie a commencé.", 409)
        if not name or not guest_name_allowed(conn, name):
            return page("Choisis un pseudo valide.", 400, code)
        if any(p["name"].casefold() == name.casefold() for p in room["players"]):
            return page("Ce pseudo est déjà utilisé dans le salon.", 409, code)
        room["players"].append(player(key, name))
        room["revision"] += 1
        save(conn, code, room)
        session["ludo_last_room"] = code
    return redirect(url_for("ludo.room", code=code))


@ludo.route("/<code>/state", methods=["GET", "POST"])
def state(code):
    write = request.method == "POST"
    guest = identity_policy.is_guest()
    if guest and re.fullmatch(r"[0-9]{5}", code):
        return identity_policy.account_required()
    key = identity()
    with db_connection() as conn:
        room = load(conn, code, write)
        if guest and (not room or room["mode"] not in ("solo", "local") or member(room, key) is None):
            return identity_policy.account_required()
        if not room:
            abort(403 if re.fullmatch(r"[0-9]{5}", code) else 404)
        current = view(room, key)
        if not write:
            return jsonify(current)
        data = request.get_json(silent=True)
        if not isinstance(data, dict) or type(data.get("revision")) is not int:
            abort(400)
        if data["revision"] != room["revision"]:
            return jsonify(current), 409
        action = data.get("action")
        events = []
        if action == "start" and current["host"] and not current["started"] and len(room["players"]) >= 2:
            start(room)
        elif action == "rematch" and current["host"] and current["winner"] is not None:
            start(room)
        elif action in ("roll", "move", "bot") and current["started"]:
            game = engine(room)
            automated = action == "bot"
            if not (current["can_bot"] if automated else current["can_play"]):
                abort(403)
            try:
                seat = game.turn
                name = room["players"][seat]["name"]
                if action == "roll" or (automated and not game.die):
                    value = game.roll()
                    events.append(dict(kind="roll", seat=seat, value=value))
                    room["last_die"] = value
                    room["message"] = f"{name} obtient {value}." + (" Aucun coup possible." if not game.die else "")
                    active = [i for i,p in enumerate(game.pieces[seat]) if 0 <= p < game.finish]
                    # Human turns only: a non-six with one active pawn, or any result
                    # when three are home, has no choice if exactly one move is legal.
                    # Server executes the move atomically and emits roll then movement.
                    choices = game.legal() if game.turn == seat and game.die else []
                    last_pawn = sum(p == game.finish for p in game.pieces[seat]) == 3
                    if (not automated and game.rules_version >= 2 and len(choices) == 1
                            and (last_pawn or (value < 6 and len(active) == 1 and choices == active))):
                        events.append(perform_move(room, game, choices[0], name))
                else:
                    index = game.bot_choice() if automated else data.get("piece")
                    if type(index) is not int:
                        abort(400)
                    events.append(perform_move(room, game, index, name))
                save_engine(room, game)
            except ValueError:
                return jsonify(current), 409
        else:
            abort(403)
        room["revision"] += 1
        if events:
            for event in events:
                event["revision"] = room["revision"]
            room["events"] = (room.get("events", []) + events)[-24:]
        save(conn, code, room)
        return jsonify(view(room, key))


from ludo_chat import register_chat

register_chat(ludo, load, identity, member)

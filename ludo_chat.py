"""Ephemeral room text and audio-only WebRTC signaling; no media is stored."""
import base64
import hmac
import json
import os
import re
import secrets
import time
import unicodedata

from flask import abort, current_app, g, jsonify, request

from database import db_connection
import native_room_identity

TEXT_TTL = 30 * 60
VOICE_TTL = 24
SIGNAL_TTL = 45
MAX_TEXT = 280
VOICE_ID = re.compile(r"[A-Za-z0-9_-]{20,64}")


def empty_chat():
    return dict(seq=0, messages=[], voices={}, signals=[])


def load_chat(conn, code, now, player_count):
    row = conn.execute("SELECT state,expires_at FROM ludo_chat WHERE code=?", (code,)).fetchone()
    state = json.loads(row["state"]) if row and row["expires_at"] > now else empty_chat()
    state["messages"] = [m for m in state["messages"] if m["at"] > now - TEXT_TTL][-40:]
    state["voices"] = {
        index: voice for index, voice in state["voices"].items()
        if int(index) < player_count and voice["last"] > now - VOICE_TTL
    }
    active = state["voices"]
    state["signals"] = [
        s for s in state["signals"]
        if s["at"] > now - SIGNAL_TTL
        and active.get(str(s["sender"]), {}).get("id") == s["sender_id"]
        and active.get(str(s["target"]), {}).get("id") == s["target_id"]
    ][-96:]
    return state


def save_chat(conn, code, state, now):
    conn.execute(
        """INSERT INTO ludo_chat(code,state,expires_at) VALUES (?,?,?)
           ON CONFLICT(code) DO UPDATE SET state=excluded.state,expires_at=excluded.expires_at""",
        (code, json.dumps(state, ensure_ascii=False), now + TEXT_TTL),
    )


def next_id(state):
    state["seq"] += 1
    return state["seq"]


def clean_text(raw):
    if not isinstance(raw, str) or not 1 <= len(raw) <= MAX_TEXT:
        return None
    # Keep ordinary Unicode text (including joiners) but remove controls and
    # directional overrides. The browser renders messages as text, never HTML.
    text = unicodedata.normalize("NFC", raw)
    text = "".join(
        " " if char.isspace() else char
        for char in text
        if char.isspace() or unicodedata.category(char) not in {"Cc", "Cs", "Cf"}
        or char in ("\u200c", "\u200d")
    ).strip()
    return text if 1 <= len(text) <= MAX_TEXT else None


def valid_voice_id(value):
    return isinstance(value, str) and VOICE_ID.fullmatch(value) is not None


def current_voice(state, seat, supplied):
    voice = state["voices"].get(str(seat))
    return voice if valid_voice_id(supplied) and voice and hmac.compare_digest(voice["id"], supplied) else None


def public_view(room, state, seat, voice_id=None, after=0):
    active = current_voice(state, seat, voice_id)
    voices = []
    for index, voice in state["voices"].items():
        row = dict(seat=int(index), name=native_room_identity.label(room["players"][int(index)]), muted=voice["muted"])
        if active:
            row["id"] = voice["id"]
        voices.append(row)
    result = dict(you=seat, messages=state["messages"], voices=voices, voice_active=bool(active))
    if active:
        result["signals"] = [
            {key: s[key] for key in ("id", "sender", "sender_id", "kind", "payload")}
            for s in state["signals"] if s["target"] == seat and s["target_id"] == voice_id and s["id"] > after
        ]
    return result


def validated_signal(kind, payload):
    if not isinstance(payload, dict):
        return None
    if kind in ("offer", "answer"):
        sdp = payload.get("sdp")
        if not isinstance(sdp, str) or not 10 <= len(sdp) <= 12000:
            return None
        # The room supports only audio. SDP is opaque to us except to enforce
        # one permitted media section and reject video / data channels.
        lines = sdp.splitlines()
        media = [line for line in lines if line.startswith("m=")]
        if not lines or lines[0] != "v=0" or len(media) != 1 or not media[0].startswith("m=audio "):
            return None
        return {"type": kind, "sdp": sdp}
    if kind == "candidate":
        candidate = payload.get("candidate")
        mid = payload.get("sdpMid")
        line = payload.get("sdpMLineIndex")
        fragment = payload.get("usernameFragment")
        if (not isinstance(candidate, str) or not candidate.startswith("candidate:")
                or len(candidate) > 2048 or any(ord(char) < 32 for char in candidate)):
            return None
        if mid is not None and (not isinstance(mid, str) or len(mid) > 64):
            return None
        if line is not None and (type(line) is not int or line != 0):
            return None
        if mid is None and line is None:
            return None
        if fragment is not None and (not isinstance(fragment, str) or len(fragment) > 128):
            return None
        return dict(candidate=candidate, sdpMid=mid, sdpMLineIndex=line, usernameFragment=fragment)
    return None


def ice_servers(now):
    """Public STUN by default; optional short-lived coturn REST credentials."""
    def urls(env, default, prefixes):
        return [
            url for url in (part.strip() for part in os.getenv(env, default).split(","))
            if url.startswith(prefixes) and len(url) <= 300 and not any(c.isspace() for c in url)
        ][:4]

    servers = []
    stun = urls("PLAYBED_STUN_URLS", "stun:stun.l.google.com:19302", ("stun:", "stuns:"))
    if stun:
        servers.append(dict(urls=stun))
    turn = urls("PLAYBED_TURN_URLS", "", ("turn:", "turns:"))
    secret = os.getenv("PLAYBED_TURN_SECRET")
    if turn and secret:
        username = f"{now + 3600}:{secrets.token_urlsafe(16)}"
        # TURN REST authentication requires HMAC-SHA1. Never expose the shared secret.
        credential = base64.b64encode(hmac.digest(secret.encode(), username.encode(), "sha1")).decode()
        servers.append(dict(urls=turn, username=username, credential=credential))
    return servers


def cleanup_expired(now):
    # Runs in its own transaction AFTER the authenticated room write commits.
    # It never locks ludo_rooms, so it cannot invert the room -> chat lock order.
    # PostgreSQL skips rows locked by concurrent activity; SQLite uses its
    # brief database-wide write transaction. Work is bounded to 100 rows.
    with db_connection() as conn:
        lock = " FOR UPDATE SKIP LOCKED" if conn.postgres else ""
        conn.execute("""DELETE FROM ludo_chat WHERE expires_at<=? AND code IN (
            SELECT code FROM ludo_chat WHERE expires_at<=?
            ORDER BY expires_at,code LIMIT 100""" + lock + ")", (now, now))



def register_chat(blueprint, load_room, identity, member):
    @blueprint.after_request
    def clean_old_chat(response):
        if request.endpoint == "ludo.chat" and response.status_code == 200 and getattr(g, "ludo_chat_cleanup", False):
            try:
                cleanup_expired(int(time.time()))
            except Exception:
                current_app.logger.exception("Nettoyage temporaire du chat Ludo indisponible")
        return response

    @blueprint.route("/<code>/chat", methods=["GET", "POST"])
    def chat(code):
        write = request.method == "POST"
        now = int(time.time())
        key = identity()
        with db_connection() as conn:
            if write:native_room_identity.fence_write(conn,key)
            # Uses the same room lock as game actions; no game revision is
            # changed by this independent, bounded state.
            room = load_room(conn, code, write)
            if not room or room["mode"] != "online":
                abort(403 if re.fullmatch(r"[0-9]{5}", code) else 404)
            seat = member(room, key)
            if seat is None or conn.execute(
                "SELECT 1 FROM admin_blocked_pseudos WHERE LOWER(pseudo)=LOWER(?)",
                (room["players"][seat]["name"],)
            ).fetchone():
                abort(403)
            state = load_chat(conn, code, now, len(room["players"]))
            if not write:
                return jsonify(public_view(room, state, seat))

            if request.content_length is None or request.content_length > 20000:
                abort(413)
            data = request.get_json(silent=True)
            if not isinstance(data, dict):
                abort(400)
            action = data.get("action")
            voice_id = data.get("voice")
            current = current_voice(state, seat, voice_id)
            active_key = str(seat)

            if action == "message":
                text = clean_text(data.get("text"))
                if not text:
                    abort(400)
                if sum(m["sender"] == seat and m["at"] > now - 10 for m in state["messages"]) >= 6:
                    abort(429)
                state["messages"].append(dict(id=next_id(state), sender=seat, name=native_room_identity.label(room["players"][seat]),
                                              text=text, at=now))
                state["messages"] = state["messages"][-40:]
            elif action == "join":
                muted = data.get("muted", True)
                if not valid_voice_id(voice_id) or type(muted) is not bool:
                    abort(400)
                if active_key in state["voices"] and not current:
                    return jsonify(error="voice_already_active"), 409
                state["voices"][active_key] = dict(id=voice_id, muted=muted, last=now)
            elif action == "leave":
                if current:
                    del state["voices"][active_key]
                    state["signals"] = [s for s in state["signals"] if seat not in (s["sender"], s["target"])]
            elif action in ("poll", "mute", "signal"):
                if not current:
                    return jsonify(error="voice_inactive"), 409
                current["last"] = now
                if action == "mute":
                    if type(data.get("muted")) is not bool:
                        abort(400)
                    current["muted"] = data["muted"]
                elif action == "signal":
                    target, target_id = data.get("target"), data.get("target_id")
                    if type(target) is not int or target == seat or not 0 <= target < len(room["players"]):
                        abort(400)
                    target_voice = current_voice(state, target, target_id)
                    if not target_voice:
                        return jsonify(error="peer_inactive"), 409
                    kind = data.get("kind")
                    payload = validated_signal(kind, data.get("payload"))
                    if payload is None:
                        abort(400)
                    if len(state["signals"]) >= 96 or sum(
                        s["sender"] == seat for s in state["signals"]
                    ) >= 36:
                        abort(429)
                    state["signals"].append(dict(id=next_id(state), sender=seat, sender_id=voice_id,
                                                 target=target, target_id=target_id, kind=kind,
                                                 payload=payload, at=now))
                elif action == "poll":
                    after = data.get("after", 0)
                    muted = data.get("muted", current["muted"])
                    if type(after) is not int or not 0 <= after <= state["seq"] or type(muted) is not bool:
                        abort(400)
                    current["muted"] = muted
                    # Only the actual recipient can acknowledge queued signals.
                    state["signals"] = [
                        s for s in state["signals"]
                        if not (s["target"] == seat and s["target_id"] == voice_id and s["id"] <= after)
                    ]
            else:
                abort(400)
            save_chat(conn, code, state, now)
            g.ludo_chat_cleanup = action in ("message", "join", "leave") or now % 30 == 0
            if action in ("signal", "mute"):
                return jsonify(ok=True)
            result = public_view(room, state, seat, voice_id, data.get("after", 0) if action == "poll" else 0)
            if action == "join":
                result["ice_servers"] = ice_servers(now)
            return jsonify(result)

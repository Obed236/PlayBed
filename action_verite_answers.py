import re
from datetime import datetime, timedelta, timezone

from flask import abort, redirect, request, session, url_for

import room_moderation as moderation


ANSWER_TTL_HOURS = 24
MAX_RESPONSE_LENGTH = 500


def _now():
    return datetime.now(timezone.utc).isoformat()


def register_action_verite_answers(app, db_connection):
    def ensure_answers_table():
        with db_connection() as conn:
            cutoff = (datetime.now(timezone.utc) - timedelta(hours=ANSWER_TTL_HOURS)).isoformat()
            conn.execute("DELETE FROM av_answers WHERE created_at < ?", (cutoff,))
            conn.commit()

    def membership_token(code):
        memberships = session.get("av_memberships")
        if not isinstance(memberships, dict):
            return None
        return memberships.get(code)

    def room_for(code):
        with db_connection() as conn:
            row = conn.execute(
                "SELECT code, status, turn_index, current_kind, current_prompt, updated_at FROM av_rooms WHERE code = ?",
                (code,),
            ).fetchone()
        return dict(row) if row else None

    def players_for(code):
        with db_connection() as conn:
            rows = conn.execute(
                "SELECT player_token, name, player_order FROM av_players WHERE room_code = ? ORDER BY player_order ASC",
                (code,),
            ).fetchall()
        return [dict(row) for row in rows]

    def current_answer(code):
        with db_connection() as conn:
            row = conn.execute(
                "SELECT player_name, kind, status, response_text, created_at FROM av_answers WHERE room_code = ?",
                (code,),
            ).fetchone()
        return dict(row) if row else None

    ensure_answers_table()

    @app.context_processor
    def inject_action_verite_answer():
        if request.endpoint != "av_room":
            return {"av_response": None}
        code = ((request.view_args or {}).get("code") or "").strip()
        if not re.fullmatch(r"\d{4}", code) or not membership_token(code):
            return {"av_response": None}
        answer=current_answer(code)
        if answer:
            me=session.get("handle")
            with db_connection() as conn:
                _,hidden=moderation.block_sets(conn,me)
            answer["reportable"]=bool(answer["player_name"]!=me and answer["player_name"] not in hidden and moderation.account(answer["player_name"]) and answer["response_text"])
            if answer["player_name"] in hidden or (answer["response_text"] and not moderation.allowed_text(answer["response_text"],1,MAX_RESPONSE_LENGTH)):
                answer["response_text"]=moderation.HIDDEN_TEXT
        return {"av_response":answer}

    @app.before_request
    def require_answer_before_next_turn():
        if request.method != "POST":
            return None
        match = re.fullmatch(r"/action-verite/classe/(\d{4})/suivant", request.path)
        if not match:
            return None
        code = match.group(1)
        room = room_for(code)
        if room and room["current_prompt"] and not current_answer(code):
            return redirect(url_for("av_room", code=code))
        return None

    @app.route("/action-verite/classe/<code>/repondre", methods=["POST"])
    def av_room_answer(code):
        if not re.fullmatch(r"\d{4}", code):
            abort(404)

        ensure_answers_table()
        room = room_for(code)
        token = membership_token(code)
        players = players_for(code) if room else []
        if not room or room["status"] != "playing" or not room["current_prompt"] or not token or not players:
            abort(403)

        current = players[int(room["turn_index"]) % len(players)]
        if current["player_token"] != token:
            abort(403)

        moderation.require_csrf(request.form.get("safety_token"))
        mode = (request.form.get("mode") or "answer").strip().lower()
        raw_text = (request.form.get("answer_text") or "").strip()

        if mode == "pass":
            status = "passed"
            response_text = ""
        elif room["current_kind"] == "verite":
            response_text=moderation.allowed_text(raw_text,1,MAX_RESPONSE_LENGTH)
            if not response_text:
                return redirect(url_for("av_room",code=code,safety="invalid"))
            status = "answered"
        elif room["current_kind"] == "action":
            response_text=moderation.allowed_text(raw_text,1,MAX_RESPONSE_LENGTH) if raw_text else ""
            if response_text is None:
                return redirect(url_for("av_room",code=code,safety="invalid"))
            status = "done"
        else:
            abort(400)

        now = _now()
        with db_connection() as conn:
            if not conn.postgres:
                conn.execute("BEGIN IMMEDIATE")
            locked=conn.execute("SELECT status,turn_index,current_kind,current_prompt FROM av_rooms WHERE code=?"+(" FOR UPDATE" if conn.postgres else ""),(code,)).fetchone()
            if not locked or any(locked[k]!=room[k] for k in ("status","turn_index","current_kind","current_prompt")):
                return redirect(url_for("av_room",code=code))
            if conn.execute("SELECT 1 FROM av_answers WHERE room_code=?",(code,)).fetchone():
                return redirect(url_for("av_room",code=code))
            conn.execute(
                """
                INSERT INTO av_answers (
                    room_code, player_token, player_name, kind, status, response_text, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    code,
                    current["player_token"],
                    current["name"],
                    room["current_kind"],
                    status,
                    response_text,
                    now,
                ),
            )
            conn.execute("UPDATE av_rooms SET updated_at = ? WHERE code = ?", (now, code))
            conn.commit()
        return redirect(url_for("av_room", code=code))

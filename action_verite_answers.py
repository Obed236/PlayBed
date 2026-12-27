import re
from datetime import datetime, timedelta, timezone

from flask import abort, redirect, request, session, url_for
import action_verite_transactions as tx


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
        return {"av_response": current_answer(code)}

    @app.route("/action-verite/classe/<code>/repondre", methods=["POST"])
    def av_room_answer(code):
        if not re.fullmatch(r"\d{4}", code):abort(404)
        with db_connection() as conn:
            room=tx.room_lock(conn,code)
            if not room or room["status"]!="playing" or not room["current_prompt"]:abort(403)
            players=tx.members(conn,code);member=tx.authorized_member(conn,code,players)
            current=players[int(room["turn_index"])%len(players)]
            if current["player_token"]!=member["player_token"]:abort(403)
            if not tx.fresh_turn(room) or conn.execute("SELECT 1 FROM av_answers WHERE room_code=?",(code,)).fetchone():
                return redirect(url_for("av_room",code=code))
            mode=(request.form.get("mode") or "answer").strip().lower()
            raw=(request.form.get("answer_text") or "").strip()
            if mode=="pass":status="passed";text=""
            elif room["current_kind"]=="verite":
                if not raw or len(raw)>MAX_RESPONSE_LENGTH:return redirect(url_for("av_room",code=code))
                status="answered";text=raw
            elif room["current_kind"]=="action":
                if len(raw)>MAX_RESPONSE_LENGTH:return redirect(url_for("av_room",code=code))
                status="done";text=raw
            else:abort(400)
            now=_now()
            conn.execute("DELETE FROM av_answers WHERE created_at<?",((datetime.now(timezone.utc)-timedelta(hours=ANSWER_TTL_HOURS)).isoformat(),))
            conn.execute("INSERT INTO av_answers(room_code,player_token,player_name,kind,status,response_text,created_at) VALUES (?,?,?,?,?,?,?)",
                         (code,current["player_token"],current["name"],room["current_kind"],status,text,now))
            conn.execute("UPDATE av_rooms SET updated_at=? WHERE code=?",(now,code))
        return redirect(url_for("av_room",code=code))

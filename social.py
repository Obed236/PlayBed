"""Comptes joueurs et relations confirmées par les deux joueurs."""
import re
import secrets
import time

from flask import Blueprint, abort, redirect, render_template, request, session, url_for
from werkzeug.security import generate_password_hash, check_password_hash

from core import current_pseudo
from database import db_connection
from party import load, role_of

social = Blueprint("social", __name__, url_prefix="/compte")
AVATARS = ("Citron", "Menthe", "Prune", "Corail", "Azur", "Rose")


@social.before_request
def protect():
    if request.method == "POST":
        token = session.get("social_token")
        if not token or not secrets.compare_digest(token.encode(), request.form.get("token", "").encode()):
            abort(403)


@social.after_request
def private(response):
    response.headers["Cache-Control"] = "private, no-store"
    response.headers["X-Robots-Tag"] = "noindex"
    return response


def account_page(error="", status=200):
    me = session.get("handle")
    friends, invites = [], []
    code = request.args.get("salon", "")
    if me:
        with db_connection() as conn:
            profile = conn.execute("SELECT avatar FROM player_accounts WHERE handle=?", (me,)).fetchone()
            if not profile:
                session.clear()
                return back()
            if profile["avatar"] != session.get("avatar"):
                session["avatar"] = profile["avatar"]
            friends = conn.execute("""
                SELECT a.handle,a.avatar,f.sender,f.accepted FROM friendships f
                JOIN player_accounts a ON a.handle = CASE WHEN f.first_handle = ?
                    THEN f.second_handle ELSE f.first_handle END
                WHERE f.first_handle = ? OR f.second_handle = ?
                ORDER BY f.accepted,a.handle""", (me, me, me)).fetchall()
            invites = conn.execute("""
                SELECT i.sender,i.code FROM party_invites i JOIN party_rooms r ON i.code=r.code
                WHERE i.recipient=? AND r.expires_at > ?""", (me, int(time.time()))).fetchall()
            if code:
                room = load(conn, code)
                if not room or role_of(room) != "host" or room["turn"]:
                    code = ""
    if "social_token" not in session:
        session["social_token"] = secrets.token_urlsafe(24)
    return render_template("account.html", pseudo=current_pseudo(), me=me, friends=friends,
                           invites=invites, avatars=AVATARS, code=code, error=error), status


@social.get("")
def account():
    return account_page()


def back():
    return redirect(url_for("social.account"))


@social.post("/acces")
def access():
    if session.get("handle"):
        return back()
    name = request.form.get("handle", "").strip().lower().removeprefix("@")
    password = request.form.get("password", "")
    if not re.fullmatch("[a-z0-9_]{3,18}", name) or not 12 <= len(password) <= 128:
        return account_page("Vérifie ton identifiant et la longueur du mot de passe.", 400)
    handle = "@" + name
    signup = request.form.get("mode") == "register"
    with db_connection() as conn:
        if conn.execute("SELECT 1 FROM admin_blocked_pseudos WHERE LOWER(pseudo) IN (?,?)",
                        (handle, name)).fetchone():
            abort(403)
        if signup:
            result = conn.execute("""INSERT INTO player_accounts(handle,password_hash,avatar)
                VALUES (?,?,0) ON CONFLICT DO NOTHING""", (handle, generate_password_hash(password)))
            failed = not result.rowcount
            avatar = 0
        else:
            row = conn.execute("SELECT password_hash,avatar FROM player_accounts WHERE handle=?",
                               (handle,)).fetchone()
            failed = not row or not check_password_hash(row["password_hash"], password)
            avatar = row["avatar"] if row else 0
        if not failed:
            conn.execute("DELETE FROM web_sessions WHERE sid=?", (session.sid,))
    if failed:
        return account_page("Identifiant déjà pris." if signup else "Identifiant ou mot de passe incorrect.", 400)
    session.sid = secrets.token_urlsafe(32)
    session.pop("current_game", None)
    session.pop("social_token", None)
    session.update(handle=handle, pseudo=handle, avatar=avatar)
    return back()


@social.post("/sortir")
def logout():
    session.clear()
    return redirect(url_for("home"))


@social.post("/avatar")
def avatar():
    me = session.get("handle")
    choice = request.form.get("avatar", type=int)
    if not me or choice not in range(len(AVATARS)):
        abort(400)
    with db_connection() as conn:
        conn.execute("UPDATE player_accounts SET avatar=? WHERE handle=?", (choice, me))
    session["avatar"] = choice
    return back()


@social.post("/amis")
def friends():
    me = session.get("handle")
    if not me:
        abort(403)
    other = "@" + request.form.get("handle", "").strip().lower().removeprefix("@")
    if other == me:
        return account_page("Saisis le nom d’un autre joueur.", 400)
    pair = tuple(sorted((me, other)))
    error = ""
    action = request.form.get("action")
    code = request.form.get("code", "")
    with db_connection() as conn:
        if not conn.postgres:
            conn.execute("BEGIN IMMEDIATE")
        lock = " FOR UPDATE" if conn.postgres else ""
        relation = conn.execute("SELECT * FROM friendships WHERE first_handle=? AND second_handle=?" + lock,
                                pair).fetchone()
        if action == "add":
            if not conn.execute("SELECT 1 FROM player_accounts WHERE handle=?", (other,)).fetchone():
                error = "Aucun compte avec cet identifiant."
            else:
                conn.execute("""INSERT INTO friendships(first_handle,second_handle,sender)
                                VALUES (?,?,?) ON CONFLICT DO NOTHING""", (*pair, me))
        elif action == "accept" and relation and relation["sender"] == other:
            conn.execute("UPDATE friendships SET accepted=1 WHERE first_handle=? AND second_handle=?", pair)
        elif action == "remove" and relation:
            conn.execute("DELETE FROM friendships WHERE first_handle=? AND second_handle=?", pair)
            conn.execute("""DELETE FROM party_invites WHERE (sender=? AND recipient=?)
                            OR (sender=? AND recipient=?)""", (me, other, other, me))
        elif action == "invite" and relation and relation["accepted"]:
            room = load(conn, code)
            if not room or room["turn"] or role_of(room) != "host":
                abort(403)
            conn.execute("""INSERT INTO party_invites(recipient,sender,code) VALUES (?,?,?)
                ON CONFLICT(recipient,sender) DO UPDATE SET code=excluded.code""", (other, me, code))
            return redirect(url_for("party.room_page", code=code))
        else:
            abort(403)
    if error:
        return account_page(error, 404)
    return back()

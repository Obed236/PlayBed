"""Comptes joueurs et relations confirmées par les deux joueurs."""
import re
import hashlib
import secrets
import time

from flask import Blueprint, abort, g, redirect, render_template, request, session, url_for
from werkzeug.security import generate_password_hash, check_password_hash

from core import current_pseudo, GAMES
from account_deletion import DeletionDenied, erase_account, lock_account_name, retired_handle
from identity_policy import safe_return
from database import db_connection
from party import load, role_of
import room_moderation as moderation

social = Blueprint("social", __name__, url_prefix="/compte")
AVATARS = ("Max", "Milo", "Sacha", "Léo", "Alex", "Iris")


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


@social.after_app_request
def private_profile(response):
    if request.endpoint in {"platform_profile","growth_public_profile"} and session.get("handle"):
        return private(response)
    return response


def account_context():
    me = session.get("handle")
    friends, invites, blocked = [], [], []
    code = request.args.get("salon", "")
    if me:
        with db_connection() as conn:
            profile = conn.execute("SELECT avatar FROM player_accounts WHERE handle=?", (me,)).fetchone()
            if profile:
                if profile["avatar"] != session.get("avatar"):
                    session["avatar"] = profile["avatar"]
                friends = conn.execute("""
                    SELECT a.handle,a.avatar,f.sender,f.accepted FROM friendships f
                    JOIN player_accounts a ON a.handle = CASE WHEN f.first_handle = ?
                        THEN f.second_handle ELSE f.first_handle END
                    WHERE f.first_handle = ? OR f.second_handle = ?
                    ORDER BY f.accepted,a.handle""", (me, me, me)).fetchall()
                own,mutual=moderation.block_sets(conn,me)
                blocked=[{"blocked":name} for name in sorted(own)]
                friends = [f for f in friends if f["handle"] not in mutual]
                invites = conn.execute("""
                    SELECT i.sender,i.code FROM party_invites i JOIN party_rooms r ON i.code=r.code
                    WHERE i.recipient=? AND r.expires_at > ?""", (me, int(time.time()))).fetchall()
                invites = [item for item in invites if item["sender"] not in mutual]
                if code:
                    room = load(conn, code)
                    if not room or role_of(room) != "host" or room["turn"]:
                        code = ""
    if "social_token" not in session:
        session["social_token"] = secrets.token_urlsafe(24)
    guest = session.get("pseudo", "") if not me else ""
    requested = request.form.get("handle") if request.method == "POST" else request.args.get("pseudo")
    candidate = (requested or guest).strip().lower().removeprefix("@")
    suggested = candidate if not me and re.fullmatch(r"[a-z0-9_]{3,18}", candidate) else ""
    selected = request.form.get("jeu") if request.method == "POST" else request.args.get("jeu")
    requested_return = request.form.get("next") if request.method == "POST" else request.args.get("next")
    return dict(me=me, friends=friends, invites=invites, blocked=blocked, avatars=AVATARS,
                code=code, suggested_handle=suggested, selected_game=selected if selected in GAMES else "",
                next_url=safe_return(requested_return), legacy_name=guest or "")


@social.app_context_processor
def profile_account():
    if request.endpoint == "platform_profile" and session.get("handle"):
        return account_context()
    if request.endpoint=="growth_public_profile" and session.get("handle"):
        me=session["handle"]; other=(request.view_args or {}).get("pseudo")
        session.setdefault("social_token",secrets.token_urlsafe(24))
        with db_connection() as conn:
            own,mutual=moderation.block_sets(conn,me)
        return {"profile_blocked":other in own,"profile_communication_blocked":other in mutual}
    return {}


def account_page(error="", status=200, recovery=None):
    return render_template("account.html", pseudo=current_pseudo(), recovery=recovery,
                           error=error, **account_context()), status


@social.get("")
def account():
    if session.get("handle"):
        # The profile is the single home for account settings. Keep the
        # friend or private-room invitation context when following old links.
        params = {name: request.args[name] for name in ("ami", "salon") if name in request.args}
        target = safe_return(request.args.get("next"))
        if target:
            return redirect(target)
        return redirect(url_for("platform_profile", _anchor="compte", **params))
    return account_page()


def back():
    return redirect(url_for("platform_profile", _anchor="compte") if session.get("handle") else url_for("social.account"))


def new_code():
    raw = secrets.token_hex(16)
    return "-".join(raw[i:i + 4] for i in range(0, 32, 4))


def digest(code):
    return hashlib.sha256(code.lower().replace("-", "").strip().encode()).hexdigest()


@social.before_app_request
def check_version():
    handle = session.get("handle")
    if handle:
        with db_connection() as conn:
            row = conn.execute("SELECT auth_version,avatar FROM player_accounts WHERE handle=?", (handle,)).fetchone()
        if not row or row["auth_version"] != session.get("auth_version"):
            session.clear()
        else:
            g.playbed_player_auth = (handle, row["auth_version"])
            if session.get("pseudo") != handle:
                session["pseudo"] = handle
            if session.get("avatar") != row["avatar"]:
                session["avatar"] = row["avatar"]


@social.post("/recuperer")
def recover():
    if session.get("handle"):
        return back()
    handle = "@" + request.form.get("handle", "").strip().lower().removeprefix("@")
    password = request.form.get("password", "")
    if not 8 <= len(password) <= 128 or password != request.form.get("confirm"):
        return account_page("Choisis deux mots de passe identiques de 8 à 128 caractères.", 400)
    fingerprint = digest(request.form.get("code", ""))
    replacement = new_code()
    with db_connection() as conn:
        result = conn.execute("""UPDATE player_accounts SET password_hash=?, recovery_hash=?,
            auth_version=auth_version+1 WHERE handle=? AND recovery_hash=?""",
            (generate_password_hash(password), digest(replacement), handle, fingerprint))
    if result.rowcount != 1:
        return account_page("Identifiant ou code de secours incorrect.", 400)
    session.pop("social_token", None)
    return account_page(recovery=replacement)


@social.post("/nouveau-code")
def rotate_code():
    handle = session.get("handle")
    if not handle:
        abort(403)
    code = new_code()
    with db_connection() as conn:
        row = conn.execute("SELECT password_hash FROM player_accounts WHERE handle=?", (handle,)).fetchone()
        if row and check_password_hash(row["password_hash"], request.form.get("password", "")):
            result = conn.execute("UPDATE player_accounts SET recovery_hash=? WHERE handle=? AND auth_version=?",
                                  (digest(code), handle, session["auth_version"]))
            if result.rowcount != 1:
                abort(409)
        else:
            code = None
    if not code:
        return account_page("Mot de passe incorrect.", 400)
    return account_page(recovery=code)


@social.post("/acces")
def access():
    if session.get("handle"):
        return back()
    name = request.form.get("handle", "").strip().lower().removeprefix("@")
    password = request.form.get("password", "")
    if not re.fullmatch("[a-z0-9_]{3,18}", name) or not 8 <= len(password) <= 128:
        return account_page("Vérifie ton identifiant et choisis un mot de passe de 8 à 128 caractères.", 400)
    handle = "@" + name
    signup = request.form.get("mode") == "register"
    with db_connection() as conn:
        if signup:
            lock_account_name(conn, handle)
            if retired_handle(conn, handle):
                return account_page("Ce pseudo n’est pas disponible.", 400)
        blocked = bool(conn.execute("SELECT 1 FROM admin_blocked_pseudos WHERE LOWER(pseudo) IN (?,?)",
                                    (handle, name)).fetchone())
        if blocked and signup:
            abort(403)
        if signup:
            code = new_code()
            version = 2 + secrets.randbelow(1_000_000_000)
            result = conn.execute("""INSERT INTO player_accounts(handle,password_hash,avatar,recovery_hash,auth_version)
                VALUES (?,?,0,?,?) ON CONFLICT DO NOTHING""", (handle, generate_password_hash(password), digest(code), version))
            failed = not result.rowcount
            avatar = 0
        else:
            row = conn.execute("SELECT password_hash,avatar,auth_version FROM player_accounts WHERE handle=?",
                               (handle,)).fetchone()
            failed = not row or not check_password_hash(row["password_hash"], password)
            avatar = row["avatar"] if row else 0
        if not failed:
            # Only scores created in this browser session, under this exact
            # guest nickname, can be transferred. A matching name is not proof
            # of ownership of older scores or another player's session.
            guest = session.get("pseudo")
            owner = session.get("guest_progress")
            if not blocked and owner and guest and guest.lower() == name:
                conn.execute("""UPDATE scores SET pseudo=?, guest_owner=NULL
                    WHERE guest_owner=? AND pseudo=?""", (handle, owner, guest))
            conn.execute("DELETE FROM web_sessions WHERE sid=?", (session.sid,))
    if failed:
        return account_page("Identifiant déjà pris." if signup else "Identifiant ou mot de passe incorrect.", 400)
    session.clear()
    session.sid = secrets.token_urlsafe(32)
    session.update(handle=handle, pseudo=handle, avatar=avatar,
                   auth_version=version if signup else row["auth_version"])
    if blocked:
        # Moderation never grants game access, but an authenticated data
        # subject must still be able to request erasure of their own account.
        return redirect(url_for("social.request_deletion"))
    if signup:
        # Keep the one-time recovery code visible before entering the game.
        return account_page(recovery=code)
    target = safe_return(request.form.get("next"))
    selected = request.form.get("jeu")
    if target:
        return redirect(target)
    return redirect(url_for("start_game", game=selected)) if selected in GAMES else back()


@social.route("/supprimer", methods=["GET", "POST"])
def request_deletion():
    """Execute the holder's request only after fresh password verification."""
    handle = session.get("handle")
    if not handle:
        abort(403)
    account_context()  # issue the normal per-session CSRF token
    if request.method == "POST":
        password = request.form.get("password", "")
        if request.form.get("confirm_delete") != "yes" or not 8 <= len(password) <= 128:
            return render_template("account_delete.html", error="Confirme la suppression et saisis ton mot de passe.", pending=False), 400
        try:
            erase_account(db_connection, handle, session.get("auth_version"), password)
        except DeletionDenied:
            return render_template("account_delete.html", error="Mot de passe incorrect ou session expirée.", pending=False), 400
        # The deleted account and *all* its prior sessions no longer exist.
        # Only an unbound, one-use confirmation is carried in a new session.
        session.clear()
        session.sid = secrets.token_urlsafe(32)
        session["deletion_success"] = True
        return redirect(url_for("social.deletion_complete"), code=303)
    with db_connection() as conn:
        pending = bool(conn.execute("SELECT 1 FROM admin_reports WHERE owner_key=? AND target_type='account-deletion' AND status='open'",
                                    ("account:" + handle,)).fetchone())
    return render_template("account_delete.html", error="", pending=pending)


@social.get("/supprime")
def deletion_complete():
    if not session.pop("deletion_success", False):
        return redirect(url_for("home"))
    return render_template("account_deleted.html")


@social.post("/bloquer")
def block_profile():
    me=session.get("handle")
    other=request.form.get("handle")
    operation=request.form.get("operation")
    if operation not in {"block","unblock"}:
        abort(400)
    with db_connection() as conn:
        if not conn.postgres:
            conn.execute("BEGIN IMMEDIATE")
        moderation.action(conn,me,other,operation,"profile")
    return redirect(url_for("growth_public_profile",pseudo=other),code=303)


@social.post("/debloquer")
def unblock():
    handle = session.get("handle")
    other = request.form.get("handle", "")
    if not handle or not re.fullmatch(r"@[a-z0-9_]{3,18}",other):
        abort(400)
    with db_connection() as conn:
        conn.execute("DELETE FROM player_blocks WHERE blocker=? AND blocked=?",(handle,other))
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
        if action in ("add","accept","invite") and moderation.blocked_pair(conn,me,other):
            abort(403)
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

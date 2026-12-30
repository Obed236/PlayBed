"""Comptes joueurs et relations confirmées par les deux joueurs."""
import re
import hashlib
import secrets
import time
from datetime import datetime, timezone

from flask import Blueprint, abort, redirect, render_template, request, session, url_for
from werkzeug.security import generate_password_hash, check_password_hash

from core import current_pseudo, GAMES
from identity_policy import safe_return, safe_guest_return
import guest_identity
from database import db_connection
from party import load, role_of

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
    if request.endpoint == "platform_profile" and session.get("handle"):
        return private(response)
    return response


def account_context():
    me = session.get("handle")
    friends, invites = [], []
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
                invites = conn.execute("""
                    SELECT i.sender,i.code FROM party_invites i JOIN party_rooms r ON i.code=r.code
                    WHERE i.recipient=? AND r.expires_at > ?""", (me, int(time.time()))).fetchall()
                if code:
                    room = load(conn, code)
                    if not room or role_of(room) != "host" or room["turn"]:
                        code = ""
    if "social_token" not in session:
        session["social_token"] = secrets.token_urlsafe(24)
    legacy_guest = session.get("pseudo", "") if not me else ""
    active_guest = guest_identity.current_guest() if not me else None
    guest = {"pseudo": active_guest["pseudo"]} if active_guest else None
    guest_unavailable = bool(not me and guest_identity.TOKEN_KEY in session and not guest)
    guest_restartable = guest_unavailable and guest_identity.restartable_guest()
    requested = request.form.get("handle") if request.method == "POST" else request.args.get("pseudo")
    # An external query string must not replace the alias of a verified guest.
    if guest and request.method != "POST":
        requested = None
    candidate = (requested or (guest["pseudo"] if guest else legacy_guest)).strip().lower().removeprefix("@")
    suggested = candidate if not me and re.fullmatch(r"[a-z0-9_]{3,18}", candidate) else ""
    selected = request.form.get("jeu") if request.method == "POST" else request.args.get("jeu")
    requested_return = request.form.get("next") if request.method == "POST" else request.args.get("next")
    guest_resume = safe_guest_return(requested_return)
    if not guest_resume and selected in GAMES:
        guest_resume = safe_guest_return(url_for("start_game", game=selected))
    return dict(me=me, friends=friends, invites=invites, avatars=AVATARS,
                code=code, suggested_handle=suggested, selected_game=selected if selected in GAMES else "",
                next_url=safe_return(requested_return), guest_resume_url=guest_resume,
                legacy_name=legacy_guest or "", guest=guest,
                guest_unavailable=guest_unavailable, guest_restartable=guest_restartable)


@social.app_context_processor
def verified_guest_context():
    guest = guest_identity.current_guest()
    return {"verified_guest": bool(guest),
            "guest_display_name": guest_identity.display_alias(guest["pseudo"]) if guest else ""}


@social.app_context_processor
def profile_account():
    if request.endpoint == "platform_profile" and session.get("handle"):
        return account_context()
    return {}


def account_page(error="", status=200, recovery=None):
    # A single public endpoint keeps old links and safe return handling intact.
    # A failed POST renders the view that actually submitted the credentials.
    view = "login"
    if request.endpoint == "social.recover":
        view = "login" if recovery else "recover"
    elif request.endpoint == "social.access":
        view = "register" if request.form.get("mode") == "register" else "login"
    elif request.args.get("oubli") == "1" or request.args.get("vue") == "recuperation":
        view = "recover"
    elif request.args.get("vue") == "inscription":
        view = "register"
    return render_template("account.html", pseudo=current_pseudo(), recovery=recovery,
                           error=error, account_view=view, **account_context()), status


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


def guest_choice_page(error="", status=200, name_unavailable=False):
    target = safe_guest_return(request.form.get("next") if request.method == "POST" else request.args.get("next"))
    selected = request.form.get("jeu") if request.method == "POST" else request.args.get("jeu")
    if not target and selected in GAMES:
        target = safe_guest_return(url_for("start_game", game=selected))
    guest = guest_identity.current_guest()
    if "social_token" not in session:
        session["social_token"] = secrets.token_urlsafe(24)
    submitted_alias = request.form.get("pseudo", "") if request.method == "POST" else ""
    account_alias = submitted_alias.strip().lower()
    account_alias = account_alias if guest_identity.NAME_RE.fullmatch(account_alias) else None
    restartable = guest_identity.restartable_guest()
    unavailable = guest_identity.TOKEN_KEY in session and not guest
    suggested_alias = None
    if name_unavailable and (not unavailable or restartable):
        try:
            suggested_alias = guest_identity.suggest_alias(excluded=account_alias)
        except Exception:
            # Cosmetic assistance must never stop manual guest entry. A
            # failed lookup is not permission to offer an unchecked name.
            suggested_alias = None
    return render_template("guest_choice.html", error=error, next_url=target,
                           old_alias=guest["pseudo"] if guest else "",
                           account_alias=account_alias,
                           alias_value=submitted_alias[:18],
                           suggested_alias=suggested_alias,
                           restartable=restartable, unavailable=unavailable), status


@social.get("/invite")
def guest_choice():
    target = safe_guest_return(request.args.get("next"))
    if session.get("handle") or (guest_identity.current_guest() and not guest_identity.alias_required()):
        return redirect(target or url_for("platform_profile"))
    return guest_choice_page()


@social.post("/invite")
def guest_alias():
    if session.get("handle"):
        return back()
    alias = request.form.get("pseudo", "").strip()
    restart = request.form.get("restart_guest") == "1"
    try:
        # Keep stale and blocked sessions fail-closed, even for an empty alias.
        if restart and not guest_identity.restartable_guest():
            raise guest_identity.GuestError("Cette session invitée ne peut pas être remplacée ainsi.")
        if not alias:
            raise guest_identity.GuestError("Choisis ton pseudo pour jouer en invité.")
        guest = guest_identity.ensure_guest(alias, explicit=True, restart=restart)
        if not guest:
            return guest_choice_page("Ta session invitée n’est plus disponible.", 409)
        if not restart and (guest_identity.alias_required(guest) or alias.lower() != guest["pseudo"]):
            guest_identity.rename_guest(alias)
    except guest_identity.GuestError as exc:
        return guest_choice_page(str(exc), 409 if restart else 400,
                                 name_unavailable=isinstance(exc, guest_identity.GuestNameUnavailable))
    target = safe_guest_return(request.form.get("next"))
    selected = request.form.get("jeu")
    if target:
        return redirect(target)
    target = safe_guest_return(url_for("start_game", game=selected)) if selected in GAMES else None
    if target:
        return redirect(target)
    # First guest entry without a chosen destination should lead to play.
    # Preserve the profile fallback for explicit unsafe/unsupported targets
    # and for stale-session recovery; profile edits supply their own return.
    if not restart and not selected and not request.form.get("next"):
        return redirect(url_for("games_catalog"))
    return redirect(url_for("platform_profile"))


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
    has_guest_proof = guest_identity.TOKEN_KEY in session
    active_guest = guest_identity.current_guest() if has_guest_proof else None
    login_choices = request.form.getlist("guest_login_confirm")
    merge = not signup and login_choices == ["merge"]
    if (login_choices and login_choices not in (["1"], ["merge"])) or (signup and login_choices == ["merge"]):
        return account_page("Choisis une seule option de connexion.", 400)
    if merge and not has_guest_proof:
        return account_page("Cette session invitée n’est plus disponible. Aucun score n’a été rattaché.", 409)
    if not signup and active_guest and not login_choices:
        return account_page("Choisis de rattacher les scores de cette session au compte du même pseudo ou de te connecter sans les transférer.", 400)
    try:
        with db_connection() as conn:
            # Serialize all transitions originating in a guest proof, including
            # an explicit no-merge login racing with a merge of the same SID.
            claim = guest_identity.lock_guest_for_claim(conn) if has_guest_proof else None
            if (signup and has_guest_proof or merge) and not claim:
                raise guest_identity.GuestError("Cette session invitée n’est plus disponible. Aucun score n’a été rattaché.")
            if conn.execute("SELECT 1 FROM admin_blocked_pseudos WHERE LOWER(pseudo) IN (?,?)",
                            (handle, name)).fetchone():
                abort(403)
            if signup:
                code = new_code()
                result = conn.execute("""INSERT INTO player_accounts(handle,password_hash,avatar,recovery_hash)
                    VALUES (?,?,0,?) ON CONFLICT DO NOTHING""", (handle, generate_password_hash(password), digest(code)))
                failed = not result.rowcount
                avatar = 0
            else:
                # During a merge, authenticate the actual account row while
                # locked so a credential change cannot interleave with claim.
                lock = " FOR UPDATE" if merge and conn.postgres else ""
                row = conn.execute("SELECT password_hash,avatar,auth_version FROM player_accounts WHERE handle=?" + lock,
                                   (handle,)).fetchone()
                failed = not row or not check_password_hash(row["password_hash"], password)
                avatar = row["avatar"] if row else 0
            if not failed:
                if merge and claim["pseudo"] != name:
                    raise guest_identity.GuestError("Pour rattacher tes scores invités, utilise le compte du même pseudo. Tu peux te connecter à un autre compte sans transfert.")
                if has_guest_proof:
                    # Consume the still-active source session once, in this
                    # transaction. Any claim or account insert rolls back if
                    # another request has already rotated/revoked that SID.
                    consumed = conn.execute("DELETE FROM web_sessions WHERE sid=? AND expires_at>?",
                                            (session.sid, datetime.now(timezone.utc).isoformat()))
                    if consumed.rowcount != 1:
                        raise guest_identity.GuestError("Cette session a déjà été renouvelée. Aucun score n’a été rattaché par cette demande.")
                if claim and (signup or merge):
                    # Account creation or verified same-alias login; never
                    # infer score ownership from the displayed nickname.
                    guest_identity.claim_guest_scores(conn, claim, handle)
                elif not has_guest_proof:
                    # Preserve the pre-upgrade migration contract for old sessions,
                    # but never interpret a new guest alias as historical ownership.
                    guest = session.get("pseudo")
                    owner = session.get("guest_progress")
                    if owner and guest and guest.lower() == name:
                        conn.execute("""UPDATE scores SET pseudo=?, guest_owner=NULL
                            WHERE guest_owner=? AND pseudo=?""", (handle, owner, guest))
                if not has_guest_proof:
                    conn.execute("DELETE FROM web_sessions WHERE sid=?", (session.sid,))
    except guest_identity.GuestError as exc:
        # Catch outside the transaction, so an unsuccessful merge/claim must
        # not commit a partial account, score transfer or SID consumption.
        return account_page(str(exc), 409)
    if failed:
        return account_page("Identifiant déjà pris." if signup else "Identifiant ou mot de passe incorrect.", 400)
    session.clear()
    session.rotate_id()
    session.update(handle=handle, pseudo=handle, avatar=avatar,
                   auth_version=1 if signup else row["auth_version"])
    if signup:
        # Keep the one-time recovery code visible before entering the game.
        return account_page(recovery=code)
    target = safe_return(request.form.get("next"))
    selected = request.form.get("jeu")
    if target:
        return redirect(target)
    return redirect(url_for("start_game", game=selected)) if selected in GAMES else back()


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

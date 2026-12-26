import hashlib
import hmac
import json
import os
import re
import secrets
from datetime import datetime, timedelta, timezone
from functools import wraps

from flask import abort, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash
from primary_admin_credentials import primary_configured, primary_credentials_valid


ADMIN_PERMISSIONS = {
    "users": "Utilisateurs",
    "games": "Jeux",
    "scores": "Scores",
    "questions": "Quiz / Vrai-Faux",
    "action_verite": "Action ou Vérité",
    "reports": "Signalements",
    "announcements": "Annonces",
    "logs": "Journal admin",
    "settings": "Paramètres",
}

PATH_PERMISSIONS = (
    ("/admin/administrateurs", "super_admin"),
    ("/admin/utilisateurs", "users"),
    ("/admin/jeux", "games"),
    ("/admin/scores", "scores"),
    ("/admin/questions", "questions"),
    ("/admin/action-verite", "action_verite"),
    ("/admin/signalements", "reports"),
    ("/admin/annonces", "announcements"),
    ("/admin/journal", "logs"),
    ("/admin/parametres", "settings"),
)

ADMIN_SESSION_MAX_AGE = timedelta(hours=8)


def register_admin_accounts(app, db_connection):
    """Add multi-admin accounts and server-side permissions to the PlayBed back-office."""

    def now_iso():
        return datetime.now(timezone.utc).isoformat()


    def legacy_configured():
        return primary_configured(db_connection)

    def legacy_credentials_valid(identifier, password):
        return primary_credentials_valid(db_connection, identifier, password)

    def parse_permissions(raw):
        try:
            values = json.loads(raw or "[]")
        except (TypeError, ValueError, json.JSONDecodeError):
            return []
        if not isinstance(values, list):
            return []
        allowed = set(ADMIN_PERMISSIONS)
        return sorted({str(value) for value in values if str(value) in allowed})

    def database_account_by_login(identifier):
        with db_connection() as conn:
            return conn.execute(
                """
                SELECT id, username, password_hash, role, permissions_json, active
                FROM admin_accounts
                WHERE LOWER(username) = LOWER(?)
                LIMIT 1
                """,
                (identifier,),
            ).fetchone()

    def database_account_by_id(account_id):
        with db_connection() as conn:
            return conn.execute(
                """
                SELECT id, username, password_hash, role, permissions_json, active
                FROM admin_accounts WHERE id = ? LIMIT 1
                """,
                (account_id,),
            ).fetchone()

    def has_database_accounts():
        try:
            with db_connection() as conn:
                row = conn.execute(
                    "SELECT COUNT(*) AS n FROM admin_accounts WHERE active = 1"
                ).fetchone()
            return bool(row and int(row["n"]) > 0)
        except Exception:
            app.logger.exception("Impossible de vérifier les comptes administrateurs")
            return False

    def admin_configured():
        return legacy_configured() or has_database_accounts()

    def clear_admin_session():
        for key in (
            "playbed_admin",
            "admin_csrf",
            "admin_role",
            "admin_permissions",
            "admin_account_id",
            "admin_source",
            "admin_authenticated_at",
            "admin_credential_version",
        ):
            session.pop(key, None)

    def admin_session_is_fresh():
        raw = session.get("admin_authenticated_at")
        if not raw:
            return False
        try:
            authenticated_at = datetime.fromisoformat(raw)
        except (TypeError, ValueError):
            return False
        if authenticated_at.tzinfo is None:
            authenticated_at = authenticated_at.replace(tzinfo=timezone.utc)
        age = datetime.now(timezone.utc) - authenticated_at
        return timedelta(0) <= age <= ADMIN_SESSION_MAX_AGE

    def set_super_admin_session(username, fresh=True):
        if fresh:
            clear_admin_session()
        session.permanent = True
        session["playbed_admin"] = username
        session["admin_role"] = "super_admin"
        session["admin_permissions"] = list(ADMIN_PERMISSIONS)
        session["admin_source"] = "environment"
        session.pop("admin_account_id", None)
        if fresh or not session.get("admin_csrf"):
            session["admin_csrf"] = secrets.token_urlsafe(32)
        if fresh or not session.get("admin_authenticated_at"):
            session["admin_authenticated_at"] = now_iso()

    def credential_version(row):
        # Derive a server-side session version from the salted password hash.
        # Regenerating the hash revokes every prior login, without a schema
        # change or storing the password/hash in the session itself.
        return hashlib.sha256(row["password_hash"].encode("utf-8")).hexdigest()

    def set_database_admin_session(row, fresh=False):
        if fresh:
            clear_admin_session()
        session.permanent = True
        session["playbed_admin"] = row["username"]
        session["admin_role"] = "admin"
        session["admin_permissions"] = parse_permissions(row["permissions_json"])
        session["admin_source"] = "database"
        session["admin_account_id"] = row["id"]
        if fresh:
            session["admin_credential_version"] = credential_version(row)
        if fresh or not session.get("admin_csrf"):
            session["admin_csrf"] = secrets.token_urlsafe(32)
        if fresh or not session.get("admin_authenticated_at"):
            session["admin_authenticated_at"] = now_iso()

    def log_action(action, details=""):
        try:
            with db_connection() as conn:
                conn.execute(
                    "INSERT INTO admin_logs (id, actor, action, details, created_at) VALUES (?, ?, ?, ?, ?)",
                    (
                        secrets.token_hex(16),
                        session.get("playbed_admin", "admin"),
                        action,
                        (details or "")[:1000],
                        now_iso(),
                    ),
                )
                conn.commit()
        except Exception:
            app.logger.exception("Impossible d'écrire le journal administrateur")

    def verify_csrf():
        supplied = request.form.get("csrf_token", "")
        expected = session.get("admin_csrf", "")
        if not supplied or not expected or not hmac.compare_digest(supplied, expected):
            abort(400)

    def is_super_admin():
        return session.get("admin_role") == "super_admin"

    def admin_can(permission):
        if is_super_admin():
            return True
        return permission in set(session.get("admin_permissions") or [])

    def super_admin_required(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if not session.get("playbed_admin"):
                return redirect(url_for("admin_login", next=request.path))
            if not is_super_admin():
                abort(403)
            return view(*args, **kwargs)
        return wrapped

    def refresh_current_admin():
        username = session.get("playbed_admin")
        if not username:
            return False

        if not admin_session_is_fresh():
            clear_admin_session()
            return False

        if session.get("admin_source") == "environment" or session.get("admin_role") == "super_admin":
            expected = os.environ.get("PLAYBED_ADMIN_USERNAME", "").strip()
            if expected and legacy_configured() and hmac.compare_digest(username, expected):
                session["admin_role"] = "super_admin"
                session["admin_permissions"] = list(ADMIN_PERMISSIONS)
                session["admin_source"] = "environment"
                return True
            clear_admin_session()
            return False

        account_id = session.get("admin_account_id")
        row = database_account_by_id(account_id) if account_id else database_account_by_login(username)
        if not row or int(row["active"]) != 1:
            clear_admin_session()
            return False
        version = session.get("admin_credential_version")
        if not isinstance(version, str) or not hmac.compare_digest(version, credential_version(row)):
            # Missing versions from older releases must reauthenticate too.
            clear_admin_session()
            return False
        set_database_admin_session(row, fresh=False)
        return True

    @app.context_processor
    def inject_multi_admin_helpers():
        return {
            "admin_can": admin_can,
            "admin_is_super": is_super_admin(),
            "admin_role_label": "Super-admin" if is_super_admin() else "Admin",
            "admin_permission_labels": ADMIN_PERMISSIONS,
        }

    @app.before_request
    def enforce_admin_permissions():
        path = request.path or ""
        if (not path.startswith("/admin") and path != "/mon-compte-admin/pseudo") or path == "/admin/login":
            return None

        if not session.get("playbed_admin"):
            return None

        try:
            if not refresh_current_admin():
                return redirect(url_for("admin_login"))
        except Exception:
            app.logger.exception("Impossible de vérifier le compte administrateur")
            clear_admin_session()
            return redirect(url_for("admin_login"))

        if path in {"/admin", "/admin/", "/admin/logout", "/mon-compte-admin/pseudo"}:
            return None

        for prefix, permission in PATH_PERMISSIONS:
            if path.startswith(prefix):
                if permission == "super_admin":
                    if not is_super_admin():
                        abort(403)
                elif not admin_can(permission):
                    abort(403)
                return None

        if not is_super_admin():
            abort(403)
        return None

    def rotate_admin_session_id():
        old_sid = getattr(session, "sid", None)
        if old_sid:
            with db_connection() as conn:
                conn.execute("DELETE FROM web_sessions WHERE sid = ?", (old_sid,))
            session.rotate_id()

    def multi_admin_login():
        if session.get("playbed_admin"):
            try:
                if refresh_current_admin():
                    return redirect(url_for("admin_dashboard"))
            except Exception:
                app.logger.exception("Impossible de vérifier le compte administrateur")
                clear_admin_session()

        error = None
        if request.method == "POST":
            supplied = request.form.get("login_token", "")
            expected = session.get("admin_login_token", "")
            if not supplied or not expected or not hmac.compare_digest(supplied, expected):
                abort(400)
            identifier = (request.form.get("username") or "").strip()
            password = request.form.get("password") or ""

            if len(identifier) > 64 or len(password) > 128:
                error = "Nom d’utilisateur ou mot de passe incorrect."
            elif legacy_credentials_valid(identifier, password):
                rotate_admin_session_id()
                session.pop("admin_login_token", None)
                set_super_admin_session(identifier, fresh=True)
                log_action("login", "Connexion super-admin")
                next_url = request.args.get("next", "")
                if next_url.startswith("/admin/"):
                    return redirect(next_url)
                return redirect(url_for("admin_dashboard"))
            else:
                try:
                    row = database_account_by_login(identifier) if identifier else None
                except Exception:
                    app.logger.exception("Connexion administrateur base de données indisponible")
                    row = None

                if row and int(row["active"]) == 1:
                    try:
                        password_ok = check_password_hash(row["password_hash"], password)
                    except (ValueError, TypeError):
                        password_ok = False
                    if password_ok:
                        rotate_admin_session_id()
                        session.pop("admin_login_token", None)
                        set_database_admin_session(row, fresh=True)
                        log_action("login", "Connexion administrateur délégué")
                        next_url = request.args.get("next", "")
                        if next_url.startswith("/admin/"):
                            return redirect(next_url)
                        return redirect(url_for("admin_dashboard"))

                error = "Nom d’utilisateur ou mot de passe incorrect."

        if not session.get("admin_login_token"):
            session["admin_login_token"] = secrets.token_urlsafe(32)
        return render_template("admin/login.html", configured=admin_configured(), error=error,
                               login_token=session["admin_login_token"])

    app.view_functions["admin_login"] = multi_admin_login

    def multi_admin_logout():
        if not session.get("playbed_admin"):
            return redirect(url_for("admin_login"))
        verify_csrf()
        log_action("logout", "Déconnexion de l'interface administrateur")
        # Rotate even when a player account remains in the session. A late
        # response with the old admin fields must not restore those privileges.
        rotate_admin_session_id()
        clear_admin_session()
        session.permanent = False
        return redirect(url_for("admin_login"))

    app.view_functions["admin_logout"] = multi_admin_logout

    def selected_permissions_from_form():
        return sorted({
            value for value in request.form.getlist("permissions")
            if value in ADMIN_PERMISSIONS
        })

    def valid_username(value):
        return bool(re.fullmatch(r"[A-Za-z0-9._-]{1,8}", value or ""))

    def valid_password(value):
        return 8 <= len(value or "") <= 128

    @app.route("/admin/administrateurs")
    @super_admin_required
    def admin_accounts_page():
        with db_connection() as conn:
            accounts = conn.execute(
                """
                SELECT id, username, role, permissions_json, active,
                       created_by, created_at, updated_at
                FROM admin_accounts
                ORDER BY created_at DESC
                """
            ).fetchall()
        normalized = []
        for row in accounts:
            normalized.append({
                "id": row["id"],
                "username": row["username"],
                "role": row["role"],
                "permissions": parse_permissions(row["permissions_json"]),
                "active": bool(int(row["active"])),
                "created_by": row["created_by"],
                "created_at": row["created_at"],
                "updated_at": row["updated_at"],
            })
        return render_template(
            "admin/admins.html",
            accounts=normalized,
            permissions=ADMIN_PERMISSIONS,
            primary_username=os.environ.get("PLAYBED_ADMIN_USERNAME", "").strip(),
            message=request.args.get("message", ""),
            error=request.args.get("error", ""),
        )

    @app.route("/admin/administrateurs/ajouter", methods=["POST"])
    @super_admin_required
    def admin_account_add():
        verify_csrf()
        username = (request.form.get("username") or "").strip()
        password = request.form.get("password") or ""
        permissions = selected_permissions_from_form()

        if not valid_username(username):
            return redirect(url_for("admin_accounts_page", error="Nom d’utilisateur invalide : 1 à 8 caractères, lettres/chiffres/._- uniquement."))
        if not valid_password(password):
            return redirect(url_for("admin_accounts_page", error="Le mot de passe doit contenir entre 8 et 128 caractères."))

        primary = os.environ.get("PLAYBED_ADMIN_USERNAME", "").strip()
        if primary and username.lower() == primary.lower():
            return redirect(url_for("admin_accounts_page", error="Ce nom d’utilisateur est réservé au super-admin principal."))

        with db_connection() as conn:
            duplicate = conn.execute(
                """
                SELECT id FROM admin_accounts
                WHERE LOWER(username) = LOWER(?)
                LIMIT 1
                """,
                (username,),
            ).fetchone()
            if duplicate:
                return redirect(url_for("admin_accounts_page", error="Ce nom d’utilisateur est déjà utilisé."))

            account_id = secrets.token_hex(16)
            internal_identifier = f"username-only:{account_id}"
            timestamp = now_iso()
            conn.execute(
                """
                INSERT INTO admin_accounts
                (id, username, email, password_hash, role, permissions_json, active, created_by, created_at, updated_at)
                VALUES (?, ?, ?, ?, 'admin', ?, 1, ?, ?, ?)
                """,
                (
                    account_id,
                    username,
                    internal_identifier,
                    generate_password_hash(password),
                    json.dumps(permissions, ensure_ascii=False),
                    session.get("playbed_admin"),
                    timestamp,
                    timestamp,
                ),
            )
            conn.commit()

        log_action("admin_create", f"Compte admin créé : {username}")
        return redirect(url_for("admin_accounts_page", message=f"Administrateur {username} ajouté."))

    @app.route("/admin/administrateurs/modifier", methods=["POST"])
    @super_admin_required
    def admin_account_update():
        verify_csrf()
        account_id = request.form.get("id") or ""
        new_username = (request.form.get("username") or "").strip()
        permissions = selected_permissions_from_form()
        active = 1 if request.form.get("active") == "1" else 0
        new_password = request.form.get("new_password") or ""

        if not valid_username(new_username):
            return redirect(url_for("admin_accounts_page", error="Nom d’utilisateur invalide : 1 à 8 caractères, lettres/chiffres/._- uniquement."))
        if new_password and not valid_password(new_password):
            return redirect(url_for("admin_accounts_page", error="Le nouveau mot de passe doit contenir entre 8 et 128 caractères."))

        primary = os.environ.get("PLAYBED_ADMIN_USERNAME", "").strip()
        if primary and new_username.lower() == primary.lower():
            return redirect(url_for("admin_accounts_page", error="Ce nom d’utilisateur est réservé au super-admin principal."))

        with db_connection() as conn:
            row = conn.execute(
                "SELECT username FROM admin_accounts WHERE id = ?",
                (account_id,),
            ).fetchone()
            if not row:
                abort(404)

            duplicate = conn.execute(
                """
                SELECT id FROM admin_accounts
                WHERE LOWER(username) = LOWER(?) AND id <> ?
                LIMIT 1
                """,
                (new_username, account_id),
            ).fetchone()
            if duplicate:
                return redirect(url_for("admin_accounts_page", error="Ce nom d’utilisateur est déjà utilisé."))

            old_username = row["username"]
            if new_password:
                conn.execute(
                    """
                    UPDATE admin_accounts
                    SET username = ?, permissions_json = ?, active = ?, password_hash = ?, updated_at = ?
                    WHERE id = ?
                    """,
                    (
                        new_username,
                        json.dumps(permissions, ensure_ascii=False),
                        active,
                        generate_password_hash(new_password),
                        now_iso(),
                        account_id,
                    ),
                )
            else:
                conn.execute(
                    """
                    UPDATE admin_accounts
                    SET username = ?, permissions_json = ?, active = ?, updated_at = ?
                    WHERE id = ?
                    """,
                    (
                        new_username,
                        json.dumps(permissions, ensure_ascii=False),
                        active,
                        now_iso(),
                        account_id,
                    ),
                )
            conn.commit()

        if old_username != new_username:
            log_action("admin_update", f"Compte admin renommé : {old_username} -> {new_username}")
        else:
            log_action("admin_update", f"Compte admin modifié : {new_username}")
        return redirect(url_for("admin_accounts_page", message=f"Administrateur {new_username} mis à jour."))

    @app.route("/admin/administrateurs/supprimer", methods=["POST"])
    @super_admin_required
    def admin_account_delete():
        verify_csrf()
        account_id = request.form.get("id") or ""
        with db_connection() as conn:
            row = conn.execute(
                "SELECT username FROM admin_accounts WHERE id = ?",
                (account_id,),
            ).fetchone()
            if not row:
                abort(404)
            conn.execute("DELETE FROM admin_accounts WHERE id = ?", (account_id,))
            conn.commit()
        log_action("admin_delete", f"Compte admin supprimé : {row['username']}")
        return redirect(url_for("admin_accounts_page", message=f"Administrateur {row['username']} supprimé."))
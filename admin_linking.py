import hmac
import re
import secrets
from datetime import datetime, timezone

from flask import abort, redirect, request, session, url_for


def register_admin_linking(app, db_connection):
    """Link PlayBed administrator identities to player pseudos."""

    def now_iso():
        return datetime.now(timezone.utc).isoformat()


    def valid_pseudo(value):
        value = (value or "").strip()
        return bool(re.fullmatch(r"@?[A-Za-z0-9_]{3,18}", value))

    def current_admin_key():
        if session.get("admin_source") == "environment" or session.get("admin_role") == "super_admin":
            return "environment"
        account_id = session.get("admin_account_id")
        return f"account:{account_id}" if account_id else None

    def linked_pseudo(admin_key):
        if not admin_key:
            return None
        try:
            with db_connection() as conn:
                row = conn.execute(
                    "SELECT player_pseudo FROM admin_player_links WHERE admin_key = ?",
                    (admin_key,),
                ).fetchone()
            return row["player_pseudo"] if row else None
        except Exception:
            app.logger.exception("Impossible de charger la liaison admin/pseudo")
            return None

    def verify_csrf():
        supplied = request.form.get("csrf_token", "")
        expected = session.get("admin_csrf", "")
        if not supplied or not expected or not hmac.compare_digest(supplied, expected):
            abort(400)

    def target_admin_key():
        target = (request.form.get("target") or "").strip()
        if target == "environment":
            return "environment"
        account_id = (request.form.get("account_id") or "").strip()
        if target == "account" and account_id:
            with db_connection() as conn:
                row = conn.execute(
                    "SELECT id FROM admin_accounts WHERE id = ? LIMIT 1",
                    (account_id,),
                ).fetchone()
            if row:
                return f"account:{account_id}"
        abort(400)

    def canonical_pseudo(pseudo):
        handle = "@" + pseudo.strip().lower().removeprefix("@")
        with db_connection() as conn:
            row = conn.execute("SELECT handle FROM player_accounts WHERE handle = ?", (handle,)).fetchone()
        return row["handle"] if row else None

    def save_link(admin_key, pseudo):
        canonical = canonical_pseudo(pseudo)
        if not canonical:
            return None, "Aucun compte joueur ne correspond à ce pseudo."
        with db_connection() as conn:
            # One transaction protects the uniqueness of the player link even
            # when two administrators try to claim the same account in parallel.
            if conn.postgres:
                conn.execute("SELECT pg_advisory_xact_lock(703103)")
            else:
                conn.execute("BEGIN IMMEDIATE")
            if not conn.execute("SELECT handle FROM player_accounts WHERE handle=?" +
                                (" FOR KEY SHARE" if conn.postgres else ""), (canonical,)).fetchone():
                return None, "Aucun compte joueur ne correspond à ce pseudo."
            conflict = conn.execute(
                "SELECT admin_key FROM admin_player_links WHERE LOWER(player_pseudo) = LOWER(?) AND admin_key <> ? LIMIT 1",
                (canonical, admin_key),
            ).fetchone()
            if conflict:
                return None, "Ce pseudo est déjà lié à un autre compte administrateur."

            existing = conn.execute(
                "SELECT admin_key FROM admin_player_links WHERE admin_key = ?",
                (admin_key,),
            ).fetchone()
            if existing:
                conn.execute(
                    "UPDATE admin_player_links SET player_pseudo = ?, updated_at = ? WHERE admin_key = ?",
                    (canonical, now_iso(), admin_key),
                )
            else:
                conn.execute(
                    "INSERT INTO admin_player_links (admin_key, player_pseudo, updated_at) VALUES (?, ?, ?)",
                    (admin_key, canonical, now_iso()),
                )
            conn.execute(
                "INSERT INTO admin_logs(id,actor,action,details,created_at) VALUES (?,?,?,?,?)",
                (secrets.token_hex(16), session.get("playbed_admin"), "player_link",
                 f"Compte {canonical} associé à {admin_key}", now_iso()),
            )
        return canonical, None

    def remove_link(admin_key):
        with db_connection() as conn:
            conn.execute("DELETE FROM admin_player_links WHERE admin_key = ?", (admin_key,))
            conn.execute(
                "INSERT INTO admin_logs(id,actor,action,details,created_at) VALUES (?,?,?,?,?)",
                (secrets.token_hex(16), session.get("playbed_admin"), "player_unlink",
                 f"Liaison retirée : {admin_key}", now_iso()),
            )

    @app.context_processor
    def inject_admin_player_link_helpers():
        if not session.get("playbed_admin"):
            return {
                "admin_linked_pseudo": None,
                "admin_linked_player": lambda _key: None,
                "current_player_pseudo": session.get("handle"),
            }
        return {
            "admin_linked_pseudo": linked_pseudo(current_admin_key()),
            "admin_linked_player": linked_pseudo,
            "current_player_pseudo": session.get("handle"),
        }

    @app.route("/mon-compte-admin/pseudo", methods=["POST"])
    def admin_self_player_link_update():
        """Allow any authenticated admin to manage only their own player link."""
        if not session.get("playbed_admin"):
            return redirect(url_for("admin_login", next=url_for("admin_dashboard")))

        verify_csrf()
        admin_key = current_admin_key()
        if not admin_key:
            abort(400)

        action = (request.form.get("action") or "link").strip()
        if action == "unlink":
            remove_link(admin_key)
            return redirect(url_for("admin_dashboard", message="Liaison avec ton pseudo joueur supprimée."))

        if action != "link":
            abort(400)
        # A guest nickname or a freely edited form field is not proof of
        # ownership. The authenticated account is the only allowed self-link.
        pseudo = session.get("handle") or ""
        if not valid_pseudo(pseudo):
            return redirect(url_for("admin_dashboard", error="Connecte-toi d’abord à ton compte joueur, puis à l’administration."))
        supplied_pseudo = (request.form.get("pseudo") or "").strip()
        if supplied_pseudo and supplied_pseudo.lower().removeprefix("@") != pseudo.lower().removeprefix("@"):
            abort(403)

        canonical, error = save_link(admin_key, pseudo)
        if error:
            return redirect(url_for("admin_dashboard", error=error))

        return redirect(url_for("admin_dashboard", message=f"Ton compte admin est maintenant associé au pseudo {canonical}."))

    @app.route("/admin/administrateurs/pseudo", methods=["POST"])
    def admin_player_link_update():
        """Super-admin management of any administrator/player association."""
        if not session.get("playbed_admin"):
            return redirect(url_for("admin_login", next=request.path))
        if session.get("admin_role") != "super_admin":
            abort(403)

        verify_csrf()
        admin_key = target_admin_key()
        action = (request.form.get("action") or "link").strip()

        if action == "unlink":
            remove_link(admin_key)
            return redirect(url_for("admin_accounts_page", message="Liaison avec le pseudo supprimée."))

        if action != "link":
            abort(400)
        pseudo = (request.form.get("pseudo") or "").strip()
        if not valid_pseudo(pseudo):
            return redirect(url_for("admin_accounts_page", error="Saisis le pseudo d’un compte joueur existant (3 à 18 lettres, chiffres ou _)."))

        canonical, error = save_link(admin_key, pseudo)
        if error:
            return redirect(url_for("admin_accounts_page", error=error))

        return redirect(url_for("admin_accounts_page", message=f"Le pseudo {canonical} est maintenant lié au compte administrateur."))

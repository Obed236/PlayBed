import hmac
import os
import secrets
import time
from datetime import datetime, timezone
from functools import wraps

from flask import abort, redirect, render_template, request, session, url_for, make_response


def support_owner_key(create=False):
    """A public nickname is not a credential. Never adopt legacy reports by name."""
    handle = session.get("handle")
    if handle:
        return "account:" + handle
    value = session.get("support_owner")
    if not value and create:
        value = secrets.token_urlsafe(24)
        session["support_owner"] = value
    return "guest:" + value if value else None


def register_support_routes(app, db_connection, current_pseudo):
    """Send public support requests straight to the PlayBed admin inbox."""

    def now_iso():
        return datetime.now(timezone.utc).isoformat()


    def support_csrf_token():
        token = session.get("support_csrf")
        if not token:
            token = secrets.token_urlsafe(32)
            session["support_csrf"] = token
        return token

    def admin_required(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if not session.get("playbed_admin"):
                return redirect(url_for("admin_login", next=request.path))
            return view(*args, **kwargs)
        return wrapped

    def verify_admin_csrf():
        supplied = request.form.get("csrf_token", "")
        expected = session.get("admin_csrf", "")
        if not supplied or not expected or not hmac.compare_digest(supplied, expected):
            abort(400)

    def write_admin_log(action, details):
        try:
            with db_connection() as conn:
                conn.execute(
                    "INSERT INTO admin_logs (id, actor, action, details, created_at) VALUES (?, ?, ?, ?, ?)",
                    (
                        secrets.token_hex(16),
                        session.get("playbed_admin", "admin"),
                        action,
                        details[:1000],
                        now_iso(),
                    ),
                )
                conn.commit()
        except Exception:
            app.logger.exception("Impossible d'enregistrer le journal du signalement")

    @app.context_processor
    def inject_support_helpers():
        return {"support_csrf_token": support_csrf_token}

    @app.route("/contact-administrateur", methods=["POST"])
    def contact_administrator():
        supplied = request.form.get("csrf_token", "")
        expected = session.get("support_csrf", "")
        if not supplied or not expected or not secrets.compare_digest(supplied, expected):
            abort(400)

        category = (request.form.get("category") or "").strip().lower()
        game = (request.form.get("game") or "").strip()[:80]
        message = (request.form.get("message") or "").strip()

        labels = {
            "bug": "Bug",
            "suggestion": "Suggestion",
            "question": "Question",
            "other": "Autre demande",
            "privacy": "Données personnelles",
            "report": "Sécurité ou contenu illicite",
        }
        if category not in labels or len(message) < 5 or len(message) > 1000:
            abort(400)

        last_report = float(session.get("last_support_report", 0) or 0)
        if time.time() - last_report < 30:
            return redirect(url_for("platform_contact", sent="too_fast"))

        reporter = current_pseudo() or None
        target_type = "game" if game else "content"
        target_value = labels[category]
        if game:
            target_value = f"{target_value} - {game}"

        with db_connection() as conn:
            conn.execute(
                "INSERT INTO admin_reports "
                "(id, reporter_pseudo, target_type, target_value, reason, status, created_at, resolved_at, owner_key) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    secrets.token_hex(16),
                    reporter,
                    target_type,
                    target_value,
                    message,
                    "open",
                    now_iso(),
                    None,
                    support_owner_key(create=True),
                ),
            )
            conn.commit()

        session["last_support_report"] = time.time()
        return redirect(url_for("platform_contact", sent="1"))

    def support_center_view():
        pseudo = current_pseudo()
        support_requests = []
        owner = support_owner_key()
        if owner:
            try:
                with db_connection() as conn:
                    support_requests = conn.execute(
                        """
                        SELECT r.id, r.target_type, r.target_value, r.reason, r.status,
                               r.created_at, r.resolved_at, d.admin_message
                        FROM admin_reports r
                        LEFT JOIN admin_report_decisions d ON d.report_id = r.id
                        WHERE r.owner_key = ?
                        ORDER BY r.created_at DESC
                        LIMIT 20
                        """,
                        (owner,),
                    ).fetchall()
            except Exception:
                app.logger.exception("Impossible de charger l'historique du support")
        response = make_response(render_template(
            "contact.html",
            pseudo=pseudo,
            support_requests=support_requests,
            support_has_owner=bool(owner),
            contact_email=os.environ.get("CONTACT_EMAIL", "").strip(),
        ))
        response.headers["Cache-Control"] = "private, no-store"
        if owner or pseudo:
            response.headers["X-Robots-Tag"] = "noindex, nofollow"
        return response

    # platform_contact existe déjà quand ce module est enregistré.
    if "platform_contact" in app.view_functions:
        app.view_functions["platform_contact"] = support_center_view

    def enhanced_admin_reports():
        status_filter = request.args.get("status", "all")
        kind = request.args.get("type", "all")
        search = (request.args.get("q") or "").strip()[:60]
        if status_filter not in {"all", "open", "resolved", "dismissed"}:
            status_filter = "all"
        categories = {
            "privacy": "Données personnelles",
            "report": "Sécurité ou contenu illicite",
            "bug": "Bug",
            "suggestion": "Suggestion",
            "question": "Question",
            "other": "Autre demande",
        }
        if kind not in {*categories, "all", "player"}:
            kind = "all"
        page = max(1, min(100000, request.args.get("page", 1, type=int)))
        page_size = 30
        conditions, params = [], []
        if status_filter != "all":
            conditions.append("r.status = ?")
            params.append(status_filter)
        if kind == "player":
            conditions.append("r.target_type='player'")
        elif kind in categories:
            label = categories[kind]
            conditions.append("(r.target_value=? OR r.target_value LIKE ?) AND r.target_type IN ('game','content','account-deletion')")
            params.extend((label, label + " - %"))
        if search:
            escaped = search.replace("!", "!!").replace("%", "!%").replace("_", "!_")
            conditions.append("(LOWER(COALESCE(r.reporter_pseudo,'')) LIKE LOWER(?) ESCAPE '!' OR LOWER(COALESCE(r.target_value,'')) LIKE LOWER(?) ESCAPE '!')")
            params.extend((f"%{escaped}%", f"%{escaped}%"))
        where = " WHERE " + " AND ".join(conditions) if conditions else ""
        with db_connection() as conn:
            total = conn.execute("SELECT COUNT(*) AS n FROM admin_reports r" + where, params).fetchone()["n"]
            pages = max(1, (total + page_size - 1) // page_size)
            page = min(page, pages)
            pending = conn.execute("SELECT COUNT(*) AS n FROM admin_reports WHERE status = 'open'").fetchone()["n"]
            reports = conn.execute(
                """SELECT r.id, r.reporter_pseudo, r.target_type, r.target_value, r.reason,
                       r.status, r.created_at, r.resolved_at, d.admin_message,
                       CASE WHEN SUBSTR(r.owner_key,1,8) = 'account:' THEN 'account'
                            WHEN SUBSTR(r.owner_key,1,6) = 'guest:' THEN 'guest'
                            ELSE 'legacy' END AS owner_type
                   FROM admin_reports r
                   LEFT JOIN admin_report_decisions d ON d.report_id = r.id"""
                + where + """ ORDER BY CASE WHEN r.status='open' THEN 0 ELSE 1 END,
                   r.created_at DESC, r.id LIMIT ? OFFSET ?""",
                (*params, page_size, (page - 1) * page_size),
            ).fetchall()
        return render_template("admin/reports.html", reports=reports, categories=categories,
                               status_filter=status_filter, kind=kind, search=search, total=total,
                               page=page, pages=pages, pending=pending)

    def enhanced_admin_report_status():
        verify_admin_csrf()
        report_id = (request.form.get("id") or "").strip()
        status = (request.form.get("status") or "").strip()
        admin_message = (request.form.get("admin_message") or "").strip()[:1000]

        if status not in {"open", "resolved", "dismissed"} or not report_id:
            abort(400)
        if status == "dismissed" and len(admin_message) < 5:
            return redirect(url_for("admin_reports", error="rejection_reason_required"))
        if status == "resolved" and not admin_message:
            admin_message = "La demande a été traitée par l’administrateur."

        resolved_at = now_iso() if status != "open" else None
        with db_connection() as conn:
            if not conn.postgres:
                conn.execute("BEGIN IMMEDIATE")
            report = conn.execute(
                "SELECT id,target_type,owner_key,status FROM admin_reports WHERE id = ?" + (" FOR UPDATE" if conn.postgres else ""),
                (report_id,),
            ).fetchone()
            if not report:
                abort(404)
            if report["target_type"] == "account-deletion":
                # A generic staff reply cannot execute or fake account erasure.
                # Only the holder can run the irreversible reauthenticated flow.
                return redirect(url_for("admin_reports", error="deletion_requires_owner"))

            conn.execute(
                "UPDATE admin_reports SET status = ?, resolved_at = ? WHERE id = ?",
                (status, resolved_at, report_id),
            )

            if status == "open":
                conn.execute(
                    "DELETE FROM admin_report_decisions WHERE report_id = ?",
                    (report_id,),
                )
            else:
                existing = conn.execute(
                    "SELECT report_id FROM admin_report_decisions WHERE report_id = ?",
                    (report_id,),
                ).fetchone()
                if existing:
                    conn.execute(
                        "UPDATE admin_report_decisions SET admin_message = ?, updated_at = ? WHERE report_id = ?",
                        (admin_message, now_iso(), report_id),
                    )
                else:
                    conn.execute(
                        "INSERT INTO admin_report_decisions (report_id, admin_message, updated_at) VALUES (?, ?, ?)",
                        (report_id, admin_message, now_iso()),
                    )
            conn.commit()

        action_label = {
            "open": "rouvert",
            "resolved": "résolu",
            "dismissed": "rejeté",
        }[status]
        write_admin_log(
            "report_status",
            f"Signalement {report_id} {action_label}",
        )
        return redirect(url_for("admin_reports", status=request.form.get("return_status", "all"),
                                type=request.form.get("return_type", "all"),
                                q=(request.form.get("return_q") or "")[:60]))

    # Les routes admin sont enregistrées après ce module. On remplace leurs vues
    # une seule fois au premier appel HTTP, quand toute l'application est prête.
    installed = {"done": False}

    @app.before_request
    def install_enhanced_report_views():
        if installed["done"]:
            return None
        if "admin_reports" in app.view_functions and "admin_report_status" in app.view_functions:
            app.view_functions["admin_reports"] = admin_required(enhanced_admin_reports)
            app.view_functions["admin_report_status"] = admin_required(enhanced_admin_report_status)
            installed["done"] = True
        return None

import hmac
import json
import os
import secrets
from datetime import datetime, timedelta, timezone
from functools import wraps

from flask import abort, redirect, render_template, request, session, url_for
from primary_admin_credentials import primary_configured, primary_credentials_valid


def register_admin_routes(app, games, db_connection, current_pseudo, core_module=None):
    """Register PlayBed's private administration interface."""

    def now_iso():
        return datetime.now(timezone.utc).isoformat()


    def get_setting(key, default=""):
        with db_connection() as conn:
            row = conn.execute(
                "SELECT value FROM admin_settings WHERE key = ?",
                (key,),
            ).fetchone()
        return row["value"] if row else default

    def set_setting(key, value):
        with db_connection() as conn:
            # One atomic upsert also serializes game status changes with the
            # row lock used by a concurrent challenge creation/acceptance.
            conn.execute(
                "INSERT INTO admin_settings (key, value, updated_at) VALUES (?, ?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at",
                (key, value, now_iso()),
            )
            conn.commit()

    def log_action(action, details=""):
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

    def admin_configured():
        return primary_configured(db_connection)

    def credentials_valid(username, password):
        return primary_credentials_valid(db_connection, username, password)

    def csrf_token():
        token = session.get("admin_csrf")
        if not token:
            token = secrets.token_urlsafe(32)
            session["admin_csrf"] = token
        return token

    def verify_csrf():
        supplied = request.form.get("csrf_token", "")
        expected = session.get("admin_csrf", "")
        if not supplied or not expected or not hmac.compare_digest(supplied, expected):
            abort(400)

    def admin_required(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if not session.get("playbed_admin"):
                return redirect(url_for("admin_login", next=request.path))
            return view(*args, **kwargs)
        return wrapped

    def game_enabled(slug):
        value = get_setting(f"game_enabled:{slug}", "1")
        return value != "0"

    def load_custom_questions(game):
        with db_connection() as conn:
            rows = conn.execute(
                """
                SELECT id, game, question, options_json, answer, active, created_at, updated_at
                FROM admin_questions
                WHERE game = ?
                ORDER BY created_at DESC
                """,
                (game,),
            ).fetchall()
        return rows

    if core_module is not None:
        original_vof_loader = core_module.load_vof_questions
        original_quiz_loader = core_module.load_quiz_questions

        def load_vof_with_admin():
            base = list(original_vof_loader())
            try:
                for row in load_custom_questions("vof"):
                    if int(row["active"]) == 1:
                        base.append({"question": row["question"], "answer": row["answer"]})
            except Exception:
                app.logger.exception("Impossible de charger les questions Vrai/Faux administrateur")
            return base

        def load_quiz_with_admin():
            base = list(original_quiz_loader())
            try:
                for row in load_custom_questions("quiz"):
                    if int(row["active"]) != 1:
                        continue
                    options = json.loads(row["options_json"] or "[]")
                    if isinstance(options, list) and row["answer"] in options:
                        base.append({
                            "question": row["question"],
                            "options": options,
                            "answer": row["answer"],
                        })
            except Exception:
                app.logger.exception("Impossible de charger les questions Quiz administrateur")
            return base

        core_module.load_vof_questions = load_vof_with_admin
        core_module.load_quiz_questions = load_quiz_with_admin

    @app.context_processor
    def inject_admin_helpers():
        return {
            "admin_session": session.get("playbed_admin"),
            "admin_csrf_token": csrf_token,
        }


    @app.after_request
    def protect_admin_responses(response):
        if request.path.startswith("/admin"):
            response.headers["X-Robots-Tag"] = "noindex, nofollow, noarchive"
            response.headers["Cache-Control"] = "private, no-store, max-age=0"
        return response

    @app.route("/admin/login", methods=["GET", "POST"])
    def admin_login():
        if session.get("playbed_admin"):
            return redirect(url_for("admin_dashboard"))

        error = None
        if request.method == "POST":
            username = (request.form.get("username") or "").strip()
            password = request.form.get("password") or ""

            if not admin_configured():
                error = (
                    "L’accès administrateur n’est pas encore configuré sur Render. "
                    "Configure l’identifiant et le hachage du compte principal."
                )
            elif credentials_valid(username, password):
                session["playbed_admin"] = username
                session["admin_csrf"] = secrets.token_urlsafe(32)
                log_action("login", "Connexion à l’interface administrateur")
                next_url = request.args.get("next", "")
                if next_url.startswith("/admin/"):
                    return redirect(next_url)
                return redirect(url_for("admin_dashboard"))
            else:
                error = "Identifiant ou mot de passe incorrect."

        return render_template("admin/login.html", configured=admin_configured(), error=error)

    @app.route("/admin/logout", methods=["POST"])
    @admin_required
    def admin_logout():
        verify_csrf()
        try:
            log_action("logout", "Déconnexion de l’interface administrateur")
        finally:
            session.pop("playbed_admin", None)
            session.pop("admin_csrf", None)
        return redirect(url_for("admin_login"))

    @app.route("/admin")
    @admin_required
    def admin_dashboard():
        # Dashboard is available to every administrator, but individual sections
        # must follow the same permissions as their dedicated routes.
        permissions = set(session.get("admin_permissions") or ())
        is_super = session.get("admin_role") == "super_admin"
        can = lambda permission: is_super or permission in permissions
        since_24h = (datetime.now(timezone.utc) - timedelta(hours=24)).isoformat()
        metrics = {}
        recent_scores, game_stats, recent_logs = [], [], []
        with db_connection() as conn:
            if can("users"):
                metrics["Comptes joueurs"] = conn.execute(
                    "SELECT COUNT(*) AS n FROM player_accounts"
                ).fetchone()["n"]
                metrics["Anciens pseudos (historique)"] = conn.execute(
                    """SELECT COUNT(DISTINCT s.pseudo) AS n FROM scores s
                    WHERE NOT EXISTS(SELECT 1 FROM player_accounts a WHERE a.handle = s.pseudo)"""
                ).fetchone()["n"]
                metrics["Pseudos bloqués"] = conn.execute(
                    "SELECT COUNT(*) AS n FROM admin_blocked_pseudos"
                ).fetchone()["n"]
            if can("scores"):
                metrics["Scores enregistrés"] = conn.execute(
                    "SELECT COUNT(*) AS n FROM scores"
                ).fetchone()["n"]
                metrics["Parties avec score sur 24 h"] = conn.execute(
                    "SELECT COUNT(*) AS n FROM scores WHERE created_at >= ?", (since_24h,)
                ).fetchone()["n"]
                recent_scores = conn.execute(
                    "SELECT pseudo, game, points, created_at FROM scores ORDER BY created_at DESC LIMIT 10"
                ).fetchall()
            if can("games") or can("scores"):
                game_stats = conn.execute(
                    "SELECT game, COUNT(*) AS plays, SUM(points) AS points FROM scores GROUP BY game ORDER BY plays DESC"
                ).fetchall()
            if can("reports"):
                metrics["Demandes en attente"] = conn.execute(
                    "SELECT COUNT(*) AS n FROM admin_reports WHERE status = 'open'"
                ).fetchone()["n"]
            if can("logs"):
                recent_logs = conn.execute(
                    "SELECT actor, action, details, created_at FROM admin_logs ORDER BY created_at DESC LIMIT 8"
                ).fetchall()

        return render_template(
            "admin/dashboard.html", metrics=metrics, games=games,
            game_stats=game_stats, recent_scores=recent_scores, recent_logs=recent_logs,
        )

    @app.route("/admin/utilisateurs")
    @admin_required
    def admin_users():
        search = (request.args.get("q") or "").strip()[:60]
        kind = request.args.get("type", "account")
        if kind not in {"all", "account", "guest", "blocked"}:
            kind = "account"
        page = max(1, min(100000, request.args.get("page", 1, type=int)))
        page_size = 40
        # An account exists before its first score. A blocked pseudo must also
        # remain manageable after its scores have been deleted.
        relation = """
            WITH identities AS (
                SELECT handle AS pseudo FROM player_accounts
                UNION SELECT pseudo FROM scores
                UNION SELECT pseudo FROM admin_blocked_pseudos
                WHERE NOT EXISTS (SELECT 1 FROM scores s WHERE LOWER(s.pseudo)=LOWER(admin_blocked_pseudos.pseudo))
                  AND NOT EXISTS (SELECT 1 FROM player_accounts a WHERE LOWER(a.handle)=LOWER(admin_blocked_pseudos.pseudo))
            ), stats AS (
                SELECT pseudo, COUNT(*) AS games_played, SUM(points) AS total_points,
                    MAX(created_at) AS last_seen FROM scores GROUP BY pseudo
            ), players AS (
                SELECT i.pseudo, a.handle AS account_handle, a.avatar,
                    COALESCE(s.games_played,0) AS games_played,
                    COALESCE(s.total_points,0) AS total_points, s.last_seen,
                    CASE WHEN EXISTS (SELECT 1 FROM admin_blocked_pseudos b
                        WHERE LOWER(b.pseudo)=LOWER(i.pseudo))
                    THEN 1 ELSE 0 END AS blocked
                FROM identities i
                LEFT JOIN stats s ON s.pseudo = i.pseudo
                LEFT JOIN player_accounts a ON a.handle = i.pseudo
            )
        """
        conditions, params = [], []
        if search:
            # Treat user-entered wildcards literally.
            escaped = search.replace("!", "!!").replace("%", "!%").replace("_", "!_")
            conditions.append("LOWER(pseudo) LIKE LOWER(?) ESCAPE '!'")
            params.append(f"%{escaped}%")
        if kind == "account":
            conditions.append("account_handle IS NOT NULL")
        elif kind == "guest":
            conditions.append("account_handle IS NULL")
        elif kind == "blocked":
            conditions.append("blocked = 1")
        where = " WHERE " + " AND ".join(conditions) if conditions else ""
        with db_connection() as conn:
            total = conn.execute(relation + "SELECT COUNT(*) AS n FROM players" + where, params).fetchone()["n"]
            pages = max(1, (total + page_size - 1) // page_size)
            page = min(page, pages)
            users = conn.execute(
                relation + "SELECT * FROM players" + where +
                " ORDER BY blocked DESC, total_points DESC, pseudo ASC LIMIT ? OFFSET ?",
                (*params, page_size, (page - 1) * page_size),
            ).fetchall()
        return render_template("admin/users.html", users=users, search=search, kind=kind,
                               total=total, page=page, pages=pages)

    @app.route("/admin/utilisateurs/blocage", methods=["POST"])
    @admin_required
    def admin_user_block():
        verify_csrf()
        pseudo = (request.form.get("pseudo") or "").strip()
        action = request.form.get("action")
        reason = (request.form.get("reason") or "").strip()[:300]
        if not pseudo:
            abort(400)

        with db_connection() as conn:
            if action == "block":
                existing = conn.execute(
                    "SELECT pseudo FROM admin_blocked_pseudos WHERE LOWER(pseudo) = LOWER(?)", (pseudo,)
                ).fetchone()
                if not existing:
                    conn.execute(
                        "INSERT INTO admin_blocked_pseudos (pseudo, reason, created_at) VALUES (?, ?, ?)",
                        (pseudo, reason, now_iso()),
                    )
                else:
                    conn.execute(
                        "UPDATE admin_blocked_pseudos SET reason = ?, created_at = ? WHERE LOWER(pseudo) = LOWER(?)",
                        (reason, now_iso(), pseudo),
                    )
                log_text = f"Pseudo bloqué : {pseudo}"
            elif action == "unblock":
                conn.execute("DELETE FROM admin_blocked_pseudos WHERE LOWER(pseudo) = LOWER(?)", (pseudo,))

                log_text = f"Pseudo débloqué : {pseudo}"
            else:
                abort(400)
            conn.commit()
        log_action("user_block", log_text)
        return redirect(url_for("admin_users", q=pseudo))

    @app.route("/admin/utilisateurs/scores/supprimer", methods=["POST"])
    @admin_required
    def admin_user_delete_scores():
        verify_csrf()
        if session.get("admin_role") != "super_admin" and "scores" not in set(session.get("admin_permissions") or []):
            abort(403)
        pseudo = (request.form.get("pseudo") or "").strip()
        if not pseudo:
            abort(400)
        with db_connection() as conn:
            conn.execute("DELETE FROM scores WHERE pseudo = ?", (pseudo,))
            conn.commit()
        log_action("delete_user_scores", f"Scores supprimés pour {pseudo}")
        return redirect(url_for("admin_users", q=pseudo))

    @app.route("/admin/scores")
    @admin_required
    def admin_scores():
        game = (request.args.get("game") or "").strip()[:60]
        pseudo = (request.args.get("pseudo") or "").strip()[:60]
        page = max(1, min(100000, request.args.get("page", 1, type=int)))
        page_size = 50
        clauses, params = [], []
        if game:
            clauses.append("game = ?")
            params.append(game)
        if pseudo:
            escaped = pseudo.replace("!", "!!").replace("%", "!%").replace("_", "!_")
            clauses.append("LOWER(pseudo) LIKE LOWER(?) ESCAPE '!'")
            params.append(f"%{escaped}%")
        where = " WHERE " + " AND ".join(clauses) if clauses else ""
        with db_connection() as conn:
            total = conn.execute("SELECT COUNT(*) AS n FROM scores" + where, params).fetchone()["n"]
            pages = max(1, (total + page_size - 1) // page_size)
            page = min(page, pages)
            scores = conn.execute(
                "SELECT pseudo, game, points, created_at FROM scores" + where
                + " ORDER BY created_at DESC,pseudo,game,points LIMIT ? OFFSET ?",
                (*params, page_size, (page - 1) * page_size),
            ).fetchall()
        return render_template(
            "admin/scores.html", scores=scores, games=games,
            selected_game=game, pseudo_filter=pseudo, total=total, page=page, pages=pages,
        )

    @app.route("/admin/scores/supprimer", methods=["POST"])
    @admin_required
    def admin_score_delete():
        verify_csrf()
        pseudo = request.form.get("pseudo") or ""
        game = request.form.get("game") or ""
        created_at = request.form.get("created_at") or ""
        try:
            points = int(request.form.get("points", ""))
        except ValueError:
            abort(400)
        with db_connection() as conn:
            conn.execute(
                "DELETE FROM scores WHERE pseudo = ? AND game = ? AND points = ? AND created_at = ?",
                (pseudo, game, points, created_at),
            )
            conn.commit()
        log_action("delete_score", f"Score supprimé : {pseudo} / {game} / {points}")
        return redirect(url_for("admin_scores", pseudo=pseudo, game=game))

    @app.route("/admin/jeux")
    @admin_required
    def admin_games():
        from catalog_routes import ARCHIVED_DRILLS, fold, party_library
        from growth import NON_SCORED_GAMES

        search = (request.args.get("q") or "").strip()[:60]
        status = request.args.get("status", "all")
        category = (request.args.get("category") or "").strip()[:60]
        scope = request.args.get("scope", "all")
        if status not in {"all", "enabled", "disabled"}:
            status = "all"
        if scope not in {"all", "autonomous", "mini", "party"}:
            scope = "all"
        with db_connection() as conn:
            rows = conn.execute(
                """SELECT game, COUNT(*) AS plays, SUM(points) AS total_points,
                    MAX(points) AS best_score, MAX(created_at) AS last_played
                    FROM scores GROUP BY game"""
            ).fetchall()
            settings = conn.execute("SELECT key,value FROM admin_settings WHERE key LIKE ?", ("game_enabled:%",)).fetchall()
        stats = {row["game"]: row for row in rows}
        overrides = {row["key"].removeprefix("game_enabled:"): row["value"] for row in settings}
        statuses = {slug: overrides.get(slug, "1") != "0" for slug in games}
        # Public Party entries are catalog metadata, not keys accepted by the
        # existing admin edit/status endpoints. Keep them strictly read-only.
        autonomous = {slug: meta for slug, meta in games.items() if slug not in ARCHIVED_DRILLS}
        mini = {slug: meta for slug, meta in games.items() if slug in ARCHIVED_DRILLS}
        party = party_library()
        groups = (("autonomous", "Jeux autonomes", autonomous),
                  ("mini", "Mini-défis", mini), ("party", "PlayBed Party", party))
        categories = sorted({meta.get("tag", "Jeu") for _, _, entries in groups
                             for meta in entries.values()}, key=fold)
        query = fold(search)
        sections = []
        for key, label, entries in groups:
            if scope not in {"all", key}:
                continue
            managed = key != "party"
            filtered = {
                slug: meta for slug, meta in sorted(entries.items(), key=lambda item: fold(item[1].get("name", item[0])))
                if (not query or query in fold(f"{slug.replace('-', ' ')} {slug} {meta.get('name', '')}"))
                and (not category or meta.get("tag", "Jeu") == category)
                and (status == "all" or (managed and statuses[slug] == (status == "enabled")))
            }
            sections.append(dict(key=key, label=label, entries=filtered, managed=managed,
                                 count=len(filtered), total=len(entries)))
        return render_template("admin/games.html", sections=sections, stats=stats, statuses=statuses,
                               search=search, status_filter=status, category=category, categories=categories,
                               scope=scope, total=sum(s["count"] for s in sections),
                               public_total=len(autonomous)+len(party), autonomous_total=len(autonomous),
                               mini_total=len(mini), party_total=len(party), managed_total=len(games),
                               enabled_count=sum(statuses.values()), non_scored=NON_SCORED_GAMES)

    @app.route("/admin/jeux/statut", methods=["POST"])
    @admin_required
    def admin_game_status():
        verify_csrf()
        slug = request.form.get("game") or ""
        if slug not in games:
            abort(400)
        enabled = request.form.get("enabled") == "1"
        set_setting(f"game_enabled:{slug}", "1" if enabled else "0")
        log_action("game_status", f"{games[slug]['name']} {'activé' if enabled else 'désactivé'}")
        return redirect(url_for("admin_games", q=slug))

    @app.route("/admin/questions")
    @admin_required
    def admin_questions():
        vof = load_custom_questions("vof")
        quiz = load_custom_questions("quiz")
        base_vof_count = 0
        base_quiz_count = 0
        if core_module:
            base_vof_count = len(core_module.load_vof_questions()) - sum(1 for row in vof if int(row["active"]) == 1)
            base_quiz_count = len(core_module.load_quiz_questions()) - sum(1 for row in quiz if int(row["active"]) == 1)
        return render_template(
            "admin/questions.html", vof_questions=vof, quiz_questions=quiz,
            base_vof_count=max(0, base_vof_count), base_quiz_count=max(0, base_quiz_count),
        )

    @app.route("/admin/questions/ajouter", methods=["POST"])
    @admin_required
    def admin_question_add():
        verify_csrf()
        game = request.form.get("game") or ""
        question = (request.form.get("question") or "").strip()
        answer = (request.form.get("answer") or "").strip()
        options_json = None
        if game not in {"vof", "quiz"} or len(question) < 5:
            abort(400)
        if game == "vof":
            answer = answer.lower()
            if answer not in {"vrai", "faux"}:
                abort(400)
        else:
            options = [item.strip() for item in (request.form.get("options") or "").split("|") if item.strip()]
            if len(options) < 2 or answer not in options:
                abort(400)
            options_json = json.dumps(options, ensure_ascii=False)
        timestamp = now_iso()
        with db_connection() as conn:
            conn.execute(
                """
                INSERT INTO admin_questions
                (id, game, question, options_json, answer, active, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (secrets.token_hex(16), game, question, options_json, answer, 1, timestamp, timestamp),
            )
            conn.commit()
        log_action("question_add", f"Question ajoutée à {game}: {question[:120]}")
        return redirect(url_for("admin_questions"))

    @app.route("/admin/questions/statut", methods=["POST"])
    @admin_required
    def admin_question_status():
        verify_csrf()
        question_id = request.form.get("id") or ""
        active = 1 if request.form.get("active") == "1" else 0
        with db_connection() as conn:
            conn.execute(
                "UPDATE admin_questions SET active = ?, updated_at = ? WHERE id = ?",
                (active, now_iso(), question_id),
            )
            conn.commit()
        log_action("question_status", f"Question {question_id} {'activée' if active else 'désactivée'}")
        return redirect(url_for("admin_questions"))

    @app.route("/admin/questions/supprimer", methods=["POST"])
    @admin_required
    def admin_question_delete():
        verify_csrf()
        question_id = request.form.get("id") or ""
        row = None
        with db_connection() as conn:
            row = conn.execute("SELECT question FROM admin_questions WHERE id = ?", (question_id,)).fetchone()
            if row:
                conn.execute("DELETE FROM admin_questions WHERE id = ?", (question_id,))
                conn.commit()
        log_action("question_delete", f"Question supprimée : {(row['question'] if row else question_id)[:120]}")
        return redirect(url_for("admin_questions"))

    @app.route("/admin/signalements")
    @admin_required
    def admin_reports():
        with db_connection() as conn:
            reports = conn.execute(
                """
                SELECT id, reporter_pseudo, target_type, target_value, reason,
                       status, created_at, resolved_at
                FROM admin_reports ORDER BY created_at DESC LIMIT 200
                """
            ).fetchall()
        return render_template("admin/reports.html", reports=reports)

    @app.route("/admin/signalements/statut", methods=["POST"])
    @admin_required
    def admin_report_status():
        verify_csrf()
        report_id = request.form.get("id") or ""
        status = request.form.get("status") or ""
        if status not in {"open", "resolved", "dismissed"}:
            abort(400)
        resolved_at = now_iso() if status != "open" else None
        with db_connection() as conn:
            conn.execute(
                "UPDATE admin_reports SET status = ?, resolved_at = ? WHERE id = ?",
                (status, resolved_at, report_id),
            )
            conn.commit()
        log_action("report_status", f"Signalement {report_id} -> {status}")
        return redirect(url_for("admin_reports"))

    @app.route("/admin/parametres", methods=["GET", "POST"])
    @admin_required
    def admin_settings():
        if request.method == "POST":
            verify_csrf()
            maintenance = "1" if request.form.get("maintenance_mode") == "1" else "0"
            message = (request.form.get("maintenance_message") or "").strip()[:500]
            set_setting("maintenance_mode", maintenance)
            set_setting("maintenance_message", message)
            log_action("settings_update", f"Maintenance {'activée' if maintenance == '1' else 'désactivée'}")
            return redirect(url_for("admin_settings"))
        return render_template(
            "admin/settings.html",
            maintenance_mode=get_setting("maintenance_mode", "0") == "1",
            maintenance_message=get_setting(
                "maintenance_message",
                "PlayBed est momentanément en maintenance. Reviens dans quelques instants.",
            ),
            configured=admin_configured(),
            password_hash_configured=admin_configured(),
            legacy_password_configured=bool(os.environ.get("PLAYBED_ADMIN_PASSWORD", "")),
        )

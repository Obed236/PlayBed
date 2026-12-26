from datetime import datetime, timedelta, timezone
import hashlib
from guest_identity import TOKEN_KEY
import json
from pathlib import Path
from flask import Response
from zoneinfo import ZoneInfo

from flask import redirect, render_template, request, url_for, session

PARIS_TZ = ZoneInfo("Europe/Paris")
VALID_PERIODS = {
    "jour": "Aujourd’hui",
    "semaine": "Cette semaine",
    "mois": "Ce mois",
}


def _local_day(value):
    if not value:
        return None
    try:
        stamp = datetime.fromisoformat(str(value))
    except (TypeError, ValueError):
        return None
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=timezone.utc)
    return stamp.astimezone(PARIS_TZ).date()


def _period_start(period):
    now = datetime.now(PARIS_TZ)
    day_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    if period == "jour":
        local_start = day_start
    elif period == "semaine":
        local_start = day_start - timedelta(days=day_start.weekday())
    elif period == "mois":
        local_start = day_start.replace(day=1)
    else:
        return None
    return local_start.astimezone(timezone.utc).isoformat()


def streak_for(db_connection, pseudo):
    if not pseudo:
        return {
            "current": 0,
            "best": 0,
            "played_today": False,
            "at_risk": False,
            "next_goal": 7,
        }

    with db_connection() as conn:
        rows = conn.execute(
            "SELECT created_at FROM scores WHERE pseudo = ? ORDER BY created_at DESC LIMIT 5000",
            (pseudo,),
        ).fetchall()

    days = sorted(
        {day for row in rows if (day := _local_day(row["created_at"])) is not None}
    )
    if not days:
        return {
            "current": 0,
            "best": 0,
            "played_today": False,
            "at_risk": False,
            "next_goal": 7,
        }

    best = 1
    run = 1
    for previous, current in zip(days, days[1:]):
        if current == previous + timedelta(days=1):
            run += 1
            best = max(best, run)
        else:
            run = 1

    today = datetime.now(PARIS_TZ).date()
    latest = days[-1]
    current_streak = 0
    if latest in {today, today - timedelta(days=1)}:
        current_streak = 1
        cursor = latest
        day_set = set(days)
        while cursor - timedelta(days=1) in day_set:
            cursor -= timedelta(days=1)
            current_streak += 1

    goals = (7, 30, 100, 365)
    next_goal = next((goal for goal in goals if current_streak < goal), current_streak + 100)

    return {
        "current": current_streak,
        "best": best,
        "played_today": today in set(days),
        "at_risk": current_streak > 0 and latest == today - timedelta(days=1),
        "next_goal": next_goal,
    }


def _ranking(conn, period, limit, pseudo=None):
    return conn.execute("""
        WITH totals AS (
            SELECT pseudo, SUM(points) AS total_points, COUNT(*) AS games_played
            FROM scores WHERE created_at >= ? GROUP BY pseudo
        ), ranked AS (
            SELECT *, ROW_NUMBER() OVER (
                ORDER BY total_points DESC, games_played ASC, pseudo ASC
            ) AS position FROM totals
        )
        SELECT ranked.*, CASE WHEN EXISTS (
            SELECT 1 FROM player_accounts a WHERE a.handle = ranked.pseudo
        ) THEN 1 ELSE 0 END AS account_linked FROM ranked
        WHERE pseudo = COALESCE(?, pseudo)
        ORDER BY position LIMIT ?
    """, (_period_start(period) or "", pseudo, limit))


def leaderboard_for(db_connection, games, period="general", limit=50):
    with db_connection() as conn:
        overall = _ranking(conn, period, limit).fetchall()
        records = conn.execute("""
            WITH records AS (
                SELECT game, pseudo, MAX(points) AS points
                FROM scores WHERE created_at >= ? GROUP BY game, pseudo
            ), ranked AS (
                SELECT *, ROW_NUMBER() OVER (
                    PARTITION BY game ORDER BY points DESC, pseudo ASC
                ) AS position FROM records
            )
            SELECT ranked.*, CASE WHEN EXISTS (
                SELECT 1 FROM player_accounts a WHERE a.handle = ranked.pseudo
            ) THEN 1 ELSE 0 END AS account_linked
            FROM ranked WHERE position <= 5 ORDER BY game, position
        """, (_period_start(period) or "",)).fetchall()
    best_by_game = {slug: [] for slug in games}
    for record in records:
        if record["game"] in best_by_game:
            best_by_game[record["game"]].append(record)
    return overall, best_by_game


def rank_for(db_connection, pseudo, period="general"):
    if not pseudo:
        return None
    with db_connection() as conn:
        row = _ranking(conn, period, 1, pseudo).fetchone()
    return row["position"] if row else None


def register_engagement(app, games, db_connection, current_pseudo):
    static_dir = Path(app.static_folder)
    worker = (static_dir / "service-worker.js").read_text(encoding="utf-8")
    files = sorted(path for path in static_dir.rglob("*")
                   if path.suffix in {".js", ".css", ".png"} and path.name != "service-worker.js")
    versions = {path.relative_to(static_dir).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()[:12]
                for path in files}
    assets = [f"/static/{name}?v={version}" for name, version in versions.items()]
    assets.append("/static/offline.html")
    # The growing library must not download every game to a new phone before
    # its first visit. Only the common shell is precached; immutable game
    # resources are cached when they are actually requested.
    shell_names = {"css/style.css", "css/platform.css", "css/engagement.css", "css/growth.css",
                   "css/navigation.css", "css/app-layout.css", "css/arcade.css", "css/game-motion.css",
                   "js/main.js", "js/platform.js", "js/pwa.js", "js/growth.js",
                   "js/navigation-swipe.js", "js/mobile-drawer.js", "js/csp-events.js", "js/game-motion.js",
                   "icons/playbed-180.png", "icons/playbed-192.png", "icons/playbed-512.png", "icons/playbed-maskable-512.png"}
    shell = [f"/static/{name}?v={version}" for name, version in versions.items() if name in shell_names]
    shell.append("/static/offline.html")
    digest = hashlib.sha256((worker + json.dumps(assets) + json.dumps(shell)).encode() +
                            (static_dir / "offline.html").read_bytes()).hexdigest()[:16]

    @app.url_defaults
    def static_version(endpoint, values):
        if endpoint == "static" and values.get("filename") in versions:
            values["v"] = versions[values["filename"]]

    @app.context_processor
    def inject_engagement():
        pseudo = current_pseudo()
        endpoint = request.endpoint or ""
        if not pseudo or TOKEN_KEY in session or endpoint not in {
            "platform_profile",
            "leaderboard",
            "platform_period_leaderboard",
        }:
            return {"engagement_streak": None, "engagement_ranks": {}}

        profile = endpoint == "platform_profile"
        period = (request.view_args or {}).get("period", "general")
        periods = [*VALID_PERIODS, "general"] if profile else [period]
        return {
            "engagement_streak": streak_for(db_connection, pseudo) if profile else None,
            "engagement_ranks": {key: rank_for(db_connection, pseudo, key) for key in periods},
        }

    @app.route("/classement/periode/<period>")
    def platform_period_leaderboard(period):
        if period not in VALID_PERIODS:
            return redirect(url_for("leaderboard"))
        overall, best_by_game = leaderboard_for(db_connection, games, period)
        return render_template(
            "leaderboard.html",
            overall=overall,
            best_by_game=best_by_game,
            games=games,
            pseudo=current_pseudo(),
            period=period,
            period_label=VALID_PERIODS[period],
        )

    @app.route("/manifest.webmanifest")
    def pwa_manifest():
        # Keep the installed application's identity stable, but version each
        # icon URL so an update cannot accidentally reuse the old cached PNG.
        manifest = json.loads((static_dir / "manifest.webmanifest").read_text(encoding="utf-8"))
        for icon in manifest["icons"]:
            filename = icon["src"].removeprefix("/static/")
            icon["src"] = url_for("static", filename=filename)
        response = Response(json.dumps(manifest, ensure_ascii=False), mimetype="application/manifest+json")
        response.headers["Cache-Control"] = "no-cache"
        return response

    @app.route("/service-worker.js")
    def pwa_service_worker():
        response = Response(
            f"self.playbedVersion={json.dumps(digest)};self.playbedAssets={json.dumps(assets)};self.playbedShell={json.dumps(shell)};\n" + worker,
            mimetype="application/javascript",
        )
        response.headers["Service-Worker-Allowed"] = "/"
        response.headers["Cache-Control"] = "no-cache"
        return response

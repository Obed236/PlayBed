import hashlib
import os
import re
import secrets
import time
from urllib.parse import urlsplit

from flask import abort, g, jsonify, request, session, url_for
from werkzeug.exceptions import SecurityError


UNSAFE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}
SUPPORT_WRITE_ENDPOINTS = frozenset({"contact_administrator", "public_report"})
# These endpoints are invariant across player/admin sessions. Preserve their
# public/static caching and existing policy, including PWA versioned assets.
SESSION_INDEPENDENT_ENDPOINTS = frozenset({
    "static", "favicon", "health", "readiness", "ads_txt", "robots_txt",
    "sitemap_xml", "pwa_manifest", "pwa_service_worker",
})

_SCRIPT_OR_STYLE_TAG = re.compile(
    r"<(?P<tag>script|style)\b(?![^>]*\bnonce\s*=)(?P<attrs>[^>]*)>",
    re.IGNORECASE,
)
_BODY_CLOSE_TAG = re.compile(r"</body\s*>", re.IGNORECASE)
_CSP_EVENTS_SCRIPT = "/static/js/csp-events.js"


def _nonce_html_response(response, nonce):
    """Attach the request nonce to inline script/style tags and load the CSP bridge."""
    if response.direct_passthrough or response.mimetype != "text/html":
        return response

    body = response.get_data(as_text=True)
    if not body:
        return response

    def add_nonce(match):
        return f'<{match.group("tag")} nonce="{nonce}"{match.group("attrs")}>'

    body = _SCRIPT_OR_STYLE_TAG.sub(add_nonce, body)

    if _CSP_EVENTS_SCRIPT not in body:
        bridge = (
            f'<script nonce="{nonce}" defer src="{url_for('static', filename='js/csp-events.js')}" '
            'data-playbed-csp-events="true"></script>'
        )
        if _BODY_CLOSE_TAG.search(body):
            body = _BODY_CLOSE_TAG.sub(lambda match: bridge + match.group(0), body, count=1)
        else:
            body += bridge

    response.set_data(body)
    return response


def register_security(app, db_connection):
    """Central security policy: rate limiting, origin checks and hardened response headers."""

    configured_hosts = os.environ.get(
        "PLAYBED_TRUSTED_HOSTS",
        "playbed.fr,www.playbed.fr,playbed.onrender.com,localhost,127.0.0.1",
    )
    trusted_hosts = [host.strip() for host in configured_hosts.split(",") if host.strip()]
    if trusted_hosts:
        app.config["TRUSTED_HOSTS"] = trusted_hosts


    def client_ip():
        return (request.remote_addr or "unknown")[:128]

    def bucket_key(label):
        raw = f"{label}|{client_ip()}".encode("utf-8", "ignore")
        return hashlib.sha256(raw).hexdigest()

    def hit_rate_limit(label, limit, window_seconds):
        now = int(time.time())
        key = bucket_key(label)
        with db_connection() as conn:
            # A single atomic upsert serializes competing requests for the
            # same bucket in SQLite and PostgreSQL, including across workers.
            cutoff = now - window_seconds
            row = conn.execute(
                """INSERT INTO security_rate_limits (bucket_key, window_start, hits)
                   VALUES (?, ?, 1)
                   ON CONFLICT (bucket_key) DO UPDATE SET
                       window_start = CASE
                           WHEN security_rate_limits.window_start <= ? THEN excluded.window_start
                           ELSE security_rate_limits.window_start END,
                       hits = CASE
                           WHEN security_rate_limits.window_start <= ? THEN 1
                           WHEN security_rate_limits.hits >= ? THEN security_rate_limits.hits
                           ELSE security_rate_limits.hits + 1 END
                   RETURNING window_start, hits""",
                (key, now, cutoff, cutoff, limit + 1),
            ).fetchone()
            hits = int(row["hits"])
            window_start = int(row["window_start"])

            if now % 97 == 0:
                conn.execute(
                    "DELETE FROM security_rate_limits WHERE window_start < ?",
                    (now - 86400,),
                )
            conn.commit()

        retry_after = max(1, window_seconds - (now - window_start))
        return hits > limit, retry_after

    def reject_rate_limit(retry_after):
        if request.path.startswith("/api/"):
            response = jsonify({"ok": False, "error": "rate_limited"})
            response.status_code = 429
        else:
            response = app.response_class(
                "Trop de requêtes. Réessaie dans quelques instants.",
                status=429,
                mimetype="text/plain",
            )
        response.headers["Retry-After"] = str(retry_after)
        response.headers["Cache-Control"] = "private, no-store"
        return response

    def same_origin_request():
        origin = request.headers.get("Origin")
        if not origin:
            return True
        try:
            origin_parts = urlsplit(origin)
        except ValueError:
            return False
        origin_host = (origin_parts.netloc or "").lower()
        request_host = (request.host or "").lower()
        return origin_parts.scheme in {"https", "http"} and origin_host == request_host

    @app.before_request
    def prepare_csp_nonce():
        # One unpredictable nonce per HTTP response. Inline blocks only execute when
        # PlayBed itself stamped them with this nonce.
        g.csp_nonce = secrets.token_urlsafe(18)

    @app.before_request
    def enforce_security_policy():
        # Flask has already refused an untrusted host during routing. Do not
        # inspect request.host or try to build a URL for that invalid request.
        if isinstance(request.routing_exception, SecurityError):
            return app.response_class("Requête invalide.", status=400, mimetype="text/plain")
        if request.method in UNSAFE_METHODS and not same_origin_request():
            abort(403)

        support_write = request.method == "POST" and request.endpoint in SUPPORT_WRITE_ENDPOINTS
        try:
            if support_write:
                # The session-based cooldown remains in place. These independent
                # shared IP buckets also cover new browsers and both report forms.
                for label, limit, window in (
                    ("support-write-minute", 5, 60),
                    ("support-write-hour", 20, 3600),
                ):
                    limited, retry_after = hit_rate_limit(label, limit, window)
                    if limited:
                        return reject_rate_limit(retry_after)

            if request.path.startswith("/compte/") and request.method == "POST":
                auth = request.path in {"/compte/acces", "/compte/recuperer", "/compte/nouveau-code"}
                limited, retry_after = hit_rate_limit("account" if auth else "friends", 15 if auth else 90, 60)
                if limited:
                    return reject_rate_limit(retry_after)

            if request.path == "/admin/login" and request.method == "POST":
                limited, retry_after = hit_rate_limit("admin-login", 10, 15 * 60)
                if limited:
                    return reject_rate_limit(retry_after)

            if request.path == "/api/memory-flip" and request.method == "POST":
                limited, retry_after = hit_rate_limit("memory-flip", 180, 60)
                if limited:
                    return reject_rate_limit(retry_after)

            if request.path == "/api/memory-score" and request.method == "POST":
                limited, retry_after = hit_rate_limit("memory-score-legacy", 10, 60)
                if limited:
                    return reject_rate_limit(retry_after)

            if request.path == "/pseudo" and request.method == "POST":
                limited, retry_after = hit_rate_limit("pseudo-change", 30, 60)
                if limited:
                    return reject_rate_limit(retry_after)

            if request.endpoint == "ludo.room" and request.method == "GET":
                limited, retry_after = hit_rate_limit("ludo-room-read", 40, 60)
                if limited:
                    return reject_rate_limit(retry_after)

            if request.method in UNSAFE_METHODS and request.path.startswith("/ludo"):
                if request.endpoint == "ludo.join":
                    bucket, limit = "ludo-join", 20
                elif request.endpoint == "ludo.chat":
                    bucket = "ludo-chat-" + session.sid if not session.new else "ludo-chat-new"
                    limit = 240 if not session.new else 30
                elif request.endpoint == "ludo.state" and not session.new:
                    bucket, limit = "ludo-state-" + session.sid, 180
                else:
                    bucket, limit = "ludo-room", 30
                limited, retry_after = hit_rate_limit(bucket, limit, 60)
                if limited:
                    return reject_rate_limit(retry_after)

            if request.method in UNSAFE_METHODS and request.path.startswith(
                ("/party", "/imposteur", "/action-verite", "/jeux/imposteur", "/jeux/action-verite")
            ):
                bucket = "room-write"
                if request.endpoint == "party.state" and not session.new:
                    bucket = "party-vote-" + session.sid
                limited, retry_after = hit_rate_limit(bucket, 180, 60)
                if limited:
                    return reject_rate_limit(retry_after)
        except Exception:
            app.logger.exception("Rate limiting temporairement indisponible")
            if support_write:
                response = app.response_class(
                    "Support momentanément indisponible. Réessaie dans quelques instants.",
                    status=503, mimetype="text/plain",
                )
                response.headers["Retry-After"] = "60"
                response.headers["Cache-Control"] = "private, no-store"
                return response
            if request.endpoint in {"ludo.chat","ludo.join","ludo.room"} or (request.path.startswith("/compte/") and request.method == "POST"):
                abort(503)
            if request.path == "/admin/login" and request.method == "POST":
                return app.response_class(
                    "Connexion administrateur temporairement indisponible.",
                    status=503,
                    mimetype="text/plain",
                )

        return None

    @app.after_request
    def harden_response(response):
        is_admin = request.path.startswith("/admin")
        nonce = getattr(g, "csp_nonce", secrets.token_urlsafe(18))

        if isinstance(request.routing_exception, SecurityError):
            # There is no URL adapter for a rejected Host. Avoid URL generation
            # and never reflect the untrusted hostname in the error body.
            response = app.response_class("Requête invalide.", status=400, mimetype="text/plain")
            response.headers["Cache-Control"] = "private, no-store"
        else:
            response = _nonce_html_response(response, nonce)

        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer" if request.blueprint in {"ludo", "party"} else "strict-origin-when-cross-origin"
        voice_allowed = request.endpoint == "ludo.room" and getattr(g, "ludo_voice_allowed", False)
        microphone = "(self)" if voice_allowed else "()"
        response.headers["Permissions-Policy"] = f"camera=(), microphone={microphone}, geolocation=(), payment=(), usb=()"
        response.headers["Cross-Origin-Resource-Policy"] = "same-origin"
        response.headers["X-Permitted-Cross-Domain-Policies"] = "none"

        if is_admin:
            response.headers["X-Frame-Options"] = "DENY"
            response.headers["Cross-Origin-Opener-Policy"] = "same-origin"
            response.headers["Cache-Control"] = "no-store, max-age=0"
            response.headers["Pragma"] = "no-cache"
            response.headers["X-Robots-Tag"] = "noindex, nofollow, noarchive"
            response.headers["Content-Security-Policy"] = (
                "default-src 'self'; "
                f"script-src 'self' 'nonce-{nonce}' 'strict-dynamic'; "
                "script-src-attr 'none'; "
                f"style-src 'self' 'nonce-{nonce}'; "
                f"style-src-elem 'self' 'nonce-{nonce}'; "
                "style-src-attr 'unsafe-inline'; "
                "img-src 'self' data:; "
                "font-src 'self' data:; "
                "connect-src 'self'; "
                "frame-ancestors 'none'; "
                "form-action 'self'; "
                "base-uri 'self'; "
                "object-src 'none'; "
                "upgrade-insecure-requests"
            )
        else:
            response.headers["X-Frame-Options"] = "SAMEORIGIN"
            response.headers["Cross-Origin-Opener-Policy"] = "same-origin-allow-popups"
            response.headers["Content-Security-Policy"] = (
                "default-src 'self'; "
                f"script-src 'self' 'nonce-{nonce}' 'strict-dynamic' "
                "https://*.googletagmanager.com https://*.googlesyndication.com "
                "https://*.google.com https://*.doubleclick.net https://*.gstatic.com "
                "https://*.googleadservices.com; "
                "script-src-attr 'none'; "
                f"style-src 'self' 'nonce-{nonce}' https:; "
                f"style-src-elem 'self' 'nonce-{nonce}' https:; "
                "style-src-attr 'unsafe-inline'; "
                "img-src 'self' data: blob: https:; "
                "font-src 'self' data: https:; "
                f"media-src 'self'{' blob:' if voice_allowed else ''}; "
                "connect-src 'self' https://*.google-analytics.com https://*.googlesyndication.com "
                "https://*.google.com https://*.doubleclick.net https://*.googleadservices.com; "
                "frame-src 'self' https://*.googlesyndication.com https://*.google.com https://*.doubleclick.net; "
                "frame-ancestors 'self'; "
                "form-action 'self'; "
                "base-uri 'self'; "
                "object-src 'none'; "
                "upgrade-insecure-requests"
            )

        # Dynamic pages render the current player's identity, even when the
        # requested page is publicly accessible. Separate anonymous variants
        # from cookie-authenticated variants and never store a personalized
        # response, including session mutations, redirects and errors.
        if request.endpoint not in SESSION_INDEPENDENT_ENDPOINTS:
            response.vary.add("Cookie")
            if (is_admin or session or session.modified
                    or request.method not in {"GET", "HEAD"}
                    or response.status_code >= 300):
                response.headers["Cache-Control"] = (
                    "private, no-store, max-age=0" if is_admin else "private, no-store"
                )
        elif response.status_code >= 400:
            # Even invariant failures must not linger in browser/proxy caches.
            # Successful responses and conditional 304s keep their own policy.
            response.cache_control.public = None
            response.cache_control.s_maxage = None
            response.cache_control.no_store = True
        if request.is_secure:
            response.headers["Strict-Transport-Security"] = "max-age=63072000; includeSubDomains; preload"

        return response

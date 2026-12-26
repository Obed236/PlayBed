"""One real player account is required for every PlayBed game and room."""
from urllib.parse import unquote, urlsplit

from flask import current_app, jsonify, redirect, request, session, url_for
from werkzeug.exceptions import HTTPException

# Public discovery, legal pages, support and account access are the exceptions.
# New gameplay endpoints are protected by default. Administration has separate
# authentication and authorization and is never unlocked by a player account.
PUBLIC_ENDPOINTS = frozenset({
    "home", "about_page", "how_to_play_page", "faq_page", "privacy_page", "terms_page",
    "ads_txt", "robots_txt", "sitemap_xml", "favicon", "health", "readiness", "static",
    "games_catalog", "catalogue_metadata", "platform_game_detail", "platform_guides", "platform_guide_detail",
    "platform_news", "platform_contact", "contact_administrator", "public_report",
    "platform_legal", "creator_page", "site_map_page", "pwa_manifest", "pwa_service_worker",
    "leaderboard", "platform_period_leaderboard", "growth_public_profile",
    "social.account", "social.access", "social.recover", "social.deletion_complete", "set_pseudo", "clear_pseudo",
    "mobile.start", "mobile.redeem",
    "mobile_links.invitation", "mobile_links.apple_association", "mobile_links.android_association",
})

# Polling/API endpoints cannot replay a game mutation via a login redirect.
API_ENDPOINTS = frozenset({
    "memory_flip", "memory_score", "strategy_api", "naval_cards_api",
    "classics_api", "board_plus_api", "abstract_api", "party.state",
    "party.qr", "ludo.state", "ludo.chat", "av_room_state", "im_state",
})


def player_pseudo():
    # social.check_version validates the account/password version on each
    # request. The deprecated guest pseudo is kept in its server-side session
    # solely to support the existing, proof-based migration at authentication.
    return session.get("handle")


def may_resume_room():
    return bool(player_pseudo())


def admin_endpoint(endpoint):
    return endpoint.startswith("admin_")


def safe_return(value):
    """Allow only known same-site player GET pages, never external URLs."""
    if not isinstance(value, str) or not value or len(value) > 600:
        return None
    if not value.startswith("/") or value.startswith("//"):
        return None
    try:
        parts = urlsplit(value)
        decoded = unquote(parts.path)
        if (parts.scheme or parts.netloc or parts.fragment or not decoded.startswith("/")
                or decoded.startswith("//") or "\\" in unquote(value)
                or any(ord(char) < 32 or ord(char) == 127 for char in unquote(value))):
            return None
        adapter = current_app.url_map.bind("localhost")
        endpoint, _ = adapter.match(decoded, method="GET")
    except (ValueError, HTTPException):
        return None
    if endpoint in PUBLIC_ENDPOINTS or endpoint in API_ENDPOINTS or admin_endpoint(endpoint):
        return None
    return value


def enforce():
    endpoint = request.endpoint
    if (endpoint is None or endpoint in PUBLIC_ENDPOINTS or admin_endpoint(endpoint)
            or player_pseudo()):
        return None
    # Never attempt to repeat POST requests after login. A GET invitation or
    # game link carries its exact local path and room/game selection through.
    target = safe_return(request.full_path.rstrip("?")) if request.method in {"GET", "HEAD"} else None
    login_url = url_for("social.account", next=target)
    if endpoint in API_ENDPOINTS or request.is_json:
        response = jsonify(error="Connecte-toi à ton compte PlayBed pour jouer.", login_url=login_url)
        response.status_code = 401
    elif request.method not in {"GET", "HEAD"}:
        # Legacy open tabs must not submit moves after their account expires.
        # Non-JSON forms return to sign-in; the player acts again deliberately.
        response = redirect(login_url, code=303)
    else:
        response = redirect(login_url)
    response.headers["Cache-Control"] = "private, no-store"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response

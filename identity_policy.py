"""Account authorization and explicitly scoped guest solo/local gameplay."""
import re
from urllib.parse import unquote, urlsplit

from flask import current_app, jsonify, redirect, request, session, url_for
from werkzeug.exceptions import HTTPException

# Public discovery and account access remain public. Guest gameplay is
# explicitly allowlisted; every new endpoint defaults to account-only.
# Administration retains its independent authentication and authorization.
PUBLIC_ENDPOINTS = frozenset({
    "home", "about_page", "how_to_play_page", "faq_page", "privacy_page", "terms_page",
    "ads_txt", "robots_txt", "sitemap_xml", "favicon", "health", "readiness", "static",
    "games_catalog", "catalogue_metadata", "platform_game_detail", "platform_guides", "platform_guide_detail",
    "platform_news", "platform_contact", "contact_administrator", "public_report",
    "platform_legal", "creator_page", "site_map_page", "pwa_manifest", "pwa_service_worker",
    "leaderboard", "platform_period_leaderboard", "growth_public_profile",
    "social.account", "social.access", "social.recover", "social.guest_alias", "set_pseudo", "clear_pseudo",
})

# Polling/API endpoints cannot replay a game mutation via a login redirect.
API_ENDPOINTS = frozenset({
    "memory_flip", "memory_score", "strategy_api", "naval_cards_api",
    "classics_api", "board_plus_api", "abstract_api", "party.state",
    "party.qr", "ludo.state", "ludo.chat", "av_room_state", "im_state",
})


# Fixed map from gameplay page/API to the registered game endpoint. Never
# infer permission from a URL prefix, catalogue search, or an arbitrary slug.
GAME_PAGES = frozenset({
    "strategy_game", "puzzle_play", "action_arcade_game", "classics_game",
    "classic_puzzle_game", "more_arcade_game", "naval_cards_game", "casual_game",
    "sports_arcade_game", "brain_game", "tabletop_game", "word_logic_game",
    "board_plus_game", "card_classic_game", "sport_classic_game", "puzzle_plus_game",
    "abstract_game", "general_game", "original_game",
})
GAME_APIS = {
    "strategy_api": "strategy_game", "classics_api": "classics_game",
    "naval_cards_api": "naval_cards_game", "board_plus_api": "board_plus_game",
    "abstract_api": "abstract_game", "original_asset": "original_game",
}
GAME_ENTRY_POINTS = frozenset({"start_game", "play_game"}) | GAME_PAGES
GAME_DISPATCH = GAME_ENTRY_POINTS | {"restart_game"}
FIXED_GAME_PAGES = frozenset({"extra_calcul", "extra_melange", "extra_suite", "extra_pair",
                             "extra_chrono", "av_home", "av_local", "ludo.home"})
GUEST_ACTIONS = frozenset({"memory_flip", "memory_score", "ludo.create", "ludo.room", "ludo.state", "platform_profile", "social.logout", "party.room_page", "party.guest_join", "party.state"})


def is_account():
    # social.check_version validates the signed server-side session before the
    # authorization hook. A guest pseudo never substitutes for this identity.
    return bool(session.get("handle"))


def guest_identity():
    if is_account():
        return None
    from guest_identity import guest_pseudo
    return guest_pseudo()


def is_guest():
    return bool(guest_identity())


def guest_online_request(action=None, mode=None, code=None):
    """Reject explicit online operations before loading or altering a room."""
    return is_guest() and (action == "join" or (action == "create" and mode == "online")
                           or bool(isinstance(code, str) and re.fullmatch(r"[0-9]{5}", code)))


def guest_room_allowed(room):
    # The format of old room codes is not proof of mode or membership.
    return not is_guest() or room.get("mode") in ("solo", "local")


def player_pseudo():
    return session.get("handle") or guest_identity()


def may_resume_room():
    # The existing Ludo resume shortcut points only to an online room.
    return is_account()


def guest_game_allowed(endpoint, game):
    if endpoint in FIXED_GAME_PAGES or endpoint in GUEST_ACTIONS:
        return True
    if endpoint not in GAME_DISPATCH and endpoint not in GAME_APIS:
        return False
    from core import GAMES
    meta = GAMES.get(game)
    if not meta or not {"solo", "local"}.intersection(meta.get("modes", ())):
        return False
    if endpoint in GAME_PAGES or endpoint in GAME_APIS:
        page = GAME_APIS.get(endpoint, endpoint)
        return meta.get("arcade_endpoint") == page
    return True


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


def account_required():
    # Never attempt to repeat POST requests after login. A GET invitation or
    # game link carries its exact local path and room/game selection through.
    target = safe_return(request.full_path.rstrip("?")) if request.method in {"GET", "HEAD"} else None
    login_url = url_for("social.account", next=target)
    if request.endpoint in API_ENDPOINTS or request.is_json:
        response = jsonify(error="Connecte-toi à ton compte PlayBed pour cette fonctionnalité.", login_url=login_url)
        response.status_code = 401
    elif request.method not in {"GET", "HEAD"}:
        response = redirect(login_url, code=303)
    else:
        response = redirect(login_url)
    response.headers["Cache-Control"] = "private, no-store"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response


def enforce():
    endpoint = request.endpoint
    if endpoint is None or endpoint in PUBLIC_ENDPOINTS or admin_endpoint(endpoint) or is_account():
        return None
    if endpoint == "party.invite" and request.method in {"GET", "HEAD"}:
        return None  # generic invitation only; never creates a guest or loads room state
    game = (request.view_args or {}).get("game")
    if not guest_game_allowed(endpoint, game):
        return account_required()
    if is_guest():
        return None
    # A deliberate GET to an actual playable game creates an identity. Never
    # bootstrap guests from assets, polling, writes, invitations or arbitrary
    # endpoint names. A stale/invalid proof is handled by the identity helper.
    if request.method == "GET" and (endpoint in GAME_ENTRY_POINTS or endpoint in FIXED_GAME_PAGES):
        from guest_identity import ensure_guest
        if ensure_guest():
            return None
    return account_required()

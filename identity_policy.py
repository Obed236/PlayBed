"""Account authorization and proof-scoped public guest gameplay."""
import re
from urllib.parse import unquote, urlsplit

from flask import abort, current_app, jsonify, redirect, request, session, url_for
from werkzeug.exceptions import HTTPException

# Public discovery and account access remain public. Guest gameplay is
# explicitly allowlisted; every new endpoint defaults to account-only.
# Administration retains its independent authentication and authorization.
PUBLIC_ENDPOINTS = frozenset({
    "home", "about_page", "how_to_play_page", "faq_page", "privacy_page", "terms_page",
    "ads_txt", "robots_txt", "sitemap_xml", "favicon", "health", "readiness", "static",
    "games_catalog", "studio_retired", "catalogue_metadata", "platform_game_detail", "platform_guides", "platform_guide_detail",
    "platform_news", "platform_contact", "contact_administrator", "public_report",
    "platform_legal", "site_map_page", "pwa_manifest", "pwa_service_worker",
    "leaderboard", "platform_period_leaderboard", "growth_public_profile",
    "social.account", "social.access", "social.recover", "social.guest_choice", "social.guest_alias", "set_pseudo", "clear_pseudo",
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
ROOM_GET_PAGES = frozenset({
    "rooms_catalog", "party.home", "party.room_page", "ludo.room", "ludo.resume",
    "av_create_room", "av_join_room", "av_room", "im_home", "im_create", "im_room",
})
GUEST_ACTIONS = ROOM_GET_PAGES | frozenset({
    "memory_flip", "memory_score", "platform_profile", "social.logout",
    "ludo.create", "ludo.join", "ludo.state", "ludo.chat",
    "party.create", "party.guest_join", "party.join", "party.qr", "party.state",
    "av_room_start", "av_room_return", "av_room_choose", "av_room_next", "av_room_close",
    "av_room_state", "av_room_preference", "av_room_answer",
    "im_join_private", "im_join_public", "im_start", "im_clue", "im_vote", "im_chat",
    "im_replay", "im_leave", "im_close", "im_state",
})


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
    """Online modes are available; native engines still enforce membership."""
    return False


def guest_room_allowed(room):
    return True


def player_pseudo():
    return session.get("handle") or guest_identity()


def may_resume_room():
    return is_account() or is_guest()


def guest_game_allowed(endpoint, game):
    if endpoint in FIXED_GAME_PAGES or endpoint in GUEST_ACTIONS:
        return True
    if endpoint not in GAME_DISPATCH and endpoint not in GAME_APIS:
        return False
    from core import GAMES
    meta = GAMES.get(game)
    if not meta:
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


def safe_guest_return(value):
    """Only a guest-eligible GET can follow explicit alias selection."""
    target = safe_return(value)
    if not target:
        return None
    try:
        endpoint, args = current_app.url_map.bind("localhost").match(unquote(urlsplit(target).path), method="GET")
    except (ValueError, HTTPException):
        return None
    if endpoint in ROOM_GET_PAGES or endpoint in {"party.invite", "platform_profile"}:
        return target
    if endpoint in GAME_DISPATCH or endpoint in FIXED_GAME_PAGES:
        if guest_game_allowed(endpoint, args.get("game")):
            return target
    return None


def guest_choice_required(target=None):
    target = safe_guest_return(target)
    location = url_for("social.guest_choice", next=target)
    if request.endpoint in API_ENDPOINTS or request.is_json:
        response = jsonify(error="Choisis ton pseudo dans ton profil avant de commencer une nouvelle partie.", login_url=location)
        response.status_code = 401
    else:
        response = redirect(location, code=302 if request.method in {"GET", "HEAD"} else 303)
    response.headers["Cache-Control"] = "private, no-store"
    return response


# Old guests with generated aliases may finish their existing matches. The
# server entry/mutation checks below only prevent starting another match.
EXTRA_SESSIONS = {"extra_calcul":"extra_calcul", "extra_melange":"extra_melange", "extra_suite":"extra_suite",
                  "extra_pair":"extra_pair", "extra_chrono":"extra_chrono"}
NATIVE_RESUME = {"strategy_game":"strategy_", "classics_game":"classics_", "naval_cards_game":"naval_",
                 "board_plus_game":"board_plus_", "abstract_game":"abstract_"}


def legacy_guest_new_entry(endpoint, game):
    if endpoint in {"ludo.create", "ludo.join", "party.create",
                    "av_create_room", "av_join_room", "im_create", "im_join_private", "im_join_public"}:
        return True
    if endpoint in {"start_game", "restart_game", "ludo.home", "av_home"}:
        return True
    if endpoint == "play_game":
        extra = EXTRA_SESSIONS.get("extra_" + (game or ""))
        if extra:
            return not bool(session.get(extra))
        state = session.get("current_game")
        return not isinstance(state, dict) or state.get("game") != game
    if endpoint in EXTRA_SESSIONS:
        return not bool(session.get(EXTRA_SESSIONS[endpoint]))
    if endpoint == "av_local":
        return not session.get("av_local") or request.form.get("action") in {"setup", "reset"}
    if endpoint in GAME_PAGES:
        prefix = NATIVE_RESUME.get(endpoint)
        return not (prefix and session.get(prefix + (game or "")))
    if endpoint in GAME_APIS and request.method == "POST":
        data = request.get_json(silent=True)
        return isinstance(data, dict) and (data.get("action") == "rematch" or (data.get("action") in {"create", "join"}))
    if endpoint == "ludo.state" and request.method == "POST":
        data = request.get_json(silent=True)
        return isinstance(data, dict) and data.get("action") in {"rematch", "restart"}
    return False


def guest_group_seat_allowed(endpoint):
    """Check a previously admitted AV/IM seat's original moderated alias."""
    family = ("av", "av_memberships") if endpoint.startswith("av_") else ("im", "im_memberships") if endpoint.startswith("im_") else None
    if not family:
        return True
    code=(request.view_args or {}).get("code") or request.form.get("code")
    memberships=session.get(family[1],{})
    token=memberships.get(code) if isinstance(memberships,dict) and isinstance(code,str) else None
    if not token:
        return True
    from database import db_connection
    from guest_identity import _blocked
    table="av_players" if family[0]=="av" else "im_players"
    with db_connection() as conn:
        row=conn.execute(f"SELECT name FROM {table} WHERE room_code=? AND player_token=?",(code,token)).fetchone()
        return not row or not _blocked(conn,row["name"].casefold().removeprefix("@").removesuffix(" (invité)"))


def enforce():
    endpoint = request.endpoint
    if endpoint is None or endpoint in PUBLIC_ENDPOINTS or admin_endpoint(endpoint) or is_account():
        return None
    if endpoint == "party.invite" and request.method in {"GET", "HEAD"}:
        return None  # generic invitation only; never creates a guest or loads room state
    game = (request.view_args or {}).get("game")
    if not guest_game_allowed(endpoint, game):
        return account_required()
    from guest_identity import TOKEN_KEY, current_guest, alias_required
    guest = current_guest()
    if guest:
        if not guest_group_seat_allowed(endpoint):
            abort(403)
        if request.method == "POST" and (endpoint.startswith("av_") or endpoint.startswith("im_")):
            # Native group forms use the same per-session token as Party.
            from party import require_csrf
            require_csrf()
        if alias_required(guest) and legacy_guest_new_entry(endpoint, game):
            target = request.full_path.rstrip("?") if request.method in {"GET", "HEAD"} else url_for("start_game", game=game) if game else url_for("ludo.home") if endpoint.startswith("ludo.") else None
            return guest_choice_required(target)
        return None
    if TOKEN_KEY not in session and request.method == "GET" and (endpoint in GAME_DISPATCH or endpoint in FIXED_GAME_PAGES or endpoint in ROOM_GET_PAGES):
        return guest_choice_required(request.full_path.rstrip("?"))
    return account_required()

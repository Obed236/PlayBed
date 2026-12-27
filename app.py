import os

from flask import g, jsonify, redirect, render_template, request, session, url_for

import core as core_module
import identity_policy
from core import app, GAMES, db_connection, current_pseudo, init_db, save_score, load_words, load_quiz_questions
from engagement import register_engagement
from platform_routes import register_platform_routes, GUIDES, GAME_CONTENT
from editorial_guides import EDITORIAL_GUIDES
from extra_games import EXTRA_GAMES, EXTRA_GAME_CONTENT, register_extra_games
from chrono_variation import register_variable_chrono
from action_verite import ACTION_GAME, ACTION_GAME_CONTENT, register_action_verite
from action_verite_preferences import register_action_verite_preferences
from action_verite_no_repeat import register_action_verite_no_repeat
from action_verite_answers import register_action_verite_answers
from action_verite_recovery import register_action_verite_recovery
from imposteur import IMPOSTEUR_GAME, IMPOSTEUR_GAME_CONTENT, register_imposteur
from versus import VersusManager
from creator_routes import register_creator_routes
from sitemap_routes import register_sitemap_route
from growth import register_growth, NON_SCORED_GAMES
from support_routes import register_support_routes
from admin_routes import register_admin_routes
from admin_accounts import register_admin_accounts
from primary_admin_credentials import initialize_primary_admin
from legacy_score_transfer import apply_score_transfer
from admin_badges import register_admin_badges
from admin_complete import register_admin_complete
from admin_action_verite import register_admin_action_verite
from catalog_routes import register_catalog_routes
from server_session import register_server_side_sessions
from party import party
from social import social
from ludo_routes import ludo
from strategy_games import STRATEGY_GAMES, STRATEGY_CONTENT, register_strategy_games
from puzzle_games import PUZZLE_GAMES, PUZZLE_CONTENT, register_puzzle_games
from action_arcade import ACTION_ARCADE_GAMES, ACTION_ARCADE_CONTENT, register_action_arcade
from classics_games import CLASSICS_GAMES, CLASSICS_CONTENT, register_classics_games
from classic_puzzles import CLASSIC_PUZZLES, CLASSIC_PUZZLE_CONTENT, register_classic_puzzles
from more_arcade import MORE_ARCADE_GAMES, MORE_ARCADE_CONTENT, register_more_arcade
from naval_cards import NAVAL_CARDS_GAMES, NAVAL_CARDS_CONTENT, register_naval_cards
from casual_games import CASUAL_GAMES, CASUAL_CONTENT, register_casual_games
from sports_arcade import SPORTS_ARCADE_GAMES, SPORTS_ARCADE_CONTENT, register_sports_arcade
from brain_games import BRAIN_GAMES, BRAIN_GAME_CONTENT, register_brain_games
from tabletop_games import TABLETOP_GAMES, TABLETOP_CONTENT, register_tabletop_games
from word_logic_games import WORD_LOGIC_GAMES, WORD_LOGIC_CONTENT, register_word_logic_games
from board_games_plus import BOARD_PLUS_GAMES, BOARD_PLUS_CONTENT, register_board_plus
from card_classics import CARD_CLASSICS_GAMES, CARD_CLASSICS_CONTENT, register_card_classics
from sport_classics import SPORT_CLASSICS_GAMES, SPORT_CLASSICS_CONTENT, register_sport_classics
from puzzle_plus import PUZZLE_PLUS_GAMES, PUZZLE_PLUS_CONTENT, register_puzzle_plus
from abstract_games import ABSTRACT_GAMES, ABSTRACT_CONTENT, register_abstract_games
from general_games import GENERAL_GAMES, GENERAL_CONTENT, register_general_games
from studio.originals import ORIGINALS, ORIGINAL_CONTENT, register_originals
from studio.portal import register_studio_portal
from room_hub import register_rooms_hub
from advertising import register_advertising
from security import register_security
from security_hardening import apply_security

init_db()
initialize_primary_admin(db_connection, app.logger)
apply_score_transfer(db_connection, app.logger)
register_server_side_sessions(app, db_connection)
app.register_blueprint(party)
app.register_blueprint(social)
app.register_blueprint(ludo)

GAMES["ludo"] = dict(name="Ludo", emoji="13", tag="Groupe", description="Quatre pions, un dé et une course stratégique. Affronte des robots ou tes amis en ligne.")
GAME_CONTENT["ludo"] = dict(headline="Sois le premier à ramener tes quatre pions.", objective="Un jeu de stratégie et de hasard pour deux à quatre joueurs.", rules=["Un six permet de sortir un pion et de rejouer.", "Avance selon le dé, capture les adversaires hors des cases protégées et rejoue après une capture.", "Un nombre exact est nécessaire pour atteindre l’arrivée.", "Le premier à terminer avec ses quatre pions gagne."], scoring="La victoire est comptabilisée pendant la session.", tips=["Répartis les pions pour multiplier tes options.", "Protège tes pions sur les cases marquées."], skills="Anticipation et stratégie.")

GUIDES.update(EDITORIAL_GUIDES)
GAMES.update(EXTRA_GAMES)
GAMES.update(ACTION_GAME)
GAMES.update(IMPOSTEUR_GAME)

# New games have their own rules and records, not legacy score challenges.
for collection, content, endpoint in (
    (STRATEGY_GAMES, STRATEGY_CONTENT, "strategy_game"),
    (PUZZLE_GAMES, PUZZLE_CONTENT, "puzzle_play"),
    (ACTION_ARCADE_GAMES, ACTION_ARCADE_CONTENT, "action_arcade_game"),
    (CLASSICS_GAMES, CLASSICS_CONTENT, "classics_game"),
    (CLASSIC_PUZZLES, CLASSIC_PUZZLE_CONTENT, "classic_puzzle_game"),
    (MORE_ARCADE_GAMES, MORE_ARCADE_CONTENT, "more_arcade_game"),
    (NAVAL_CARDS_GAMES, NAVAL_CARDS_CONTENT, "naval_cards_game"),
    (CASUAL_GAMES, CASUAL_CONTENT, "casual_game"),
    (SPORTS_ARCADE_GAMES, SPORTS_ARCADE_CONTENT, "sports_arcade_game"),
    (BRAIN_GAMES, BRAIN_GAME_CONTENT, "brain_game"),
    (TABLETOP_GAMES, TABLETOP_CONTENT, "tabletop_game"),
    (WORD_LOGIC_GAMES, WORD_LOGIC_CONTENT, "word_logic_game"),
    (BOARD_PLUS_GAMES, BOARD_PLUS_CONTENT, "board_plus_game"),
    (CARD_CLASSICS_GAMES, CARD_CLASSICS_CONTENT, "card_classic_game"),
    (SPORT_CLASSICS_GAMES, SPORT_CLASSICS_CONTENT, "sport_classic_game"),
    (PUZZLE_PLUS_GAMES, PUZZLE_PLUS_CONTENT, "puzzle_plus_game"),
    (ABSTRACT_GAMES, ABSTRACT_CONTENT, "abstract_game"),
    (GENERAL_GAMES, GENERAL_CONTENT, "general_game"),
    (ORIGINALS, ORIGINAL_CONTENT, "original_game"),
):
    for slug, meta in collection.items():
        GAMES[slug] = dict(meta, arcade_endpoint=endpoint, new_release=True, score_enabled=False)
    GAME_CONTENT.update(content)
NEW_GAMES = {slug for slug, meta in GAMES.items() if meta.get('arcade_endpoint')}
PREVIOUS_GAMES = set(STRATEGY_GAMES) | set(PUZZLE_GAMES) | set(ACTION_ARCADE_GAMES)
for i, (slug, meta) in enumerate(GAMES.items(), 1):
    meta['emoji'] = f'{i:02d}'
    meta['new_release'] = slug in NEW_GAMES - PREVIOUS_GAMES
NON_SCORED_GAMES.update(NEW_GAMES | {"ludo", "imposteur"})

from catalog_routes import decorate_catalog
decorate_catalog(GAMES)
register_strategy_games(app)
register_puzzle_games(app)
register_action_arcade(app)
register_classics_games(app)
register_classic_puzzles(app)
register_more_arcade(app)
register_naval_cards(app)
register_casual_games(app)
register_sports_arcade(app)
register_brain_games(app)
register_tabletop_games(app)
register_word_logic_games(app)
register_board_plus(app)
register_card_classics(app)
register_sport_classics(app)
register_puzzle_plus(app)
register_abstract_games(app)
register_general_games(app)
register_originals(app)
GAME_CONTENT.update(EXTRA_GAME_CONTENT)
GAME_CONTENT.update(ACTION_GAME_CONTENT)
GAME_CONTENT.update(IMPOSTEUR_GAME_CONTENT)


class PlatformGames(dict):
    """Expose le catalogue complet tout en limitant le défi quotidien aux jeux scorés compatibles."""
    def keys(self):
        excluded = set(EXTRA_GAMES) | set(ACTION_GAME) | set(IMPOSTEUR_GAME) | NEW_GAMES | {"ludo"}
        return [slug for slug in super().keys() if slug not in excluded]


platform_games = PlatformGames(GAMES)

DATABASE_OPTIONAL_ENDPOINTS = {
    "static",
    "home",
    "games_catalog",
    "studio_public",
    "creator_legacy",
    "catalogue_metadata",

    "about_page",
    "how_to_play_page",
    "faq_page",
    "privacy_page",
    "terms_page",
    "ads_txt",
    "favicon",
    "robots_txt",
    "sitemap_xml",
    "health", "readiness",
    "platform_game_detail",
    "platform_guides",
    "platform_guide_detail",
    "platform_news",
    "platform_contact",
    "platform_legal",
    "creator_page",
    "site_map_page",
    "pwa_manifest",
    "pwa_service_worker",
}


@app.after_request
def isolate_adult_game_from_indexing(response):
    path = request.path or ""
    if path.startswith("/action-verite") or path.startswith("/jeux/action-verite"):
        response.headers["X-Robots-Tag"] = "noindex, nofollow, noarchive"
    return response


versus_games = {slug: meta for slug, meta in GAMES.items() if slug not in {"imposteur", "ludo"} | NEW_GAMES}
versus = VersusManager(app, versus_games, db_connection, current_pseudo, save_score)
# Les jeux historiques appellent core.save_score directement : on branche le
# gestionnaire de défis pour créditer le solde et enregistrer la manche active.
core_module.save_score = versus.save_score

register_platform_routes(app, platform_games, db_connection, current_pseudo)
register_extra_games(app, GAMES, current_pseudo, versus.save_score, load_words)
register_variable_chrono(app, GAMES, GAME_CONTENT, versus.save_score, current_pseudo)
register_action_verite(app, GAMES, GAME_CONTENT, db_connection, current_pseudo)
register_action_verite_preferences(app, db_connection, GAME_CONTENT)
register_action_verite_no_repeat(app, db_connection)
register_action_verite_answers(app, db_connection)
# À enregistrer après les autres modules Action ou Vérité pour entourer
# leurs routes finales sans modifier leurs contrôles d'autorisation.
register_action_verite_recovery(app)
register_imposteur(app, GAMES, GAME_CONTENT, db_connection, current_pseudo)
# Les gardes de défi doivent entourer les routes finales de démarrage/reprise.
versus.register_routes()
register_engagement(app, GAMES, db_connection, current_pseudo)
register_growth(app, GAMES, db_connection, current_pseudo)
register_creator_routes(app, current_pseudo)
register_sitemap_route(app, platform_games, current_pseudo)
register_support_routes(app, db_connection, current_pseudo)
register_admin_routes(app, GAMES, db_connection, current_pseudo, core_module)
register_admin_accounts(app, db_connection)
register_admin_badges(app, db_connection)
register_admin_complete(app, GAMES, db_connection, current_pseudo, core_module)
register_admin_action_verite(app, db_connection)
register_catalog_routes(app, GAMES, current_pseudo)
register_studio_portal(app, GAMES, current_pseudo)
register_rooms_hub(app, GAMES, current_pseudo)
register_advertising(app)

@app.context_processor
def catalog_counts():
    from catalog_routes import party_library
    entries = party_library()
    count = sum(bool(meta.get('curated')) for meta in GAMES.values())
    return {'catalog_count': count + len(entries), 'standalone_count': count,
            'party_count': len(entries), 'library_party': entries}

@app.before_request
def apply_admin_runtime_controls():
    if request.path.startswith("/admin"):
        return None

    endpoint = request.endpoint
    if endpoint in {
        "static",
        "health", "readiness",
        "robots_txt",
        "ads_txt",
        "favicon",
        "sitemap_xml",
        "pwa_manifest",
        "pwa_service_worker",
    }:
        return None

    # L’accueil reste soumis aux contrôles de maintenance.
    if endpoint in DATABASE_OPTIONAL_ENDPOINTS and endpoint != "home":
        return None

    game_slug = None
    if request.view_args:
        game_slug = request.view_args.get("game")
    if endpoint == "memory_flip":
        game_slug = "memory"
    if not game_slug:
        game_slug = {
            "/arcade/calcul": "calcul",
            "/arcade/mot-melange": "melange",
            "/arcade/suite-logique": "suite",
            "/arcade/pair-impair": "pair",
            "/arcade/chrono-10": "chrono",
        }.get(request.path)
    if not game_slug and (
        request.path.startswith("/action-verite")
        or request.path.startswith("/jeux/action-verite")
    ):
        game_slug = "action-verite"
    if not game_slug and (
        request.path.startswith("/imposteur")
        or request.path.startswith("/jeux/imposteur")
    ):
        game_slug = "imposteur"

    if request.blueprint == "ludo":
        game_slug = "ludo"

    try:
        maintenance_enabled = False
        maintenance_message = "PlayBed est momentanément en maintenance. Reviens dans quelques instants."
        blocked = False
        disabled_game = False
        pseudo = current_pseudo()

        with db_connection() as conn:
            maintenance_row = conn.execute(
                "SELECT value FROM admin_settings WHERE key = ?",
                ("maintenance_mode",),
            ).fetchone()
            maintenance_enabled = bool(maintenance_row and maintenance_row["value"] == "1")

            if maintenance_enabled:
                message_row = conn.execute(
                    "SELECT value FROM admin_settings WHERE key = ?",
                    ("maintenance_message",),
                ).fetchone()
                if message_row and message_row["value"]:
                    maintenance_message = message_row["value"]

            if pseudo:
                blocked = bool(conn.execute(
                    "SELECT pseudo FROM admin_blocked_pseudos WHERE LOWER(pseudo) = LOWER(?)",
                    (pseudo,),
                ).fetchone())

            if game_slug in GAMES:
                game_row = conn.execute(
                    "SELECT value FROM admin_settings WHERE key = ?",
                    (f"game_enabled:{game_slug}",),
                ).fetchone()
                disabled_game = bool(game_row and game_row["value"] == "0")

        if maintenance_enabled:
            return render_template("maintenance.html", message=maintenance_message), 503

        if blocked:
            if session.get("handle"):
                session.clear()
            session.pop("pseudo", None)
            session.pop("current_game", None)
            return redirect(url_for("home", pseudo_blocked=1))

        if disabled_game:
            if endpoint == "memory_flip":
                # Preserve the normal origin, rate and account checks before
                # returning the game-unavailable response for this API.
                g.memory_game_disabled = True
                return None
            return render_template(
                "game_disabled.html",
                meta=GAMES[game_slug],
                pseudo=current_pseudo(),
            ), 503
    except Exception:
        app.logger.exception("Contrôles administrateur indisponibles")
        if endpoint != "home":
            return "Service momentanément indisponible", 503
    return None


register_security(app, db_connection)
apply_security(app)


@app.before_request
def enforce_player_account():
    return identity_policy.enforce()


@app.before_request
def enforce_memory_runtime():
    if g.get("memory_game_disabled"):
        return jsonify(ok=False, error="game_disabled",
                       message="Memory est temporairement indisponible."), 503



if __name__ == "__main__":
    app.run(host=os.getenv("PLAYBED_HOST", "127.0.0.1"), port=int(os.environ.get("PORT", 10000)), debug=False)

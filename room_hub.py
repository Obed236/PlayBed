"""One public room chooser. Membership and state remain in the native game engines."""
import secrets

from flask import current_app, make_response, render_template, session, url_for

# Stable engine routing. Codes are intentionally namespaced by the selected game:
# identical numeric/alpha codes may exist in different engines.
ROOM_GAME_ADAPTERS = {
    'ludo': ('Ludo', '2 à 4 joueurs', 'ludo.create', 'ludo.join'),
    'puissance4': ('Puissance 4', '2 joueurs', None, None),
    'reversi': ('Reversi', '2 joueurs', None, None),
    'echecs': ('Échecs', '2 joueurs', None, None),
    'dames': ('Dames', '2 joueurs', None, None),
    'bataille-navale': ('Bataille navale', '2 joueurs', None, None),
    'huit-americain': ('8 américain', '2 à 4 joueurs', None, None),
    'imposteur': ('L’Imposteur', '3 à 12 joueurs', 'im_create', 'im_join_private'),
    'action-verite': ('Action ou Vérité', '2 à 25 joueurs', 'av_create_room', 'av_join_room'),
    'party': ('PlayBed Party', '2 à 25 joueurs · Écran commun', 'party.create', 'party.join'),
}


# game -> (page endpoint, API endpoint, token session key, header, resume flag)
API_ADAPTERS = {
    'puissance4': ('strategy_game', 'strategy_api', 'strategy_token', 'X-Strategy-Token', 'hub'),
    'reversi': ('strategy_game', 'strategy_api', 'strategy_token', 'X-Strategy-Token', 'hub'),
    'echecs': ('classics_game', 'classics_api', 'classics_token', 'X-Classics-Token', 'resume'),
    'dames': ('classics_game', 'classics_api', 'classics_token', 'X-Classics-Token', 'resume'),
    'bataille-navale': ('naval_cards_game', 'naval_cards_api', 'naval_token', 'X-Naval-Token', 'resume'),
    'huit-americain': ('naval_cards_game', 'naval_cards_api', 'naval_token', 'X-Naval-Token', 'resume'),
}


def room_hub_page(games, pseudo):
    from ludo_routes import token
    from party import csrf_token, GUEST_GAMES
    import party_games
    from action_verite import class_party_choices
    choices = getattr(party_games, 'PARTY_GAMES', party_games.GAMES)
    if not isinstance(choices, dict):
        choices = {slug: party_games.GAMES[slug] for slug in choices}
    adapters = dict(ROOM_GAME_ADAPTERS)
    apis = {}
    for slug, (page, api, key, header, resume) in API_ADAPTERS.items():
        if page not in current_app.view_functions or api not in current_app.view_functions:
            adapters.pop(slug, None)
            continue
        session.setdefault(key, secrets.token_urlsafe(24))
        apis[slug] = dict(page=url_for(page, game=slug), api=url_for(api, game=slug),
                          token=session[key], header=header, resume=resume)
    response = make_response(render_template('rooms.html', games=games, pseudo=pseudo,
        adapters=adapters, party_choices=choices, party_class_choices=class_party_choices(), apis=apis, ludo_token=token(), party_token=csrf_token(), guest_games=GUEST_GAMES))
    response.headers['Cache-Control'] = 'private, no-store'
    response.headers['Referrer-Policy'] = 'no-referrer'
    return response


def register_rooms_hub(app, games, current_pseudo):
    @app.get("/salles")
    def rooms_catalog():
        return room_hub_page(games, current_pseudo())

"""Client-side arcade games. Record scores stay on the device."""
from flask import abort, render_template

ACTION_ARCADE_GAMES = {
    "snake": {
        "name": "Snake", "emoji": "18", "tag": "Arcade",
        "description": "Mange, grandis, accélère et évite de te mordre la queue. Solo ou duel sur le même écran.",
    },
    "casse-briques": {
        "name": "Casse-briques", "emoji": "19", "tag": "Arcade",
        "description": "Brise chaque mur de briques, enchaîne les rebonds et bats le record seul ou à deux.",
    },
}

ACTION_ARCADE_CONTENT = {
    "snake": {
        "headline": "Un serpent, un terrain, un record à battre.",
        "objective": "Attrape les fruits sans heurter les murs ni ton propre corps. Plus tu progresses, plus le serpent accélère.",
        "rules": ["Utilise les flèches du clavier ou les commandes tactiles. Tu peux aussi glisser sur le terrain.",
                  "Chaque fruit prolonge le serpent et rapporte 10 points.",
                  "En duel local, deux joueurs disputent chacun une manche sur le même appareil. Le meilleur score gagne."],
        "scoring": "Le record solo est conservé sur cet appareil, sans classement en ligne.",
        "tips": ["Garde de la place pour tourner.", "Anticipe la prochaine case."],
        "skills": "Réflexes, anticipation et précision.",
    },
    "casse-briques": {
        "headline": "Détruis les murs sans laisser filer la balle.",
        "objective": "Déplace la raquette et renvoie la balle vers les briques. Trois vies pour parcourir le plus de niveaux.",
        "rules": ["Déplace la raquette avec le doigt, la souris ou les flèches gauche et droite.",
                  "Appuie sur Lancer pour servir la balle.",
                  "En duel local, chacun joue une partie complète à tour de rôle."],
        "scoring": "Chaque brique rapporte des points. Le record solo reste local à cet appareil.",
        "tips": ["Les extrémités de la raquette modifient l'angle du rebond.", "Vise les passages libres."],
        "skills": "Coordination, réflexes et précision.",
    },
}


def register_action_arcade(app):
    from core import current_pseudo

    @app.get("/arcade/action/<game>")
    def action_arcade_game(game):
        if game not in ACTION_ARCADE_GAMES:
            abort(404)
        return render_template("action_arcade.html", game=game,
                               meta=ACTION_ARCADE_GAMES[game], pseudo=current_pseudo())

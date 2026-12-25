"""Additional local arcade titles, with browser-only personal records."""
from flask import abort, render_template

MORE_ARCADE_GAMES = {
    "pong": {
        "name": "Pong", "emoji": "24", "tag": "Arcade",
        "description": "Un duel de raquettes sur le terrain. Affronte l'ordinateur ou un ami sur le même écran.",
    },
    "blocs": {
        "name": "Blocs", "emoji": "25", "tag": "Arcade",
        "description": "Empile des pièces, complète les lignes et garde la tête froide quand le rythme accélère.",
    },
}
MORE_ARCADE_CONTENT = {
    "pong": {
        "headline": "Sept points pour remporter le duel.",
        "objective": "Renvoie la balle avec ta raquette et trouve une ouverture pour marquer.",
        "rules": ["En solo, tu joues avec la raquette du bas. Choisis parmi trois difficultés.",
                  "À deux, chacun contrôle une extrémité du terrain. Sur téléphone, glisse sur ta moitié du terrain.",
                  "Au clavier, les flèches contrôlent le joueur du bas, A et D le joueur du haut.",
                  "Le premier à sept points gagne. La balle accélère à chaque échange."],
        "scoring": "Un point par balle manquée. Le score reste celui de la partie locale.",
        "tips": ["Vise les coins.", "Le rebond varie selon le point de contact sur la raquette."],
        "skills": "Réflexes, coordination et placement.",
    },
    "blocs": {
        "headline": "Une ligne pleine, et tout descend.",
        "objective": "Oriente et déplace les pièces avant qu'elles ne se posent. Complète des lignes pour libérer de l'espace.",
        "rules": ["Déplace la pièce à gauche ou à droite, pivote-la ou accélère sa chute.",
                  "L'ombre indique où elle se posera. La chute directe la pose immédiatement.",
                  "Une ligne pleine disparaît. Toutes les dix lignes effacées, la vitesse augmente.",
                  "La partie s'arrête lorsque la prochaine pièce ne peut plus entrer."],
        "scoring": "Plusieurs lignes effacées d'un coup rapportent davantage. Le record est conservé sur cet appareil.",
        "tips": ["Observe la prochaine pièce.", "Évite de laisser des trous au milieu des lignes."],
        "skills": "Anticipation, logique spatiale et rapidité.",
    },
}


def register_more_arcade(app):
    from core import current_pseudo

    @app.get("/arcade/more/<game>")
    def more_arcade_game(game):
        if game not in MORE_ARCADE_GAMES:
            abort(404)
        return render_template("more_arcade.html", game=game,
                               meta=MORE_ARCADE_GAMES[game], pseudo=current_pseudo())

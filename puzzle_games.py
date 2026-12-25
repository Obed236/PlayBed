"""Client-side puzzle games. Personal records remain on the player's device."""
from flask import render_template
from core import current_pseudo

PUZZLE_GAMES = {
    "2048": dict(name="2048", emoji="16", tag="Logique", description="Fusionne les tuiles, multiplie les points et vise la tuile 2048."),
    "demineur": dict(name="Démineur", emoji="17", tag="Logique", description="Déduis où se cachent les mines et révèle le terrain sans exploser."),
}

PUZZLE_CONTENT = {
    "2048": dict(
        headline="Une grille, des fusions, un objectif : 2048.",
        objective="Fais glisser les tuiles pour réunir les nombres identiques.",
        rules=["Glisse dans les quatre directions ou utilise les flèches.", "Deux tuiles identiques se combinent en une seule.", "Une nouvelle tuile apparaît après chaque déplacement valide.", "Atteins 2048, puis continue si tu le souhaites."],
        scoring="Chaque fusion ajoute la valeur obtenue au score. Ton record reste sur cet appareil.",
        tips=["Garde ta plus grande tuile dans un coin.", "Prépare des chaînes de fusions avant de déplacer."],
        skills="Anticipation, stratégie et organisation.",
    ),
    "demineur": dict(
        headline="Chaque case compte.",
        objective="Révèle toutes les cases sans mine en utilisant les indices numériques.",
        rules=["Le premier clic est toujours sûr.", "Les chiffres indiquent le nombre de mines voisines.", "Marque les mines présumées avec le mode drapeau ou le clic droit.", "Révèle toutes les cases sûres pour gagner."],
        scoring="Ton meilleur temps dans chaque difficulté reste sur cet appareil.",
        tips=["Cherche les groupes de cases sûres avant de prendre un risque.", "Marque les mines certaines pour clarifier le terrain."],
        skills="Déduction logique et observation.",
    ),
}


def register_puzzle_games(app):
    @app.get("/arcade/<any('2048',demineur):game>")
    def puzzle_play(game):
        return render_template("puzzle_game.html", game=game,
                               meta=PUZZLE_GAMES[game], pseudo=current_pseudo())

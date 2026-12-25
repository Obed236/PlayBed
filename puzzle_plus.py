"""Six original solo puzzle games without remote score submission."""
from flask import render_template
from core import current_pseudo

PUZZLE_PLUS_GAMES = {
    "tangram": dict(name="Tangram", emoji="27", tag="Logique", description="Tourne et assemble les sept pièces géométriques pour compléter une silhouette."),
    "tuyaux": dict(name="Tuyaux", emoji="28", tag="Logique", description="Fais pivoter les tuyaux pour reconnecter chaque branche du réseau."),
    "puzzle": dict(name="Puzzle", emoji="29", tag="Logique", description="Recompose des illustrations colorées en déplaçant les pièces du puzzle."),
    "futoshiki": dict(name="Futoshiki", emoji="30", tag="Logique", description="Place les chiffres dans une grille en respectant les signes d’inégalité."),
    "kakuro": dict(name="Kakuro", emoji="31", tag="Logique", description="Complète les sommes croisées avec les chiffres de 1 à 9, sans répétition."),
    "ponts": dict(name="Ponts", emoji="32", tag="Logique", description="Relie les îles par des ponts simples ou doubles pour former un réseau."),
}
_CONFIG = {
    "tangram": ("Une silhouette, sept pièces.", "Assemble les pièces du tangram sans les superposer.", ["Sélectionne une pièce puis tourne-la par pas de 45 degrés.", "Choisis une zone de la silhouette pour y placer une pièce de forme et orientation compatibles.", "Remplis chaque zone avec une des sept pièces."], ["Les deux grands triangles sont interchangeables.", "Commence par les formes asymétriques."]),
    "tuyaux": ("Reconnecte tout le réseau.", "Fais pivoter chaque tuile pour relier tous les tuyaux sans fuite.", ["Appuie sur une tuile pour la tourner de 90 degrés.", "Chaque extrémité doit être reliée à un tuyau voisin.", "Tous les tuyaux doivent former un seul réseau."], ["Commence par les coins.", "Vérifie les branches qui n’ont qu’une sortie."]),
    "puzzle": ("Une image à retrouver.", "Échange les morceaux d’une illustration jusqu’à ce que l’image soit complète.", ["Sélectionne deux pièces pour échanger leurs places.", "Tu peux aussi faire glisser une pièce sur une autre.", "Ouvre l’aperçu si tu as besoin de voir le modèle."], ["Cherche les coins et les bords.", "Les formes et les lignes doivent se prolonger."]),
    "futoshiki": ("Chaque signe est un indice.", "Complète chaque ligne et colonne avec les chiffres de 1 à la taille de la grille.", ["Un chiffre ne peut figurer qu’une fois dans chaque ligne et colonne.", "Respecte les inégalités entre cases voisines.", "Les chiffres donnés sont fixes."], ["Repère les chaînes de signes.", "Un grand chiffre ne peut pas être inférieur à un autre."]),
    "kakuro": ("Des mots croisés, avec des chiffres.", "Chaque groupe horizontal ou vertical doit atteindre la somme indiquée.", ["Utilise les chiffres de 1 à 9.", "Ne répète aucun chiffre dans un groupe.", "Les indices du haut concernent les cases à droite, ceux du bas les cases en dessous."], ["Une somme de 3 sur deux cases donne forcément 1 et 2.", "Commence par les combinaisons extrêmes."]),
    "ponts": ("Une seule île isolée suffit à perdre.", "Construis un réseau connecté qui satisfait le nombre affiché par chaque île.", ["Sélectionne deux îles alignées, sans autre île entre elles.", "Chaque liaison accepte zéro, un ou deux ponts.", "Les ponts ne se croisent jamais.", "Toutes les îles doivent être reliées dans un seul réseau."], ["Commence par les îles de grand nombre.", "Vérifie qu’aucun groupe n’est isolé."]),
}
PUZZLE_PLUS_CONTENT = {
    slug: dict(headline=v[0], objective=v[1], rules=v[2], tips=v[3],
               scoring="Les parties se jouent sans classement en ligne.",
               skills="Observation, déduction logique et raisonnement spatial.")
    for slug, v in _CONFIG.items()
}

def register_puzzle_plus(app):
    @app.get("/arcade/puzzle-plus/<any(tangram,tuyaux,puzzle,futoshiki,kakuro,ponts):game>")
    def puzzle_plus_game(game):
        return render_template("puzzle_plus.html", game=game,
                               meta=PUZZLE_PLUS_GAMES[game], pseudo=current_pseudo())

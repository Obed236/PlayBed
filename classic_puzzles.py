"""Classic solo games. These games keep their records on the player's device."""
from flask import render_template
from core import current_pseudo

CLASSIC_PUZZLES = {
    "sudoku": dict(name="Sudoku", emoji="22", tag="Logique", description="Remplis la grille sans répéter les chiffres. Trois niveaux et une nouvelle énigme à chaque partie."),
    "solitaire": dict(name="Solitaire", emoji="23", tag="Cartes", description="Réorganise les cartes du tableau et complète les quatre familles. Un classique à retrouver sur téléphone ou ordinateur."),
}
CLASSIC_PUZZLE_CONTENT = {
    "sudoku": dict(
        headline="Neuf lignes, neuf colonnes, une seule solution.",
        objective="Complète chaque ligne, colonne et carré avec les chiffres de 1 à 9.",
        rules=["Les chiffres déjà présents ne peuvent pas être modifiés.", "Chaque chiffre doit apparaître une seule fois dans chaque ligne, colonne et carré.", "Utilise les notes pour indiquer les possibilités, puis valide les chiffres.", "Une grille générée possède une solution unique."],
        scoring="Ton meilleur temps dans chaque difficulté est enregistré localement, sans classement en ligne. Un indice exclut la partie du record.",
        tips=["Commence par les zones où il manque peu de chiffres.", "Élimine les possibilités incompatibles avec une ligne ou une colonne."],
        skills="Déduction logique, concentration et patience.",
    ),
    "solitaire": dict(
        headline="Du premier as au dernier roi.",
        objective="Déplace les 52 cartes dans quatre piles, une par famille, de l’as au roi.",
        rules=["Sur le tableau, empile les cartes en ordre décroissant et en alternant rouge et noir.", "Une colonne vide accepte un roi ou une suite commençant par un roi.", "Pioche une carte à la fois ou retourne la défausse lorsque la pioche est vide.", "Sélectionne une carte ou une suite de cartes, puis sa destination. Au clavier, utilise Tab et Entrée."],
        scoring="Le nombre de coups est affiché pendant la partie, et ton meilleur temps est conservé sur cet appareil.",
        tips=["Libère les cartes cachées du tableau dès que possible.", "Évite de remplir une colonne vide sans avoir de roi utile."],
        skills="Planification et gestion des possibilités.",
    ),
}


def register_classic_puzzles(app):
    @app.get("/arcade/classic-puzzle/<any(sudoku,solitaire):game>")
    def classic_puzzle_game(game):
        return render_template("classic_puzzle.html", game=game,
                               meta=CLASSIC_PUZZLES[game], pseudo=current_pseudo())

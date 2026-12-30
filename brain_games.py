"""Independent solo logic and tile games, with private device records."""
from flask import render_template
from core import current_pseudo

BRAIN_GAMES = {
    "sokoban": dict(name="Sokoban", emoji="24", tag="Logique", description="Pousse les caisses sur leurs emplacements. Chaque entrepôt est un nouveau casse-tête."),
    "nonogramme": dict(name="Nonogramme", emoji="25", tag="Logique", description="Révèle un dessin caché grâce aux indices de chaque ligne et colonne."),
    "mahjong": dict(name="Mahjong", emoji="26", tag="Logique", description="Associe les tuiles libres par paires et démonte un plateau à plusieurs étages."),
}
BRAIN_GAME_CONTENT = {
    "sokoban": dict(headline="Une caisse ne se tire pas.", objective="Déplace le personnage et pousse chaque caisse sur une case cible.", rules=["Avance dans les quatre directions.", "Tu peux pousser une caisse à la fois, sans la tirer.", "N’enferme pas tes caisses contre les murs.", "Place toutes les caisses sur les cibles pour terminer le niveau."], scoring="Ton plus petit nombre de déplacements par niveau est conservé sur cet appareil.", tips=["Prépare le trajet de chaque caisse.", "Utilise Annuler si tu bloques une caisse."], skills="Planification spatiale et anticipation."),
    "nonogramme": dict(headline="Les chiffres dessinent l’image.", objective="Colorie les cases qui correspondent aux indices de chaque ligne et colonne.", rules=["Un chiffre indique un groupe de cases remplies.", "Deux groupes sont séparés par au moins une case vide.", "Une croix indique une case que tu sais vide.", "Termine les lignes et colonnes pour révéler le motif."], scoring="Chaque dessin se joue en une session : quitter ou recommencer repart d’une grille vide, sans reprise de la progression.", tips=["Commence par les indices les plus longs.", "Compare les possibilités des lignes avec les colonnes."], skills="Déduction et observation."),
    "mahjong": dict(headline="Libère les tuiles, couche après couche.", objective="Retire les paires de tuiles identiques pour vider le plateau.", rules=["Une tuile est libre si aucune tuile ne la recouvre et si son côté gauche ou droit est dégagé.", "Choisis deux tuiles libres portant le même symbole.", "Les indices prennent en compte les étages.", "Chaque nouveau plateau est généré avec un chemin de résolution."], scoring="Ton meilleur temps est conservé localement, sans indice ni mélange : une partie aidée ne modifie pas le record.", tips=["Libère d’abord les étages supérieurs.", "Compare les tuiles qui bloquent le plus de voisines."], skills="Observation et stratégie."),
}

def register_brain_games(app):
    @app.get("/arcade/brain/<any(sokoban,nonogramme,mahjong):game>")
    def brain_game(game):
        return render_template("brain_game.html",game=game,meta=BRAIN_GAMES[game],pseudo=current_pseudo())

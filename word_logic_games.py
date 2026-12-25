"""Original, client-side word and logic games; scores remain local."""
from flask import abort, render_template

WORD_LOGIC_GAMES = {
    'mots-mystere': dict(name='Mots mystère', emoji='MM', tag='Lettres', description='Six essais pour dénicher un mot français de cinq lettres.'),
    'mots-meles': dict(name='Mots mêlés', emoji='ML', tag='Lettres', description='Repère les mots dissimulés dans une grille qui se renouvelle à chaque partie.'),
    'hanoi': dict(name='Tours de Hanoï', emoji='TH', tag='Logique', description='Déplace une tour de disques sans jamais poser un grand disque sur un petit.'),
    'labyrinthe': dict(name='Labyrinthe', emoji='LB', tag='Logique', description='Trouve la sortie de dédales aléatoires de plus en plus difficiles.'),
}
WORD_LOGIC_CONTENT = {
    'mots-mystere': dict(headline='Un mot, six essais.', objective='Retrouve un mot français courant de cinq lettres.', rules=['Entre cinq lettres et valide le mot.', 'Vert : lettre exacte. Ambre : lettre présente ailleurs. Gris : lettre absente ou déjà comptée.', 'Les accents sont ignorés. Le dictionnaire du jeu est consultable.', 'Six essais maximum.'], scoring='Trouve le mot avec le moins d’essais possible.', tips=['Essaie plusieurs voyelles.', 'Une lettre répétée ne reçoit de couleur que si elle existe suffisamment de fois.'], skills='Vocabulaire et déduction.'),
    'mots-meles': dict(headline='La grille cache ses mots.', objective='Retrouve tous les mots de la liste.', rules=['Appuie sur la première lettre puis la dernière, ou glisse de l’une à l’autre.', 'Les mots sont tout droits, horizontalement, verticalement ou en diagonale, dans les deux sens.', 'Un mot déjà trouvé reste surligné.'], scoring='Le temps et le nombre de mots trouvés sont affichés.', tips=['Repère une lettre rare.', 'Consulte la liste après chaque sélection.'], skills='Observation et concentration.'),
    'hanoi': dict(headline='Reconstruis la tour.', objective='Déplace les disques de la colonne A à la colonne C.', rules=['Un seul disque à la fois, depuis le sommet.', 'Un gros disque ne peut jamais reposer sur un plus petit.', 'Choisis trois à six disques pour varier la difficulté.'], scoring='Compare tes déplacements au minimum théorique.', tips=['Commence par résoudre le problème avec un disque de moins.', 'Utilise B pour libérer la destination.'], skills='Planification et raisonnement.'),
    'labyrinthe': dict(headline='Trouve le passage.', objective='Rejoins la sortie en suivant les couloirs.', rules=['Utilise le clavier, les boutons directionnels ou touche une case voisine.', 'Impossible de traverser un mur.', 'Chaque niveau gagné ouvre un labyrinthe plus grand.'], scoring='Le temps et le nombre de pas sont affichés.', tips=['Observe les bifurcations.', 'Reviens sur tes pas si nécessaire.'], skills='Orientation et mémoire.'),
}


def register_word_logic_games(app):
    from core import current_pseudo

    @app.get('/arcade/word-logic/<game>')
    def word_logic_game(game):
        if game not in WORD_LOGIC_GAMES:
            abort(404)
        return render_template('word_logic_game.html', game=game, meta=WORD_LOGIC_GAMES[game],
                               rules=WORD_LOGIC_CONTENT[game]['rules'], pseudo=current_pseudo())

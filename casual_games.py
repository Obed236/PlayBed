"""Short, standalone classics with complete, client-side rules and local records."""
from flask import abort, render_template
from core import current_pseudo

CASUAL_GAMES = {
    'morpion': dict(name='Morpion', emoji='28', tag='Stratégie', description='Aligne trois symboles avant le robot ou ton adversaire.'),
    'code-secret': dict(name='Code secret', emoji='29', tag='Logique', description='Déchiffre une combinaison de quatre couleurs en dix essais.'),
    'taquin': dict(name='Taquin', emoji='30', tag='Logique', description='Fais glisser les tuiles pour reconstituer la grille numérotée.'),
    'match3': dict(name='Match 3', emoji='31', tag='Arcade', description='Aligne les gemmes, provoque des cascades et relève les objectifs des niveaux.'),
    'yams': dict(name='Yams', emoji='32', tag='Dés', description='Cinq dés, trois lancers par tour et treize combinaisons pour remplir ta grille.'),
}
CASUAL_CONTENT = {
    'morpion': dict(headline='Trois cases, une victoire.', objective='Aligne trois X ou trois O sur la grille.', rules=['Choisis une case vide à ton tour.', 'Trois symboles alignés gagnent la manche.', 'Si la grille est pleine sans alignement, la partie est nulle.'], scoring='Le compteur de manches affiche les victoires et les matchs nuls.', tips=['Occupe le centre ou un coin.', 'Crée une double menace.'], skills='Anticipation et tactique.'),
    'code-secret': dict(headline='Quatre couleurs à retrouver.', objective='Déduis la combinaison cachée.', rules=['Choisis quatre couleurs, répétitions autorisées.', 'Un indice plein signifie bonne couleur et bonne place.', 'Un indice vide signifie bonne couleur mais mauvaise place.', 'Tu as dix tentatives.'], scoring='Ton record de tentatives reste dans le navigateur.', tips=['Utilise les tentatives pour éliminer les couleurs.', 'Un indice ne correspond pas à une position précise.'], skills='Déduction logique.'),
    'taquin': dict(headline='Remets les tuiles dans l’ordre.', objective='Reconstitue une grille ordonnée avec la case vide en bas à droite.', rules=['Touche une tuile adjacente à la case vide.', 'Choisis une grille 3 × 3, 4 × 4 ou 5 × 5.', 'Chaque grille est générée par des déplacements légaux.'], scoring='Records de coups locaux pour chaque taille.', tips=['Résous les premières lignes puis les dernières colonnes.'], skills='Organisation spatiale.'),
    'match3': dict(headline='Aligne, combine et crée des cascades.', objective='Atteins le score demandé avant la fin des coups.', rules=['Échange deux gemmes adjacentes.', 'Un échange doit former une ligne de trois gemmes ou plus.', 'Les alignements disparaissent et les gemmes tombent.', 'Chaque nouveau niveau propose un objectif plus exigeant.'], scoring='Les cascades multiplient les points. Record enregistré sur cet appareil.', tips=['Anticipe les chutes des gemmes.', 'Cherche plusieurs alignements en un coup.'], skills='Observation, anticipation et stratégie.'),
    'yams': dict(headline='Fais les meilleures combinaisons.', objective='Obtiens le plus de points en remplissant les treize lignes.', rules=['Lance les cinq dés.', 'Garde les dés que tu veux et relance les autres, deux fois au maximum.', 'Choisis une combinaison non utilisée pour terminer le tour.', 'Chaque combinaison ne peut être marquée qu’une fois.'], scoring='Total des points plus 35 si la partie supérieure atteint 63. Compare ton score ou celui de ton adversaire local.', tips=['Garde les dés utiles à plusieurs combinaisons.', 'Le bonus supérieur peut faire la différence.'], skills='Probabilités et choix stratégiques.'),
}


def register_casual_games(app):
    @app.get('/arcade/casual/<game>')
    def casual_game(game):
        if game not in CASUAL_GAMES:
            abort(404)
        return render_template('casual_game.html', game=game, meta=CASUAL_GAMES[game],
                               rules=CASUAL_CONTENT[game]['rules'], pseudo=current_pseudo())

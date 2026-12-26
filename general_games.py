"""Six self-contained browser games, without fabricated online scores."""
from flask import abort, render_template
GENERAL_GAMES={
 'mots-croises':dict(name='Mots croisés',emoji='MC',tag='Lettres',description='Remplis une grille avec des définitions et des lettres qui se croisent.'),
 'grille-mots':dict(name='Grille de mots',emoji='GM',tag='Lettres',description='Relie les lettres voisines pour trouver un maximum de mots.'),
 'anagrammes':dict(name='Anagrammes',emoji='AN',tag='Lettres',description='Compose un maximum de mots avec six lettres imposées.'),
 'memoire-sequentielle':dict(name='Mémoire séquentielle',emoji='MS',tag='Mémoire',description='Observe et reproduis chaque séquence de couleurs, de plus en plus longue.'),
 'tir-arc':dict(name='Tir à l’arc',emoji='TA',tag='Sport',description='Stabilise ton viseur et choisis le bon instant pour tirer au centre.'),
 'anneaux':dict(name='Lancer d’anneaux',emoji='LA',tag='Sport',description='Dose la force et l’angle de ton lancer pour accrocher les piquets.'),
}
GENERAL_CONTENT={
 'mots-croises':dict(headline='Les mots se croisent.',objective='Trouve les réponses à toutes les définitions.',rules=['Chaque indice correspond à un mot horizontal ou vertical.','Sélectionne un indice, puis écris les lettres dans les cases.','Vérifie la grille lorsque toutes les cases sont remplies.'],scoring='Le nombre de cases correctes est affiché.',tips=['Commence par les mots les plus courts.'],skills='Vocabulaire et logique.'),
 'grille-mots':dict(headline='Relie les lettres.',objective='Trouve des mots de trois lettres ou plus dans la grille.',rules=['Choisis les lettres voisines, y compris en diagonale.','Une case ne peut être utilisée deux fois dans un mot.','Valide un mot du dictionnaire avant la fin des deux minutes.'],scoring='Un point par lettre, avec des mots distincts.',tips=['Cherche les mots courts avant leurs variantes longues.'],skills='Observation et vocabulaire.'),
 'anagrammes':dict(headline='Six lettres, de nombreuses possibilités.',objective='Trouve le plus de mots du dictionnaire de jeu.',rules=['Utilise au plus une fois chaque lettre du tirage.','Trouve autant de mots distincts que possible en deux minutes.','Les mots comptent à partir de trois lettres.'],scoring='Un point par lettre.',tips=['Essaie différents débuts et terminaisons.'],skills='Vocabulaire et rapidité.'),
 'memoire-sequentielle':dict(headline='Observe la séquence.',objective='Répète la suite de couleurs dans le bon ordre.',rules=['Attends la fin de la démonstration.','Reproduis exactement la séquence éclairée.','Chaque manche ajoute une couleur.','Le mode Numéros annoncés permet un entraînement plus lent sans record. Les chiffres 1 à 4 correspondent aux quatre touches.'],scoring='Le nombre de séquences réussies constitue ton score en mode classique.',tips=['Mémorise le rythme et la position des touches.'],skills='Mémoire visuelle et attention.'),
 'tir-arc':dict(headline='Trouve le centre.',objective='Vise la cible et tire au bon moment sur dix flèches.',rules=['Touche ou clique pour placer le viseur sur la cible.','Le viseur tremble légèrement. Appuie sur Tirer au bon instant.','Le vent annoncé décale chaque flèche.'],scoring='Jusqu’à 10 points par flèche.',tips=['Compense le vent et attends que le point approche du centre.'],skills='Précision et coordination.'),
 'anneaux':dict(headline='Un lancer bien dosé.',objective='Fais atterrir le centre d’un anneau au plus près d’un piquet.',rules=['Ajuste la direction et la force du lancer.','Le projectile suit une trajectoire en arc puis retombe.','Dix anneaux par partie.'],scoring='Les piquets les plus proches du centre rapportent davantage.',tips=['Les piquets éloignés demandent plus de force.'],skills='Estimation et précision.'),
}

def register_general_games(app):
 from core import current_pseudo
 @app.get('/arcade/general/<game>')
 def general_game(game):
  if game not in GENERAL_GAMES:abort(404)
  return render_template('general_game.html',game=game,meta=GENERAL_GAMES[game],rules=GENERAL_CONTENT[game]['rules'],pseudo=current_pseudo())

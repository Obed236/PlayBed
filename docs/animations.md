# Animations dans PlayBed 5.2

Les 100 jeux gardent leurs règles, contrôles et modes. L'animation est une
couche visuelle; elle ne décide jamais d'un coup, d'un résultat ou d'une
réponse réseau.

| Famille | Rendu |
|---|---|
| Échecs, dames, Go, Hex, Gomoku, Awalé, Backgammon, Moulin, Dames chinoises, Renard et poules, Lignes d'action, Ataxx | Déplacement depuis la position précédente, apparition d'une pièce, indication du tour; les dés du Backgammon tournent. |
| Puissance 4, Reversi, Ludo | Chute et retournement des jetons, déplacement du Ludo case par case conservé, animation du dé et retour inverse lors d'une capture conservés. |
| Solitaire, FreeCell, Spider, Pyramide, Dame de pique, Whist, Belote, Dominos, Rami, Président, 8 américain | Déplacements des cartes et pièces visibles; aucune animation des mains cachées en mode passage du téléphone. |
| 2048, Taquin, Match 3, Sokoban, Mahjong, Hanoi, Labyrinthe, Puzzle | Déplacement des objets; les fusions, échanges et cascades suivent les coordonnées de la grille; disparition courte des paires de Mahjong. |
| Sudoku, Démineur, Nonogramme, Tangram, Tuyaux, Futoshiki, Kakuro, Ponts, Mots mystère, Mots mêlés, Mots croisés, Grille de mots, Anagrammes, Morpion, Code secret, Yams | Réactions aux changements de cases, scores, tours, validation ou résultat; impulsion visuelle et rotation des dés/tuyaux. |
| Arcade et sport | Simulation existante conservée; interpolation du Snake, trajectoire de Penalty, impacts brefs aux événements du jeu et compteurs stables. |
| Party (26 jeux), Imposteur, Action ou Vérité et anciens jeux de quiz/mémoire | Transition courte à la nouvelle question et au tour; classement animé, réponses et résultats lisibles. Le dessin tactile n'est pas animé ni bloqué. |

La plupart des animations ne dépassent pas 300 ms. Une partie en ligne
ne rejoue pas un mouvement lorsque la même révision est reçue. Le moteur
ne crée pas de nouveaux états ou de données cachées. Le mode système
de réduction des animations supprime les nouveaux mouvements et les effets
canvas (les contrôles et les règles restent actifs).

## 5.4 : trajectoires visibles et coups distincts

Le moteur n'anime plus une pièce à l'intérieur de sa case d'arrivée : il
dessine temporairement une copie non interactive au-dessus du plateau,
avec les couleurs et la géométrie de la pièce réelle. Celle-ci suit le
trajet depuis sa position précédente, sans être masquée par les autres
cases. Seule l'apparence de la pièce finale est masquée le temps du trajet;
la grille, le clavier et l'état serveur restent inchangés. Une sélection
ou une mise à jour sans nouveau coup conserve le trajet en cours sans le
rejouer. Les copies sont supprimées lors d'un changement d'écran,
de dimensions, du mouvement réduit ou de la fin de l'animation.

Aux dames, les prises successives suivent les vrais points d'atterrissage.
Une prise aux dames ou aux échecs est rendue visible avant la disparition
de la pièce capturée. Les jeux de plateau contre le robot peuvent présenter
les états publics intermédiaires réellement calculés, l'un après l'autre,
sans modifier les dés, les règles, les scores ou la validation des coups.
Puissance 4 fait tomber les jetons depuis l'entrée de la colonne.
Le même moteur couvre les pierres, graines, dominos, cartes visibles,
les caisses, les disques et les fragments des puzzles; les fusions du
2048 montrent les deux valeurs initiales qui se rejoignent. Le Tangram
montre le transfert de la pièce entre la réserve et la silhouette, et
Blocs interpole la pièce courante sans toucher à la collision exacte.

Les jeux sans pièces à déplacer gardent leurs animations adaptées
(quiz, réponses, dessin, scores, impacts). Le Ludo conserve son moteur
dédié de déplacement case par case. Le mode de mouvement réduit laisse
les états finaux et les contrôles entièrement utilisables.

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

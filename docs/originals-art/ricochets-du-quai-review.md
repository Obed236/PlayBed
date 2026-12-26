# Les Ricochets du quai

Candidat PlayBed Originals, arcade de précision, solo objectif et duel local. Ni partie en ligne, ni score distant. Le manifeste ne permet pas la publication autonome.

## Mécanique

Une impulsion de 3, 5 ou 7 pas, dans l'une des huit directions, avance un palet sur une grille 6 × 6. Toute composante qui sortirait du bassin s'inverse avant le pas. Un coin inverse les deux axes avec un unique rebond. Une balise traversée (1 ou 2 points) est retirée immédiatement ; si l'impulsion a déjà rebondi, elle rapporte un point supplémentaire. Le bonus ne vaut que pour cette impulsion et ne se cumule pas avec les rebonds suivants. La prochaine impulsion part de la case d'arrêt. Trois impulsions exactement, même si le bassin est vide.

Le mode solo atteint un objectif. En duel local, deux personnes jouent alternativement sur deux bassins indépendants identiques, avec le même budget et les mêmes balises de départ. Le meilleur score gagne ; les égalités sont autorisées. Le premier joueur s'inverse à chaque revanche. Le mode, les choix et les conseils sont publics, sans information cachée ni classement distant.

Comparaison : contrairement au mini-golf, le but n'est pas d'atteindre un trou final ni de minimiser le nombre de coups ; contrairement au billard, il n'y a pas de collision entre billes ni de poches ; contrairement au curling, la position finale ne rapporte pas des points de proximité et les joueurs ne se poussent pas ; contrairement aux Prismes de minuit, le rayon n'est pas construit avec des miroirs et les balises disparaissent progressivement. Il faut ajuster la force pour collecter et préparer l'origine du coup suivant.

## Contrôles et interface

Plateau fixe, pas de cases tactiles trop petites : seules les commandes direction/puissance/lancement sont actives. Les trajectoires numérotées, la balise marquée par sa valeur, la case finale L et la synthèse textuelle ne reposent pas sur une couleur seule. Huit boutons de direction, trois puissances et un lancement volontaire ; Tab et Entrée/Espace, flèches cardinales et Début/Page précédente/Fin/Page suivante diagonales. Animation finie, 475 ms maximum selon le délai déclaré (sept pas et un arrêt final), instantanée en réduction de mouvement. Un changement de mode/parcours ou Rejouer invalide les callbacks ; un passage en arrière-plan termine seulement l'impulsion déjà confirmée. Aucune réactivation automatique après la fin.

Le CSS réserve la hauteur de la ligne de tour et du panneau de prévision, les boutons ont une hauteur et largeur minimales de 44 px. Les mesures réelles 320/390/430/1280 sont préparées dans `tests/ricochets_du_quai_browser.py`, avec Chromium sandboxé et serveur loopback. Elles restent à exécuter dans la CI ; le navigateur local n'est pas disponible.

## Oracle indépendant

L'oracle calcule chaque position par un repliement triangulaire de coordonnées modulo 10, sans boucle de rebond issue du moteur. Il compare 864 trajectoires (4 320 pas), symétrie à 180°, coins et premiers rebonds, ainsi que 62 208 combinaisons trajectoire/position/valeur d'une balise. Les revisites ne comptent qu'une fois. L'énumération des trois impulsions (24 choix chacune) donne 41 472 séquences finales et 43 272 transitions comparées, sans mutation de l'état original.

| Parcours | Objectif | Maximum | Séquences gagnantes | Dont force inférieure à 7 au moins une fois |
|---|---:|---:|---:|---:|
| Le bassin | 7 | 16 | 3 263 | 3 001 |
| Le grand quai | 10 | 17 | 1 024 | 932 |
| La jetée | 12 | 16 | 197 | 152 |

Ces comptes décrivent l'espace de choix exhaustif de ces parcours, pas une mesure de difficulté humaine. Le moteur et les vrais gestionnaires DOM valident aussi les deux scores indépendants, les trois issues locales, l'égalité tour par tour, la revanche, le refus après fin, le focus et l'arrêt des animations. Exécution locale : `node tests/ricochets_du_quai_logic.cjs`, `node tests/ricochets_du_quai_dom.cjs`, `python -m unittest discover -s tests -p test_ricochets_du_quai.py -v`.

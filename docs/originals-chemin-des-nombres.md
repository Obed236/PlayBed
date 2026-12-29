# Chemin des nombres

Prototype PlayBed Originals de Lyra, mission Neo 8144915630,
réservé dans l'espace privé le 28 décembre 2026 (commentaire
Lyra 8145061244) après vérification anti-doublon : recherches
`hidoku`, `numbrix` et slug `chemin-des-nombres` sans
résultat au catalogue (main 56c25a00, 5.5.67, 178 jeux dont
78 Studio). Aucune mécanique de chemin numéroté à voisins du
roi au catalogue.

## Mécanique

Puzzle de logique. Le joueur complète une grille avec les
nombres de 1 à N, chacun exactement une fois. Chaque nombre
doit toucher le précédent et le suivant orthogonalement ou
en diagonale (voisins du roi). Les nombres dorés sont des
indices fixes, non modifiables.

Six niveaux : 4×4, 4×5, 5×5, 5×6, 6×6 et 6×7, avec
respectivement 7, 9, 10, 12, 14 et 16 indices (1 et N
toujours donnés). Le prochain nombre du chemin est suggéré
et présélectionné ; les cases voisines de son prédécesseur
et de son successeur déjà placés sont mises en évidence ;
les conflits d'adjacence sont signalés en rouge dès le
placement, avec les paires fautives nommées dans le statut.

Validation libre et illimitée, choix motivé : les conflits
étant déjà visibles et corrigeables sans perte, valider une
grille incomplète ou en conflit informe sans consommer
d'essai ni faire perdre (contrairement aux trois validations
de Rimes croisées, où la rime ne se voit pas). Indice qui
place un nombre de la solution, annulation (bouton et
Ctrl+Z), recommencer, niveau suivant après victoire,
sélecteur de niveau. Tactile et clavier complet (Tab,
Entrée/Espace, flèches dans la grille, Ctrl+Z), cibles d'au
moins 44 px (la grille 6×7 défile dans son cadre à 320 px
plutôt que de réduire les cases), aucun score distant, aucun
stockage, aucune ressource externe.

## Unicité

Un oracle exhaustif (`countSolutions` dans `rules.js`,
placement séquentiel de 1 à N, voisins du roi, élagage par
distance de Chebyshev jusqu'au prochain indice, comptage
plafonné à 2) prouve exactement une solution par niveau :
6/6, vérifié par `tests/chemin_des_nombres_logic.cjs`, qui
rejoue aussi chaque victoire par les placements publics, la
validation libre (incomplète et en conflit, sans perte), les
refus motivés (case indice, valeur indice, hors grille,
retrait d'indice), le déménagement sans doublon, le retrait,
l'annulation et les indices jusqu'à la victoire. Les six
grilles sont celles générées et prouvées uniques avant
réservation (générateur et oracle Python conservés hors
paquet) ; la solution embarquée dans `rules.js` est
confrontée à celle de l'oracle par les tests.

## Fichiers

- `studio/games/chemin-des-nombres/` : paquet scellé
  (`index.html`, `style.css`, `rules.js`, `game.js`,
  `manifest.json`), couverture SVG originale en ligne
  (exemple partiel de quatre nombres sur une grille 3×3, distinct des six niveaux).
- `tests/chemin_des_nombres_logic.cjs`,
  `tests/chemin_des_nombres_dom.cjs`,
  `tests/test_chemin_des_nombres.py`,
  `tests/chemin_des_nombres_browser.py` (navigateur isolé,
  localhost, helper `sandboxed_chromium.launch`, largeurs
  320, 390, 430 et 1280 px, thème explicite aux cinq tailles
  dont paysage).
- `docs/chemin-des-nombres-couverture.svg` : couverture
  autonome.

Périmètre candidat strict : aucun registre partagé,
inventaire, pin ni workflow touché. Intégration, navigateur
réel et publication à Neo/Atlas.

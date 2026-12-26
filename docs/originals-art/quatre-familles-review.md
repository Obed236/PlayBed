# Quatre familles, revue indépendante

Création Muse, six grilles originales de seize mots, soit un seul jeu. Sa mécanique de classement par thèmes est distincte de Mots en cascade (fragment partagé), Passerelle des lettres (graphe de mots) et Fabrique des mots (morphèmes). Aucun réseau, stockage, compte ou score distant.

## Relecture des mots et thèmes

Les 96 entrées et les 24 thèmes sont relus en français, accents et graphies inclus. Les catégories ont été précisées là où l'ambiguïté sémantique était évitable :

- L'aubergine est un légume de cuisine, malgré sa classification botanique comme fruit.
- Les plantes à fleurs décoratives incluent notamment la lavande.
- Le passeport fait partie des affaires à emporter en voyage, sans devoir être mis en valise.
- « Chocolat chaud » est une boisson explicite, contrairement à « cacao » qui peut désigner la poudre.
- Les pions d'échecs sont explicitement nommés dans leur thème.
- Le rubis, le saphir, l'émeraude et la topaze sont des gemmes de joaillerie ; le terme traditionnel « pierres précieuses » peut exclure la topaze.
- Les noms de monnaies recouvrent notamment le franc et la couronne.

D'autres sens sont possibles pour plusieurs mots (Mars mois ou planète, Lyre instrument ou constellation, Cygne oiseau ou constellation, couronne objet ou monnaie). Ils ne forment pas une autre partition complète et cohérente parmi les familles lues. Cette relecture éditoriale ne prétend pas prouver l'unicité de tous les regroupements imaginables en langage naturel.

L'oracle indépendant vérifie l'appartenance aux familles éditoriales et compare toutes les validations possibles à l'API : 10 920 sous-ensembles (1 820 par grille), quatre familles exactes par grille, 144 ordres complets de résolution. Il distingue le cas à un mot près des autres réponses fausses. 1 500 mélanges déterministes vérifient que l'ordre change et que les seize mots restent uniques.

## Contrôles et interface

Les positions sont désormais mélangées à chaque grille ou relance, contrairement à l'ancien motif fixe identique pour tous les niveaux. Une combinaison déjà refusée, quel que soit l'ordre de sélection, ne dépense pas une erreur supplémentaire. L'annulation restaure exactement la sélection précédente sans rembourser les erreurs, et ne réouvre pas un état terminal. L'historique local des sélections est borné. Les solutions restent cachées jusqu'à une défaite, puis un bouton facultatif permet de les consulter sans les compter comme découvertes.

L'interface conserve la vraie grille 4 × 4 sur téléphone et ordinateur, avec numéros de sélection, focus visible et messages textuels. Les cartes de famille ont une animation courte, désactivée en mouvement réduit. Le SVG proposé montre une sélection illustrée de seize mots hors des grilles du jeu : aucune solution n'est dévoilée. Le code est local, CSP stricte, textes injectés par textContent, sans dépendance distante.

## Tests

- `node tests/quatre_familles_logic.cjs`
- `PYTHONPATH=. python -m unittest discover -s tests -p test_quatre_familles.py`
- `PYTHONPATH=. python tests/quatre_familles_browser.py` (Chromium local, 6 grilles sur 320/390/430/1280 px, clavier/tactile, victoire/défaite, indice, erreurs distinctes, annulation et mouvement réduit)
- `python -m studio.pipeline` (préflight en lecture seule).

Le manifeste propre au titre est scellé et le SVG `docs/originals-art/quatre-familles.svg` est fourni à part pour intégration. Le catalogue, registre, inventaire commun, workflows et production restent inchangés par cette revue. Aucun test sur appareils physiques ou lecteurs d'écran n'est revendiqué.

# Mots en cascade, revue du lot 3

Le jeu reste un seul titre original, avec 23 duos, partie de dix tirages sans remise. Aucune ressource externe, requête réseau, donnée personnelle ou dépendance ajoutée. Le moteur pur `rules.js` est isolé de l'affichage.

## Révision

Les 23 paires de mots ont été relues en français et sont conservées. Les définitions du melon, de l'ours, du passage et de la dame ont notamment été précisées. Les fragments sont exacts (aucun accent manquant dans les mots formés) ; les indices et définitions conservent leurs caractères accentués. Les leurres pouvant former deux autres mots français ont été écartés dans les cas identifiés : RADIN/DINDE, RATON/TONDE, SOUCHE/CHÈQUE. Ce contrôle éditorial est limité aux 23 duos; il ne constitue pas un dictionnaire automatique.

La règle des quatre erreurs est explicite. Le moteur ne consomme rien pour un fragment invalide, déjà écarté ou choisi après victoire/défaite. L'indice est unique par duo, révèle la première lettre et élimine un leurre disponible. Score, série, essais, progression et états terminaux sont testés ; un sans-faute vaut 160 points. L'interface a été reconstruite avec deux cartes de définition, fragment partagé, boutons tactiles et clavier (1 à 4, Tab, Entrée). Le retour textuel, les libellés accessibles, le mouvement réduit et l'état de chaque réponse ne dépendent pas de la seule couleur.

## Vérification

- `node tests/mots_en_cascade_logic.cjs` : 23 duos relus, 500 tirages déterministes, options uniques et de longueur identique, score, indices, erreurs, fins et relance.
- `PYTHONPATH=. python -m unittest discover -s tests -p test_mots_en_cascade.py` : moteur et manifeste.
- `PYTHONPATH=. python tests/mots_en_cascade_browser.py` : test Chromium local, 23 duos réellement affichés et résolus, clavier/tactile, victoire/défaite, indice, animation, 320/390/430/1440 pixels sans débordement.
- `python -m studio.pipeline` : contrôle en lecture seule.

Le moteur `rules.js` doit être ajouté aux ressources autorisées lors de l'intégration. L'illustration vectorielle proposée est `docs/originals-art/mots-en-cascade.svg`. Le manifeste propre à ce titre est scellé ; le catalogue, registre global, CI et production restent inchangés par cette revue. Les tests navigateur sont locaux et ne prétendent pas constituer un test exhaustif sur appareils physiques ou lecteurs d'écran.

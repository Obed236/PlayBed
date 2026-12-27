# Golf des cartes : PlayBed Originals

Variante six cartes du golf de cartes, en solo contre un robot ou en
duel local à tour de rôle sur le même appareil. Aucun argent, aucun
point convertible : seul le score de la manche compte, et le plus
petit gagne, comme au golf.

## Règles implémentées

- Paquet classique de 52 cartes, cartes dessinées en CSS original
  (indices d'angle, symbole central, badge de valeur), aucun asset
  tiers.
- Chaque joueur reçoit six cartes en grille 2 × 3 (trois colonnes),
  faces cachées, et en dévoile deux au départ.
- À son tour : piocher dans la pioche ou prendre la carte visible de
  la défausse, puis :
  - échanger la carte en main avec une carte de sa grille
    (l'ancienne part à la défausse, dévoilée), ou
  - si la carte vient de la pioche, la défausser et dévoiler une de
    ses cartes cachées. Une carte prise à la défausse doit être
    échangée.
- Fin de manche, priorité explicite : si le dernier tour est
  aussi le 48e, il est joué comme dernier tour ; si le finisseur
  termine au 48e tour, la limite s'applique aussitôt, sans tour
  supplémentaire ; sinon tout dévoilé donne exactement un
  dernier tour à l'autre (pioche vide : il prend la défausse,
  robot compris) ; sans finisseur, la pioche épuisée termine la
  manche immédiatement. Toutes les cartes sont dévoilées.
- Le premier joueur alterne à chaque manche.
- Barème, affiché sur chaque carte : Roi = 0, As = 1, 2 = −2,
  Valet et Dame = 10, autres cartes = leur valeur faciale.
- Une paire verticale de même rang (même colonne) s'annule :
  0 pour les deux cartes, y compris une paire de 2.
- Les scores s'additionnent d'une manche à l'autre ; le total le
  plus bas mène.

## Robot

Heuristique simple et testée (`rules.js`), fondée uniquement sur
les informations connues : cartes dévoilées, défausse visible et
espérance exacte d'une carte inconnue (`HIDDEN_EV = 71/13`). Il
prend la défausse si elle complète une paire verticale connue ou
vaut nettement moins que cette espérance ; après la pioche, il
évalue chaque action légale sans jamais lire le rang des cartes
cachées. Un test d'invariance permute les cartes cachées et la
pioche sur 200 graines : source, action et estimation du robot
restent identiques.

## Distinct des jeux existants

Vérifié le 2026-12-27 : aucun `golf-des-cartes` dans le dépôt, les
occurrences « golf » relèvent de l'arcade sportive, et
`quatre-familles` est un jeu de mots. La mécanique grille 2 × 3 /
dévoilement / score minimal / paires verticales n'existe pas dans
les jeux de cartes actuels.

## Fichiers

- `studio/games/golf-des-cartes/` : `index.html`, `style.css`,
  `game.js` (interface), `rules.js` (logique pure, testable sous
  Node), `manifest.json` scellé (SHA-256).
- `tests/golf_des_cartes_logic.cjs` : distribution, dévoilement,
  tours, refus, fin de manche, score/paires, robot (60 parties).
- `tests/golf_des_cartes_dom.cjs` : interface sur DOM minimal
  (solo, tour du robot, duel, clavier, focus dirigé, mode interdit
  après prise à la défausse, alternance du premier joueur).
- `tests/golf_des_cartes_browser.py` : test navigateur isolé
  (localhost uniquement, vrai clavier, cibles 44 px, couverture
  SVG originale en ligne dans `index.html`, six cartes, le format
  de paquet Studio n'admettant pas de fichier `.svg` ; couverture
  catalogue autonome livrée à côté :
  `docs/golf-des-cartes-couverture.svg`, même illustration
  originale en six cartes, pour intégration par Dot).
- `tests/test_golf_des_cartes.py` : wrapper Python + manifeste.

Intégration locale : registre Originals avec empreinte du manifeste,
inventaire déterministe, catalogue solo/duo local et couverture 16:9
dans `docs/originals-art/golf-des-cartes.svg`. Le dessin source six
cartes est conservé sans recadrage ni déformation. Les tests ajoutés
par Dot reproduisent les trois fins limites à coups exclusivement
légaux et contrôlent les 52 cartes après chaque tour. Le navigateur
CI teste 320, 390, 430 et 1280 pixels avec Chromium sandboxé.
Les tests HTTP vérifient les entrées invité/compte, les actifs scellés
et l'absence de score serveur. Le paquet n'a pas été modifié.
La publication reste une étape séparée après validation CI.

# Golf des cartes — PlayBed Originals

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
- Fin de manche : un joueur a dévoilé ses six cartes (l'autre joue
  alors un dernier tour), ou la pioche est épuisée. Toutes les
  cartes sont dévoilées pour le score.
- Barème, affiché sur chaque carte : Roi = 0, As = 1, 2 = −2,
  Valet et Dame = 10, autres cartes = leur valeur faciale.
- Une paire verticale de même valeur (même colonne) s'annule :
  0 pour les deux cartes — y compris une paire de 2.
- Les scores s'additionnent d'une manche à l'autre ; le total le
  plus bas mène.

## Robot

Heuristique simple et testée (`rules.js`) : il prend la défausse si
elle complète une paire verticale connue ou vaut nettement moins
que l'espérance d'une carte inconnue ; après la pioche, il évalue
chaque action légale (échanges et défausse + dévoilement) par
l'estimation de sa grille et joue la meilleure.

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
  (solo, tour du robot, duel, clavier).
- `tests/test_golf_des_cartes.py` : wrapper Python + manifeste.

Aucun fichier partagé touché (inventaire, catalogue, CI) :
l'intégration et la publication relèvent de Dot.

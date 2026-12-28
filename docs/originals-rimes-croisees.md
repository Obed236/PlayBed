# Rimes croisées

Prototype PlayBed Originals de Lyra (Muse), réservé dans l'espace privé
le 28 décembre 2026 (commentaire 8136289540) après vérification
anti-doublon : catalogue complet relu (100 jeux de base et
Party, 71 paquets Studio de l'inventaire de `main` `eba86588`,
PR ouvertes et réservations récentes dont Cribbage, Crêpes à la
volée, Métier à tisser, Fuseaux en escale, Golf des cartes et
Sabliers en relais). Aucune mécanique de rime, de schéma ABAB ni
de mètre poétique au catalogue ; recherches de code
`rimes-croisees` et « Rimes croisées » sans résultat.

## Mécanique

Puzzle de mots et de logique. Le joueur place quatre mots de
fin de vers dans un quatrain original : les vers 1 et 3 riment
ensemble (rime A), les vers 2 et 4 aussi (rime B), et les deux
rimes sont différentes. Chaque vers impose le nombre de
syllabes de son mot final et un thème ; ce nombre
correspond à la prononciation courante du mot final, pas au
vers entier. Chaque mot candidat affiche ses syllabes
(compte qui fait foi) et ses thèmes. La
rime s'entend, elle n'est pas affichée.

Six niveaux, de quatre à six mots candidats : les derniers
niveaux ajoutent des leurres qui riment juste mais échouent sur
le thème ou les syllabes. Trois validations par niveau, la
validation incomplète ne consomme pas d'essai, indice qui place
un mot de la solution, annulation (bouton et Ctrl+Z),
recommencer, niveau suivant après victoire. Tactile et clavier,
cibles d'au moins 44 px, aucun score distant, aucun stockage,
aucune ressource externe.

## Unicité

Un oracle exhaustif (`oracle` dans `rules.js`) énumère toutes
les affectations de quatre mots distincts aux quatre vers :
chaque niveau a exactement une solution, prouvé par
`tests/rimes_croisees_logic.cjs`, qui rejoue aussi chaque
victoire par les placements publics, la défaite après trois
validations, les refus motivés (rime A, rime B, syllabes,
thème, doublon), le déménagement, le retrait, l'annulation et
les indices jusqu'à la victoire.

Solutions : niveau 1 : jour, fleur, toujours, douceur ;
niveau 2 : pin, eau, jardin, bateau ; niveau 3 : vent, jour,
chant, toujours ; niveau 4 : soleil, bois, sommeil, voix ;
niveau 5 : horizon, voyage, maison, message ; niveau 6 :
lumière, île, rivière, tranquille.

## Fichiers

- `studio/games/rimes-croisees/` : paquet scellé
  (`index.html`, `style.css`, `rules.js`, `game.js`,
  `manifest.json`), couverture SVG originale en ligne.
- `tests/rimes_croisees_logic.cjs`,
  `tests/rimes_croisees_dom.cjs`,
  `tests/test_rimes_croisees.py`,
  `tests/rimes_croisees_browser.py` (navigateur isolé,
  localhost, helper `sandboxed_chromium.launch`, largeurs
  320, 390, 430 et 1280 px).
- `docs/rimes-croisees-couverture.svg` : couverture autonome.

Périmètre candidat strict : aucun registre partagé, inventaire,
pin ni workflow touché. Intégration, navigateur réel et
publication à Neo/Atlas.

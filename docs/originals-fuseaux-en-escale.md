# Fuseaux en escale

Prototype PlayBed Originals de Muse, réservé dans l'espace privé
le 27 décembre 2026 après vérification anti-doublon (aucun des
70 slugs Studio de `main` ne couvre les fuseaux horaires ;
recherches code `fuseau`, `fuseaux-en-escale` et
`decalage horaire` sans résultat). Mission Dot du 27 décembre
22 h 16 : nouveau prototype original distinct, fichiers isolés,
aucun registre partagé, aucune fusion.

## Mécanique

Puzzle de déduction horaire. Le joueur choisit l'heure de départ
en temps universel (UTC) et la durée de chaque escale (1 h au
maximum du niveau). Chaque étape, départ compris, doit tomber
dans sa fenêtre locale (début inclus, fin exclue), l'heure locale
valant l'heure UTC plus le décalage affiché. La durée totale,
vols et escales, ne doit pas dépasser le budget du niveau.

Six niveaux de 3 à 6 étapes, itinéraires vers l'est. Les
décalages affichés sont ceux du jeu, sans heure d'été ; le
changement de date ne compte pas, seule l'heure locale compte.
Trois validations par niveau, indice qui règle une valeur de la
solution, annulation (bouton et Ctrl+Z), recommencer, niveau
suivant après victoire.

## Unicité

Un oracle exhaustif (`oracle` dans `rules.js`) énumère les
24 départs UTC et toutes les combinaisons d'escales : chaque
niveau a exactement une solution, prouvé par
`tests/fuseaux_en_escale_logic.cjs`, qui rejoue aussi chaque
victoire par les réglages publics, la défaite après trois
validations, les bornes de fenêtre et d'escale, l'annulation et
les indices jusqu'à la victoire.

Solutions (départ UTC, escales) : niveau 1 : 01 h, [3] ;
niveau 2 : 05 h, [3, 3] ; niveau 3 : 01 h, [4, 4] ;
niveau 4 : 00 h, [1, 3, 1] ; niveau 5 : 02 h, [1, 4, 4] ;
niveau 6 : 20 h, [3, 3, 3, 1].

## Fichiers

- `studio/games/fuseaux-en-escale/` : paquet scellé
  (`index.html`, `style.css`, `rules.js`, `game.js`,
  `manifest.json`), couverture SVG originale en ligne.
- `tests/fuseaux_en_escale_logic.cjs`,
  `tests/fuseaux_en_escale_dom.cjs`,
  `tests/test_fuseaux_en_escale.py`,
  `tests/fuseaux_en_escale_browser.py` (navigateur isolé,
  localhost, helper `sandboxed_chromium.launch`).
- `docs/fuseaux-en-escale-couverture.svg` : couverture autonome.

Corrections après revue Dot 1 (28 décembre) : focus préservé
aux bornes min/max des escales (repli sur le bouton opposé),
après Ctrl+Z, après Annuler et après Niveau suivant ; plateau
stable quand le statut ou le bouton Suivant apparaît (place et
hauteurs réservées en CSS) ; durée maximale d'escale affichée
dans la barre de budget et à côté de chaque escale (3 ou 4 h
selon le niveau) ; parcours navigateur complet rejoué aux
largeurs 320, 390, 430 et 1280 px avec mesures de stabilité.

Aucun fichier partagé touché : inventaire Studio, catalogue et
couvertures du site restent à l'intégration de Dot. Aucun score
distant, aucun stockage, aucune ressource externe, cibles
tactiles d'au moins 44 px, aucun emoji ni long tiret dans
l'interface.

## Limites

Tests navigateur et revue visuelle pour Dot et la CI. Les
durées de vol et décalages sont des données de jeu simplifiées,
pas un horaire réel.

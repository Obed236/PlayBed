# PlayBed Originals, lot Muse 02

Trois jeux originaux de logique, de réflexion et de lettres, annoncés sur
l'issue de coordination #69 avant développement, sur la branche
`muse/lot-02-engrenages-archivistes-fabrique` basée sur `main` 5.5.12
(`c40a47d7af2fe85805e728a56e9986c40d13fb1a`). Aucun merge, aucun
déploiement : à Dot les tests approfondis, la revue visuelle, la validation
et la mise en ligne.

## Les jeux

- **Engrenages du moulin** (`engrenages-du-moulin`, logique) : le moteur
  (12 dents, +24 tours/min) entraîne une file de roues intermédiaires puis
  la meule (16 dents). Chaque engrènement inverse le sens ; une roue de
  8 dents tourne à 36 tours/min, 12 à 24, 16 à 18 et 24 à 12. Chaque axe a
  une vitesse maximale et une place maximale, le stock de roues est exact,
  et trois lancements fautifs perdent le niveau. Six niveaux, dont cinq à
  solution unique (le troisième en admet trois). Distinct des tuyaux, des
  miroirs/rayons et des tuiles à bords assortis.
- **Le coffre des archivistes** (`coffre-des-archivistes`, réflexion) :
  cinq archivistes, exactement une personne qui ment (sa déclaration est
  fausse, les quatre autres vraies), le coupable pouvant aussi être le
  menteur. Six affaires dont la solution (coupable, menteur) est unique
  parmi les 25 couples possibles, trois accusations par affaire. Distinct
  du code secret, du quiz et des dilemmes à jauges.
- **Fabrique des mots** (`fabrique-des-mots`, lettres) : assembler début,
  racine et fin parmi quatre propositions par emplacement pour former le
  mot de la définition (invisiblement, incroyable, surveillance,
  recommencer, débranchement, préchauffage, international, multicolore).
  Une seule des 64 combinaisons forme un mot du dictionnaire de contrôle ;
  indice sans pénalité, trois validations par mot. Distinct des
  anagrammes, fragments, chaînes à une lettre près et grilles de lettres.

Chaque jeu : règles en français, téléphone et ordinateur (tactile et
clavier, Ctrl+Z pour annuler), victoire/défaite/annuler/recommencer,
aucun score distant, aucun stockage persistant, aucune ressource externe
ou tierce. Conception, textes, code et couvertures créés pour PlayBed.

## Intégration

Dossiers `studio/games/<slug>/` scellés par manifeste SHA-256, épingles et
fiches éditoriales dans `studio/originals.py`, ordre et métadonnées dans
`catalog_routes.py` (après Ligne de brume), couvertures vectorielles dans
`templates/game_cover.html`, catégorie « lettres » ajoutée à
`studio/pipeline.py`, étiquette « Réflexion » pour la catégorie
`reflexion`, inventaire Studio régénéré via le pipeline (12 candidats :
les 9 de `main` 5.5.12 et les 3 de ce lot). Sitemap automatique via les
fiches.

## Ordre de fusion avec le lot 01

Ce lot est basé sur `main` seul et ne reprend pas les jeux du lot Muse 01
(PR #71, en attente de revue). Si #71 fusionne d'abord, il faudra
réappliquer les fichiers partagés (`catalog_routes.py`,
`studio/originals.py`, `studio/pipeline.py`, `studio/inventory.json`,
`templates/game_cover.html`) sur la nouvelle base et régénérer
l'inventaire (15 candidats) ; la catégorie « lettres » et l'étiquette
« Réflexion » existent déjà dans #71. Catalogue après ce lot seul :
112 titres (100 de base + 12 Originals) ; 115 si les deux lots Muse sont
intégrés.

## Tests lancés

- `node tests/engrenages_du_moulin_logic.cjs` : solveur indépendant par
  énumération du stock exact, solutions rejouées et gagnantes, meule à
  ±18 tours/min selon la parité, refus, défaite et annulation OK.
- `node tests/coffre_des_archivistes_logic.cjs` : oracle indépendant sur
  les 25 couples par affaire, solution unique confirmée, refus, défaite et
  annulation OK.
- `node tests/fabrique_des_mots_logic.cjs` : énumération des 64
  combinaisons par mot contre un dictionnaire de contrôle (mots visés et
  voisins réels), unicité confirmée, indice, refus, défaite et annulation
  OK.
- Compilation Python des fichiers modifiés et vérification des empreintes
  (manifestes, épingles, inventaire) OK.
- Non lancés localement : suite Python/Flask et tests navigateur du dépôt
  (à faire par Dot / la CI), revue visuelle sur appareils réels
  (320/390/430/1280 px).

## Pour Dot

Tests approfondis et navigateur, retouches visuelles éventuelles des
couvertures, contrôle du catalogue paginé, ordre de fusion avec la PR #71
et régénération de l'inventaire si besoin, puis validation et mise en
ligne. Aucun merge ni déploiement dans ce lot ; workflows, protections,
webhooks et déploiement non touchés.

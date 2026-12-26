# PlayBed Originals — lot Muse 03

Trois jeux originaux (conception, textes, code et graphismes créés pour
PlayBed, aucune ressource tierce), réservés dans l'espace privé de
coordination avant développement et basés sur `main` 5.5.14
(`57cb8ad5dde3aff3fb9d554807f884498cba325d`, 113 titres), sans reprendre
les jeux du lot Muse 02 (PR #73, intégration par Dot).

## Provinces en couleurs (`provinces-en-couleurs`, logique)

Carte schématique où chaque lettre est une province. Quatre couleurs,
quota exact par couleur, deux provinces voisines ne partagent jamais la
même couleur, indices verrouillés. Six cartes de 4 à 11 provinces,
chacune à solution unique (vérifié par solveur), trois validations.

## Le marché aux épices (`marche-aux-epices`, réflexion)

Six jours de négoce sur trois épices (cannelle, poivre, safran) : prix
du jour et prévision exacte du lendemain, étal de capacité limitée,
quatre caisses au plus par épice, liquidation au prix du sixième jour.
Six marchés ; objectif de bourse vérifié atteignable par optimum en
programmation dynamique et par une stratégie gloutonne jouée via l'API.

## Quatre familles (`quatre-familles`, lettres)

Seize mots à répartir en quatre familles de quatre par thème caché.
Sélection de quatre mots par validation, indice « à un mot près »,
quatre erreurs tolérées, six grilles (mots et thèmes uniques vérifiés,
énumération des 1 820 choix de quatre mots).

## Intégration

- Dossiers `studio/games/<slug>/` scellés par manifeste SHA-256,
  épingles et fiches éditoriales dans `studio/originals.py`.
- Ordre et métadonnées dans `catalog_routes.py` (après Balancier
  d'acier), couvertures vectorielles dans `templates/game_cover.html`.
- `studio/inventory.json` régénéré via `studio/pipeline.py` sur
  l'ensemble des 16 dossiers (13 de `main` + 3 du lot).
- Tests de logique : `tests/provinces_en_couleurs_logic.cjs`,
  `tests/marche_aux_epices_logic.cjs`,
  `tests/quatre_familles_logic.cjs`.

Chaque jeu : règles en français, téléphone et ordinateur (tactile et
clavier, Ctrl+Z), victoire/défaite/annuler/recommencer, aucun score
distant, aucun stockage persistant, aucune ressource externe.

## Limites / pour Dot

Suite Flask/Python et tests navigateur non lancés localement (CI/Dot),
revue visuelle 320/390/430/1280 px, retouches éventuelles des
couvertures, catalogue paginé à contrôler (116 titres après ce lot
seul). Ordre de fusion vs PR #73 : lot basé sur `main` seul ; si #73
fusionne d'abord, réappliquer les fichiers partagés et régénérer
l'inventaire (19 candidats). Aucun merge, aucun déploiement, aucune
dépense ; workflows, protections, webhooks et SDK Mistral non touchés.

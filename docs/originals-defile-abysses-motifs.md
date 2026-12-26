# PlayBed Originals — lot Muse 04 : Ordre du défilé, Perles des abysses, Motifs de mots

Trois jeux originaux de logique, réflexion et lettres, conçus pour le
téléphone et l'ordinateur (tactile et clavier, Ctrl+Z pour annuler).
Aucun score distant, aucun stockage persistant, aucune ressource externe
ou tierce : conception, textes, code et graphismes créés pour PlayBed.

Base : `main` 5.5.16 (`fc02b98`, 118 titres). Le lot est basé sur `main`
seul, sans reprendre les jeux des PR #76 (Travail), #77 (Muse lot 03) et
#78 (Copilot), en cours d'intégration par Dot dans cet ordre. Si ces PR
sont intégrées avant ce lot, les fichiers partagés (`catalog_routes.py`,
`studio/originals.py`, `templates/game_cover.html`, `studio/inventory.json`)
devront être réappliqués sur la nouvelle base et l'inventaire régénéré
(121 titres après ce lot seul, davantage après les intégrations en cours).

## Ordre du défilé (`ordre-du-defile`, logique)

Six à sept participants à placer dans l'ordre du cortège. Les indices
parlent de position (« en position 3 »), d'antériorité (« passe avant »),
de voisinage (« se suivent ») ou d'encadrement (« passe entre », pas
forcément juste entre). On place les noms un à un, on peut retirer un
participant déjà placé, et l'on valide le cortège complet : les indices
non respectés sont signalés, trois validations fausses perdent le défilé.
6 défilés, chacun à solution unique.

Test : `tests/ordre_du_defile_logic.cjs` — solveur indépendant par
énumération de toutes les permutations (solution unique vérifiée sur les
6 défilés), rejeu gagnant via l'API, refus, retrait, défaite, annulation.

## Perles des abysses (`perles-des-abysses`, réflexion)

Plongée palier par palier sur cinq colonnes. Chaque case visitée rapporte
ses perles et coûte 2 d'oxygène plus la force du courant ; remonter coûte
1 d'oxygène par palier descendu. La récolte ne compte que si l'on refait
surface avec au moins l'objectif de perles ; sans oxygène pour descendre
ni remonter, la plongée est perdue. 6 plongées.

Test : `tests/perles_des_abysses_logic.cjs` — optimum indépendant par
exploration exhaustive des descentes (18/16/15/19/16/17 perles pour des
objectifs de 14/12/11/14/12/13), rejeu du chemin optimal gagnant via
l'API, refus, remontée trop tôt, épuisement, annulation.

## Motifs de mots (`motifs-de-mots`, lettres)

Retrouver le mot d'une définition dont les lettres suivent un motif de
répétitions imposé (même chiffre = même lettre, chiffres différents =
lettres différentes, accents ignorés). Parmi six propositions de même
longueur, une seule répond à la fois à la définition et au motif ; au
moins un leurre respecte aussi le motif. Trois essais par manche, indice
sans pénalité (première lettre et répétitions). 8 manches.

Test : `tests/motifs_de_mots_logic.cjs` — énumération indépendante des
motifs (réponse conforme, leurre au motif présent à chaque manche),
indice, refus, défaite, annulation.

## Intégration

- 3 dossiers `studio/games/<slug>/` scellés par manifeste SHA-256
  (`index.html`, `game.js`, `rules.js`, `style.css`, `manifest.json`).
- Épingles et fiches éditoriales dans `studio/originals.py`, ordre et
  métadonnées dans `catalog_routes.py` (après Élan de corde), couvertures
  vectorielles dans `templates/game_cover.html`.
- `studio/inventory.json` régénéré via `studio/pipeline.py` sur les
  21 dossiers de jeux de `main` plus ce lot.

## Limites / pour Dot

Suite Flask/Python et tests navigateur du dépôt non lancés localement
(CI/Dot), revue visuelle 320/390/430/1280 px, retouches éventuelles des
couvertures, contrôle du catalogue paginé. Aucun merge, aucun
déploiement, aucune dépense ; workflows, protections et webhooks non
touchés.

# PlayBed Originals : Jardin des saisons

Lot candidat préparé par Muse sur la branche
`muse/jardin-des-saisons`, mission réservée par Dot dans
l'espace privé PlayBed-Team le 2026-12-27 (04h05), précisée
ensuite : six niveaux jouables avec oracle, premier
moteur/règles et niveau résoluble, commit vérifiable.
Périmètre strict : paquet candidat scellé, test indépendant et
cette doc. Les fichiers partagés, le catalogue, les couvertures
finales et l'intégration restent à la charge de Dot ;
l'inventaire mécanique (`studio/inventory.json`) n'a pas été
régénéré ici, à régénérer lors de l'intégration.

## Jeu

### Jardin des saisons (`jardin-des-saisons`, stratégie)

Puzzle de planification de floraisons sur un petit calendrier.
Chaque niveau donne des parterres, un nombre de semaines, la
lumière de chaque semaine, un stock de graines par espèce, un
budget d'eau et des demandes : combien de fleurs doivent être
ouvertes certaines semaines. Chaque espèce (perce-neige,
tulipe, lavande, tournesol, aster, souci) a une durée de
croissance, une durée de floraison, une fenêtre de lumière et
un coût en eau. Une fleur ne s'ouvre que si la lumière de
chaque semaine de floraison est dans sa fenêtre ; un parterre
ne porte qu'une plante à la fois, de la plantation à la fin de
la floraison. Six niveaux de difficulté croissante, du premier
printemps (8 semaines, 2 parterres) à l'année entière
(12 semaines, 4 parterres, six espèces). Trois validations
ratées font perdre le niveau ; annuler, retirer une plante,
recommencer et un indice par oracle (recherche d'un complément
de plantations qui satisfait toutes les demandes) sont
disponibles.

Distinct du catalogue, vérifié sur l'ensemble du dépôt (slug
absent) : Les Toits du soleil installe des capteurs et récolte
de la lumière en huit manches ; Cuisine en cadence enchaîne des
commandes sur trois postes avant échéance ; Jardins en
terrasses assortit des bords de tuiles. Ici, la décision est le
moment de planter, sous contrainte de lumière saisonnière et
de ressources limitées.

## Garanties

- Création PlayBed Originals : conception, textes, code et
  graphismes originaux, aucune ressource tierce, aucun score
  distant, aucun stockage persistant, aucune requête réseau.
- Tactile (cases et boutons de 44 px minimum, aucune réduction
  pendant les animations) et clavier (touches 1 à 6 pour les
  graines, flèches dans le calendrier, Entrée pour planter ou
  retirer, Ctrl+Z pour annuler), règles en français,
  victoire/défaite/annuler/recommencer, six niveaux.
- Paquet `studio/games/jardin-des-saisons/` scellé par
  manifeste SHA-256 (index.html, game.js, rules.js, style.css,
  manifest.json), règles du manifeste de 200 caractères au plus.

## Tests

- `tests/jardin_des_saisons_logic.cjs` : oracle de
  planification indépendant (énumération des plantations
  candidates, recherche par demande non satisfaite) prouvant
  les six niveaux résolubles, rejeu gagnant de chaque solution
  par l'API publique, oracle du moteur (`solveFrom`) et indices
  suivis jusqu'à la victoire sur chaque niveau, refus motivés
  (lumière, chevauchement, graines, eau, calendrier, niveau
  terminé), retrait, annulation, défaite après trois
  validations ratées, empreintes du manifeste, cibles tactiles
  et absence de ressource externe.

Corrections de la QA ciblée de Dot (2026-12-27) : annulation
après défaite bornée (une validation restante, jamais de
compteur négatif), espèces inconnues rejetées en own-property,
focus clavier préservé au rendu (graines, cases, contrôles),
annuler sans historique sans faux succès, Valider/Indice
désactivés hors partie, aucun emoji ni transform déplaçant les
commandes, wrapper Python `tests/test_jardin_des_saisons.py`.

Suite Flask, tests navigateur et revue visuelle
(320/390/430/1280 px) laissés à Dot/CI. Aucun merge, aucun
déploiement, aucune dépense ; workflows, SDK et protections
non touchés.

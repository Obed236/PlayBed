# Curling des glaces, revue indépendante

Création originale solo contre robot et duel local. Trois manches et quatre pierres par équipe forment un seul titre. Le jeu reste autonome, sans compte, stockage ni score distant. Son ressort est distinct du billard ou du mini-golf : glisse et effet d'une pierre, choix du balayage, prise de position et déblaiement adverse, comptage des pierres dans la maison et alternance du dernier lancer.

## Règles et physique

La simulation est déterministe et n'est pas un modèle officiel de curling : frottement constant, effet latéral simple, balayage planifié, restitution égale à 0,86 pour les collisions, pas de règle de garde protégée. La pierre lancée doit franchir la ligne de jeu sauf contact ; les pierres touchant le bord latéral ou dépassant complètement la ligne arrière sont retirées. Seule l'équipe dont la meilleure pierre est la plus proche du centre marque. Une égalité entre meilleures pierres des deux équipes donne une manche blanche ; celle-ci conserve le dernier lancer. L'autre équipe prend le dernier lancer suivant après une manche gagnée.

Une collision rasante était manquée par la simulation initiale : pour une pierre immobile à x = 0,339 m, y = 10,25 m, le lancer droit traversait son diamètre entre deux pas de calcul. La revue introduit les instants continus de contact et de sortie à l'intérieur de chaque pas de frottement, et les applique dans l'ordre temporel. Les glisses sans obstacle conservent leurs distances. Une chaîne d'événements est bornée pour éviter une boucle incontrôlée.

L'oracle de score indépendant, les 1 890 lancers exhaustifs, les 630 trajectoires droites dérivées de la somme des vitesses discrètes et 12 000 transitions issues de 500 parties déterministes vérifient les positions, sorties, règles de score, victoire, nul et changements de dernier lancer. Aucun chevauchement final n'est observé dans cette campagne. Le robot évalue ses 693 candidats ; son choix est comparé à une notation indépendante sur trois positions, dont une pierre adverse centrale à déblayer. Ce n'est pas un solveur de stratégie optimale à plusieurs tours.

## Interface et sécurité

Le lancer animé n'engage plus l'état avant l'arrêt de la pierre. La pause suspend la trajectoire et laisse les compteurs inchangés ; la reprise reprend ce même lancer. La réinitialisation annule les animations et les timers du robot. Une pause automatique en cas d'onglet masqué repose sur le même mécanisme. La préférence de mouvement réduit permet de jouer sans attendre une animation.

Les options de visée et de force ont des libellés accessibles, et les positions sont disponibles sous forme de liste textuelle avec distances horizontales, longitudinales et statut dans la maison. Le tracé de prévision correspond à la trajectoire simulée sans obstacle, plutôt qu'à une ligne droite représentant seulement la destination. L'interface garde une piste lisible et des commandes compactes à faible largeur. La CSP n'autorise ni scripts inline ni styles inline et la page n'utilise que ses propres ressources.

L'illustration originale `docs/originals-covers/curling-des-glaces.svg` a été relue : anneaux de la maison, poignées rouges et jaunes, glisse et balai, sans ressource externe ni reprise d'une œuvre tierce. Conservée telle quelle.

## Tests

- `node tests/curling_des_glaces_logic.cjs`
- `PYTHONPATH=. python -m unittest discover -s tests -p test_curling_des_glaces.py`
- `PYTHONPATH=. python tests/curling_des_glaces_browser.py` (Chromium local, 320/390/430/1280 px, clavier et tactile, duel local, robot, score, pause/réinitialisation, animation et mouvement réduit)
- `python -m studio.pipeline` (préflight en lecture seule).

Le manifeste propre au jeu est scellé ; aucun registre, catalogue, inventaire commun, workflow ni serveur public n'a été modifié. Les tests navigateur sont locaux, pas des essais sur appareils physiques ou lecteurs d'écran.

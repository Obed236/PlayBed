# Cuisine en cadence, revue indépendante

Création originale autonome, un seul titre et trois services. Les quatre recettes (Lune d'ambre, Comète azur, Nuage de jade, Éclat rubis) sont fictives et leurs durées sont des pulsations abstraites du jeu. Aucun aliment, température, durée de cuisson réelle, nutrition ou conseil alimentaire n'est fourni. Le jeu ne dépend d'aucune action rapide ni d'un chronomètre réel.

La mécanique de planification de chaînes d'étapes sous échéances avec trois ressources parallèles est distincte de Courrier des îles (itinéraire et capacité de transport), Forge des marées (affectation séquentielle et moules exacts) et Brigade des braises (propagation synchrone spatiale). Aucun compte, score distant, stockage persistant ni ressource extérieure.

## Ordonnancement vérifié

Un oracle indépendant teste les étapes éligibles, les arrivées, la capacité des postes, les durées, l'avancement simultané et les fins de service. Il énumère 7 459 états atteignables et 14 219 transitions. Une recherche séparée dans l'oracle confirme les parcours réalisables minimaux. Le remplacement et l'annulation d'un plan ne font pas avancer le temps ; après engagement, le poste reste occupé jusqu'à la fin de l'étape. Une commande servie exactement à son échéance est valide. Toute commande non servie à son échéance déclenche une défaite terminale.

| Service | Commandes | Minimum de pulsations | États / gagnants / perdants |
|---|---:|---:|---:|
| Petit service | 3 | 7 | 263 / 8 / 117 |
| Coup de feu | 5 | 10 | 3 423 / 12 / 2 274 |
| Service de gala | 6 | 11 | 3 773 / 10 / 2 435 |

Les minima et le nombre de commandes augmentent. La part des états terminaux gagnants dans ce graphe de recherche décroît (environ 6,4 %, 0,52 %, 0,41 %). C'est une indication de difficulté combinatoire, pas une mesure de probabilité de victoire humaine.

## Interface, sécurité et accessibilité

Les messages de remplacement, annulation et refus de planification sont explicites, notamment au clavier. Le focus est restauré après annulation d'un poste et reprise de pause. La pause et le masquage de l'onglet n'avancent aucune pulsation. Les étapes terminées, prévues et en cours sont indiquées par du texte, pas seulement la couleur. L'animation de service ne se joue qu'à l'instant où la commande est effectivement servie, et est supprimée en mouvement réduit. Les tickets sont présentés sur deux colonnes lorsque la largeur le permet, une colonne sur le plus petit écran. L'identité PlayBed et les avertissements « unités de jeu » restent visibles.

La CSP est stricte (aucun script/style inline autorisé), les graphismes SVG sont locaux et décoratifs, les textes proviennent uniquement des données du jeu. Le navigateur local est lancé avec `chromium_sandbox=True` ; le CDP confirme l'absence de drapeaux de désactivation du sandbox. Aucune requête externe n'est effectuée pendant les essais. L'illustration originale `docs/originals-covers/cuisine-en-cadence.svg` montre les trois postes et tickets fictifs, sans apporter de conseil culinaire réel ; elle a été relue et conservée.

## Tests

- `node tests/cuisine_en_cadence_logic.cjs`
- `PYTHONPATH=. python -m unittest discover -s tests -p test_cuisine_en_cadence.py`
- `PYTHONPATH=. python tests/cuisine_en_cadence_browser.py` (Chromium local avec sandbox activé, tactile et clavier, trois services, simultanéité, remplacement/annulation, échéances inclusives, pause, mouvement réduit, 320/390/430/1280 px)
- `python -m studio.pipeline` (préflight en lecture seule).

Le manifeste propre au jeu est scellé ; aucun registre, catalogue, inventaire commun, workflow ni serveur public n'a été modifié. Les essais navigateur locaux ne remplacent pas des tests physiques ou lecteurs d'écran.

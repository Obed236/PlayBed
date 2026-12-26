# Fabrique des mots, revue indépendante

Création Muse, huit mots et huit définitions dans un seul titre. Le code est local et déterministe hors mélange des propositions. Il n'y a pas de réseau tiers, stockage, compte ou score distant.

Les mots ont été vérifiés en français, accents inclus. Les définitions ont été précisées et une explication de la construction s'affiche après validation finale. Les trois pièces ne sont pas présentées comme une analyse étymologique exhaustive. Certains leurres peuvent former un autre mot français sans répondre à la définition (par exemple recommencement, nom, plutôt que recommencer, verbe). Les terminaisons proches de synonymes ont été écartées dans les cas identifiés de débranchement et préchauffage.

L'ordre des propositions est désormais mélangé indépendamment par emplacement à chaque nouveau mot et chaque relance ; il n'est plus possible de gagner en choisissant toujours la première pièce. Un contrôle exhaustif teste les 512 combinaisons (64 par mot) contre les huit graphies éditorialement relues, et 4 000 mélanges déterministes vérifient les positions. Ce contrôle n'est pas une analyse automatique de tout le dictionnaire français.

Corrections concrètes : une annulation après défaite à zéro essai ne peut plus réouvrir la partie ; la répétition exacte d'une mauvaise validation ne coûte pas un autre essai ; un choix invalide ou une validation incomplète ne consomme rien. L'annulation restaure la pièce précédente et son état d'indice, mais ne rend jamais les essais dépensés. L'historique local des choix est borné. Les résultats restent sur l'écran de jeu.

L'interface reprend l'identité PlayBed, avec des pièces colorées distinctes pour le début, la partie centrale et la fin. Les libellés, états, messages, boutons tactiles et animation d'insertion (désactivable via mouvement réduit) restent lisibles. Le SVG proposé illustre trois pièces qui s'emboîtent pour construire « reconstruire », un exemple hors des huit mots, sans en révéler les réponses.

Tests :
- `node tests/fabrique_des_mots_logic.cjs`
- `PYTHONPATH=. python -m unittest discover -s tests -p test_fabrique_des_mots.py`
- `PYTHONPATH=. python tests/fabrique_des_mots_browser.py` (Chromium local, 8 mots sur 320/390/430/1280 px, clavier, tactile, indices, erreurs, animation et mouvement réduit)
- `python -m studio.pipeline` (préflight en lecture seule).

Le manifeste propre au jeu est scellé ; le SVG est fourni séparément pour intégration au catalogue. Registre, catalogue, inventaire, workflows et production ne sont pas touchés par cette revue. Aucun test sur appareils physiques ou lecteurs d'écran n'est revendiqué.

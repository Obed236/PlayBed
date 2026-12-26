# Forge des marées, revue du lot 2

Le jeu est une création originale autonome, sans dépendance, ressource ou serveur externe. Le fichier SVG est une illustration originale proposée pour la vignette du catalogue, à intégrer par l'équipe de publication. Les cinq commandes constituent un seul titre.

Le moteur `rules.js` évalue les choix de manière déterministe et refuse toute affectation après débordement, pénurie, surplus ou victoire. Les entrées non valides et les forges déjà complètes ne consomment pas de lingot. Le dernier moule n'est validé que si la file entière est également épuisée. L'annulation reconstitue exactement l'état précédent. Les cinq commandes sources restent inchangées.

Le contrôle exhaustif indépendant vérifie 21 824 affectations possibles en utilisant les sommes cumulées des moules comme oracle. Chacune des cinq commandes a exactement une solution. Le contrôle utilisateur Chromium vérifie aussi le clavier A/B, les boutons au toucher, le bonus visible, l'annulation, la reprise, la progression, les états terminaux et la préférence de mouvement réduit à 320, 390, 430 et 1440 pixels.

Commandes de test:
- `node tests/forge_des_marees_logic.cjs`
- `PYTHONPATH=. python -m unittest discover -s tests -p test_forge_des_marees.py`
- `PYTHONPATH=. python tests/forge_des_marees_browser.py` (Playwright Chromium)
- `python -m studio.pipeline` (préflight en lecture seule)

La nouvelle ressource `rules.js` doit être incluse dans l'autorisation de fichiers du jeu lorsqu'il est intégré à Originals. Le dossier et le manifeste ont été scellés séparément. Ni le registre global, ni la route, ni le catalogue de production n'ont été modifiés par cette revue. Les tests navigateur sont locaux, pas des essais sur appareils physiques ou en production.

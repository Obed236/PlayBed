# Passerelle des lettres, revue indépendante

Jeu original Muse, six parcours dans un titre. Le moteur, les textes et les illustrations ont été relus avant exécution. Aucun réseau externe, compte, stockage ni score distant.

Les mots de la réserve ont été relus en français : pluriels et conjugaisons sont volontaires. Aucun accent n'est omis dans ces graphies (MURS est le pluriel de mur, distinct de mûrs). Les termes moins courants pore, mors et leste sont expliqués dans les règles. Les six réserves restent inchangées.

Un oracle indépendant énumère les chemins simples possibles et vérifie chaque préfixe et chaque choix. Il trouve 12 chemins gagnants, avec des longueurs minimales de 3, 3, 4, 2, 3 et 4 pas. Les 56 états atteignables, dont 23 terminaux (7 impasses, 4 épuisements du budget, 12 victoires), sont contrôlés, y compris les refus et les annulations.

Deux corrections concrètes : l'indice tient désormais compte des pas restants, et une impasse sans aucun mot jouable termine la tentative sans empêcher l'annulation. Le moteur refuse toute action après un état terminal et ne consomme jamais un pas illégal. Les contrôles clavier 1 à 6, Tab, Entrée et Ctrl/Cmd+Z sont disponibles, et l'état de la réserve est indiqué par du texte, pas seulement la couleur. La transition du dernier mot est désactivée si le mouvement réduit est demandé.

Tests :
- `node tests/passerelle_des_lettres_logic.cjs`
- `PYTHONPATH=. python -m unittest discover -s tests -p test_passerelle_des_lettres.py`
- `PYTHONPATH=. python tests/passerelle_des_lettres_browser.py` (Chromium local, tactile/clavier, six parcours, impasse, expiration du budget, indice, annulation et victoire, 320/390/430/1280 px)
- `python -m studio.pipeline` (préflight en lecture seule).

Le SVG proposé montre de vrais pas MONT → PONT → PORT, avec exactement la lettre changée surlignée, à la différence de l'illustration initiale qui rapprochait directement MONT et PART. Il est fourni séparément pour intégration au catalogue. Le manifeste propre au jeu est scellé ; le registre global, le catalogue, les workflows et la production restent inchangés par cette revue. Les tests navigateur sont locaux, pas des essais sur appareils physiques ou lecteurs d'écran.

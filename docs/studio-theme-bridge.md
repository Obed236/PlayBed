# Thème des écrans Studio

Les pages de jeu Studio approuvées reçoivent le script local `studio-theme.js` après vérification de leur empreinte. Il lit uniquement la préférence `playbed-theme` déjà choisie sur PlayBed : `light` ou `dark`, avec `dark` par défaut si la valeur est absente, invalide ou inaccessible. Il ne fait aucune écriture ni requête réseau. Il actualise `html[data-theme]` lorsqu'une autre page du même site change la préférence, ou lors d'un retour depuis le cache de navigation.

Ce pont n'impose ni couleurs, ni propriété `color-scheme`, ni style à un jeu existant. Les jeux disposant de styles explicites pour `html[data-theme="light"]` / `html[data-theme="dark"]` peuvent désormais suivre le choix PlayBed. Adapter les jeux aux deux thèmes reste une tâche graphique séparée qui nécessite une revue et un nouveau scellement de leurs propres fichiers. Le pont ne modifie aucun paquet ni son manifeste.

Contrôles locaux : `node tests/studio_theme_dom.cjs` et `PYTHONPATH=.:tests python -m unittest test_theme_storage test_originals`. Le scénario Chromium préparé dans `tests/studio_theme_browser.py` utilise un serveur local fictif et le lanceur sandboxé existant ; il reste à exécuter en CI autorisée.

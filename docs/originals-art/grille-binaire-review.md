# Grille binaire

Adaptation du puzzle logique classique Takuzu : six masques de 4 × 4 et 6 × 6, avec équilibre des deux valeurs, interdiction des triples et unicité des lignes/colonnes. Contrairement au Sudoku, il n'y a que deux valeurs et aucune région ; contrairement au Nonogramme, aucun indice de séries hors grille ; contrairement aux Rectangles à chiffres, aucune partition géométrique.

Paquet scellé (5 fichiers) : manifeste `ea646404aec013d8604c6f72ae8ffe612334e7a0be530359fbdc9641109dcca3`, empreinte du paquet `19dc452afde39a6f95f8aeb1ac8cccf2e549079018535e67940d8b2264faed00` (11 647 octets hors manifeste). Couverture SVG originale montrant seulement cinq indices de la première grille et un emplacement vide. Source couverture `97715f5ff3f48fe593971c67a455c8929aabe2bbd63fb764cd6ce23d60d322a3` (SHA-256), rendu vérifié à 320 et 160 px de large.

Vérifications locales : profil SDK sans exécution du candidat ; oracle indépendant des lignes et colonnes (72 + 4 140 grilles complètes, six solutions uniques, 110 indices), modèle DOM tactile/clavier, victoire et reprise. Les tests navigateur sont programmés à 320/390/430/1280 px dans le shard C avec Chromium isolé, sans accès extérieur ; leur réussite réelle reste indispensable à la publication. Les six grilles sont en solo, sans score global, stockage local ni réseau.

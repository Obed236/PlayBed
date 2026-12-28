# Cases effacées

Adaptation des règles classiques du Hitori ; code, six grilles originales, interface et couverture PlayBed. Aucune grille externe copiée. Le Takuzu impose des valeurs binaires et le Sudoku demande d'inscrire des chiffres ; ici les chiffres ne changent pas, le joueur masque les doublons en maintenant la connexité des cases claires.

Deux niveaux de chaque dimension 4, 5 et 6. Les masques dessinés sur la couverture sont partiels, ne révèlent pas la solution. Sur le plateau, la marque claire facultative ne change pas la règle. La victoire est validée sans conversion automatique ni envoi de score. L'indice corrige une contrainte ou prouve l'état d'une case par une recherche contradictoire ; aucune marque n'est modifiée.

L'oracle indépendant énumère tous les masques de lignes sans noirs voisins, vérifie les chiffres clairs par colonne puis la connexité orthogonale. Résultats : 31, 34, 103, 89, 319, 64 branches, une solution pour chaque grille. Il compare également chaque combinaison binaire 4×4 et 5 000 états à trois marques pour chacun des quatre niveaux suivants à l'inspecteur produit ; le solveur booléen contrôle l'impossibilité de la couleur contraire pour chaque case. Les six victoires, clavier, indices non mutatifs, annulation et reset sont exercés en DOM synthétique. Le test Chromium réel 320/390/430/1280 est préparé pour une CI sandbox ; aucun rendu navigateur local revendiqué.

Pas de stockage, réseau, compte, dépendance tierce ni publication. Le paquet reste candidat jusqu'à intégration, contrôle du catalogue et CI réelle.

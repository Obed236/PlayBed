# Solitaire de billes

Candidat local, non publié. Le paquet conserve les protections Studios : quatre fichiers déclarés, scripts et styles du même dossier, CSP bloquant les connexions réseau, aucun stockage, aucune ressource externe. Le manifeste ne donne aucun droit de publication. Couverture SVG originale séparée.

## Règles et vérifications

- Deux configurations d'entraînement de 21 trous (7 et 13 billes), construites en inversant des sauts depuis le centre. Version classique : croix de 33 trous et 32 billes, trou central libre.
- Chaque saut orthogonal retire exactement une bille. La victoire impose une seule bille au centre ; une bille isolée ailleurs et tout blocage avec plusieurs billes sont des défaites. Annulation disponible après victoire ou défaite.
- Oracle local indépendant par paires de coordonnées : 3 022 états et 8 830 transitions des deux petits plateaux exhaustivement vérifiés ; 246 états bloqués ; deux états gagnants. Les témoins de victoire de 6, 12 et 31 sauts sont rejoués, avec vérification de chaque capture et annulation.
- Le témoin classique provient d'une recherche DFS bitboard hors CI (1 931 777 états visités), dont les 31 transitions sont validées par l'oracle des tests. La CI n'a besoin que du témoin et non de la recherche coûteuse.
- Les trous restent les mêmes boutons lors des mises à jour, avec navigation par flèches et focus tournant. La grille classique a sept colonnes de minimum 44 px, espacées de 1 px pour tenir dans 314 px à 320 px de viewport.
- Test navigateur de première partie préparé pour quatre viewports : 320, 390, 430 et 1280 px, clavier/tactile, victoire sur les trois configurations, perte réelle, annulation et vérification des cibles 44 px. Non exécuté en local : le binaire Chromium sous le lanceur système manque, et le sandbox ne doit pas être désactivé.
- Vérification HTTP locale : index, style et deux scripts servis avec statut 200 et empreintes conformes. Aucun test de production. L'inventaire partagé, le registre Originals, les workflows et le catalogue ne sont pas modifiés dans ce commit candidat.

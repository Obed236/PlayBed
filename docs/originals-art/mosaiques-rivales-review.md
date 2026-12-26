# Revue indépendante Mosaïques rivales

Candidat source 59ea9aa7eeaae967368b73deaabd9a0e8d418ff7. Un seul jeu tactique original, trois configurations de départ, duel local ou robot, marché commun renouvelé à chaque pose. Aucun titre ajouté au catalogue par cette revue.

## Règles et jeu

Le moteur est conservé. Un oracle distinct énumère 256 carrés possibles (vide et trois symboles), puis compare chaque rotation et pose à des coordonnées explicites et recalcule le score sur les 25 carrés complets de la grille. Sur 60 parties déterministes, 233 712 placements vérifiés, 41 237 légaux, 40 fins avant dix poses, 21 victoires du joueur 1, 35 victoires du joueur 2 et 4 égalités. Le score total est exactement le supplément de motifs après chaque pose, aucune case n'est écrasée, et les coups invalides ou terminaux ne mutent pas l'état. Les valeurs mal typées, hors limites et non finies sont refusées.

Le robot inspecte le plateau et les pièces communs. Ses réponses sont déterministes pour un état et une graine donnés. Contre 36 adversaires simulés choisissant uniformément parmi les placements physiques différents, 36 victoires du robot, aucune défaite ni égalité; ce résultat n'est pas une garantie contre des joueurs expérimentés. Le temps de décision observé localement est d'environ 12 ms en médiane et 20 ms au 95e centile. Les parcours réels démontrent que le robot peut être battu, et qu'une égalité est possible.

## Interface

- Les flèches ne franchissent plus accidentellement le bord d'une ligne, les cases restent navigables au clavier.
- Les motifs à compléter sont surlignés avant confirmation. Leur nombre de points et leurs coordonnées sont exposés en texte et en région de statut; la description de chaque pièce indique les symboles et leurs coordonnées dans l'orientation courante.
- Ancrage, aperçu invalide et motifs sont distingués par des contours ou textures; les symboles ont chacun une forme différente.
- Les pièces ont un relief discret, le bureau affiche marché et plateau côte à côte; le mobile conserve les cibles tactiles de 44 px ou plus. Les plus petits écrans peuvent nécessiter un défilement vertical.
- Les animations respectent les préférences de réduction du mouvement et les boutons sont désactivés pendant les réponses du robot ou après la fin; revoir une partie ne modifie pas une partie antérieure.

Contrôles de navigation Chromium avec sandbox activée, ressource HTTP loopback uniquement et blocage de tout trafic extérieur, aux tailles 320×680, 390×844, 430×932 et 1280×900. Victoire, défaite et égalité en duel local; victoire et égalité contre le robot; vérification supplémentaire de défaite solo et annulation de réponse lors d'un changement de mode sur 430. Les scores et prévisualisations sont vérifiés en interface et les raccourcis ne franchissent pas les bords. Captures vérifiées visuellement. Pas de test Safari/iOS ou Android physique, ni test en ligne (aucune fonctionnalité multijoueur réseau annoncée).

## Sécurité et identité

Code/HTML/CSS et scripts de test inspectés avant exécution. Aucun réseau ni bibliothèque externe, aucun stockage demandé; CSP interdit les connexions et objets. La couverture SVG locale conserve les formes et couleurs de l'illustration candidate, avec les attributs décoratifs du catalogue. Comparaison raster exacte à 132 couvertures existantes : aucune identique, écart RGB moyen minimal 37,42 sur 255. Ce test n'est pas une recherche juridique exhaustive de similarité.

Le manifeste a été recalculé par studio.seal et validé par studio.pipeline; le statut reste en quarantaine, sans autorisation de publication.

## Correction d’intégration

À l'intégration, la mise à l'échelle de l'animation de motif et de résultat a été remplacée par un déplacement de deux pixels et un fondu, pour conserver des cibles tactiles de 44 pixels minimum pendant toute l'animation. La revue navigateur mesure les cibles au début, au milieu et à la fin de l'animation CSS réelle. Les règles et la couverture sont inchangées. Le manifeste a été scellé de nouveau.

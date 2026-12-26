# Les Toits du soleil

Candidat PlayBed Originals autonome en quarantaine. Le jeu et la couverture sont des créations originales (règles fictives, aucune ressource externe, aucun score réseau, aucun stockage). Ce n'est pas une simulation physique de panneaux solaires. Un seul titre, deux modes : solo contre robot et duel local sur le même appareil. Aucun changement de catalogue, registre, version, runtime commun ou workflow.

## Mécanique

Une partie dure huit manches de deux actions égales. Chaque joueur dispose de deux capteurs bas et deux hauts, à poser ou à déplacer vers un toit libre. Après les deux actions, quatre rayons traversent les lignes ou les colonnes depuis le bord annoncé. Un capteur bas éclairé gagne un point et transmet la lumière. Le premier capteur haut éclairé gagne deux points et coupe le rayon, y compris derrière lui pour les pièces de son propriétaire. Les scores s'accumulent, le soleil tourne, l'ordre des joueurs alterne à chaque manche et la première main s'inverse en revanche. Égalité en cas de scores identiques. Les deux prochaines directions sont annoncées tant qu'il reste deux manches.

Le bot joue les mêmes actions légales. Il évalue toutes les actions de départ, puis recherche deux demi-tours supplémentaires avec un faisceau déterministe de douze branches par nœud interne et élagage alpha-bêta, en tenant compte du score, de deux directions et des pièces déployées. Il ne voit aucune information cachée, ne dispose d'aucune action spéciale et n'utilise aucun tirage. Ce n'est pas une preuve d'optimalité. Les parties témoin démontrent des victoires, défaites et égalités réellement atteignables en local et contre le bot. Huit oppositions contre un glouton indépendant, à départs alternés, sont gagnées par le bot dans le test local ciblé.

## Contrôles

- Oracle géométrique indépendant : 20 000 motifs de rayons, tous les placements possibles des deux premiers tours, 120 parties explorées. Vérification des quatre directions, ombres propres, symétries, points, actions, réserves, alternance, immutabilité, fin et refus. Témoins des trois résultats en local et des trois résultats en solo.
- DOM modèle du véritable script : pose et déplacement, focus/flèches, Escape, action invalide non comptée, récolte, trois résultats, verrouillage après fin, revanche, annulation d'un ancien callback robot. Ce n'est pas un test de navigateur.
- La grille quatre colonnes a des cibles de min. 44 px dans le CSS, marques A/B, bas/haut, points et hachures d'ombre distinctes sans dépendre de la couleur. Le test Chromium préparé vérifie tactile et clavier, géométrie à 320/390/430/1280 px, score, vraie IA, fin, revanche, requêtes et stockage. Mesures réelles non effectuées dans le cloud local : son binaire Chromium est incomplet, et le sandbox ne doit pas être désactivé. La CI réelle exacte est un préalable à toute intégration.

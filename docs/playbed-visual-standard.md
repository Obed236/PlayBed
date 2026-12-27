# Identité visuelle PlayBed pour les salles et les jeux

Chaque salle et chaque jeu doit se reconnaître comme une partie de PlayBed, sans uniformiser les mécaniques des jeux ni leurs plateaux.

- Palette de l’application : fond et cartes neutres, clair ou sombre selon le thème ; jaune PlayBed pour l’action principale, tons secondaires sobres. Les couleurs du plateau, des pions, des cartes et les états de jeu restent propres au jeu.
- Un titre de jeu lisible, une information d’état ou de tour, une action principale. Le code de salle et les options de partage restent disponibles en attente de joueurs, puis disparaissent lorsque la partie est lancée, si le moteur les réservait déjà à l’attente.
- Les règles, aides et options complémentaires restent disponibles sans occuper la moitié de l’écran ; les avertissements essentiels (âge, choix de passer, confidentialité d’une réponse) ne sont jamais retirés.
- Les salles conservent le menu PlayBed et les commandes utiles. En partie, pas de pied de page documentaire, d’espace artificiellement réservé ni d’ornement qui couvre le plateau.
- Boutons d’action d'au moins 44 px, focus clavier visible, contrastes lisibles et pas de recouvrement par la navigation. Les cases denses, éléments de jeu et canvas gardent leurs propres dimensions ; tester les cas spécifiques avant toute modification.
- Les jeux Studio utilisent le bandeau commun PlayBed et le retour aux jeux. Ne pas dupliquer ces liens dans les paquets ni altérer un paquet scellé pour la décoration seule.
- Vérification mobile 320, 390 et 430 px, desktop et paysage selon le jeu, thèmes pertinents, état d’attente, partie en cours et fin. Vérifier les commandes et les vraies règles ; une maquette ou une mesure statique ne remplace pas un essai navigateur.

# Duel de Nim — candidat PlayBed Originals

Nim classique normal : chaque joueur retire une quantité positive d'un seul tas. Le dernier retrait gagne. Cinq tables, 3 ou 4 tas, 1 à 8 jetons par tas. La règle n'est pas nouvelle historiquement ; le code, la mise en scène, les commandes, les textes et la couverture sont des créations PlayBed. Aucun contenu tiers.

## Équité et apprentissage

Le robot choisit un coup vers une somme XOR nulle quand il existe. Sinon il prend un jeton du plus grand tas (un joueur parfait gagne alors). En solo, le joueur commence lorsque la table est gagnante pour le premier ; le robot commence si la table est équilibrée. Les cinq tables sont donc gagnables par une stratégie parfaite sans triche ni hasard caché. En duo local, le départ alterne à chaque revanche. Le joueur désigne le tas, la quantité puis confirme. Aperçu des jetons retirés, annonce de chaque coup et de la fin ; les choix non disponibles sont marqués ARIA et bloqués par le moteur. Aucun score distant/persistant ni compte au sein du paquet.

## Contrôles

Les oracles Node vérifient toutes les positions atteignables avec une récurrence minimax indépendante (sans XOR), les transitions, les choix du robot, les fins, l'alternance et les refus. Le DOM simulé exécute le vrai `game.js` et vérifie choix, clavier, focus, annulation de callback robot, victoire/défaite et revanche. Le test Chromium sandboxé réel est préparé pour 320/390/430/1280 px ; rendu réel non mesuré dans le Cloud (binaire absent). Le manifeste scelle les quatre fichiers d'exécution. Le catalogue, le registre, le workflow et la couverture inline restent à intégrer par Dot après revue indépendante. Aucun push, fusion ou déploiement dans ce lot.

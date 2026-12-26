# Transmission à la revue indépendante

Trois créations solo pour PlayBed Originals. Le lot ajoute les sources et les manifestes des jeux, sans dépendance externe, appel réseau, stockage persistant ni remontée de score. Aucun changement de route, de base, de contrat SDK ou de fichier de test partagé. Aucun titre ne devient public par simple ajout de ces dossiers.

Chaque jeu se lance localement depuis la racine du dépôt en remplaçant SLUG par son identifiant.

```sh
python -m http.server 8765 --bind 127.0.0.1 --directory studio/games/SLUG
```

Ouvrir http://127.0.0.1:8765/ dans le navigateur. Les parcours suivants permettent de vérifier chaque mécanique après intégration.

## Garde des caps

Dans Le détroit, en commençant avant le robot, jouer Bastion sur Anse, Relais sur Dune, Vigie sur Nord puis Fanal sur Sud. Avec le robot de cette révision, le joueur gagne 7 à 6. Vérifier la répartition des forces latérales, les égalités, l’annulation de la dernière paire de coups et le changement de premier joueur à la revanche. Refaire une partie sur chacune des deux autres cartes. Le robot évalue les réponses possibles par recherche minimax à profondeur limitée.

## Prismes de minuit

Les positions de départ sont fixes. Tourner une fois chaque miroir indiqué, depuis la grille initiale. Vérifier que les trois cristaux sont éclairés simultanément et que le rayon termine sur la sortie. Les coordonnées commencent en A1 en haut à gauche.

1. A4, D4
2. A3, C3, C6
3. B1, C3, C5, D5
4. C1, C2, E2, E3, D6
5. E1, E3, A4, F4, A5, F5
6. B2, C2, A3, C3, D4, D5, B6

Les six configurations gagnantes sont uniques parmi les orientations possibles des miroirs de chaque grille. Vérifier également les trajets incomplets et la navigation au clavier.

## Mots en cascade

Le jeu tire dix duos distincts parmi 23. Le fragment TON doit compléter CHA et NERRE pour former CHATON et TONNERRE. Vérifier qu’une mauvaise proposition est désactivée, qu’une quatrième erreur termine la partie, que l’indice baisse la valeur de base et qu’un sans-faute sans indice donne 160 points. Relancer doit réinitialiser score, série et tentatives.

## Intégration par Dot

Reprendre la dernière base avant intégration. Si le lot de la PR 67 est arrivé entre-temps, conserver tous les dossiers et régénérer le rapport depuis la racine avec `python -m studio.pipeline > studio/inventory.json`. Le rapport ne vaut pas autorisation de publication. Les interactions sur navigateur, la présentation, l’accessibilité, la sécurité, les performances et la publication relèvent de la revue indépendante.

## Provenance

Les sources originales et les empreintes des fichiers se trouvent dans chaque dossier de jeu. Empreintes SHA-256 des manifestes de cette révision :

- `studio/games/garde-des-caps/manifest.json`  
  `13584742d2cc48fca614a48081430c07e6c9ee5d0e920f1c85938ab19b2105bb`
- `studio/games/prismes-de-minuit/manifest.json`  
  `e969e40500dc795b69baaa6e2d175dfd1f32bbdcad2a42349a252ca37a335de6`
- `studio/games/mots-en-cascade/manifest.json`  
  `29261ac51a926c93e3482dfe9dedbe5812b443818c817d49e998218cb0e0a394`

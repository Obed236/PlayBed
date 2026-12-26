# PlayBed Originals • Reflets, Forge et Orbite

Trois jeux solo autonomes à examiner. Aucun changement de route, de compte, de score distant, de base de données ou de registre de publication. Les interfaces sont locales, sans stockage persistant. Chaque dossier contient le code source complet, les règles, les commandes et les empreintes des fichiers. Les illustrations du catalogue restent à préparer lors de la revue.

## Relecture locale

Depuis la racine du dépôt, remplacer SLUG par l’identifiant du jeu dans cette commande.

```sh
python -m http.server 8765 --bind 127.0.0.1 --directory studio/games/SLUG
```

Ouvrir http://127.0.0.1:8765/ et vérifier les commandes au clavier et au toucher. Les parcours ci-dessous sont des cas de référence destinés à la revue indépendante. Les trois jeux sont soumis en tant que candidats.

## Reflets polaires

Les murs bloquent chaque personnage séparément. La contrainte horizontale inversée rend possible un changement de distance entre les explorateurs. Une collision ou un échange de positions doit laisser le compteur intact.

Parcours des six banquises dans l’ordre, avec G pour gauche, D pour droite, H pour haut et B pour bas.

1. BBDH
2. DHHGBH
3. HDBBHGGG
4. BBGHGGGHDB
5. GGGHHGBBDDDB
6. GGBGGHDHHHBDDH

Vérifier que l’annulation après victoire retire la victoire, que la relance restaure le budget et que le passage au niveau suivant réinitialise les deux pions.

## Forge des marées

La quantité d’un lingot dépend de sa position dans la file et de la forge retenue. La valeur inscrite sur chaque bouton comprend déjà le bonus. Les commandes ont été construites pour admettre une seule affectation exacte chacune.

1. ABBBAA
2. ABBAABAB
3. ABAAABBBAB
4. ABABBAABABBA
5. ABBBBAAAABAABB

Essayer un débordement, annuler puis reprendre. Vérifier la fermeture des forges terminées et la restitution du bonus à chaque annulation.

## Orbite fugace

Le premier anneau commence à 90 degrés. En mode pas à pas, décoller puis avancer 56 fois pour atteindre 358,8 degrés. Traverser doit valider un anneau. Pour les suivants, avancer jusqu’à la mention « Passage ouvert » puis traverser. Répéter sur les trois secteurs. Les trois secteurs constituent une seule partie.

Sur une nouvelle partie en mode pas à pas, trois tentatives immédiates sans avancer doivent épuiser les boucliers. Vérifier le retour au début du secteur, la pause automatique lors du changement d’onglet et le mode pas à pas par défaut avec mouvement réduit.

## Sources et intégrité

Code et graphismes originaux pour PlayBed, sans ressources externes. Le SHA du commit de la PR identifie la révision soumise. Les empreintes SHA-256 des manifestes ci-dessous lient les métadonnées aux fichiers du lot. Toute retouche exige de recalculer les empreintes concernées et l’inventaire.

- `studio/games/forge-des-marees/manifest.json`  
  `a2d0c3ebbe37fc77bd8c6c5e97c3911290c7fad8ab8445884eb926c71c182f82`

- `studio/games/orbite-fugace/manifest.json`  
  `60dc593e3d88885fb69992539b972b0205ad5d9e6b69b7916d1279361ac85dc2`

- `studio/games/reflets-polaires/manifest.json`  
  `c13844183ed161e3c1c4f5d85630bffd9713b92b0c0af86abc54c89ff7c2d9a6`

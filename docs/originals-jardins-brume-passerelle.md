# PlayBed Originals • Jardins, Brume et Passerelle

Premier lot Muse : trois jeux solo originaux de logique, de réflexion et de
mots, préparés pour PlayBed 5.5.13 (112 jeux au total), intégrés au catalogue comme les Originals précédents (registre scellé
par empreintes, fiche catalogue, couverture vectorielle, sitemap automatique).
Aucun score distant, aucun stockage persistant, aucune ressource externe.
Les résultats restent sur l'écran de jeu.

## Pourquoi ce ne sont pas des doublons

- **Jardins en terrasses** (logique) : pose de tuiles dans un ordre imposé,
  bords assortis entre voisins **et** bordure extérieure imposée. Ni Tuyaux
  (rotation d'un réseau déjà posé), ni Tangram, ni Ponts, ni les Originals
  existants (livraison, miroir, remplissage exact, anneaux, territoire,
  rayon lumineux, fragment de mot) ne partagent cette mécanique.
- **Brume et boussole** (réflexion) : dilemmes à effets affichés, trois
  jauges à tenir dans leurs limites pendant dix nuits. Ce n'est ni une
  gestion de capacité de chargement (Courrier des îles), ni un remplissage
  exact (Forge des marées).
- **Passerelle des lettres** (lettres) : chaîne de mots où chaque pas change
  exactement une lettre, dans une réserve fermée. Ni mot à deviner, ni grille
  de lettres voisines, ni anagrammes, ni définitions.

## Relecture locale

Depuis la racine du dépôt, remplacer SLUG par l'identifiant du jeu.

```sh
python -m http.server 8765 --bind 127.0.0.1 --directory studio/games/SLUG
node tests/jardins_en_terrasses_logic.cjs
node tests/brume_et_boussole_logic.cjs
node tests/passerelle_des_lettres_logic.cjs
python tests/jardins_en_terrasses_browser.py
python tests/brume_et_boussole_browser.py
python tests/passerelle_des_lettres_browser.py
PYTHONPATH=. python tests/muse_originals_integration_browser.py
```

Vérifier les commandes au clavier et au toucher, à 320 px comme sur écran
large, sans débordement horizontal.

## Jardins en terrasses

Quatre terrasses (3×3, 3×4, 4×4, 4×4). Les cases sont numérotées de gauche
à droite, de haut en bas, à partir de 0 ; `rN` indique le nombre de quarts
de tour depuis la présentation initiale. Parcours de référence vérifiés par
le solveur du test de logique :

1. `4r1 5r2 8r1 1r0 3r2 0r2 2r3 7r2 6r0`
2. `7r3 8r2 5r3 10r0 2r0 6r0 1r1 0r0 3r2 9r2 4r2 11r0`
3. `10r0 6r2 14r2 2r3 13r1 7r3 12r3 8r2 11r0 4r1 9r1 15r0 1r0 0r2 5r3 3r0`
4. `10r3 14r0 15r1 13r1 11r3 12r3 9r3 7r2 6r2 8r3 5r1 3r3 4r1 1r2 0r3 2r1`

La revue indépendante contrôle 6 200 états et 390 400 placements avec un oracle indépendant.
Vérifier qu'une pose contre la bordure ou contre un voisin est refusée sans
consommer la parcelle, et que l'annulation après une impasse rouvre la partie.

## Brume et boussole

Trois traversées de dix nuits. L'oracle du test énumère les 1 024 suites de
décisions de chaque traversée : 285, 223 et 226 routes arrivent au port.
La revue indépendante valide 3 072 parcours, 2 303 préfixes et 31 impasses récupérables.
Vérifier qu'une jauge à 0 comme à 10 termine la traversée, et que
l'annulation après un naufrage restaure la nuit précédente.

## Passerelle des lettres

Six passerelles. Plus courts chemins vérifiés par l'oracle du test :
MONT → PART (3 pas), ROSE → LOGE (3), VENT → MURS (4), LITRE → VIVRE (2),
PORTE → LISTE (3), TERRE → PORTE (4). L'indice répété suit un plus court
chemin dans le budget de pas restant. La revue indépendante valide 56 états et 12 chemins gagnants. Vérifier les refus (deux lettres changées, mot déjà utilisé) et la
défaite par épuisement des pas.

## Sources et intégrité

Code, textes et graphismes originaux pour PlayBed, sans ressources externes.
Empreintes SHA-256 des manifestes de ce lot :

- `studio/games/jardins-en-terrasses/manifest.json`
  `86a814dab0cb65f6df7ed9f6892cb55d00f6828bb058ff74d6670ac17d617ff9`
- `studio/games/brume-et-boussole/manifest.json`
  `02cb8f8c16cedc23143269b09fd8472368f41c8c1a57aee3dbacc0af2ec4eae9`
- `studio/games/passerelle-des-lettres/manifest.json`
  `b45c13c1c9c9db2f7afd7296fb0138aadaebce7b0fc397792357798ce0305c63`

Toute retouche exige de recalculer les empreintes du manifeste, l'épingle du
registre `studio/originals.py` et `studio/inventory.json`.

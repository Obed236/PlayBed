# PlayBed Originals • Jardins, Brume et Passerelle

Premier lot Muse : trois jeux solo originaux de logique, de réflexion et de
mots, intégrés au catalogue comme les Originals précédents (registre scellé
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

Vérifier qu'une pose contre la bordure ou contre un voisin est refusée sans
consommer la parcelle, et que l'annulation après une impasse rouvre la partie.

## Brume et boussole

Trois traversées de dix nuits. L'oracle du test énumère les 1 024 suites de
décisions de chaque traversée : 285, 223 et 226 routes arrivent au port.
Vérifier qu'une jauge à 0 comme à 10 termine la traversée, et que
l'annulation après un naufrage restaure la nuit précédente.

## Passerelle des lettres

Six passerelles. Plus courts chemins vérifiés par l'oracle du test :
MONT → PART (3 pas), ROSE → LOGE (3), VENT → MURS (4), LITRE → VIVRE (2),
PORTE → LISTE (3), TERRE → PORTE (4). L'indice répété suit un plus court
chemin. Vérifier les refus (deux lettres changées, mot déjà utilisé) et la
défaite par épuisement des pas.

## Sources et intégrité

Code, textes et graphismes originaux pour PlayBed, sans ressources externes.
Empreintes SHA-256 des manifestes de ce lot :

- `studio/games/jardins-en-terrasses/manifest.json`
  `fb7620dad334a2baa3897c20c5a5acc0d458bd70ba81bdbb00b60c796c38e6a0`
- `studio/games/brume-et-boussole/manifest.json`
  `b5d3be1f220f49788d58e771974572bef9354c93d7ad8a4c194d94fc4aa49fc6`
- `studio/games/passerelle-des-lettres/manifest.json`
  `bf1d4f9cd76f463857d3141b17fd40ba971690758ea09a6c817502051aab3ff7`

Toute retouche exige de recalculer les empreintes du manifeste, l'épingle du
registre `studio/originals.py` et `studio/inventory.json`.

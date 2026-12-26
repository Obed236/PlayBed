# PlayBed Originals, lot Muse 02

Trois jeux originaux de logique, de réflexion et de lettres, annoncés sur
l’issue de coordination #69 puis soumis dans la PR #73 (révision
8d630940db4ca3ccabf6875ade69bcfb5835cac7). Les trois paquets relus portent
PlayBed à 116 titres (100 de base et 16 Originals, avec les lots précédents
et Balancier d’acier). Ce document décrit l’intégration vérifiée localement,
pas un déploiement public.

## Les jeux

- **Engrenages du moulin** : le moteur (12 dents, +24 tours/min) entraîne une
  file de roues intermédiaires puis la meule (16 dents). Chaque engrènement
  inverse le sens. Le stock exact et les limites de chaque axe imposent une
  disposition. Six niveaux, dont cinq à solution unique ; le troisième en
  admet trois. Annulation avant le résultat final ; après trois lancements
  fautifs, le niveau est perdu et doit être recommencé. Aucun compteur
  négatif ni réouverture d’une tentative épuisée.
- **Le coffre des archivistes** : cinq déclarations, exactement un menteur.
  Le coupable peut aussi mentir. Six affaires, chacune avec une seule
  solution parmi 25 couples. Trois accusations incorrectes distinctes
  terminent l’affaire. Une accusation déjà écartée ne coûte pas un nouvel
  essai ; annuler modifie le choix sans restituer les essais consommés.
  Il faut recommencer après un résultat final.
- **Fabrique des mots** : assembler début, partie centrale et fin pour
  former le mot de la définition (huit mots). Une seule combinaison parmi
  64 répond à chaque définition. Les choix sont mélangés, les accents et
  graphies respectés, et l’indice pose une pièce juste sans pénalité.
  Trois mots faux distincts terminent la tentative ; l’annulation ne
  rend pas les essais consommés.

Ces jeux autonomes solo ne sont pas des variantes comptées séparément.
Règles et interface en français, clavier et tactile, mouvement réduit,
aucun score distant, stockage persistant ni ressource tierce. Code,
textes et couvertures originaux pour PlayBed.

## Intégration et provenance

Les fichiers de jeu et leurs tests viennent exclusivement des révisions
de revue suivantes :

- Engrenages : 884b011f7bd04e360e30469b0cab335366ea5db5
- Coffre : b78dfab83b9eb8f7f12eff98e3754a20e78ad6c0
- Fabrique : 67740056804565f3c127a91a0f331086f530b80e

Les manifestes sont scellés et épinglés dans le registre
`studio/originals.py` ; l’inventaire contient 16 candidats et ne
déclenche aucune publication automatique. Les métadonnées et illustrations
sont ajoutées sans supprimer ni réordonner les titres antérieurs entre eux.
Les catégories déjà utilisées et le SDK de quarantaine sont conservés.
Les fiches publiques restent indexables ; l’accès au jeu et aux ressources
exige un véritable compte. Aucun score n’est envoyé au classement.

## Tests

- `node tests/engrenages_du_moulin_logic.cjs` : 2 168 états partiels et
  complets, 41 144 placements contrôlés contre l’oracle indépendant.
- `node tests/coffre_des_archivistes_logic.cjs` : 150 couples,
  750 déclarations comparées, six solutions uniques.
- `node tests/fabrique_des_mots_logic.cjs` : 512 combinaisons,
  4 000 mélanges, accents, indice et états terminaux.
- `python tests/engrenages_du_moulin_browser.py`
- `python tests/coffre_des_archivistes_browser.py`
- `python tests/fabrique_des_mots_browser.py`
- `PYTHONPATH=. python tests/muse_lot02_integration_browser.py`

Les trois suites autonomes couvrent 320, 390, 430 et 1280 pixels.
Le test d’intégration parcourt le catalogue, le sitemap canonique, les
routes publiques et les routes de jeu réellement authentifiées.

# PlayBed Originals : Vents de cuivre et La Veine bleue

Deux nouveaux titres originaux, préparés pour PlayBed 5.5.17 : 120 jeux
distincts au catalogue (100 de base et 20 Originals). Les missions et descentes
ne sont pas comptées séparément.

## Provenance et intégration

Les dossiers de jeu et leurs tests viennent exclusivement des révisions QA :

- Vents de cuivre : 2ae1d5549ba7c1ecef1291fd5d1775d7299651ad ;
  manifeste SHA-256 16791342af9c97ca53956f97815e41fcada757f99ebe824bdafcb6d2c08ba2a0.
- La Veine bleue : b99a25a33c86d609605c82ea6eb26e10f5bca744 ;
  manifeste SHA-256 377e094687f459a40b806d48d5f04376e3158396d710968ba793e52a3074f593.

Vents de cuivre : quatre trajets postaux dans un ballon, en utilisant les
courants d'air de différents niveaux, avec gaz limité, deux lettres à
récupérer et une piste exacte. Le mouvement peut être annulé, et la pause
et le mouvement réduit sont disponibles.

La Veine bleue : gestion de ressources et probabilités avec extraction
sans remise de minerais et roches. Trois descentes au plus, un étai,
30 points virtuels à rapporter. Il s’agit d’un jeu gratuit : aucun pari,
achat, argent, récompense réelle, jeton monétaire ou conversion de points.
Les résultats restent sur l’écran du jeu et n’alimentent aucun classement.

Les deux mécanismes, textes et couvertures vectorielles sont originaux,
sans ressource ni bibliothèque tierce. Les 118 titres précédents et le SDK
de quarantaine restent inchangés. Le registre épingle explicitement les
manifestes ; l’inventaire contient 20 candidats et n’accorde aucune
publication automatique. Les fiches publiques et le sitemap restent
accessibles ; le jeu et les ressources nécessitent un compte PlayBed.
Ce document décrit une préparation locale, pas une mise en ligne.

## Vérification

- `node tests/vents_filons.cjs` : tests d'origine combinés conservés.
- `node tests/vents_de_cuivre_independent.cjs` : 385 transitions,
  235 arrivées contrôlées et quatre parcours gagnables.
- `node tests/la_veine_bleue_logic.cjs` : contrôle indépendant du tirage
  uniforme, des ressources, du risque, des points virtuels et des états
  terminaux.
- `python tests/vents_de_cuivre_browser.py`
- `python tests/la_veine_bleue_browser.py`
- `PYTHONPATH=. python tests/vents_veine_integration_browser.py`

Les suites autonomes couvrent clavier, tactile, mouvement réduit, victoire,
défaite et redémarrage à 320, 390, 430 et 1280 pixels. Le test d’intégration
vérifie toutes les pages du catalogue, le sitemap canonique, les routes
publiques, puis la victoire de chaque jeu avec un véritable compte de test
et des tirages déterministes uniquement dans l’environnement de test.

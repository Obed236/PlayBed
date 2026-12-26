# PlayBed Originals : Brigade des braises et Élan de corde

Deux nouveaux titres originaux, préparés pour PlayBed 5.5.16.
Le catalogue contient 118 titres distincts (100 de base, 18 Originals).
Les trois missions de chaque jeu ne sont pas comptées séparément.

## Provenance et intégration

Les dossiers de jeu et leurs tests viennent exclusivement des révisions QA :

- Brigade des braises : 8f3022702cbbb6ba0d8c448e336f30735accc574,
  manifeste SHA-256 08ed662103e7317e318d49bca22344b543fa73c7315c3226c2eada98d06e5043.
- Élan de corde : 6c8a5e55952bb5e81503b415d8e82eef37acb42a,
  manifeste SHA-256 56009792041f54d672e336a06a2b4572d750827d05645cd31b05d18ce67406ff.

Les deux mécanismes sont distincts : contrôle spatial d'un front de feu
synchrone avec vent, eau et obstacles ; pendule et vol par impulsions et
ancrages successifs. Les revues indépendantes et les illustrations originales
sont conservées dans `docs/originals-covers` et `docs/originals-art`.
Aucune ressource externe, score distant ni compte supplémentaire dans les jeux.

Le registre épingle explicitement les manifestes, sans publication automatique
par l'inventaire. Les jeux et ressources restent protégés par le compte PlayBed,
leurs fiches publiques et le sitemap restent accessibles. Les 116 titres
précédents et le SDK de quarantaine sont conservés sans changement.
Ce document décrit une préparation locale, pas une mise en ligne.

## Vérification

- `node tests/brigade_des_braises_logic.cjs` : 2 852 états et 3 234 transitions
  vérifiés contre l'oracle indépendant ; les trois missions sont solubles.
- `node tests/elan_de_corde_logic.cjs` : 133 856 états et 179 754 transitions,
  contrôle géométrique indépendant et routes gagnantes dans les trois missions.
- `python tests/brigade_des_braises_browser.py`
- `python tests/elan_de_corde_browser.py`
- `PYTHONPATH=. python tests/brigade_elan_integration_browser.py`

Les deux suites autonomes testent clavier et tactile, mouvement réduit,
victoire, défaite et redémarrage à 320, 390, 430 et 1280 pixels.
Le test d'intégration parcourt toutes les pages du catalogue, vérifie le sitemap,
l'accès protégé aux jeux, puis termine une mission de chaque titre à travers un
compte de test créé sur la vraie application locale.

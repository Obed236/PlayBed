# PlayBed Studio : préflight, SDK et publication

La chaîne commence par un espace de quarantaine versionné dans le dépôt. Les dossiers de `studio/games/` ne sont pas publiés dans `static/`. La validation structurelle lit les fichiers pour contrôler leur manifeste et leurs empreintes ; elle ne charge ni n'exécute le code d'un jeu. Seuls les paquets explicitement approuvés et épinglés dans le registre Originals sont servis par les routes vérifiées du site. Une présence dans la quarantaine ou un préflight vert ne vaut pas publication.

Le [SDK local](../sdk/README.md) distingue le moteur JavaScript v0.1.0, les outils de préparation et de vérification v0.2, et les [traces synthétiques v0.3](../sdk/REPLAY.md). Le moteur `sdk/engine.js` est une bibliothèque locale : la liste blanche des ressources Originals ne sert pas `engine.js`. Les traces ne pilotent aucun jeu en production.

## Enregistrer un jeu candidat

Un dossier plat porte le slug du jeu. Il contient `index.html`, les fichiers locaux nécessaires et `manifest.json`, selon le modèle de Courrier des îles. Le manifeste v1 décrit le titre, la catégorie, un identifiant de mécanique unique, l'objectif, les règles, les contrôles, l'origine des droits et les empreintes SHA-256 de tous les autres fichiers. Les fichiers non déclarés, les liens symboliques, les chemins imbriqués et les formats non autorisés sont refusés.

Pour recalculer la liste des fichiers d'un candidat dont on est l'auteur (depuis la racine du dépôt) :

```sh
python -m studio.seal studio/games/courrier-des-iles
python -m studio.pipeline > /tmp/playbed-inventory-review.json
python -m unittest discover -s tests -p test_studio_pipeline.py -v
node tests/courrier_des_iles_logic.cjs
```

Le préflight compare aussi les identifiants et titres à ceux du catalogue de référence et des six mini-défis historiques, et détecte les doublons de fichiers ou de mécanique déclarée entre candidats. Il ne peut pas prouver automatiquement que deux mécaniques diffèrent, que les licences déclarées sont valides, que les fichiers ne contiennent pas de code malveillant, ou que le jeu est de qualité. Il ne donne donc jamais un droit de publication. Les jeux tiers doivent passer par le contrôle humain de la licence, des ressources et de la sécurité. Ne pas exécuter des soumissions tierces sur un poste ou un runner de production.

Cette commande de rapport ne change pas `studio/inventory.json` : la mise à jour de l'inventaire versionné relève de l'intégration revue, pas de la soumission d'un jeu.

Pour un **nouveau** jeu dans `builds/`, compléter explicitement l'auteur réel et la note de droits du manifeste (aucune déclaration automatique), puis utiliser :

```sh
python -m studio.seal builds/mon-jeu
python -m studio.pipeline --games builds --compare-existing --require-candidate
```

La comparaison valide et contrôle en lecture seule l'ensemble de `studio/games/` de la copie locale, en plus de `builds/` et du catalogue historique. Les quatre clés de collision sont le slug, le titre normalisé, le design_id et l'empreinte du paquet. Une référence invalide, absente ou vide, un doublon ou une sélection vide entraînent un refus avec les options correspondantes. Le rapport contient uniquement les candidats de `builds/` et `compared_existing_count` pour la taille de la référence. Ne pas utiliser cette commande pour écraser l'inventaire versionné ; pour une révision d'un jeu existant, vérifier la copie complète du dépôt avec le préflight normal. L'ancien appel sans options garde son comportement et son JSON exacts.

La CI actuelle est décrite par [le workflow Studio](../.github/workflows/studio.yml) :
- `studio-static` recalcule et compare l'inventaire, lance le test du pipeline, la liste explicite des tests Node des jeux de première partie relus, les tests du moteur SDK et du générateur de squelette, puis le contrôle de couverture du workflow.
- `studio-browser` répartit les scripts de navigateur explicitement inscrits sur trois groupes A, B, C ; les suites des jeux revus et le test du squelette SDK utilisent le lanceur Chromium sandboxé. Aucun programme n'est découvert dans un dossier candidat et exécuté automatiquement.
- `studio-preflight`, contrôle agrégateur requis, ne réussit que si le job statique et tous les groupes navigateur réussissent ; échec, annulation et omission ne sont pas une validation. La suite Python de [PlayBed checks](../.github/workflows/ci.yml) exécute aussi les tests SDK découverts dans `tests/`, dont les traces synthétiques.

Ne pas confondre ces contrôles avec une autorisation de publier. Les tests de navigateur ne prouvent pas le comportement sur un téléphone physique.

## Pilote PlayBed Originals

Courrier des îles est un jeu de stratégie original sur les trajets, les échéances et une capacité de chargement limitée. Il contient trois missions, comptées comme un seul jeu. Aucun score n'est transmis et aucun service externe n'est utilisé.

Pour lancer le pilote de confiance uniquement :

```sh
python -m http.server 8765 --bind 127.0.0.1 --directory studio/games/courrier-des-iles
```

Ouvrir http://127.0.0.1:8765/. Ne pas utiliser cette commande pour une soumission non auditée.

Tests interactifs (seulement un jeu de confiance relu, Chromium sandboxé) :

```sh
python -m pip install playwright
python -m playwright install chromium
python tests/courrier_des_iles_browser.py
```

## Inventaire

`inventory.json` est le rapport reproductible du préflight. `baseline_documented` représente uniquement le nombre de titres documentés dans le catalogue historique, et non une inspection récente du service en ligne. `candidate_count` ne représente jamais le nombre de jeux publiés. Le rapport est contrôlé à chaque CI. L'intégration et la publication d'un titre exigent encore une revue manuelle, le registre explicite, les empreintes exactes, la couverture et les tests appropriés, puis les vérifications du déploiement. Aucun outillage SDK n'effectue ces étapes automatiquement.

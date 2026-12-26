# PlayBed Studio / SDK v0.1

La chaîne commence par un espace de quarantaine versionné dans le dépôt. Les dossiers de `studio/games/` ne sont pas publiés dans `static/`. La validation structurelle ne charge et n'exécute jamais le code d'un jeu.

## Enregistrer un jeu candidat

Un dossier plat porte le slug du jeu. Il contient `index.html`, les fichiers locaux nécessaires et `manifest.json`, selon le modèle de Courrier des îles. Le manifeste v1 décrit le titre, la catégorie, un identifiant de mécanique unique, l'objectif, les règles, les contrôles, l'origine des droits et les empreintes SHA-256 de tous les autres fichiers. Les fichiers non déclarés, les liens symboliques, les chemins imbriqués et les formats non autorisés sont refusés.

Pour recalculer la liste des fichiers d'un candidat dont on est l'auteur (depuis la racine du dépôt) :

```sh
python -m studio.seal studio/games/courrier-des-iles
python -m studio.pipeline > studio/inventory.json
python -m unittest discover -s tests -p test_studio_pipeline.py -v
node tests/courrier_des_iles_logic.cjs
```

Le préflight compare aussi les identifiants et titres à ceux du catalogue de référence et des six mini-défis historiques, et détecte les doublons de fichiers ou de mécanique déclarée entre candidats. Il ne peut pas prouver automatiquement que deux mécaniques diffèrent, que les licences déclarées sont valides, que les fichiers ne contiennent pas de code malveillant, ou que le jeu est de qualité. Il ne donne donc jamais un droit de publication. Les jeux tiers doivent passer par le contrôle humain de la licence, des ressources et de la sécurité. Ne pas exécuter des soumissions tierces sur un poste ou un runner de production.

La CI exécute uniquement les règles et le navigateur du pilote de première partie, pas un programme découvert dans un dossier de soumission.

## Pilote PlayBed Originals

Courrier des îles est un jeu de stratégie original sur les trajets, les échéances et une capacité de chargement limitée. Il contient trois missions, comptées comme un seul jeu. Aucun score n'est transmis et aucun service externe n'est utilisé.

Pour lancer le pilote de confiance uniquement :

```sh
python -m http.server 8765 --bind 127.0.0.1 --directory studio/games/courrier-des-iles
```

Ouvrir http://127.0.0.1:8765/. Ne pas utiliser cette commande pour une soumission non auditée.

Tests interactifs :

```sh
python -m pip install playwright
python -m playwright install chromium
python tests/courrier_des_iles_browser.py
```

## Inventaire

`inventory.json` est le rapport reproductible du préflight. `baseline_documented` représente uniquement le nombre de titres documentés dans le catalogue historique, et non une inspection récente du service en ligne. `candidate_count` ne représente jamais le nombre de jeux publiés. Le rapport est contrôlé à chaque CI, et la prochaine étape est l'intégration explicite au registre et aux tests de publication.

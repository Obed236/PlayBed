# PlayBed SDK v0.1

Socle réutilisable pour créer plus vite des jeux originaux PlayBed réellement distincts. Sans réseau, sans suivi, sans dépendance externe.

## Contenu

- `engine.js` : moteur JavaScript autonome, exposé sous l'espace de noms `PB`.
  - `PB.createRng(seed)` : générateur pseudo-aléatoire déterministe (mulberry32), plus `PB.rngInt` et `PB.rngPick`.
  - `PB.createLoop({update, render}, {step, maxSteps})` : boucle à pas fixe avec rattrapage plafonné ; `tick(dt)` utilisable hors navigateur pour les tests.
  - `PB.createInput(bindings, {pointer})` : clavier (`e.code`) et pointeur/tactile unifiés, avec `isDown`, `wasPressed`, `endFrame` et `releaseAll`.
  - `PB.createStorage()` : wrapper localStorage sans exception, avec repli mémoire (`persistent` indique si le stockage réel est disponible).
  - `PB.createA11y()` : annonces `aria-live` polies et détection `prefers-reduced-motion`.
- `scaffold.py` : générateur de squelette de jeu candidat.
- `tests/sdk_engine_logic.cjs` : règles du moteur sous Node.
- `tests/test_sdk_scaffold.py` : générateur (unittest).

## Démarrer un jeu

1. Générer le squelette (le dossier cible doit porter le slug ; ne jamais cibler `static/`, `templates/`, `migrations/`, `studio/`, `sdk/`, `tests/` ou `data/`) :

```sh
python -m sdk.scaffold mon-jeu "Mon Jeu" logique mecanique-unique --target builds/mon-jeu --author "Prénom Nom"
```

2. Adapter `game.js` et `index.html` ; garder une mécanique réellement distincte des jeux existants (une variante ou une série de niveaux n'est pas un jeu distinct).
3. Compléter objectif, règles, contrôles et `author` du manifeste.
4. Remplir l'inventaire et les empreintes, puis prévalider :

```sh
python -m studio.seal builds/mon-jeu
python -m studio.pipeline > studio/inventory.json
python -m unittest discover -s tests -p "test_sdk_*" -v
node tests/sdk_engine_logic.cjs
```

5. Proposer le dossier en quarantaine `studio/games/` via une branche et une PR ; la prévalidation ne donne jamais un droit de publication.

## Limites v0.1

- Le moteur ne gère ni audio, ni réseau, ni rendu avancé : les jeux gardent le contrôle total du rendu.
- La copie d'`engine.js` embarquée dans un jeu doit rester identique au fichier du SDK : pas de modification locale par jeu.
- Le générateur écrit un `files: {}` vide : les empreintes viennent de `studio.seal`.
- Aucun code exécuté par ces outils ; aucune publication automatique ; aucune dépense.

# PlayBed SDK v0.1

Socle réutilisable pour créer des jeux originaux distincts. Pas de service réseau, de suivi ni de dépendance externe. Le squelette est une démonstration technique, jamais un jeu publié.

## Moteur

- `PB.createRng(seed)` : Mulberry32 déterministe, y compris pour la graine zéro ; les graines numériques sont converties en entier non signé 32 bits. `PB.rngInt(rng,max)` accepte une borne entière positive sûre et `PB.rngPick(rng,items)` retourne `undefined` pour une liste vide. Ce générateur sert aux règles locales, jamais aux secrets, sessions ou tirages adversariaux compétitifs.
- `PB.createLoop({update,render},{step,maxSteps})` : pas fixe fini de 1 ms à 1 s, cinq rattrapages par défaut (120 au maximum). Le surplus de temps est abandonné après rattrapage, sans accumulation infinie. `tick(dt)` permet de tester hors navigateur ; `start()` retourne `false` sans RAF disponible. `stop()` annule la chaîne, `reset()` vide l'accumulateur. Une boucle n'empile pas de RAF après arrêt/reprise dans un callback.
- `PB.createInput(bindings,{pointer})` : clavier et pointeur, `isDown`, `wasPressed`, `endFrame`, `releaseAll`. Plusieurs touches ou pointeurs d'une même action restent indépendants. Attacher de préférence un élément de jeu focusable, puis détacher en quittant. Les champs, boutons, liens, raccourcis Ctrl/Alt/Meta ne sont pas interceptés. Pour un contrôle tactile persistant, réserver `touch-action: none` à la zone interactive, pas à tout l'écran ; utiliser des boutons natifs quand une pression suffit. Le squelette illustre la piste tactile, les boutons et le clavier.
- `PB.createStorage('mon-jeu', storage?)` : clés préfixées `pb-sdk:mon-jeu:`. Sans slug valide, mémoire seulement ; aucun accès aux clés de compte ni à un autre jeu via ce wrapper. `persistent` indique la disponibilité actuelle, devient faux lors d'un échec du stockage ; `set()` indique un succès d'écriture dans le backend disponible (mémoire si nécessaire). Pas de sonde de stockage qui écrase une clé. Clés de 1 à 80 caractères ASCII alphanumériques, point, tiret ou underscore ; valeurs JSON jusqu'à 65 536 caractères. Aucune donnée personnelle ou clé de session à stocker ici. Ce wrapper n'isole pas des scripts non fiables sur une même origine.
- `PB.createA11y({region?})` : région `role=status`, `aria-live=polite`, `aria-atomic=true` ; annonces courtes, pas une annonce à chaque image. La classe `pb-visually-hidden` du squelette assure le masquage visuel. `destroy()` annule l'annonce et supprime la région créée par le moteur, sans supprimer une région fournie par le jeu. `prefersReducedMotion()` lit la préférence actuelle ; les jeux doivent utiliser cette information pour prévoir une alternative non animée ou pas à pas.

## Démarrer un jeu local

1. Sur un système POSIX compatible avec les descripteurs de répertoire et `O_NOFOLLOW` (Linux/macOS), créer un dossier de travail `builds` puis générer un squelette :

```sh
mkdir -p builds
python -m sdk.scaffold mon-jeu "Mon Jeu" logique mecanique-unique --target builds/mon-jeu --author "Prénom Nom"
```

La cible doit être neuve et porter le slug. Traversées `..`, liens symboliques (y compris les parents) et répertoires réservés sont refusés. Dans le dépôt, seul `builds/` est autorisé. Les fichiers sont créés de façon exclusive, jamais écrasés. L'option `--engine`, si utilisée, accepte uniquement une copie byte pour byte du moteur fourni. Le titre est échappé comme texte HTML ; le document inclut une CSP à ressources locales et `connect-src 'none'`.

2. Remplacer la démonstration par une mécanique réellement distincte, ses illustrations et ses règles. Une variante ou une série de niveaux n'est pas un jeu distinct. Aucun compte de jeu, aucun score serveur et aucune autorisation de publication ne sont créés par le SDK.
3. Compléter `objective`, `rules`, `controls` et les informations de droits/attribution. Ces champs commencent vides : même scellée, la démonstration brute est refusée par le pipeline.
4. Sceller et prévalider la proposition dans un dossier de quarantaine dédié (ne pas éditer l'inventaire public) :

```sh
python -m studio.seal builds/mon-jeu
python -m studio.pipeline --games builds
python -m unittest discover -s tests -p "test_sdk_*" -v
node tests/sdk_engine_logic.cjs
PYTHONPATH=. python tests/sdk_browser.py
```

Le test navigateur utilise uniquement un dossier temporaire et un serveur HTTP de boucle locale. Il n'ajoute aucun jeu au catalogue.

5. Proposer le dossier révisé en quarantaine `studio/games/` via une branche et une PR. La prévalidation renvoie toujours `publication_allowed: false`. Une revue des règles, de l'accessibilité, des droits, des ressources et de la sécurité est requise avant publication.

## Limites et frontières de sécurité

- Le moteur ne gère ni audio, ni réseau, ni rendu avancé. Le jeu reste responsable du rendu, des interactions et de l'alternative à la rapidité.
- Le pipeline vérifie le manifeste et les empreintes, pas l'innocuité d'un JavaScript arbitraire. Ne pas exécuter ni héberger un paquet inconnu sur l'origine de PlayBed. La CSP du squelette concerne les ressources de cet exemple, ce n'est pas un bac à sable de code tiers ni une garantie contre toute navigation.
- Le fichier `engine.js` est admis dans un paquet de prévalidation. La liste blanche des ressources Originals publiées ne le sert pas encore. Une revue distincte devra autoriser précisément la ressource et ses empreintes, uniquement pour un jeu approuvé ; ce SDK ne modifie aucun registre ni route publique.
- La démonstration ne stocke aucune donnée et n'est pas un titre de catalogue. Aucune publication, intégration automatique ou dépense.
- Le support navigateur a été vérifié en Chromium émulé ; iPhone/Safari et Android physiques restent à contrôler. Le générateur refuse les plateformes qui ne fournissent pas les primitives de création de fichier sûres requises.

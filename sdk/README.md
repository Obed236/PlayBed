# PlayBed SDK v0.2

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

## Vérifier un candidat sans lancer son code (outillage v0.2)

Après avoir scellé les fichiers de ton propre jeu :

```sh
python -m sdk.verify_candidate builds/mon-jeu
```

Cette commande est facultative et réservée au développement local. Elle ne modifie aucun fichier du candidat, ne recalcule pas ses empreintes, ne lance ni JavaScript ni navigateur, et ne fait aucune requête réseau explicite. Sur un système POSIX compatible, elle capture uniquement les fichiers déclarés depuis le descripteur du dossier, sans suivre les liens symboliques ni accepter les fichiers non réguliers ou à liens physiques multiples. Les tailles et le nombre de fichiers sont bornés. Une copie temporaire privée (répertoire 0700, fichiers 0600) est créée puis supprimée, y compris si un contrôle échoue. Elle appelle `studio.pipeline.validate_package` sur cette copie isolée, puis examine statiquement les fichiers HTML déclarés. Le rapport JSON sur stdout inclut les empreintes du manifeste et du paquet, le résultat de chaque étape, les observations avec fichier et numéro de ligne quand disponible, et les vérifications manuelles encore requises.

- Code de sortie 0 : profil HTML accepté, avec éventuellement des avertissements. Le paquet reste non approuvé.
- Code de sortie 1 : paquet refusé, lecture impossible, ou convention HTML/CSP non respectée.
- `publication_allowed` vaut toujours `false`. `candidate_executed` vaut toujours `false`. Aucune preuve de qualité, de sécurité réelle en navigateur ou de droits d'auteur n'est produite.
- Le profil vise les documents HTML locaux simples du SDK : document explicite et équilibré, CSP meta directement dans head avant les ressources, valeurs strictes pour les scripts, les styles, les formulaires et les URL de base ; noms de ressources plats, littéraux et effectivement déclarés. Les contextes ambigus ou inertes, les formulaires, certaines déclarations et types de scripts hors profil sont refusés. Une limite de complexité et d’observations évite les rapports démesurés. Pas d'URL absolue, de chemin relatif complexe, de script en ligne ni d'attribut événementiel. Les fragments sur les liens d'ancrage sont acceptés. Les styles inline et les structures complexes (dont SVG inline) font l'objet d'avertissements pour une revue manuelle, même lorsque ce contenu a été légitimement réalisé par l'auteur.
- Ce profil d'auteur est volontairement plus étroit que HTML et CSP. Il peut signaler du contenu légal et sûr ; inversement, il ne détecte pas toute construction dangereuse. Il utilise un parseur HTML simplifié, pas la sémantique du navigateur, et ne relit pas le contenu CSS, JavaScript ou JSON. Il ne valide pas les URL générées dynamiquement ni les accès indirects. Travailler sur une copie locale stable. La lecture source est bornée et confinée au dossier ouvert : les changements de métadonnées, d’inodes et d’inventaire détectés pendant la capture entraînent un refus. Le rapport identifie les empreintes de la copie capturée, pas celles d’une version source ultérieure. La capture n’est pas atomique et ne constitue pas un bac à sable contre un processus hostile partageant les mêmes droits système. Ne pas utiliser ce contrôle sur des emplacements non confiables, des systèmes de fichiers spéciaux ou avec un autre processus modifiant le candidat. Une lecture peut modifier les dates d’accès gérées par le système sans modifier le contenu du candidat.
- Pour rechercher des doublons dans une collection et le catalogue historique, exécuter `python -m studio.pipeline --games builds`. Le nouveau contrôle ne remplace ni cette commande ni la revue de publication et n'intervient dans aucune route publique.

Les règles et la démonstration du moteur restent en v0.1. La version v0.2 concerne uniquement les outils Python. Pour un code de jeu déjà relu, écrire des tests déterministes qui importent uniquement son module de règles et comparent les transitions à un oracle indépendant. Couvrir un état initial, les entrées invalides, les limites, la fin et la reprise. Ensuite, adapter un test navigateur existant de confiance à l'interface et utiliser le helper `tests/sandboxed_chromium.py` : il conserve le sandbox Chromium activé et échoue s'il n'est pas disponible. Le test doit rester hors production, utiliser une origine de boucle locale dédiée, bloquer les requêtes vers l'extérieur, vérifier les erreurs console et tester clavier, tactile, mouvement réduit et les largeurs 320/390/430/1280 px. N'exécuter aucun test découvert dans un paquet inconnu. Ne jamais désactiver le sandbox pour contourner un échec.

Tests de l'outillage lui-même :

```sh
python -m unittest discover -s tests -p 'test_sdk_*' -v
```

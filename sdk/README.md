# PlayBed SDK : moteur et outillage local

Socle réutilisable pour créer des jeux originaux distincts : moteur JavaScript v0.1.0, outillage Python v0.2 et description de traces synthétiques v0.3. Pas de service réseau, de suivi ni de dépendance externe. Le squelette est une démonstration technique, jamais un jeu publié.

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
3. Compléter `objective`, `rules`, `controls`, `origin.author` et `origin.rights_note` dans `manifest.json`. Le nom fourni via `--author` est conservé ; sans cette option, le champ auteur est vide. La note de droits commence toujours vide : décrire volontairement les droits et la provenance des ressources. Le type `original` est une indication du modèle, pas une validation des droits. Même scellée, la démonstration brute est refusée tant que ces champs ne sont pas renseignés. Les manifestes existants ne sont pas modifiés.
4. Sceller et prévalider la proposition dans un dossier de quarantaine dédié (ne pas éditer l'inventaire public) :

```sh
python -m studio.seal builds/mon-jeu
python -m studio.pipeline --games builds --compare-existing --require-candidate
python -m unittest discover -s tests -p "test_sdk_*" -v
node tests/sdk_engine_logic.cjs
PYTHONPATH=. python tests/sdk_browser.py
```

Les deux options de préflight sont facultatives et destinées aux **nouveaux** paquets locaux :
- `--compare-existing` valide aussi les paquets existants de `studio/games/` dans cette copie stable du dépôt et refuse les collisions de slug, titre normalisé, `design_id` ou empreinte de paquet entre les deux collections, en plus du catalogue historique et des doublons internes. Un paquet de référence invalide ou une référence absente/vide entraîne un refus, et un slug déjà présent est refusé même si les autres champs diffèrent. Pour réviser un jeu existant, utiliser une copie de travail complète et le préflight normal, jamais cette option pour ignorer un doublon.
- `--require-candidate` refuse une sélection sans aucun dossier candidat (code 1). Sans cette option, le comportement historique accepte un inventaire vide.
- Avec `--compare-existing`, `candidate_count` et `candidates` ne concernent que la sélection (`builds/` dans cet exemple), et le champ additionnel `compared_existing_count` indique le nombre de paquets de référence vérifiés. Ce rapport local ne doit pas remplacer l'inventaire versionné. Sans les options, le JSON et le contrôle de l'inventaire restent inchangés.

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

Cette commande est facultative et réservée au développement local. Elle ne modifie aucun fichier du candidat, ne recalcule pas ses empreintes, ne lance ni JavaScript ni navigateur, et ne fait aucune requête réseau explicite. Sur un système POSIX compatible, elle capture uniquement les fichiers déclarés depuis le descripteur du dossier, sans suivre les liens symboliques ni accepter les fichiers non réguliers ou à liens physiques multiples. Les tailles et le nombre de fichiers sont bornés. Une copie temporaire privée (répertoire 0700, fichiers 0600) est créée puis supprimée, y compris si un contrôle échoue. Elle appelle `studio.pipeline.validate_package` sur cette copie isolée, puis examine statiquement les fichiers HTML et les en-têtes des images raster déclarées. Le rapport JSON sur stdout inclut les empreintes du manifeste et du paquet, le résultat de chaque étape, les observations avec fichier et numéro de ligne quand disponible, et les vérifications manuelles encore requises.

- Code de sortie 0 : profil HTML accepté, avec éventuellement des avertissements, et profil raster accepté ou non applicable. Le paquet reste non approuvé.
- Code de sortie 1 : paquet refusé, lecture impossible, convention HTML/CSP ou profil raster non respecté.
- `publication_allowed` vaut toujours `false`. `candidate_executed` vaut toujours `false`. Aucune preuve de qualité, de sécurité réelle en navigateur ou de droits d'auteur n'est produite.
- Le profil vise les documents HTML locaux simples du SDK : document explicite et équilibré, CSP meta directement dans head avant les ressources, valeurs strictes pour les scripts, les styles, les formulaires et les URL de base ; noms de ressources plats, littéraux et effectivement déclarés. Les contextes ambigus ou inertes, les formulaires, certaines déclarations et types de scripts hors profil sont refusés. Une limite de complexité et d’observations évite les rapports démesurés. Pas d'URL absolue, de chemin relatif complexe, de script en ligne ni d'attribut événementiel. Les fragments sur les liens d'ancrage sont acceptés. Les styles inline et les structures complexes (dont SVG inline) font l'objet d'avertissements pour une revue manuelle, même lorsque ce contenu a été légitimement réalisé par l'auteur.
- Ce profil d'auteur est volontairement plus étroit que HTML et CSP. Il peut signaler du contenu légal et sûr ; inversement, il ne détecte pas toute construction dangereuse. Il utilise un parseur HTML simplifié, pas la sémantique du navigateur, et ne relit pas le contenu CSS, JavaScript ou JSON. Il ne valide pas les URL générées dynamiquement ni les accès indirects. Travailler sur une copie locale stable. La lecture source est bornée et confinée au dossier ouvert : les changements de métadonnées, d’inodes et d’inventaire détectés pendant la capture entraînent un refus. Le rapport identifie les empreintes de la copie capturée, pas celles d’une version source ultérieure. La capture n’est pas atomique et ne constitue pas un bac à sable contre un processus hostile partageant les mêmes droits système. Ne pas utiliser ce contrôle sur des emplacements non confiables, des systèmes de fichiers spéciaux ou avec un autre processus modifiant le candidat. Une lecture peut modifier les dates d’accès gérées par le système sans modifier le contenu du candidat.
- Pour rechercher des doublons d’une sélection de nouveaux candidats entre eux, avec le catalogue historique et les paquets Studio existants de la copie locale, exécuter `python -m studio.pipeline --games builds --compare-existing --require-candidate`. Le contrôle du profil SDK ne remplace ni cette commande ni la revue de publication et n’intervient dans aucune route publique.

### Profil statique facultatif des images raster

Il s’agit d’une étape de la commande locale `sdk.verify_candidate`, et non d’un nouveau contrôle obligatoire de `studio.pipeline`, d’une règle de publication ou d’un changement des routes Originals. Elle ne s’applique qu’aux fichiers `.png`, `.jpg` et `.webp` déclarés dans le manifeste et dont l’empreinte est vérifiée dans la copie privée déjà capturée. Aucun fichier caché ou non déclaré n’est ouvert ; aucune image n’est décodée, décompressée, rendue ou transmise. Les métadonnées (EXIF, ICC, XMP, commentaires ou textes) ne sont ni interprétées ni affichées.

- Dimensions primaires autorisées : de 1 à 4 096 pixels sur chaque axe, au plus 4 194 304 pixels par image, et 8 388 608 pixels cumulés pour tous les fichiers raster déclarés. Les doublons de contenu comptent par fichier. Les bornes d’octets du pipeline continuent de s’appliquer.
- Contrôle limité des signatures et du cadrage des blocs : PNG avec IHDR simple, longueurs et CRC des chunks, présence d’IDAT et fin IEND ; JPEG à image primaire 8 bits baseline, séquentielle étendue ou progressive, de marqueur SOF jusqu’aux scans et à EOI ; WebP statique RIFF avec trame VP8 ou VP8L et, si présent, canevas VP8X de même taille. Les blocs et marqueurs sont parcourus dans des limites bornées sans interpréter les données de pixels.
- APNG et WebP animés, JPEG à hauteur différée (DNL), autres types de trames JPEG, structures atypiques hors profil ou conteneurs tronqués/refusés produisent un échec. Il s’agit d’un profil volontairement conservateur : un fichier légal dans sa spécification peut nécessiter une revue et ne pas être accepté ici. Convertir les ressources correctement dimensionnées avec son outil de création de confiance, puis resceller ; ne pas renommer l’extension ni contourner les bornes.
- Le rapport JSON reste au schéma 1 : cette extension est additive (une nouvelle clé dans `checks` et deux nouveaux champs de rapport), sans modifier les valeurs existantes. Les consommateurs qui comparent exactement l’ensemble des clés doivent tenir compte de cette extension. Le rapport conserve les résultats `pipeline` et `html-profile` indépendants. La clé `checks.raster-profile` vaut `not-run` si la vérification initiale échoue, `not-applicable` en l’absence d’images, `passed` lorsque les métadonnées cadrées et les budgets sont conformes, ou `failed` en cas de refus. `raster_assets` liste uniquement les fichiers dont les dimensions ont passé le profil (format, largeur, hauteur, nombre de pixels), sans aucune donnée de métadonnée libre ; `raster_pixels` en est la somme, donc partielle si certains fichiers sont refusés. Les erreurs utilisent des codes fixes `image-format`, `image-dimensions`, `image-budget`, `image-animation`, `image-complexity` ou `read-failed`. Le rapport reste déterministe, borné et sans décision de publication.

Un résultat `passed` ne garantit **ni l’intégrité du contenu compressé, ni la sécurité d’un décodeur, ni la qualité visuelle, ni la provenance**. Par exemple, un PNG dont les blocs sont correctement cadrés et les dimensions bornées peut avoir un IDAT illisible ; ce profil ne tente pas de le décoder. Le budget représente un nombre de pixels déclarés et non une mesure de la mémoire que pourrait consommer un décodeur. Une revue manuelle des ressources et un test d’affichage isolé après revue restent indispensables. Aucune exécution de code candidat, aucune publication ni aucune requête réseau n'est effectuée. Les paquets sans raster conservent leurs contrôles précédents.

Les règles et la démonstration du moteur restent en v0.1. La version v0.2 concerne uniquement les outils Python. Pour un code de jeu déjà relu, écrire des tests déterministes qui importent uniquement son module de règles et comparent les transitions à un oracle indépendant. Couvrir un état initial, les entrées invalides, les limites, la fin et la reprise. Ensuite, adapter un test navigateur existant de confiance à l'interface et utiliser le helper `tests/sandboxed_chromium.py` : il conserve le sandbox Chromium activé et échoue s'il n'est pas disponible. Le test doit rester hors production, utiliser une origine de boucle locale dédiée, bloquer les requêtes vers l'extérieur, vérifier les erreurs console et tester clavier, tactile, mouvement réduit et les largeurs 320/390/430/1280 px. N'exécuter aucun test découvert dans un paquet inconnu. Ne jamais désactiver le sandbox pour contourner un échec.

Tests de l'outillage lui-même :

```sh
python -m unittest discover -s tests -p 'test_sdk_*' -v
```

## Rapport collectif local de la quarantaine

Le rapport facultatif `sdk.verify_collection` rassemble les contrôles d'auteur
des candidats scellés dans ce dépôt. Il ne remplace ni le pipeline existant,
ni les tests de jeu, ni une revue de droits, de sécurité ou de publication.

```sh
# Toute la collection en quarantaine de ce dépôt
python -m sdk.verify_collection

# Seulement deux slugs exacts, dans un ordre déterministe
python -m sdk.verify_collection atelier-des-plis duel-des-passages
```

Le JSON (schéma 1, scope `sdk-collection-checklist`) est écrit sur stdout.
Aucun fichier de rapport ou d'inventaire public n'est écrit automatiquement.
Il n'existe pas d'option de chemin, d'URL ou de racine externe : seuls les slugs
simples sous `studio/games/` du dépôt et le catalogue fixe
`docs/catalogue-100.md` sont admis. Une sélection explicite vide (aucun argument)
signifie toute la collection ; les slugs répétés, invalides, les collections
vides et les listes trop grandes sont refusés. Une sélection partielle ne
permet pas de conclure à l'absence de doublons avec les candidats omis.

- `candidates` contient une ligne par slug sélectionné, triée, avec
  `status`, les trois étapes `checks` du vérificateur de candidat, la capture
  source et les empreintes SHA-256 distinctes du manifeste brut et du paquet.
  `bytes` est le total des fichiers du paquet validé selon le pipeline
  (hors manifeste). Ces champs restent nuls si l'étape initiale échoue.
  `raster_pixels` reprend le total de dimensions acceptées par le profil
  raster, qui peut être partiel.
- Les observations sont regroupées par gravité et code avec leur nombre
  exact ; `finding_counts` donne les nombres exacts d'erreurs et
  d'avertissements par candidat. Pour les messages détaillés, fichiers et
  lignes, utiliser `sdk.verify_candidate studio/games/<slug>` sur la même
  version locale stable. Ne pas traiter le rapport comme un contenu HTML.
- `totals` compte ces lignes, les statuts, chaque état de chaque étape,
  les observations individuelles et les octets validés. Les erreurs de
  collection (distinctes) figurent dans `collection_findings`.
  Un candidat refusé n'empêche pas l'examen des suivants, sauf épuisement
  du budget de capture. Les étapes non exécutées restent `not-run`.
- `collection_pipeline` indique si `studio.pipeline.inventory` a accepté
  **les mêmes copies privées** des candidats et le catalogue de référence
  pour les contrôles collectifs existants (doublons notamment).
  Il reste `not-run` si la capture est incomplète ou la collection a changé ;
  un refus de l'inventaire est `failed`. Il peut être `passed` alors qu'un
  profil HTML ou raster individuel échoue. `baseline_documented` est
  le nombre de titres de référence validé par cet inventaire, sinon nul.
  Le rapport n'attribue jamais des statuts CI, d'intégration ou de production.

La sortie vaut 0 si le pipeline collectif est accepté et tous les candidats
sont `passed` ou `warnings` (les avertissements restent visibles et
nécessitent une lecture manuelle), 1 en cas de refus, de capture incomplète
ou de vérification individuelle échouée/non exécutée. Une erreur de syntaxe
CLI ou un rapport dépassant la limite de sortie vaut 2 et ne produit pas un
rapport tronqué paraissant accepté. `publication_allowed=false` et
`candidate_executed=false` sont invariants.

### Limites de la collection

L'outil réutilise `candidate_snapshot`, `sdk.verify_candidate.verify` et
`studio.pipeline.inventory` sans leur substituer de nouvelles règles.
Chaque candidat est capturé séquentiellement, par les primitives POSIX
bornées et sans suivre les liens ; seuls les fichiers de la copie privée
sont réutilisés pour les contrôles collectifs. La racine de la collection
est vérifiée avant et après les captures. Les changements individuels
détectés pendant une capture et les changements détectés de la racine
entraînent un refus. Le catalogue fixe est aussi capturé par lecture
bornée sans lien symbolique. Les copies privées temporaires sont supprimées
à la fin ; les sources ne sont ni rescellées ni modifiées.

Ce n'est pas une capture atomique de l'ensemble : un fichier source modifié
après sa capture peut différer des octets déjà examinés. Les pins identifient
la copie examinée, pas une version ultérieure du disque. Éviter les
modifications parallèles et relancer sur un arbre de travail stable ;
ne pas l'utiliser comme frontière contre un processus hostile partageant
les mêmes droits. Les dates d'accès gérées par le système peuvent changer
lors d'une lecture.

Maximum 128 candidats par invocation ; 64 Mio cumulés de copies retenues
(manifeste inclus), plus les limites existantes de chaque capture
(8 Mio de ressources, 32 fichiers, 32 Kio de manifeste). Une capture
individuelle est bornée même si elle échoue avant d'être comptabilisée ;
le budget cumulé concerne les copies retenues et non une mesure exacte
des octets d'E/S ou de la mémoire. Catalogue de référence limité à 256 Kio,
sortie JSON limitée à 2 Mio. Pour une collection plus grande, examiner
des sous-ensembles et effectuer indépendamment le pipeline Studio complet.
Ce CLI ne doit pas être exécuté par une route publique, un serveur web,
ou un portail Studio sur des chemins soumis par des utilisateurs.
Aucune requête réseau, aucun navigateur, aucun code candidat exécuté,
aucun déploiement, et aucune modification du moteur, du registre ou du
catalogue.


## Traces synthétiques v0.3 et exemple à pas fixes

Voir [la référence des traces](REPLAY.md) et [le tutoriel](../docs/sdk-replay-tutoriel.md).
`sdk.replay_trace` et `sdk.trace_diff` valident et comparent les seules
descriptions de test fournies. Ils ne connaissent pas les règles d'un jeu,
n'exécutent pas les événements, ne capturent ni ne lisent de véritables
journaux, et ne vérifient pas un score réel. Les deux indicateurs
`publication_allowed` et `candidate_executed` restent faux, même si deux
traces sont identiques.

Pour illustrer séparément une simulation à pas fixes, le test local
`tests/sdk_replay_fixed_ticks.cjs` emploie la bibliothèque de confiance
`sdk/engine.js` avec une petite règle inventée pour le test et la fixture
unique `examples/replay/pas-fixes.json`. Le test Python vérifie la trace
via les API v0.3 et compare le résultat du test Node à un oracle indépendant.
Ce n'est pas un moteur générique de replay, ni un jeu, ni une nouvelle route.
Le script n'accepte aucun chemin ou fichier fourni par l'utilisateur.

```sh
node tests/sdk_replay_fixed_ticks.cjs
python -m unittest discover -s tests -p test_sdk_replay_fixed_ticks.py -v
```

Le fait que cet exemple soit reproductible à deux cadences de test ne
prouve pas que tous les moteurs de jeu le sont. Le moteur SDK n'est pas
servi par les routes Originals ; l'outillage est destiné au développeur
dans sa copie locale, sans télémétrie, collecte ni publication.

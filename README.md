# PlayBed 5.1.0

PlayBed est une plateforme gratuite de mini-jeux web, accessible depuis un navigateur sur mobile et ordinateur.

**Créé et développé par Obed Gelly Ousmane Tassango.**

## Compte joueur

Sur `/compte`, choisir un identifiant et un mot de passe de 8 à 128 caractères. Le préfixe @ distingue les comptes des pseudos invités. Les scores déjà associés aux pseudos invités restent séparés. Les mots de passe sont hachés avec Werkzeug. Conserver le code de secours affiché à l’inscription. Le lien « Mot de passe oublié ? » demande cet identifiant et ce code. La réinitialisation invalide les sessions et fournit un nouveau code à usage unique. Un joueur connecté peut remplacer son code avec son mot de passe. Sans code ni mot de passe, il n’y a pas de récupération par courriel.

Chaque joueur peut choisir parmi six avatars et envoyer une demande à un autre identifiant. Le destinataire peut accepter ou refuser. Dans le salon, l’hôte connecté peut inviter ses amis. L’invitation apparaît sur leur page de compte à la prochaine ouverture ou actualisation.

## PlayBed Party

Sur le grand écran, ouvrir `/party` et créer un salon. Chaque joueur scanne le QR code ou saisit le code à six caractères depuis son téléphone. Utiliser une adresse accessible depuis les téléphones pour tester en réseau local. Le navigateur qui crée la salle reste la télécommande de l’hôte.

Dans **Solo ou zéro**, 2 à 25 joueurs choisissent un nombre par manche. Seuls les choix uniques rapportent des points. Les choix sont révélés après le dernier vote ou après 20 secondes. Après cinq manches, le classement tient compte des égalités.

Autres jeux disponibles dans le salon et dans les classes privées de 25 joueurs maximum.

- **Alibi**, dès trois joueurs. Le groupe interroge les participants et essaie de démasquer le bluffeur.
- **Double Jeu**, dès trois joueurs. Deux joueurs défendent secrètement des choix opposés.
- **Dernier Mot**, dès deux joueurs. Une erreur élimine le joueur et le temps de réponse décroît.
- **Qui me connaît ?**, dès deux joueurs. Chaque joueur devient le sujet d’une question à tour de rôle.

Dix jeux courts complètent la sélection. Feu vert et Pile à temps mesurent les temps côté serveur, donc le délai réseau peut influencer les résultats. Flash mémoire, Coup d’œil, Encre folle et Méli-mélo sollicitent la mémoire et l’observation. Casse du siècle, À contre-courant, Qui serait capable ? et Sur le fil reposent sur les décisions du groupe.

Depuis /action-verite, le créateur sélectionne un jeu de classe et joue aussi sur son téléphone. Il peut revenir au choix des jeux sans changer le code de classe. Le mode local sur un seul téléphone reste limité à cinq personnes.

Les salons expirent au bout de deux heures. La création d’un salon supprime les anciennes salles expirées. Le navigateur récupère les scores de sa session après un rechargement. Les points restent dans le salon. Les migrations 003, 004 et 005 sont appliquées au démarrage.

## Fonctionnalités principales
- Flask + Gunicorn
- PostgreSQL en production, SQLite possible en local
- 100 jeux dans la bibliothèque principale : 74 jeux autonomes en solo, local ou en ligne, et 26 jeux Party pour les groupes. Les six anciens mini-défis restent accessibles séparément, sans être comptés deux fois.
- pseudo sans création de compte obligatoire
- scores persistants et classements général, quotidien, hebdomadaire et mensuel
- XP, niveaux, missions quotidiennes et hebdomadaires
- séries quotidiennes et succès
- profils joueurs et profils publics
- favoris, jeux récents et découverte par recherche/catégorie
- défis de score partageables
- affrontements 1 contre 1 avec mise de points virtuels sur tous les jeux à score
- solde de défi lié à la session du navigateur pour éviter qu’un simple pseudo puisse prendre les points d’un autre joueur
- une seule manche par joueur et comparaison automatique des scores
- remboursement des mises en cas d’égalité ou d’annulation avant toute manche
- Chrono avec une cible aléatoire de 5 à 30 secondes, différente de la partie précédente
- Action ou Vérité local à 2-5 joueurs
- classes privées Action ou Vérité à distance avec code à 4 chiffres, réponses et synchronisation des tours
- choix individuel Classique/Osé/Très osé pour chaque joueur majeur dans Action ou Vérité
- verrouillage automatique des niveaux adultes si un mineur est présent
- PWA installable
- analytics d’interaction et suivi des Core Web Vitals
- pages éditoriales, guides, FAQ, mentions légales et politique de confidentialité
- `robots.txt`, plan XML généré depuis les fiches publiques (`/sitemap.xml`), canonical et données structurées
- endpoint de santé `/health`

## Jeux disponibles

| Jeu | Catégorie |
| --- | --- |
| Pendu | Lettres |
| Plus ou Moins | Logique |
| Vrai ou Faux | Culture |
| Quiz Express | Quiz |
| Memory | Mémoire |
| Calcul Mental | Logique |
| Mot Mélangé | Lettres |
| Suite Logique | Logique |
| Pair ou Impair | Rapidité |
| Chrono | Rapidité |
| Action ou Vérité | Groupe |
| L’Imposteur | Groupe |

### L’Imposteur

De 3 à 12 personnes peuvent créer ou rejoindre une salle publique ou privée. Les joueurs décrivent leur mot à tour de rôle puis votent. La page vérifie les changements moins souvent pendant les périodes d’inactivité et suspend les requêtes en arrière-plan.

### Affrontements 1 contre 1

Le mode `/affronter` permet de choisir un jeu à score et une mise de points virtuels. Le créateur partage ensuite le lien du défi à un adversaire.

Chaque navigateur possède un solde de défi séparé du simple texte du pseudo. Le solde commence avec 1 000 points virtuels et les parties terminées dans les jeux à score peuvent le créditer. Quand un défi est accepté, la même mise est retirée aux deux joueurs. Le meilleur score reçoit les deux mises, soit un gain net égal à la mise de l’adversaire. Une égalité rembourse les deux mises.

Les points de défi n’ont aucune valeur monétaire : ils ne peuvent pas être achetés, retirés, convertis en argent ou échangés contre un bien réel. Action ou Vérité est exclu des affrontements car il n’a pas de score permettant de désigner un gagnant.

### Chrono

À chaque nouvelle partie, PlayBed choisit une durée entière entre **5 et 30 secondes**. La nouvelle cible ne peut pas être identique à celle de la partie précédente. Le joueur voit la durée à viser, puis le temps s’écoule sans chronomètre visible. Le score dépend uniquement de l’écart entre le temps réel et la cible.

### Action ou Vérité

Deux modes sont disponibles :
- **local** : 2 à 5 personnes jouent sur un seul téléphone ;
- **classe privée** : le créateur obtient un code à 4 chiffres et les autres joueurs rejoignent depuis leur propre appareil.

Le jeu demande l’âge au démarrage uniquement pour adapter le contenu. Chaque joueur majeur choisit individuellement entre **Classique**, **Osé** et **Très osé**. Un joueur ayant choisi Classique ne reçoit pas de proposition d’un niveau supérieur. Si au moins une personne a moins de 18 ans, les niveaux adultes sont désactivés pour toute la partie afin qu’aucun contenu 18+ ne soit affiché devant un mineur. Un joueur peut toujours passer une question ou une action. Action ou Vérité ne produit pas de score et n’influence pas les classements.

## Lancer en local

```bash
pip install -r requirements.lock
python server.py
```

Puis ouvrir `http://127.0.0.1:10000`.

## Render

Build Command :

```text
pip install -r requirements.lock
```

Start Command :

```text
gunicorn wsgi:app
```

Variables recommandées :
- `SECRET_KEY` : clé secrète Flask forte ;
- `DATABASE_URL` : URL PostgreSQL de production ;
- `CONTACT_EMAIL` : adresse de support affichée sur les pages concernées.

Le démarrage applique automatiquement les migrations SQL dans une transaction. Utiliser Gunicorn sans préchargement pour que chaque processus possède son propre pool PostgreSQL. `PLAYBED_POOL_SIZE` fixe le maximum de connexions par processus (5 par défaut). Tenir compte du nombre de processus et de la capacité du serveur PostgreSQL.

### Mise en production

1. Vérifier la rétention et le forfait PostgreSQL dans Render. Le modèle fourni déclare une base gratuite temporaire. Choisir une offre persistante pour conserver les scores.
2. Sauvegarder la base sur un stockage privé extérieur au service. Restaurer la sauvegarde dans une base de test vide et vérifier les scores et les comptes.
3. Déployer avec `DATABASE_URL` et une clé `SECRET_KEY` stable. Lancer `python database.py` pour appliquer les migrations séparément si nécessaire. Ajouter les évolutions dans de nouveaux fichiers SQL numérotés.
4. Configurer le contrôle HTTP Render sur `/ready`. Vérifier ensuite l’accueil et une partie. `/health` vérifie uniquement que le processus répond. `/ready` renvoie 503 lorsque le schéma requis est indisponible.
5. Pour revenir à la version précédente, redéployer son commit. Les deux premières migrations ajoutent des tables et des index sans supprimer les données.

### Sauvegarde PostgreSQL

Sur une machine de confiance disposant des outils PostgreSQL, configurer la connexion source avec les variables libpq et un fichier de mots de passe protégé. Définir `BACKUP_DIR` sur un répertoire privé hors du dépôt. Programmer la commande suivante avec le planificateur de la machine de sauvegarde.

```bash
bash scripts/backup.sh
```

Pour tester la restauration, sélectionner un serveur de test et une base vide réservée à cet usage. Remplacer le nom du fichier par celui de la sauvegarde.

```bash
pg_restore --exit-on-error --no-owner --no-acl -d playbed_restore_test sauvegarde.dump
```

### Vérifications locales

```bash
python -m unittest discover -s tests -v
python tests/gunicorn_smoke.py
python -m pip install playwright
python -m playwright install chromium
PYTHONPATH=. python tests/browser_smoke.py
```

Les tests utilisent une base SQLite temporaire. Pour PostgreSQL, fournir uniquement une base jetable vide dans `PLAYBED_TEST_DATABASE_URL`. La suite y écrit des scores et crée des salles. Le classement départage les joueurs par points décroissants, puis par nombre de parties croissant et enfin par pseudo.

## Architecture

- `core.py` : application Flask, jeux historiques et scores ;
- `database.py` et `migrations/` pour les connexions et le schéma SQL
- `imposteur/` pour les salles et la logique des tours
- `admin_routes.py`, `admin_accounts.py` et `admin_complete.py` pour la gestion des comptes et des contenus
- `extra_games.py` : jeux additionnels ;
- `chrono_variation.py` : cible aléatoire et calcul du Chrono ;
- `versus.py` : solde de défi et affrontements 1 contre 1 avec mise de points virtuels ;
- `action_verite.py` : jeu Action ou Vérité, mode local et classes privées ;
- `action_verite_preferences.py` : préférences individuelles et sélection des propositions ;
- `action_verite_answers.py` : réponses synchronisées des classes privées ;
- `platform_routes.py` : pages publiques, guides et profils ;
- `engagement.py` : séries et classements temporels ;
- `growth.py` : XP, niveaux, missions, profils publics et défis ;
- `editorial_guides.py` : contenus éditoriaux longs ;
- `static/` : CSS, JavaScript et PWA ;
- `templates/` : interfaces Jinja.

## Objectif

PlayBed évolue d’un projet de mini-jeux vers une plateforme web de jeu légère : accès immédiat, progression, compétition, jeu de groupe, partage et catalogue extensible, sans imposer de compte utilisateur pour commencer à jouer.

## Ludo (4.1)
Le catalogue et l'accueil donnent accès à `/ludo`. La partie peut être jouée avec
1 à 3 robots, sur un même écran ou dans un salon privé de 2 à 4 participants.
Le code à cinq chiffres du salon permet de le rejoindre avant le compte à rebours. La salle d'attente se ferme lorsque l'hôte lance le jeu ; seuls les joueurs déjà inscrits peuvent retrouver leur place ; seuls les membres peuvent lire et modifier
son état. Les dés, les coups légaux, les captures et la victoire sont déterminés sur
le serveur. Les salons expirent après huit heures sans modification. Un joueur
connecté utilise son compte et peut retrouver son salon depuis un autre appareil.

Les étoiles et les cases de départ colorées ne permettent pas les captures. Une capture a lieu uniquement sur la case d'arrivée ; passer au-dessus d'un adversaire ne le renvoie pas en base. Les pions et le dé sont animés. Depuis les règles version 4, aucun pion ne bloque le passage. Sur les étoiles et les cases de départ protégées, plusieurs pions peuvent cohabiter sans capture. Sur toute autre case, un pion ne peut pas rejoindre un pion allié déjà présent (excepté l'arrivée au centre). Le tirage est uniforme parmi les faces admissibles : une face est écartée dès qu'un de ses déplacements aboutirait sur un pion allié non protégé, même si un autre pion pourrait jouer. Si ce filtre exclut tous les déplacements possibles, le dé choisit parmi les faces permettant un déplacement légal, sans autoriser de superposition interdite. Les résultats naturellement sans coup restent possibles dans les autres cas. Le résultat n'est pas modifié selon le joueur ou le score. Les parties commencées avec les anciennes règles les conservent jusqu'à la revanche. Le couloir de chaque couleur est réservé à ses pions. Les couleurs changent entre les manches sans déplacer le plateau. Les joueurs arrivés restent spectateurs et le classement final affiche toutes les places. Un six fait sortir un pion et
donne un tour supplémentaire, comme une capture. Il faut atteindre l'arrivée avec
un jet exact. La revanche conserve le nombre de manches gagnées dans le salon.

### Chat des salons Ludo

Les salons en ligne proposent une messagerie repliable et un vocal WebRTC dans le
cadre du plateau. Après une interaction volontaire avec le plateau, le joueur
reçoit le vocal sans demander son microphone. Le bouton micro permet de parler
après autorisation explicite ; le couper arrête la piste sortante sans interrompre
l'écoute. Quitter la page ou passer en arrière-plan arrête le vocal et ses pistes.
L'audio circule entre les joueurs, chiffré par WebRTC ; PlayBed ne l'enregistre
pas et ne reçoit que de la signalisation de connexion.

Le serveur conserve les 40 derniers messages (280 caractères maximum), disponibles
pendant au plus 30 minutes. La signalisation privée est limitée aux destinataires
actifs, expire après 45 secondes et est éliminée lorsqu'elle est acquittée.
Les états expirés sont nettoyés lors de l'activité du salon ou de la création d'un
nouveau salon. Seuls les membres d'un salon Ludo en ligne ont accès au chat.

L'écoute requiert un navigateur compatible WebRTC et HTTPS. Parler requiert en plus
l'autorisation explicite du microphone. La découverte d'adresse utilise par défaut le serveur STUN public
`stun:stun.l.google.com:19302`. Une connexion directe peut révéler l'adresse IP
aux autres participants. Sur certains réseaux restrictifs, STUN ne suffit pas ;
un serveur TURN (non inclus dans PlayBed) peut relayer la connexion.

Variables de déploiement optionnelles, à configurer selon le service réseau choisi :

- `PLAYBED_STUN_URLS` : adresses STUN séparées par des virgules (vide pour désactiver STUN).
- `PLAYBED_TURN_URLS` : adresses TURN/TURNS séparées par des virgules.
- `PLAYBED_TURN_SECRET` : secret TURN REST pour coturn (uniquement côté serveur).
  PlayBed crée des identifiants de relais temporaires d'une heure lors de l'entrée
  dans le vocal. Ne jamais mettre ce secret dans le dépôt ou le navigateur.

Les vérifications locales du chat et des connexions entre deux navigateurs avec
microphones factices se lancent avec :

```bash
PYTHONPATH=. python tests/ludo_chat_browser.py
```

En CI, coturn fournit un véritable relais TURN de test sur la boucle locale
(`PLAYBED_TEST_LOCAL_TURN=1`). Aucun serveur externe n'est contacté par ce test.
Dans un environnement isolé qui ne fournit pas de candidats ICE au navigateur,
`PLAYBED_CHAT_SIGNALING_ONLY=1` permet de vérifier explicitement les échanges SDP,
le texte, les contrôles du micro et leur arrêt, sans prétendre avoir testé l'audio.
Ce test local n'établit pas à lui seul la traversée de NAT ou le fonctionnement
d'un fournisseur TURN externe, à vérifier séparément après configuration.

### Nouveautés 5.0

Catalogue illustré, navigation par mode de jeu, favoris et jeux récents. Six nouveaux jeux : Puissance 4 et Reversi (solo contre robot, duo local, salon privé), 2048 et Démineur (solo), Snake et Casse-briques (solo ou duel local). Les records d’arcade et de réflexion restent sur l’appareil ; aucun score client non vérifié n’est publié dans le classement. Les jeux historiques, comptes, salons Party et Ludo restent disponibles.

### Nouveautés 5.1

100 jeux jouables sélectionnés, accès commun aux salons privés sur `/salles`, et refonte de PlayBed Party. La bibliothèque est filtrable par mode et catégorie. Les anciens codes et données des jeux sont conservés. [Catalogue des 100 jeux](docs/catalogue-100.md). Les jeux locaux n’enregistrent pas de score global fourni par le navigateur. Les jeux en ligne conservent leurs contrôles de membres, de coups et de session.

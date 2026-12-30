# PlayBed Mobile 0.5 (candidat séparé, non publié)

Application iOS et Android de PlayBed, sans modification du site. Identifiant provisoire : `fr.playbed.app`. Le catalogue est construit depuis le registre web du checkout, et non depuis une liste de démonstration ou un service distant.

## État réel de ce candidat

- PlayBed web 5.5.59 : **170 titres distincts**, hors six mini-défis archivés, dont 70 implémentations signées PlayBed Studio. Le catalogue est embarqué au build, sans mise à jour automatique. Le bouton Catalogue en ligne ouvre le catalogue web actuel. 51 jeux client sont embarqués hors connexion et proposent aussi un bouton Jouer sur le site ; les 119 autres ouvrent leur destination web canonique. Grille binaire, Golf des cartes, Tentes et arbres et Archipel des lagunes restent web uniquement tant que leurs adaptations locales scellées n’ont pas été auditées. Le filtre En ligne désigne les 35 titres avec un mode multijoueur en ligne, pas simplement ceux qui nécessitent Internet.
- Premier jeu local : le joueur choisit un pseudo d'appareil (3 à 18 lettres sans accent, chiffres ou `_`). Pas de compte obligatoire, ni appel réseau pour ce choix. Le pseudo est une préférence locale, pas une preuve d’identité. Il s’affiche dans les 51 jeux locaux, sur une courte ligne distincte du statut de partie, et dans les véritables libellés de joueur des moteurs concernés ; les records restent liés à l’appareil, pas au pseudo. Un jeu déjà ouvert conserve son nom d’entrée ; une nouvelle entrée utilise le pseudo choisi. L’export neutralise le compte de rendu fictif et hydrate 19 attributs de nom, trois libellés initiaux des moteurs et la ligne de pseudo locale de chaque jeu, avant les moteurs ; le contrôle de build refuse toute occurrence du compte fictif. Les clés des records des cinq moteurs concernés restent celles des jeux, non des noms : `playbed-action-best:<jeu>`, `playbed-blocs-best`, `playbed-sports-best:<jeu>`, `playbed-sport-classic:<jeu>` et `pb-casual:<jeu/taille>`. Une entrée directe sans pseudo garde uniquement le slug local autorisé, puis ouvre ce jeu après le choix. Le code de liaison 0.4 a été retiré ; aucun ancien endpoint de liaison n'est réactivé. Les anciennes données de l'appareil sont conservées et jamais réattribuées au nouveau pseudo ou à un compte. Le vieux champ de liaison n'est pas lu. Les records et favoris hors ligne restent sur l'appareil, même au changement de pseudo ; ils ne sont pas envoyés au classement. Effacement local volontaire et explicite dans les réglages.
- Compte, profils web, jeux serveur, classements et salons : navigateur système intégré (SFSafariViewController/Custom Tabs). La vraie session du site choisit un invité avec preuve serveur ou un compte, préserve les CSRF, et permet le rattachement de scores web seulement après authentification. Aucune fusion des scores locaux ni transfert de mot de passe, pseudo, cookie, jeton ou preuve entre le WebView local et le navigateur web. Ne pas présumer que le navigateur système partage une session Safari/Chrome préexistante ; vérifier sur appareil. Aucun pont natif exposé à du code distant ni configuration `server.url` distante.
- Invitations collées : destinations HTTPS canoniques strictement validées. Tous les 170 titres sont ouverts aux invités web, y compris les 26 jeux Party, les jeux hybrides, Action ou Vérité et L’Imposteur. Les invitations `/party/invite/<code>` ouvrent la page générique du site. Le site vérifie la preuve, l'appartenance, l'admission et le lancement. Le lien Ludo accepte les nouveaux codes à 5 chiffres ainsi que les anciens codes canoniques à 8 caractères de l'alphabet autorisé. Aucun lien ne garantit une place disponible. L'application n'accorde aucun accès par lien, pseudo ou code seul. Les anciennes formes de liens valides restent traduites vers les destinations web canoniques ; aucune association Universal Links/App Links n'est activée sans configuration et vérification serveur réelles.
- Signature de lancement PlayBed Studio partagée à l'entrée des 51 jeux locaux : scripts CSS/JS web exacts, décorative, ne bloque ni clic ni chrono, respecte mouvement réduit, rechargement et navigation historique. Elle n'apparaît pas sur le catalogue ni les réglages. Le crédit « Développé par PlayBed Studio » ne s'affiche que dans les fiches des implémentations enregistrées avec ce crédit, jamais pour les 51 classiques locaux.
- Recherche, filtre hors ligne, favoris, récents facultatifs, vibrations réglables, partage natif et détection de connexion. Métadonnées par blocs locaux de 1 000, catalogue paginé (24 cartes maximum), couvertures SVG locales dédupliquées. Aucune publicité ni push actifs ; aucune inscription de boutique, signature ou soumission.

## Construire et vérifier

Depuis la racine du dépôt, disposer de Python avec `requirements.lock` et `mobile/requirements-dev.txt`, de Node et des dépendances npm du projet. Les dossiers générés ne sont pas des sources de vérité.

```sh
cd mobile
npm ci
npm run build
node --test test_catalogue.mjs test_local_profile.mjs test_privacy.mjs test_room_links.mjs
python test_server_contract.py
# Chromium réellement sandboxé, seulement si disponible
PYTHONPATH=../tests python test_web.py
PYTHONPATH=../tests python test_room_links_browser.py
PYTHONPATH=../tests python test_catalogue_scale.py
```

Diagnostic hors connexion si npm n'a pas accès au registre (ne remplace pas le bundle ni la CI) : `python build_web.py`, puis `python test_server_contract.py --export-only`. Le second contrôle vérifie toutes les routes invitées, les invitations, les 51 fichiers locaux et leurs assets, mais ne valide pas le fichier `native.js` minifié. Le test standard sans option exige toujours le véritable bundle.

L'export n'accède qu'à une base SQLite temporaire et au registre de ce checkout. Les tests navigateur servent les fichiers locaux, simulent les destinations web attendues et bloquent les requêtes externes ; aucun test sur la production. Le navigateur doit être sandboxé et ne possède aucun mode de repli non sécurisé. Le workflow mobile est séparé du site ; les compilations natives sont réservées à une demande explicite (pas de jobs iOS/Android automatiques sur PR).

Avec les SDK natifs disponibles, après autorisation : `npx cap add android`, `npx cap add ios`, `python prepare_native.py`, `npx cap sync`. Android : SDK 36/JDK21 puis `./gradlew assembleDebug` ; iOS : macOS/Xcode, build simulateur sans signature. Le paquet 0.5 n'est pas encore compilé sur ces SDK dans cet environnement et aucun appareil physique n'a été testé.

## Avant toute distribution

- La branche mobile 0.4 historique contenait des routes serveur d'effacement, modération et association de liens qui ne sont pas intégrées dans le web 5.5.52. Ce candidat **ne les réintroduit pas**. Le lien Gérer mon compte mène à `/compte` ; la suppression effective du compte web et les contrôles de modération/sécurité des groupes doivent être audités, implémentés si nécessaire, vérifiés en production et documentés avant de proposer une distribution. L'effacement local ne supprime pas le compte web. Aucune affirmation de disponibilité d'un store.
- Revue de sécurité des liens, authentification, modération et appareils physiques (retour au navigateur, session, permissions audio, accès hors ligne, tailles de cibles, accessibilité et mouvement réduit). Les tests fictifs ne prouvent pas ces comportements natifs.
- Politique confidentialité, données collectées, sécurité des mineurs et classification, captures réelles, comptes de revue, conformité et autorisations de l'utilisateur restent à valider séparément. Pas de paiement, compte développeur, annonce, signature, publication ni intégration web serveur sans nouvelle décision explicite.

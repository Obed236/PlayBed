# PlayBed Mobile 0.4 (brouillon, non publié)

Application iOS et Android de PlayBed, sans modification du site en production. Identifiant provisoire : `fr.playbed.app`.

## État réel
- Catalogue de 104 jeux issu du dépôt existant (hors mini-défis archivés).
- 51 jeux client embarqués, utilisables sans réseau après liaison d’un vrai compte, sans publicité ni traçage dans le module local. Mêmes moteurs JavaScript, illustrations et règles que sur le web. Les records sont locaux et ne sont jamais injectés dans les classements serveur.
- Recherche sur toutes les métadonnées embarquées, filtre hors ligne, favoris, historique facultatif des jeux récents, vibrations en option, partage natif et détection de connexion. Catalogue paginé de 24 cartes maximum ; les couvertures SVG originales sont des images locales, chargées à la demande et dédupliquées par empreinte. Les métadonnées sont générées par blocs de 1 000, sans requête réseau distante. Les titres en ligne ouvrent toujours PlayBed dans le navigateur système.
- Les jeux côté serveur, les salons, le classement et le compte ouvrent actuellement playbed.fr dans un navigateur système intégré (SFSafariViewController/Custom Tabs). Ceci préserve l'authentification web, les CSRF, les sessions et le multijoueur existants. Pas de pont natif exposé à du code distant ni de configuration server.url distante. L'accès en ligne n'est **pas encore une intégration native complète**.
- Liaison de compte par vérification à usage unique : un défi SHA-256 est créé sur l'appareil, confirmé via la véritable session PlayBed puis échangé contre le pseudo et une autorisation **locale seulement**, valable sept jours. Aucun mot de passe ni jeton de session web n'est communiqué à l'application. Les jeux locaux et leurs records restent hors classement et sans synchronisation ; les données locales sont effacées en cas de changement de compte ou sur demande dans les réglages. La vérification locale n'est pas une frontière de sécurité serveur. Les parties connectées exigent toujours la vraie session web active.
- Suppression effective du compte depuis l’application ou le profil web, avec mot de passe actuel, CSRF et confirmation irréversible. Voir `docs/account-deletion.md` pour la portée et les limites hors connexion.
- Signalement et blocage de la communication Ludo : écrit et audio, retrait de la liaison vocale, déblocage dans le profil. Ne bloque pas la partie elle-même. Party, L’Imposteur et Action ou Vérité disposent également de contrôles, voir `docs/group-moderation.md`.
- Pas de notifications push ni de configuration publicitaire. Les annonces restent désactivées. Pas de compte développeur créé, de signature ni de soumission.

## Construire
Depuis la racine du dépôt, dans un environnement Python avec `requirements.lock` et `mobile/requirements-dev.txt` installés :
```sh
cd mobile
npm ci
npm run build
npx cap add android
npx cap add ios
python3 prepare_native.py
npx cap sync
```
Le dossier www et les projets natifs sont générés à partir des fichiers suivis ; ne pas les modifier comme source de vérité. Les répertoires Android et iOS n'ont besoin d'être ajoutés qu'une seule fois. La génération n'accède pas à la base de production.

Android : SDK 36 et JDK 21, `cd android && ./gradlew assembleDebug`. Pour iOS : macOS, Xcode, `npx cap open ios` ou build simulateur. La signature de distribution requiert les comptes du propriétaire.

Test local : depuis mobile, `python3 -m playwright install chromium`, puis `node --test test_catalogue.mjs test_privacy.mjs test_room_links.mjs`, `python3 test_web.py`, `python3 test_room_links_browser.py` et `python3 test_catalogue_scale.py`. Le serveur local n'utilise que les fichiers embarqués et bloque toutes les requêtes externes.

## Avant la publication
1. La branche inclut de nouvelles routes serveur non déployées : après validation distincte, publier et vérifier d’abord le serveur. Construire et tester les paquets sur un vrai iPhone et un vrai Android, notamment le retour du navigateur intégré, l'authentification, les invitations et les permissions audio.
2. Portage progressif des jeux côté serveur vers une interface/app intégrée, en conservant les règles côté serveur et sans exposer de jetons d'authentification aux scripts distants. La navigation sécurisée par lien d’invitation est préparée ; les associations Universal Links/App Links officielles et les notifications APNs/FCM nécessitent encore des identifiants de signature, une vérification réelle et, pour les notifications, le consentement.
3. Vérifier en production l’effacement et la politique des sauvegardes, valider la modération des jeux de groupe et préparer un mécanisme de sécurité pour les utilisateurs mineurs. Vérifier également l'intégralité des jeux et de leurs contenus au regard des critères d'âge.
4. Mettre à jour la politique de confidentialité, les fiches de collecte Apple et Google, la classification et les métadonnées. Préparer captures réelles, compte de revue/test et instructions d'accès, sans données personnelles.
5. Les comptes développeurs exigent une vérification d'identité et l'accord du propriétaire. Apple : 99 USD/an (prix local à confirmer), Google : 25 USD une fois (prix local à confirmer), et pour un nouveau compte personnel Google Play, 12 testeurs inscrits en continu à un test fermé 14 jours au moins avant la demande de production. Vérifier le statut de commerçant selon la situation réelle, ne pas déclarer un statut inventé. Aucune publicité ni rémunération avant clarification de la compatibilité avec le titre de séjour étudiant.
6. Faire valider les inscriptions, paiements et la soumission par Obed. La décision des stores n'est pas garantie.

Références : [Apple Review](https://developer.apple.com/app-store/review/guidelines/), [Apple Membership](https://developer.apple.com/programs/enroll/), [Google Play](https://support.google.com/googleplay/android-developer/answer/6112435), [test fermé](https://support.google.com/googleplay/android-developer/answer/14151465), [Capacitor](https://capacitorjs.com/docs).

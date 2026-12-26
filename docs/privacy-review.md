# Revue confidentialité et CGU, 26 décembre 2026

## État et sources

PlayBed est exploité comme projet gratuit ; le compte AdSense est encore en examen et les annonces sont désactivées. Toute monétisation est conditionnée à la clarification du statut juridique du porteur et aux validations applicables. Aucune adresse de domicile ni numéro de téléphone privé n'est ajouté au site. La dérogation LCEN pour l'édition non professionnelle suppose la communication des éléments d'identification au fournisseur d'hébergement : le propriétaire doit vérifier que Render détient ces éléments et faire vérifier son statut si le projet devient professionnel.

Sources officielles : [RGPD, art. 13-22](https://www.cnil.fr/fr/reglement-europeen-protection-donnees/chapitre3), [CNIL information](https://www.cnil.fr/fr/conformite-rgpd-information-des-personnes-et-transparence), [CNIL cookies](https://cnil.fr/fr/cookies-et-autres-traceurs/regles/cookies/FAQ), [LCEN](https://www.legifrance.gouv.fr/codes/article_lc/LEGIARTI000049568614/2026-04-25), [DPA Render](https://render.com/dpa), [CMP Google](https://support.google.com/adsense/answer/13554116), [favicon Google](https://developers.google.com/search/docs/appearance/favicon-in-search?hl=fr).

## Registre simplifié des traitements et critères de conservation

| Traitement | Données et finalité | Base envisagée | Destinataires et conservation |
| --- | --- | --- | --- |
| Compte obligatoire pour jouer, progression | Identifiant public, avatar, empreintes de mot de passe/secours, amitiés, invitations, scores | Service demandé et intérêt légitime de sécurité | Administrateur, profils/amis selon les fonctionnalités, Render ; nécessité du compte et de la progression, revoir les comptes inactifs |
| Session et ancienne identité invitée | Identifiants techniques, protections CSRF, état du jeu ; anciennes preuves de provenance des scores | Service demandé, sécurité | Render ; 24 h par défaut côté serveur, sessions permanentes 8 h, nettoyage opportuniste |
| Salons | Membres, pseudos, identifiants, état de jeu, réponses | Mode de jeu demandé | Participants, serveur ; Party 2h, nombreux jeux 8h d'inactivité, Action ou Vérité 24h, Imposteur 18h |
| Ludo texte et voix | 40 messages, pseudo/date, signalisation WebRTC | Communication volontaire dans le salon | Membres et réseau STUN/TURN si utilisé ; 30 min pour texte, signalisation éphémère, aucun enregistrement audio |
| Défis | Solde, points virtuels, scores, identifiants | Service demandé et intégrité des résultats | Joueurs/serveur ; défis expirés après 72 heures ; résultats et solde aussi longtemps que nécessaires |
| Support et modération | Pseudo si disponible, motif, date, décision, propriétaire technique, réponse | Intérêt légitime, droits légaux le cas échéant | Administrateur et auteur authentifié/session ; nécessité du traitement, du suivi et des obligations, purge des dossiers clos à formaliser |
| Préférences locales | Thème, favoris, records, état du jeu | Fonctionnalités locales demandées | Appareil ; jusqu'à effacement ou remplacement |
| Sécurité | Adresses IP chez l'hébergeur, hachage du compartiment de limitation, journaux | Sécurité, obligation légale éventuelle | Hébergeur et administrateur autorisé ; seuils techniques et durée des journaux à confirmer |
| Publicités et mesure | Aucun outil de mesure tiers chargé, annonces désactivées | Consentement préalable lorsque requis avant activation | Préparer CMP certifiée et vérifier les fournisseurs, finalités, durées et retraits avant toute annonce réelle |

## Correctifs de cette version

- CGU révisées pour les comptes obligatoires, salons et voix, protection des mineurs, signalements, jeux gratuits et absence de mise réelle.
- Politique révisée : responsable, données et finalités, bases, destinataires, transferts, durées ou critères, droits et réclamation CNIL.
- Information au moment de créer un compte ou d'envoyer un message.
- Désactivation du chargement GTM et de son iframe sans JavaScript en attendant un consentement adapté. Les mécanismes de jeux, de compte et de publicité déjà désactivée sont préservés.
- Historique du support propriétaire par compte authentifié ou jeton d'une session invitée : aucun accès par simple pseudo. Les anciens messages sans preuve de propriété sont conservés pour l'administration, mais ne sont pas redistribués automatiquement. Pas de suppression de données existantes par la migration. Les résultats d’anciens invités restent dans les classements publics sous le pseudo historique ; aucun profil actif sans compte. Ils ne sont transférés qu’après authentification avec preuve de la session d’origine.
- Favicon ICO stable reprenant l'identité visuelle existante.

## Vérifications restant à faire pour une conformité durable

- Vérifier les informations déclarées à Render, ses conditions de sous-traitance, la configuration de conservation des journaux et sauvegardes. Formaliser les garanties de transfert et la procédure de droit d'accès.
- Définir les durées précises et les purges pour les comptes inactifs, scores, soldes et demandes traitées. Proposer une revue par date et informer les joueurs avant une éventuelle suppression de compte. Ne pas supprimer arbitrairement l'historique de production. La suppression authentifiée directe est implémentée dans le projet mobile isolé ; vérifier les copies de sauvegarde, durées et obligations avant publication.
- Vérifier tous les mécanismes de signalement et la protection des mineurs, mettre en place blocage/modération des chats et procédure d'incident/violation de données.
- Tester le bandeau Google réellement diffusé, y compris refus, retrait, pas d'annonce sans consentement et compatibilité avec les règles Google ; confirmer les paramètres de l'éditeur et les partenaires. Revoir la présence de jeux à contenu adulte et les restrictions publicitaires sur l'ensemble du site avant d'activer des annonces. En particulier, aucun changement de statut publicitaire dans cette version.
- La procédure de droits doit permettre une réponse même après expiration d'une session invitée. Le propriétaire gagnerait à configurer une adresse de contact dédiée, sans publier un e-mail personnel non autorisé. Répondre aux demandes dans les délais légaux.
- Ce document est une revue technique et de rédaction, non une attestation de conformité juridique.

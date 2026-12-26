# Modération des jeux en ligne (brouillon mobile 0.3)

Cette branche n'est pas publiée. Les jeux PlayBed utilisent déjà un compte joueur obligatoire. Les protections ci-dessous s'appuient exclusivement sur la session authentifiée et les participants du salon, jamais sur une identité fournie par le client.

## Couverture

| Espace | Signalement | Blocage |
| --- | --- | --- |
| PlayBed Party et jeux de classe | Comportement, dessins, devinettes (Mimes / Mot interdit), Petit Bac, affirmations, questions et propositions, mots communs et contributions du téléphone dessiné visibles par le joueur. | Masquage dans les deux sens des contributions libres, sans modification des règles ni des scores. Les prochains salons Party/classe refusent les comptes bloqués entre eux. |
| L'Imposteur | Comportement, message ou indice courant. | Messages masqués et indices remplacés par une indication neutre, même dans une partie en cours. Admission refusée pour les futurs salons incompatibles. |
| Action ou Vérité (classe) | Comportement ou réponse écrite courante. | Masquage des réponses, passage au tour suivant conservé. Admission refusée pour les futures classes incompatibles. |
| Profils et amis | Signalement d'un profil public existant. | Blocage et déblocage, liste dans le compte, demandes d'amis et invitations invisibles/interdites tant que le blocage existe dans l'un des deux sens. Les relations déjà acceptées ne sont pas supprimées automatiquement. |
| Ludo | Déjà implémenté dans la version 0.2 (messages et comportement; aucun enregistrement vocal). | La communication écrite et la signalisation vocale sont filtrées. |
| Jeux de stratégie et cartes sans chat | Les pseudos publics sont signalables depuis leur profil. Aucun nouveau canal de communication n'est ajouté. | Pas de texte libre ni de dessin échangé. Le blocage ne modifie pas les coups, les pions ni les résultats. |

Les pseudos nécessaires au déroulement d'un jeu, les votes et les scores ne disparaissent pas. Un écran partagé physiquement est hors du contrôle de l'application : un contenu projeté par un autre joueur peut rester visible hors de l'appareil personnel. La personne peut quitter le salon.

## Protections techniques

- Les signalements de contenu reprennent uniquement les données réelles et visibles du serveur. L'identifiant de la contribution, l'auteur, le salon et la manche courante sont validés. Aucune preuve textuelle ni image arbitraire transmise par un client n'est acceptée.
- Les dessins sont des listes de coordonnées numériques bornées. Seul le dessin explicitement signalé est copié dans le signalement; il est rendu sous forme SVG dans l'administration à partir de coordonnées contrôlées. L'utilisateur qui a envoyé le signalement voit son suivi, pas la copie de coordonnées. Aucun jeton de joueur ou donnée audio n'est stocké dans la preuve. Les autres dessins restent soumis à la durée du salon.
- Déduplication des signalements de contribution et des signalements comportementaux par salon; limitation de dix signalements joueurs par jour pour un compte via les nouvelles routes. Les actions de modération sensibles nécessitent le jeton CSRF de session. Les routes de messages/indices/réponses écrites vérifient également ce jeton. L'Imposteur limite le débit de messages et garde au maximum 60 messages par salon (40 visibles).
- Filtre textuel initial, appliqué à l'écriture et à la restitution d'anciens contenus : longueur, contrôles Unicode, liens, adresses e-mail, numéros ressemblant à des coordonnées téléphoniques, quelques insultes ciblées et menaces explicites. Le filtre vise à réduire les abus courants; il ne prétend pas détecter tous les comportements, toutes les langues ou les variantes de contournement. Les dessins sont bornés techniquement, pas analysés sémantiquement.
- Le serveur masque les contenus bloqués avant sérialisation JSON ou rendu HTML. Les états de partie restent inchangés. Le statut de masquage se rafraîchit lors des interrogations habituelles de l'état du salon.
- Les signalements sont exclusivement accessibles aux administrateurs autorisés et à leur auteur selon les règles de support existantes. Aucune sanction automatique ni suppression de compte n'est déclenchée par le simple signalement.

## Avant la distribution

Faire fonctionner la modération humaine : consulter régulièrement la file, documenter des délais et une procédure de retrait/sanction et d'appel, conserver uniquement les preuves nécessaires, vérifier la purge des salons expirés et des signalements, maintenir le filtre multilingue et les mécanismes de sécurité des utilisateurs mineurs. Le caractère adulte des niveaux Osé/Très osé d'Action ou Vérité et l'âge actuellement autodéclaré demandent une évaluation spécifique; un contrôle d'âge et/ou une restriction des contenus pourra être nécessaire selon les exigences des stores. La présence d'un formulaire de signalement ne garantit pas l'acceptation Apple/Google.

Contrôles locaux : `python -m unittest discover -s tests` et `PYTHONPATH=. python tests/group_moderation_browser.py` (Chromium Playwright). Les essais sont réalisés avec des comptes fictifs et une base jetable, pas sur les comptes réels. Prévoir une validation séparée sur appareils iPhone/Android et sur le futur serveur approuvé.

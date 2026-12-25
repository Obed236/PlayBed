# Publicités PlayBed

Le compte AdSense déjà associé au domaine est conservé. Le fichier public
`/ads.txt` et la balise de vérification restent accessibles sans annonce.
Ne pas créer un second compte.

## Avant d'activer les annonces

1. Dans [AdSense, Sites](https://adsense.google.com/adsense/), vérifier que
   playbed.fr est prêt, que son fichier ads.txt est autorisé et terminer les
   éventuelles étapes de compte. Si Google demande des corrections, traiter
   le motif exact puis demander un nouvel examen. L'intégration ne garantit
   ni l'approbation du site ni un montant de revenus.
2. Désactiver les annonces automatiques (ancres, vignettes, interstitiels,
   multiplex automatiques et remplissage des emplacements vides compris).
   Vérifier également l'absence de balises publicitaires dans GTM. Cette
   version est conçue exclusivement pour deux emplacements manuels au sein
   du contenu public : un par page, sans annonce pendant une partie.
3. Publier le message européen de la CMP Google certifiée avec trois
   choix clairement accessibles (accepter, refuser, gérer). Vérifier que la
   CMP est bien disponible avec l'AdSense du site et que le retrait fonctionne.
   Laisser le stockage publicitaire, la personnalisation et la mesure
   refusés par défaut. Ne pas personnaliser les annonces à partir des profils
   PlayBed ; configurer les protections d'audience et catégories sensibles
   appropriées au public familial dans AdSense.
4. Créer deux blocs Display responsifs dans Ads > Par bloc d'annonces,
   par ex. `PlayBed - Accueil` et `PlayBed - Catalogue`.
   Récupérer uniquement leurs identifiants numériques `data-ad-slot`.
   [Documentation Google](https://support.google.com/adsense/answer/9274025).
5. Configurer les variables suivantes sur Render, après validation :
   - `PLAYBED_ADSENSE_HOME_SLOT` : identifiant numérique à dix chiffres
   - `PLAYBED_ADSENSE_CATALOG_SLOT` : identifiant numérique à dix chiffres
   - `PLAYBED_ADSENSE_ENABLED=1` : seulement après étapes 1–4 et vérifications.
   Sans activation explicite ou avec des identifiants invalides, rien n'est
   affiché. Il est possible d'activer un seul emplacement à la fois.

## Contrôles en production

Tester l'arrivée sans consentement, le refus, l'accord et le retrait sur un
navigateur neuf en France. Toute demande du bloc est suspendue jusqu'à
réception d'un signal TCF autorisant le stockage et Google, ou d'un signal
indiquant que le RGPD ne s'applique pas. Google reste responsable de
l'application des autres signaux transmis par la CMP.
Vérifier absence de débordement à 320/390 px et sur bureau, absence
d'affichage dans les parties/salons/comptes, et pas de bloc vide après
réponse « unfilled ». Ne jamais cliquer sur ses propres publicités, ne pas
fabriquer de clics ou d'impressions. Les tests utilisent uniquement des
doubles du fournisseur, sans requêtes publicitaires réelles.

Les scripts restent soumis à la CSP à nonce existante. Ne pas désactiver la
CSP pour corriger un problème publicitaire ; diagnostiquer les violations
réelles et limiter tout ajustement au strict nécessaire.
Pour couper la diffusion, retirer `PLAYBED_ADSENSE_ENABLED=1`. Les jeux,
les données et la vérification du domaine restent indépendants.

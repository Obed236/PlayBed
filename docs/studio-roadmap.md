# Campagne PlayBed : chaîne de publication

## État de départ du 26 décembre 2026

La version 5.5.8 documente 74 titres autonomes, 26 jeux Party et six mini-défis hors catalogue. La branche v4.1 Ludo est déjà incluse dans main. Un chantier mobile séparé est en cours (PR 63) et ne doit pas être écrasé.

## En cours : Studio v0.1

- Préflight hors ligne, manifeste, inventaire reproductible et refus des collisions.
- Premier jeu original en quarantaine : Courrier des îles.
- Tests structurels, règles exhaustives sur les trois missions et parcours navigateur automatisé.

## Ordre des prochains lots

1. Vérifier la CI du pilote et introduire le registre des jeux internes sans casser les parcours existants. Faire évoluer les tests du nombre exact de titres pour préserver les 100 entrées historiques tout en permettant de nouvelles entrées.
2. Isoler l'exécution des jeux et définir les contrôles de publication : revue de code, tests de mécaniques, mobile, clavier, performances, absence de suivi, droits d'utilisation et retrait rapide.
3. Développer PlayBed Originals et Studios par lots de jeux réellement différents ; une série de niveaux, des couleurs ou des variantes mineures ne doivent pas être comptées comme des titres distincts.
4. Mettre en place PlayBed Creator, un espace distinct du profil existant /createur, avec soumissions authentifiées, historique, revue et modération. Aucun code envoyé par un tiers ne doit s'exécuter sur le serveur applicatif.
5. PlayBed Classics et Publishing : ajouter uniquement des titres ou ressources autorisés, avec provenance, attribution, licence vérifiée et mécanisme de retrait. Aucun contrat, rémunération, dépense ou inscription payante sans accord.
6. Rendre le catalogue évolutif : pagination côté serveur, index de recherche, filtres, cache et recommandations respectueuses de la vie privée.
7. Étendre Party, tournois, social et applications mobiles après vérification des chantiers existants.

## Critères de livraison

- CI verte pour le commit réellement prévu, santé du service, sauvegarde vérifiée et procédure de retour arrière avant fusion ou livraison en production.
- Aucun changement non testé, aucune publication automatique d'une soumission, aucune dépense.
- Compter séparément jeux documentés, candidats, jeux testés, jeux intégrés et jeux déployés.
- Cadence cible de 100 jeux distincts par heure sur 14 jours (33 600), non garantie. Ne jamais produire de doublons ou de faux jeux pour atteindre le chiffre.

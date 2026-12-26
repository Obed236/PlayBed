# Rattachement de scores historiques

Le classement affiche les anciens résultats publics avec un repère Historique. Ils ne constituent pas des comptes actifs. Les inscriptions et connexions ne rattachent automatiquement que les scores que l’ancienne session permet de vérifier.

Lorsque le propriétaire de la plateforme a explicitement confirmé l’identité et les résultats exacts à rattacher, une opération administrative ponctuelle peut être préparée. La configuration de service `PLAYBED_LEGACY_SCORE_TRANSFER` contient un objet JSON avec les clés `id`, `source`, `target`, `count` et `points`. Aucun transfert n’est effectué sans cette configuration ; un simple nom identique ne suffit jamais.

La source est le pseudo historique exact et la cible son compte existant, non bloqué, normalisé. Les nombres de lignes et de points doivent correspondre à la confirmation avant mise à jour. Une transaction unique enregistre le rattachement et conserve l’identifiant de transfert sur les lignes existantes, ainsi que l’ancienne preuve de session lorsque présente. Un identifiant déjà utilisé ne peut pas être appliqué une deuxième fois.

Après la publication de la version compatible, remettre la configuration à vide après confirmation du journal privé `LEGACY_SCORE_TRANSFER_DONE` et de la vérification des totaux. En cas de refus, ne pas modifier la portée automatique ; revoir les résultats avec le propriétaire. Aucun mot de passe, compte, ni autre pseudo n’est changé.

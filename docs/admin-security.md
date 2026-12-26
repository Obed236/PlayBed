# Compte administrateur principal

Le compte principal garde son identifiant `PLAYBED_ADMIN_USERNAME`. Un hachage explicite fourni via `PLAYBED_ADMIN_PASSWORD_HASH` reste prioritaire. Sinon, au démarrage, le secret historique est transformé localement par Werkzeug en hachage scrypt salé ; seule l'empreinte est enregistrée dans la table dédiée `primary_admin_credential`. Les autres comptes et leurs droits sont inchangés.

## Migration d’un déploiement historique

1. Déployer la version qui contient la migration de schéma 012. Conserver temporairement la variable historique.
2. Attendre le déploiement opérationnel et la ligne de journal `PRIMARY_ADMIN_CREDENTIAL_READY source=database_scrypt legacy_env=present`. Cette ligne n'est émise qu'après validation du hachage et commit de sa transaction. Aucune valeur secrète n'est journalisée.
3. Vider ou retirer le secret historique `PLAYBED_ADMIN_PASSWORD` sur le service sans modifier les autres variables et redéployer.
4. Vérifier la disponibilité du service et la ligne `PRIMARY_ADMIN_CREDENTIAL_READY source=database_scrypt legacy_env=absent`. Le mot de passe déjà connu par le propriétaire ne change pas.

Ne pas revenir à une version antérieure à la migration sans configurer préalablement un hachage explicite dans Render : elle ne saura pas utiliser l'empreinte persistée. Si une réinitialisation est nécessaire, utiliser un nouveau mot de passe fort, générer son hachage scrypt hors ligne, renseigner uniquement `PLAYBED_ADMIN_PASSWORD_HASH` et conserver son mot de passe dans le gestionnaire de mots de passe. Ne jamais copier d'empreinte ou de mot de passe dans les journaux ni le dépôt.

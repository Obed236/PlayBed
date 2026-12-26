# Skate des dunes : revue indépendante du candidat

Jeu d'arcade local de contrôle de trajectoire, trois parcours et une seule création. Les colonnes, hauteurs et impulsions sont des unités fictives ; ce n'est pas une simulation ni un conseil de pratique du skate réel. Pas de score serveur, de requête distante, d'audio ou de ressource tierce.

## Validation

- Source et empreintes de soumission inspectées avant exécution. Le moteur balaye toutes les colonnes traversées à chaque commande. Chaque zone ne peut être créditée que par un atterrissage en descente, jamais par un contact ascendant ou un simple passage au sol. Les positions terminales sont cohérentes avec le dernier point effectivement balayé, y compris rocher, dune et réception trop rapide. Les anciennes trois solutions restent valides.
- Oracle indépendant à numérateurs entiers : 36 292 états et 83 002 transitions comparés, 149 états gagnants, immuabilité, progression bornée par la limite du parcours, sept types de défaite, refus d'un deuxième saut en l'air, masque des zones monotone et fin de partie bloquée. Régressions contrôlées : même à vitesse 3, le rocher intermédiaire arrête le trajet ; un vrai contact tangent en montant reste en vol sans valider une zone.
- Trajectoires optimales physiquement distinctes (commandes équivalentes quand la vitesse est bloquée dédupliquées) : Dune d'ambre, 1 en 9 coups sur 24 ; Crête solaire, 26 en 14 sur 28 ; Mer de sable, 17 en 14 sur 33. D'autres routes plus longues restent possibles.
- Piste et interface affinées : caméra avec segment balayé animé, y compris sommet et chute basse, sans raccourci de rendu entre deux points. Le masque et le ratio exact de la carte empêchent tout aperçu supplémentaire aux grandes largeurs. Les coordonnées entières ou fractionnaires affichées sont celles du moteur. Prévision du prochain coup facultative, progression native, zones numérotées avec statut textuel, obstacles groupés par colonnes, focus après pause et remise à zéro, annonce atomique, préférence de mouvement réduit y compris en cours de jeu. Aucun style dynamique inline ni accès réseau.
- Chromium en bac à sable activé, serveur HTTP de boucle locale uniquement, dimensions 320, 390, 430 et 1280 px. Trois victoires réelles, obstacles intermédiaires, creux, sommet, contact en montée, zones, pause/reprise et clavier/tactile. Les défaites par réception, mauvaise arrivée, zone manquée, dune et limite sont aussi jouées dans le navigateur. Aucun appel réseau externe.
- Illustration vectorielle originale conservée (attributs décoratifs adaptés au catalogue uniquement). Rasterisée dans Chromium à 320 × 180 puis comparée aux 129 illustrations du catalogue et archives au point de départ. Aucun doublon exact, écart RGB moyen minimal 45,59/255, aucune ressource externe.

```sh
node tests/skate_des_dunes_logic.cjs
python -m unittest discover -s tests -p test_skate_des_dunes.py -v
python tests/skate_des_dunes_browser.py
```

Tests sur Chromium émulé, pas sur appareil physique ou Safari natif. Prévalidation uniquement : `preflight-only`, `publication_allowed: false`. Le registre et le déploiement restent une décision séparée ; aucun titre additionnel par parcours.

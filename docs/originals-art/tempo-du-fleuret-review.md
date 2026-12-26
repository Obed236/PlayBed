# Tempo du fleuret : revue indépendante du candidat

Jeu de sport abstrait et local, inspiré par l'escrime mais sans règlement officiel. Un seul duel, cinq choix simultanés, distance de 1 à 4, initiative et récupération. Premier à cinq points fictifs, ou meilleur score à la limite des 24 échanges. Le robot ne reçoit que l'état public avant la commande et l'historique des choix déjà révélés. Aucun conseil de pratique sportive réelle, aucun score serveur ni ressource externe.

## Validation

- Moteur conservé à l'identique depuis la soumission 9a67459c04b436687f8f638705a95ac77c7f1143 : oracle indépendant avec table des touches, mouvement, initiative et récupération, 17 485 états et 322 316 transitions atteignables. Symétrie complète entre les deux joueurs ; fins à cinq points, à la limite, victoire, défaite et égalité, et états terminaux bloqués. Test des commandes illégales et absence de mutation.
- 300 graines de test de la politique initiale : 61 victoires sur 300 sans lecture et 190 sur 300 avec lecture de l'état. Nouvelle simulation utilisant une source aléatoire indépendante de la graine du robot sur 512 graines : 110 victoires, 336 défaites, 66 égalités sans lecture ; 326 victoires, 129 défaites, 57 égalités avec une politique déterministe basée sur l'état public. La graine avance exactement une fois par commande légale, l'historique ne change que pour cette commande, et l'action du robot reste identique pour tous les choix humains possibles au même état avant échange. Ces résultats sont une mesure de simulation, pas une garantie du résultat d'un joueur.
- Piste et interface clarifiées : distance graduée, initiative, récupération individuelle, choix des deux joueurs révélés ensemble, résultat visible et annonce atomique contenant le choix du robot, le score et les repères utiles. Réactions abstraites propres à chaque commande, anciennes animations annulées à l'échange suivant ou à la remise à zéro, mouvement réduit respecté même en cours de jeu. Aucun style inline dynamique, aucun stockage ni appel réseau.
- Tests Chromium sandbox activé, sur serveur local uniquement, dimensions 320, 390, 430 et 1280 px. Victoire à cinq, défaite à la limite, égalité, verrouillage des commandes en fin de partie, remise à zéro, vraies touches et pressions tactiles, respect de la politique CSP et du mouvement réduit.
- Illustration vectorielle originale conservée ; seuls les attributs de présentation décorative et d'accessibilité ont été adaptés. Raster Chromium à 320 × 180 comparé aux 124 illustrations du catalogue et archives au point de départ : aucun doublon exact, écart RGB moyen minimal 35,79/255. SVG sans image externe, script, lien ni ressource distante.

```sh
node tests/tempo_du_fleuret_logic.cjs
python -m unittest discover -s tests -p test_tempo_du_fleuret.py -v
python tests/tempo_du_fleuret_browser.py
```

Prévalidation locale uniquement, sur navigateur émulé. Pas de test physique iPhone/Safari ou Android. Le paquet reste en quarantaine (`preflight-only`, `publication_allowed: false`) jusqu'à revue distincte du registre et du déploiement. Aucun titre fictif supplémentaire : ce duel forme une création unique.

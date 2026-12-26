# Catalogue mobile, brouillon 0.4

Les 104 titres réels de PlayBed 5.5.10 sont référencés, dont 51 jeux vérifiés hors ligne. Courrier des îles, Reflets polaires, Forge des marées et Orbite fugace sont disponibles via les routes web canoniques, pas hors ligne. Les jeux d’essai du benchmark sont uniquement des métadonnées temporaires, jamais exportées dans `www`, ni ajoutées au catalogue publié.

## Architecture

- `catalogue_export.py` produit un ordre stable, sans doublons, et des blocs locaux de 1 000 métadonnées. Le manifeste `catalogue.json` conserve l’inventaire réel et la liste hors ligne. Un bloc absent ou invalide rend une erreur explicite plutôt qu’un catalogue partiel trompeur.
- Les couvertures sont extraites uniquement des templates du dépôt, dédupliquées par empreinte et chargées comme images SVG locales ; pas de SVG inline ni de contexte Flask recalculé par couverture. Aucun code distant dans le WebView.
- Les 24 cartes visibles sont reconstruites par pagination ; recherche insensible aux accents sur nom, catégorie, slug et description, index en mémoire par pseudo-identifiant, et favoris/récents accessibles même quand un jeu se trouve sur une autre page. Les textes sont affectés avec `textContent` et les identifiants et les destinations URL sont vérifiés (seuls `/start/<slug>` et le salon Party correspondant sont admis). Retour et navigation préservent les mécanismes de compte existants.
- Les 51 jeux hors ligne sont la liste d’autorisation préexistante. Les nouveaux jeux restent en ligne jusqu’à audit séparé. Le navigateur système ouvre la destination HTTPS canonique ; pas de jeton web ni de pont natif exposé à une page distante.

## Mesures locales (Chromium, 320/390 px)

Les chiffres sont des observations en environnement de développement, pas une promesse sur téléphone physique. L’ensemble des métadonnées reste en mémoire pour que la recherche fonctionne sans Internet. Les temps incluent l’ouverture du document et la première grille ; ils ne mesurent ni un démarrage iOS natif ni une connexion de production.

| Entrées | HTML initial | Métadonnées non compressées | Blocs | Nœuds DOM initiaux | Ouverture (320/390 px) | Recherche cible finale |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 104 (réelles) | 6,47 ko | 24,93 ko | 1 | 339 | 219 / 187 ms | 29 / 31 ms |
| 1 000 | 6,47 ko | 270 ko | 1 | 339 | 225 / 136 ms | 21 / 17 ms |
| 10 000 | 6,95 ko | 2,75 Mo | 10 | 348 | 403 / 307 ms | 18 / 20 ms |
| 33 600 | 8,22 ko | 9,28 Mo | 34 | 372 | 586 / 554 ms | 22 / 24 ms |

Le build réel embarque 104 fichiers SVG, 51 pages de jeux et 14 scripts de jeux. Le contenu réel généré dans `www` compte 218 fichiers et 1 011 362 octets (avant empaquetage natif). Les mesures de taille ci-dessus concernent les métadonnées et le document, pas les couvertures futures distinctes.

Le reste du DOM ne croît pas avec le nombre de jeux : les 33 scripts supplémentaires correspondent aux blocs de métadonnées. À 33 600 références, il faudra encore vérifier le coût mémoire, le temps de parsing, les tailles des couvertures uniques ainsi que le démarrage sur des appareils physiques d’entrée de gamme. Les titres futurs ne sont ni fabriqués ni approuvés par ce test.

Exécuter `python test_catalogue_scale.py` après le build ; le test vérifie les pages, le focus clavier, la recherche d’un titre en fin de catalogue, les favoris, le filtre hors ligne, le refus de navigation sans réseau et l’absence de requête externe. Le test standard ouvre les 51 jeux client embarqués, contrôle la liaison, le consentement, les réglages, les favoris et les récents.

# Catalogue paginé

Le catalogue public contient 36 cartes par page. Les paramètres GET
`q` (80 caractères), `category`, `mode`, `page` et `collection` restent
partageables et fonctionnent sans JavaScript. Les pages de la liste complète
ont chacune leur URL canonique; les combinaisons de filtres et les mini-défis
portent `noindex,follow`. Les titres et leurs liens ne sont pas modifiés.
Le catalogue de 101 jeux conserve son ordre et reste découvrable sur trois
pages.

La sélection parcourt les métadonnées une seule fois sans liste de résultats
complète, sans grand dictionnaire copié ni calcul quadratique d'ordre.
L'accueil n'embarque plus les métadonnées de tous les titres dans le DOM.
Les favoris (20) et jeux récents (6) restent dans le stockage local ; un
appel JSON borné permet de retrouver les liens de titres absents de la page.
Seuls leurs identifiants publics sont transmis dans le corps de la requête.
La réponse est privée et non mise en cache; aucun historique n'est enregistré
par cet endpoint.

## Mesure locale

Commande reproductible: `PYTHONPATH=. python scripts/benchmark_catalogue.py`.
Chaque taille est mesurée dans un processus neuf, SQLite temporaire et
métadonnées fictives, sans créer ni publier de jeux. 101 titres réels restent
dans le catalogue; le reste des entrées est synthétique.

| Nombre de fiches | /jeux, premier appel | HTML | RSS maximal du scénario |
|---:|---:|---:|---:|
| 101 | 0,309 s | 130 241 o | 48,35 Mio |
| 1 000 | 0,326 s | 130 313 o | 48,64 Mio |
| 10 000 | 0,588 s | 130 318 o | 53,24 Mio |
| 33 600 | 0,358 s | 130 318 o | 65,18 Mio |

Pour 33 600 fiches: page 2 à 0,030 s (164 549 o), recherche parmi toutes les
fiches à 0,284 s (78 717 o), accueil à 0,050 s (99 582 o).
Mesures locales ponctuelles, pas garanties de service ni test de charge.
Les métadonnées synthétiques ne sont pas des jeux fonctionnels. À cette
échelle réelle, un index de catalogue persistant, les coûts de publication
et le trafic concurrent devront être mesurés séparément. Le filtrage actuel
est linéaire et la mémoire des métadonnées reste proportionnelle au catalogue.

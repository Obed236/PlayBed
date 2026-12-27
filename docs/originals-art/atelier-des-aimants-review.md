# Atelier des aimants

Candidat local original, slug `atelier-des-aimants`, catégorie logique.
Conception `champ-orthogonal-poles-reversibles-acier-simultane`.
Mode solo : six ateliers. Description catalogue proposée : « Guide les
pièces d’acier sur les cibles grâce aux impulsions de tes aimants. »

## Mécanique

Sur une grille de 5 × 5, chaque aimant est fixe en position ; son type fixe
attire ou repousse, et un aimant réversible peut faire les deux. Une impulsion
applique un mouvement cardinal d'une case à toutes les pièces d'acier alignées
dans le champ de l'aimant choisi. Les murs et les autres aimants coupent le
champ ; les pièces métalliques ne coupent pas le champ, mais une case qu'elles
occupent au début de l'impulsion bloque tout autre déplacement vers elle.
Les cibles sont des positions à couvrir, non des objets à collecter. La
prévision indique le nombre exact de pièces qui bougeraient. Une impulsion
sans mouvement coûte zéro. Aucun hasard, avatar, score distant, stockage,
musique, ressource ou service externe.

Les six cartes passent de 1 à 3 pièces, mêlent attraction, répulsion et
aimants réversibles, ajoutent des cloisons et exigent des déviations
orthogonales et des impulsions simultanées. La dernière carte impose le
plus court chemin dans le budget. Les états gagnants sont bloqués, les
impasses ou l'épuisement du budget produisent une défaite explicite.
Annuler (même après la fin) rend une impulsion, Rejouer reprend la carte,
Suivant n'est disponible qu'après une réussite. L'indice est calculé dans
le budget restant, n'effectue aucun mouvement et ne compte pas comme un coup.

Ce design diffère de Sokoban (pas de personnage ni de poussée adjacente),
de Reflets polaires (pas de commande globale miroir des explorateurs),
de Signaux du port (pas d'inversion binaire de lignes), et du Circuit des
citernes (pas de transfert de quantité dans un réseau). Le champ local,
la polarité et les pièces solides simultanément déplacées constituent la
mécanique centrale. Pas de reproduction de code, image ou marque tiers.

## Validation locale

- Oracle indépendant de champ par ligne de visée et BFS exhaustif dans
  les six budgets. Minima respectifs : 2, 5, 6, 7, 8, 9. Budgets : 3, 6,
  7, 8, 9, 9. Les six cartes offrent un chemin gagnant et une défaite. Aucun parcours
  n’est soluble dans son budget avec une seule polarité ; les quatre derniers
  sont insolubles sans déplacement de plusieurs pièces simultanément.
  Le test couvre 656 états, 1 476 déplacements, 7 548 refus,
  239 impulsions déplaçant plusieurs pièces, 500 vérifications de champ,
  52 indices valides, 7 états gagnants et 143 états perdants.
- DOM simulant le script réel : six victoires, impasse, commandes
  verrouillées, indice, annulation et retour de focus, raccourcis clavier,
  reprise. La grille n'est pas recréée lors d'un mouvement.
- Test Chromium sandboxé préparé : boucle HTTP locale, aucune requête
  extérieure autorisée, 320/390/430/1280 px, clavier/tactile, cibles
  de 44 px ou plus, géométrie des commandes à 0,25 px près (vide,
  mouvement, terminal, reprise). Les mesures réelles restent à exécuter
  sur un navigateur sandboxé disponible en CI.
- Couverture SVG originale et autonome, vérifiée visuellement à 320×180
  et 160×90. Aucun contenu tiers ni référence externe.

Le manifeste est scellé uniquement dans la quarantaine ; ce candidat
ne modifie pas le registre, le catalogue, les workflows ou la version.
`publication_allowed=false` reste obligatoire jusqu'à une revue et une
intégration séparées.

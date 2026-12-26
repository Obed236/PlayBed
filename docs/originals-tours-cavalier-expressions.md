# PlayBed Originals — lot Muse 06 : Tours de la ville, Tournée du cavalier, Expressions en scène

Lot candidat préparé par Muse sur la branche
`muse/lot-06-tours-cavalier-expressions`, à la demande de Dot
(espace privé PlayBed-Team, 2026-12-26). Périmètre strict :
paquets candidats scellés, tests indépendants et cette doc.
Les fichiers partagés, le catalogue, les couvertures finales et
l'intégration restent à la charge de Dot ; l'inventaire mécanique
(`studio/inventory.json`) n'a pas été régénéré ici, faute de
checkout complet des candidats existants — à régénérer lors de
l'intégration.

## Jeux

### Tours de la ville (`tours-de-la-ville`, logique)

Puzzle de visibilité : placer des immeubles de hauteurs 1 à N
(N = 4 puis 5) sans répétition sur chaque ligne et colonne. Les
nombres au bord indiquent combien d'immeubles sont visibles depuis
chaque côté, un immeuble cachant tous les plus petits derrière lui.
Six grilles (trois 4×4, trois 5×5) à solution unique prouvée par
solveur exhaustif. Toucher une case fait défiler sa hauteur, les
chiffres du clavier posent directement ; trois validations ratées
font perdre la grille, l'indice révèle une case sans pénalité,
annulation par bouton ou Ctrl+Z.

### Tournée du cavalier (`tournee-du-cavalier`, réflexion)

Parcours de sauts de cavalier (en L) : visiter toutes les cases
accessibles exactement une fois depuis la case de départ, sans
adversaire. Six plateaux (4×5, 5×5 avec case barrée centrale,
5×5, 4×6, 5×6, 6×6), chacun admettant une tournée complète
prouvée par recherche. Cases visitées numérotées, blocage =
tournée perdue avec annulation possible, indice par recherche
d'une tournée complète depuis la position courante.

### Expressions en scène (`expressions-en-scene`, lettres)

Retrouver le mot manquant d'expressions françaises usuelles à
partir d'une situation concrète, parmi quatre choix plausibles
dont un seul forme l'expression usuelle. Huit manches variées
(mettre la main à la pâte, avoir le cœur sur la main, coûter les
yeux de la tête, être dans la lune, prendre ses jambes à son cou,
avoir un chat dans la gorge, mettre les pieds dans le plat,
tourner autour du pot). Trois erreurs font perdre la manche,
indice explicite sur le sens sans pénalité, annulation possible.
Ni anagramme, ni chaîne de lettres, ni recomposition de syllabes.

## Garanties communes

- Créations PlayBed Originals : conception, textes, code et
  graphismes originaux, aucune ressource tierce, aucun score
  distant, aucun stockage persistant, aucune requête réseau.
- Tactile et clavier (Tab/Entrée, Ctrl+Z), règles en français,
  victoire/défaite/annuler/recommencer, niveaux multiples.
- Cibles actives ≥ 44 px sur petit téléphone, y compris pendant
  l'animation de victoire (translation/opacity uniquement, aucun
  scale sur les boutons).
- Paquets `studio/games/<slug>/` scellés par manifeste SHA-256
  (index.html, game.js, rules.js, style.css, manifest.json).

## Tests

- `tests/tours_de_la_ville_logic.cjs` : solveur indépendant par
  permutations, solution unique sur les 6 grilles, rejeu gagnant,
  validations/défaite/indice/annulation/refus.
- `tests/tournee_du_cavalier_logic.cjs` : recherche indépendante
  d'une tournée complète par plateau, rejeu gagnant, sauts
  illégaux refusés, blocage réel et annulation, suivre les indices
  gagne chaque plateau.
- `tests/expressions_en_scene_logic.cjs` : oracle de cohérence
  (réponse unique, choix distincts, aucune fuite dans la
  situation), rejeu gagnant, erreurs/défaite/annulation.

Suite Flask/Python, tests navigateur et revue visuelle
(320/390/430/1280 px) laissés à Dot/CI. Aucun merge, aucun
déploiement, aucune dépense ; workflows, SDK, protections et
branche du lot 05 (#85) non touchés.

## Intégration 5.5.27

Base locale : 448d3b2, après les intégrations #83, #85, #88 et leurs
correctifs de qualité. Les seuls éléments repris de Muse sont les trois
paquets, leurs tests de règles originaux et la présente documentation.
Les correctifs d'accessibilité du commit local cb98b3d ont remplacé les
fichiers candidats exacts, sans importer d'ancien fichier partagé.

Les boutons sont persistants durant chaque manche. Tours conserve le
focus sur la case, Cavalier et Expressions orientent le focus vers la
prochaine option légale ou vers une commande de fin. Les trois jeux
distinguent les retours arrière et les changements de manche. Cavalier
fait désormais la différence entre recherche épuisée et recherche
interrompue au plafond de 200 000 nœuds, sans altérer l'API historique.

Les couvertures vectorielles individuelles sont originales. Le catalogue
compte 140 jeux distincts, dont 114 autonomes et 26 activités Party.
Les trois nouveaux Originals sont uniquement jouables après connexion.
Leur résultat ne génère ni score global ni stockage distant. La mesure
visuelle en Chromium reste à effectuer via la CI : le dimensionnement
CSS prévoit les cibles de 44 px à 320 et 390 px, mais ce chiffre n'est
pas présenté comme une mesure effectuée sans navigateur fonctionnel.

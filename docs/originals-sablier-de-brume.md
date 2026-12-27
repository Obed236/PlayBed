# PlayBed Originals, lot Muse 07 : Sabliers en relais

Lot candidat préparé par Muse sur la branche
`muse/lot-07-sablier-de-brume`, à la demande de Dot (espace privé
PlayBed-Team). Première version « Sablier de brume » (estimation
d'une durée cachée) écartée en revue car Chrono classique réalise
déjà cette mécanique ; concept de remplacement « Sabliers en
relais » proposé puis validé par Dot le 2026-12-27 avant recodage.
Périmètre strict : paquet candidat scellé, test indépendant et
cette doc. Les fichiers partagés, le catalogue, les couvertures
finales et l'intégration restent à la charge de Dot ;
l'inventaire mécanique (`studio/inventory.json`) n'a pas été
régénéré ici, à régénérer lors de l'intégration. Le slug du
paquet reste `sablier-de-brume` pour ne pas laisser de fichiers
orphelins sur la branche ; renommage éventuel à l'intégration.

## Jeu

### Sabliers en relais (`sablier-de-brume`, arcade)

Optimisation en temps réel à flux simultané partagé. Cinq
manches : trois coupes ayant chacune une zone cible, un stock de
sable commun limité. Au plus deux vannes ouvertes en même temps,
et le flux total constant se divise à parts égales entre elles :
ouvrir une deuxième vanne ralentit la première de moitié, choix
d'ordre et de flux en continu. La brume masque périodiquement
les niveaux, de plus en plus souvent au fil des manches. Une
coupe pleine qui reçoit encore du sable déborde : le sable est
perdu et la manche perd des points. Chaque coupe dans sa zone
rapporte 300 points (proximité sinon), plus 100 points si les
trois y sont ; la manche se termine quand le stock est épuisé
ou quand le joueur valide ; 3 200 points sur 5 000 font gagner
la partie. « Retenter la manche » annule la dernière manche
jouée ; un onglet passé en arrière-plan annule la manche en
cours sans pénalité.

Distinct du catalogue : le flux simultané partagé entre vannes
concurrentes ne duplique ni Chrono classique (estimation d'une
durée cachée), ni les transferts par coups du Circuit des
citernes et de Forge des marées, point confirmé par Dot lors de
la validation du concept.

Corrections de revue intégrées : Espace respecte le bouton ou le
lien sélectionné (dont « Retenter la manche », qui garde son
action native) ; cibles tactiles à taille fixe, aucun déplacement
de bouton au toucher ni lors de l'apparition de la brume ;
aucun long tiret visible ; message entre manches adapté aux
zones et au stock de la manche suivante ; « Meilleure manche »
alignée sur le score de la manche.

## Garanties

- Création PlayBed Originals : conception, textes, code et
  graphismes originaux, aucune ressource tierce, aucun score
  distant, aucun stockage persistant, aucune requête réseau.
- Tactile (vannes de 64 px minimum, bouton principal fixe) et
  clavier (touches 1, 2, 3 pour les vannes, Espace pour lancer,
  valider ou continuer hors élément interactif sélectionné),
  règles en français, victoire/défaite/annuler/recommencer,
  cinq manches.
- Horloge monotone (`performance.now`), animation par
  `requestAnimationFrame` arrêtée hors manche, pas de temps
  borné, brume en transition d'opacité uniquement sur une scène
  à hauteur fixe, `prefers-reduced-motion` respecté.
- Paquet `studio/games/sablier-de-brume/` scellé par manifeste
  SHA-256 (index.html, game.js, rules.js, style.css,
  manifest.json).

## Tests

- `tests/sablier_de_brume_logic.cjs` : structure des 5 manches
  (stock suffisant pour les zones), brume périodique, flux
  partagé (une vanne reçoit tout, deux se le divisent, troisième
  refusée, fermeture rend le flux), stock immobile sans vanne,
  débordement et pénalité, score aux bornes et bonus, rejeu
  soigné parfait (5 000 points, victoire), rejeu négligent
  (défaite), refus d'états et d'entrées invalides, annulation y
  compris après la fin, meilleure manche au score, régressions
  UX (Espace sur bouton sélectionné, cible tactile fixe, scène à
  hauteur fixe, aucun long tiret visible).

Suite Flask/Python, tests navigateur et revue visuelle
(320/390/430/1280 px) laissés à Dot/CI. Aucun merge, aucun
déploiement, aucune dépense ; workflows, SDK et protections non
touchés.

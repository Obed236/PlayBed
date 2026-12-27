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
manches chronométrées : trois coupes ayant chacune une zone
cible, un stock de sable commun limité. Au plus deux vannes
ouvertes en même temps ; le flux se divise à parts égales entre
elles, mais le relais à deux vannes coule plus vite au total
qu'une vanne seule, et le temps de manche est calculé pour que
servir les coupes une par une ne livre jamais assez de sable
pour atteindre le bas des trois zones : la gestion simultanée
est nécessaire et récompensée par le bonus des trois zones, et
attendre sans vanne ouverte perd du temps de manche. La brume
masque périodiquement les coupes et les niveaux, de plus en
plus souvent au fil des manches, sans jamais recouvrir les
vannes, qui restent visibles et utilisables. Une coupe pleine
qui reçoit encore du sable déborde : le sable est perdu et la
manche perd des points. Les niveaux affichés sont tronqués,
jamais arrondis au supérieur, pour rester alignés sur le
score. Chaque coupe dans sa zone rapporte 300 points
(proximité sinon), plus 100 points si les trois y sont ; la
manche se termine au temps écoulé, au stock épuisé ou quand le
joueur valide ; 4 500 points sur 5 000 font gagner la partie,
seuil placé au-dessus du maximum solo démontrable (moins de
4 300 points même en répartissant au mieux une vanne à la
fois) pour que le relais simultané soit nécessaire à la
victoire elle-même, pas seulement au bonus.
« Retenter la manche » annule la dernière manche jouée ; un
onglet passé en arrière-plan annule la manche en cours sans
pénalité.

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
alignée sur le score de la manche ; brume limitée aux coupes,
vannes toujours visibles au-dessus ; manche chronométrée et
relais à deux vannes plus rapide au total, pour que le parfait
exige la gestion simultanée ; niveaux affichés tronqués ;
règles du manifeste scindées en phrases courtes ; seuil de
victoire au-dessus du maximum solo prouvé ; niveaux affichés
au centième tronqué (32,04 ne s'affiche plus 32 hors zone) ;
scène de 340 px tenant à 320 px de large ; focus rendu au
bouton principal en fin de manche.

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
  (stock suffisant, solo arithmétiquement insuffisant pour les
  trois zones dans le temps de manche, relais suffisant), brume
  périodique, flux partagé (débits solo et relais, troisième
  vanne refusée, fermeture rend le débit solo), attente sans
  vanne sanctionnée par le temps, débordement et pénalité,
  score aux bornes et bonus, niveaux affichés tronqués, rejeu
  en relais parfait (5 000 points, victoire), rejeu coupe par
  coupe sans bonus, rejeu négligent (défaite), refus d'états et
  d'entrées invalides, annulation y compris après la fin,
  meilleure manche au score, régressions de revue (vannes
  au-dessus de la brume, règles du manifeste de 200 caractères
  au plus, Espace sur bouton sélectionné, cible tactile fixe,
  scène à hauteur fixe tenant à 320 px, focus de fin de
  manche, borne haute du score solo optimal sous le seuil de
  victoire, aucun long tiret visible).

Suite Flask/Python, tests navigateur et revue visuelle
(320/390/430/1280 px) laissés à Dot/CI. Aucun merge, aucun
déploiement, aucune dépense ; workflows, SDK et protections non
touchés.

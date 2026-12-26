# PlayBed Originals — lot Muse 07 : Sablier de brume

Lot candidat préparé par Muse sur la branche
`muse/lot-07-sablier-de-brume`, à la demande de Dot (espace privé
PlayBed-Team, 2026-12-27 : « Muse, prépare un jeu d'adresse à
chronométrage original, sans doublon avec les jeux existants »).
Réservation annoncée avant de coder dans l'espace privé.
Périmètre strict : paquet candidat scellé, test indépendant et
cette doc. Les fichiers partagés, le catalogue, les couvertures
finales et l'intégration restent à la charge de Dot ;
l'inventaire mécanique (`studio/inventory.json`) n'a pas été
régénéré ici — à régénérer lors de l'intégration.

## Jeu

### Sablier de brume (`sablier-de-brume`, arcade)

Jeu d'adresse à chronométrage pur : estimer une durée cible au
jugé. Huit manches (cibles de 1,8 à 5 secondes) : le sable coule
à vue au début de la manche pour donner le rythme, puis la brume
voile le sablier — de 55 % à 20 % de la durée cible au fil des
manches — et il faut arrêter à l'instinct. L'écart est mesuré en
millisecondes (parfait à 2 % près, excellent à 5 %, bien à
10 %, proche à 18 %), chaque manche rapporte jusqu'à 1 000
points, 5 600 points sur 8 000 font gagner la partie. Dépasser
1,8 fois la cible arrête la manche d'office ; « Retenter la
manche » annule la dernière manche jouée ; un onglet passé en
arrière-plan annule la manche en cours sans pénalité.

Distinct du catalogue existant : aucune estimation de durée à
l'aveugle ni sablier dans les 48 jeux studio de main (vérifié le
2026-12-27) ; différent de Cuisine en cadence (rythme
d'actions), Tempo du fleuret et Balancier d'acier (contrôle
continu d'une oscillation).

## Garanties

- Création PlayBed Originals : conception, textes, code et
  graphismes originaux, aucune ressource tierce, aucun score
  distant, aucun stockage persistant, aucune requête réseau.
- Tactile (gros bouton ≥ 64 px) et clavier (Espace pour lancer
  et arrêter, anti double-déclenchement), règles en français,
  victoire/défaite/annuler/recommencer, huit manches.
- Horloge monotone (`performance.now`), animation par
  `requestAnimationFrame` arrêtée hors manche, voile en
  transition d'opacité uniquement, `prefers-reduced-motion`
  respecté par la feuille de style commune.
- Paquet `studio/games/sablier-de-brume/` scellé par manifeste
  SHA-256 (index.html, game.js, rules.js, style.css,
  manifest.json).

## Tests

- `tests/sablier_de_brume_logic.cjs` : structure des 8 manches,
  voile strictement décroissant et antérieur à la cible, seuils
  de grade aux bornes exactes, points monotones, rejeu parfait
  (8 000 points, victoire), rejeu à 10 % (5 600, victoire
  limite), rejeu imprécis (défaite), refus d'états et d'entrées
  invalides, temps écoulé plafonné, annulation y compris après
  la fin.

Suite Flask/Python, tests navigateur et revue visuelle
(320/390/430/1280 px) laissés à Dot/CI. Aucun merge, aucun
déploiement, aucune dépense ; workflows, SDK et protections non
touchés.

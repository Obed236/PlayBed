# Élan de corde : revue indépendante du candidat

Le jeu de précision simule un pendule discret, le lâcher tangent puis le vol sous gravité et les accrochages successifs. Les trois parcours font appel à la même mécanique. Ce candidat est un seul jeu, pas trois titres. Aucun changement de règles, de budgets ou de niveaux durant la revue visuelle.

## Vérification

- Oracle géométrique indépendant : 133 856 états et 179 754 transitions atteignables, coordonnées entières reproductibles, captures exclusivement à l'ancrage suivant, pas de raccourci vers la plateforme. L'arrivée valide, la limite de coups, l'ancrage oublié et la sortie du parcours sont contrôlés, ainsi que l'immutabilité et les commandes refusées.
- Nombre de séquences optimales distinctes : atelier 3 en 10 coups sur 24, canyon 2 en 14 sur 34, traversée 26 en 18 sur 45. Les budgets laissent une marge de réflexion sans supprimer les échecs.
- Caméra vérifiée pour un mouvement à gauche de l'origine, une chute sous le parcours et une sortie latérale. L'interruption d'un mouvement par une nouvelle impulsion conserve la trajectoire circulaire du pendule et sa longueur. L'arrivée de l'animation rejoint les coordonnées entières exactes de l'état.
- Prévision de trajectoire lisible sous « Repères de position », ancrage suivant mis en évidence, texte de résultat français, commandes tactiles d'au moins 44 px, raccourcis clavier, focus et préférence de mouvement réduit.
- Illustration originale vectorielle rasterisée à 320 × 180 en Chromium : vérifiée par comparaison avec les 118 couvertures existantes (catalogue et archives). Aucun doublon exact ni ressource externe, différence moyenne RGB avec la plus proche de 26,26/255. SVG sans image incorporée, script ou lien externe.

## Exécution locale

```sh
node tests/elan_de_corde_logic.cjs
python tests/elan_de_corde_browser.py
```

Les quatre dimensions 320, 390, 430 et 1280 px sont émulées dans Chromium ; aucun test sur téléphone physique ni Safari natif, et aucune requête réseau externe. Le paquet reste uniquement en quarantaine (`preflight-only`, `publication_allowed: false`) tant que le registre de publication n'a pas été validé séparément. La revue ne publie ni jeu ni catalogue.

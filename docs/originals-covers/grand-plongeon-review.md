# Grand Plongeon : revue de première partie

Candidat fictif de sport abstrait, sans instruction réelle de plongeon et sans score serveur, récompense ou achat. Un seul titre, trois sauts, jouables en solo ou en duel local à tour de rôle. Les rotations sont des compteurs abstraits de 5, 25 ou 45 degrés par pulsation virtuelle, pas un modèle physique. Les deux derniers choix non allongés retirent chacun 20 points. L'écart est calculé sur la rotation totale (non modulo 360). Exactement 240 points suffisent en solo.

Oracle indépendant par convolution des 14 premiers choix et des neuf combinaisons finales, soit 43 046 721 séquences comptées par saut. La cible est atteignable et 100 points possibles pour chaque saut. Nombre de séquences parfaites : 7 098, 616 227, 7 098. Les cibles montent (180/360/540 degrés) ; la difficulté combinatoire n'est pas monotone : le deuxième saut admet davantage de séquences parfaites que les deux autres, symétriques. Ce sont des comptes de séquences, pas des probabilités de réussite humaine. Pas de modification des règles historiques du candidat.

Tests dédiés : 6 084 transitions, 756 concours représentatifs et seuil exact 240, états terminaux/invalides, cumul et alternance. Test combiné original sauvegardé intact. Le code a été relu avant exécution. Interface : lecture des écarts et pénalités, vraie distinction du bouton de posture choisi, focus ramené au prochain saut en fin, statut vocal non réécrit à chaque pulsation, raccourcis et pause, arrêt sur visibilité/pagehide, choix pas à pas par défaut en mode mouvement réduit. Interpolation du rendu uniquement, état et score restent discrets. Pas de transformation des boutons ni de diminution des zones interactives.

Commandes :
- `node tests/grand_plongeon_logic.cjs`
- `node tests/plongeon_safari.cjs`
- `PYTHONPATH=. python -m unittest discover -s tests -p test_grand_plongeon.py`
- `PYTHONPATH=. python tests/grand_plongeon_browser.py` (Chromium sandbox activé, réseau extérieur bloqué, quatre largeurs).

Limites : navigateur Chromium émulé, aucun essai iPhone/Safari physique, pas de test réseau multijoueur (duel local seulement). Couverture SVG originale hors package, destinée à la revue éditoriale ; aucune modification du catalogue ni des registres.

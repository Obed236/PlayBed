# Signaux du port : revue indépendante

Jeu de logique original dans la famille des puzzles d'inversion : un choix inverse les sept lampes de la ligne et de la colonne sélectionnées, intersection comptée une seule fois. À distinguer d'un jeu d'inversion de voisins immédiats : ici les deux axes entiers sont concernés. Aucun autre titre du catalogue historique n'est identifié comme cette mécanique exacte ; six quais comptés comme un seul titre.

Oracle indépendant par mots de 16 bits : masque ligne OU colonne (sept bits). Les 65 536 ensembles de parité produisent exactement 65 536 effets distincts, donc l'application linéaire est bijective. Chaque quai dispose d'une seule solution minimale en tant qu'ensemble de touches (les permutations restent équivalentes). Minima : 3, 4, 5, 5, 6, 7 touches ; budgets 5, 6, 7, 7, 8, 9. Difficulté en progression non décroissante mesurée par la longueur minimale. Toutes les permutations des solutions minimales, un succès exactement au budget après une paire réversible, et un épuisement du budget ont été réellement exécutés dans le moteur puis annulés jusqu'à l'état initial. 6 042 parcours, 40 998 transitions vérifiées, entrées invalides et terminal protégés.

La grille originale recréait toutes les cellules à chaque action, perdant le focus clavier. La nouvelle grille conserve ses boutons, offre les flèches en plus de Tab, Entrée/Espace, Ctrl+Z ; le focus revient à un contrôle pertinent sur victoire, perte, annulation et passage de quai. L'annulation récupère le budget sans effets persistants. Les lampes ont un contraste de forme et lumière, un état textuel accessible, et le mouvement réduit désactive les transitions. Les animations n'affectent pas la taille des cibles. Thème quai nocturne bleu/vert et or PlayBed ; couverture SVG indépendante. Aucun score serveur, accès extérieur, progression enregistrée ou récompense.

Tests :
- `node tests/signaux_du_port_logic.cjs` (original, inchangé).
- `node tests/signaux_du_port_oracle.cjs`
- `PYTHONPATH=. python -m unittest discover -s tests -p test_signaux_du_port.py`
- `PYTHONPATH=. python tests/signaux_du_port_browser.py` (Chromium sécurisé via le helper sandbox existant; écran 320/390/430/1280, clavier et tactile).

Limites : ces contrôles ne prouvent pas la difficulté humaine ni l'accessibilité de tous les lecteurs d'écran ; l'essai navigateur est Chromium émulé, pas iPhone/Safari physique. Le SVG reste hors paquet et hors catalogue. Aucune publication.

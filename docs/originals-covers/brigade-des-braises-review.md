# Brigade des braises, revue indépendante du candidat

Ce jeu original autonome reste un seul titre et trois missions, sans ressource externe, compte, stockage ni score distant. Son ressort est inédit dans le lot inspecté : front de feu spatial synchrone, vents successifs, obstacles, protection temporaire et bâtiments à sauver. Il ne reproduit ni la gestion abstraite de jauges de Brume et boussole, ni les moules de Forge des marées, ni le trajet de Courrier des îles ou la connexion de tuiles de Jardins en terrasses.

## Règles vérifiées

Le feu se propage simultanément vers les destinations combustibles dans les deux directions annoncées ; une flamme nouvelle attend le tour suivant. Les pierres et la citerne bloquent la propagation. Une case arrosée ne se propage plus et demeure protégée pendant le tour de l'arrosage et le suivant. Les cendres ne peuvent plus brûler. Recharger coûte un tour et rétablit la réserve une seule fois si une citerne existe. La partie doit s'arrêter dès l'incendie d'un bâtiment, l'épuisement du délai ou l'extinction du dernier foyer. Les actions interdites et terminales ne consomment rien.

Le solveur indépendant par destinations calcule 2 852 états atteignables et compare 3 234 transitions. Une recherche séparée dans l'oracle trouve les trajets gagnants minimaux suivants (cases numérotées à partir de zéro, de gauche à droite) :

| Mission | Tours minimaux | Parcours |
|---|---:|---|
| Les vergers | 4 | 5, 17, recharge, 23 |
| Le hameau | 6 | 16, 0, 2, recharge, 7, 14 |
| Les serres | 4 | 12, attendre, 21, 1 |

Chacune possède des victoires et des défaites, par bâtiment incendié et par délai épuisé. Les contrôles concrets vérifient également la chronologie de propagation et de protection, la recharge non répétable, les refus d'indices invalides et l'arrêt du jeu.

## Interface et sécurité

La page de jeu reçoit une CSP stricte et n'utilise que ses propres scripts et styles. Les illustrations SVG sont des formes locales, sans image distante ni contenu utilisateur. Les commandes de carte navigables au clavier restent identifiables même si une action est indisponible ; une tentative injustifiée annonce qu'aucun tour n'a été consommé. Les états de la pause et du résultat sont distingués ; les flammes ne bougent pas en pause ou après la fin et sont statiques en mouvement réduit. Les indications de menaces, d'eau et de recharge sont actualisées. Le visuel de couverture est propre à ce mécanisme : grille, maisons, flammes, pierre, citerne et eau (la route décorative qui n'existait pas dans le jeu a été retirée).

Commandes :
- `node tests/brigade_des_braises_logic.cjs`
- `PYTHONPATH=. python -m unittest discover -s tests -p test_brigade_des_braises.py`
- `PYTHONPATH=. python tests/brigade_des_braises_browser.py` (Chromium local, tactile/clavier, victoire/défaite, pause, mouvement réduit, 320/390/430/1280 px)
- `python -m studio.pipeline` (préflight en lecture seule).

Le manifeste du jeu seul est scellé. L'illustration `docs/originals-covers/brigade-des-braises.svg` reste séparée pour intégration ultérieure. Aucun registre, catalogue, workflow, inventaire commun ni serveur public n'a été modifié. Les tests navigateur sont locaux, pas des essais sur téléphones physiques ou lecteurs d'écran.

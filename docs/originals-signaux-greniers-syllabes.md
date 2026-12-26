# PlayBed Originals, lot Muse 05 : Signaux du port, Duel des greniers, Syllabes en file

Trois créations originales PlayBed (conception, textes, code et graphismes
créés pour PlayBed, aucune ressource tierce), réservées dans l'espace privé
de coordination avant développement et basées sur `main` 5.5.22 (131 titres, lot réappliqué après publication de la PR #84).

- **Signaux du port** (`signaux-du-port`, logique) : grille 4×4 de lampes,
  toucher une lampe inverse sa ligne et sa colonne, allumer les seize
  lampes dans un budget de touches, 6 quais à solution minimale unique.
- **Duel des greniers** (`duel-des-greniers`, réflexion) : draft de douze
  lots de récolte à tour de rôle, valeurs et bonus de paires par famille,
  solo contre un robot glouton ou duel local à deux, 6 marchés.
- **Syllabes en file** (`syllabes-en-file`, lettres) : remettre les
  syllabes dans l'ordre pour former le mot de la définition, syllabes
  leurres, trois erreurs par manche, indice sans pénalité, 8 manches.

Chaque jeu : règles en français, tactile et clavier (Ctrl+Z),
victoire/défaite/annuler/recommencer, aucun score distant, aucun stockage
persistant, aucune ressource externe. Cibles tactiles d'au moins 44px,
y compris pendant l'animation de victoire (translation/opacity, pas de
scale sur les boutons, correction du lot 04 reprise).

Tests de logique Node : solveur exhaustif des 2^16 suites de touches
(solution minimale unique par quai), oracle de draft avec meilleure marge
contre le robot, énumération des suites de syllabes (mot unique par
manche). Suite Flask, tests navigateur et revue visuelle pour Dot/CI.

Base `main` seul, sans les jeux de la PR #83 : si Dot l'intègre
avant ce lot, réappliquer les fichiers partagés et régénérer l'inventaire.
Catalogue après ce lot seul : 134 titres.

## Intégration cumulative

La base effective d'intégration est la version 5.5.25, 134 jeux, incluant la correction de Safari des cimes et la révision des animations. Seuls les trois paquets candidats, leurs couvertures et tests ont été repris ; les registres et l'inventaire ont été complétés depuis cette base, sans régression de la branche historique. La version 5.5.26 compte 137 jeux distincts, dont 111 autonomes et 26 activités Party. Les résultats des Originals restent locaux, sans classement global. Les règles définitives figurent dans les manifestes scellés et les interfaces.

# Motifs de mots, revue indépendante

Création Muse, huit manches dans un seul titre. La mécanique est distincte de Mots en cascade (fragment partagé), Passerelle des lettres (graphe de mots), Fabrique des mots (assemblage) et Quatre familles (classement sémantique). Ici, il faut reconnaître une structure de répétition et recouper une définition.

## Relecture des mots et difficulté

Les huit réponses et les six propositions de chaque manche sont relues en français, accents inclus. « Tatane » et « nanar » sont remplacés par les leurres plus familiers « tatami » et « papas », qui conservent exactement le motif. « Sœur » est remplacé par « tante » pour ne pas brouiller le nombre de lettres visible. Les accents n'affectent pas le motif ; l'orthographe affichée est conservée et l'indice de « église » indique bien É.

Chaque manche a deux mots exactement compatibles avec le motif, dont un leurre réel, et au moins deux mots sémantiquement compatibles avec la définition. L'intersection éditorialement revue est unique : les deux indices sont utiles, pas seulement la définition. Exemples : pomme/poire pour la définition, pomme/balle pour le motif ; église/temple pour la définition, église/érable pour le motif ; citron/pomelo pour la définition, citron/marche pour le motif. Les définitions ont été reformulées pour ce fonctionnement. La vérification sémantique est une relecture des 48 options, pas une analyse automatique exhaustive du français.

Un oracle indépendant compare la relation d'égalité entre toutes les paires de positions plutôt que de reprendre le calcul de motif du jeu. Les 48 validations (6 par manche), les huit couples réponse/leurre, la normalisation accentuée et 2 000 mélanges déterministes ont été vérifiés.

## Essais et progression

La sélection est séparée de la validation, ce qui empêche un toucher accidentel de consommer un essai. Annuler restaure une sélection non validée ; il ne rend pas les essais dépensés, ne fait pas oublier un indice déjà révélé et ne réouvre pas une manche terminée. Les mots déjà refusés deviennent indisponibles. L'indice est gratuit, unique par manche. Le résultat explique si un leurre partage le motif ou non. Les huit manches sont sélectionnables, leurs propositions sont mélangées et le compteur local ne crédite une manche réussie qu'une fois ; une nouvelle série remet ce compteur à zéro. Aucun score n'est transmis ni stocké.

La nouvelle interface utilise des chiffres colorés avec leurs valeurs visibles, des libellés accessibles, des choix au clavier (1 à 6, Tab, Entrée) et au toucher, un focus préservé et une animation courte désactivée en mouvement réduit. Le code est local, CSP stricte, textes injectés par textContent, sans code ni ressource tierce. Le SVG proposé illustre le motif correct 1-2-3-1-4 de TARTE, exemple extérieur aux huit manches, contrairement à la vignette initiale qui omettait une lettre de POMME et révélait une réponse.

## Tests

- `node tests/motifs_de_mots_logic.cjs`
- `PYTHONPATH=. python -m unittest discover -s tests -p test_motifs_de_mots.py`
- `PYTHONPATH=. python tests/motifs_de_mots_browser.py` (Chromium local, 8 manches sur 320/390/430/1280 px, clavier/tactile, indice, essais, score unique, retour à zéro et mouvement réduit)
- `python -m studio.pipeline` (préflight en lecture seule).

Le manifeste propre au titre est scellé ; le SVG `docs/originals-art/motifs-de-mots.svg` est fourni à part pour intégration ultérieure. Catalogue, registre, inventaire commun, workflows et production restent inchangés. Aucun test sur appareils physiques ou lecteurs d'écran n'est revendiqué.

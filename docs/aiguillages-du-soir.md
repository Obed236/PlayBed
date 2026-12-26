# Aiguillages du soir

Candidat autonome en quarantaine. Un plan ferroviaire miniature contient trois scénarios, soit trois niveaux d'une seule création. Tous les trains avancent simultanément, d'une gare par créneau. Aucun réseau, stockage distant, dépendance ou ressource tierce.

## Relecture et commandes

La partie démarre en cadence manuelle : on prépare les aiguillages, puis on avance. Les rails dorés indiquent les voies actives. Les destinations et positions des convois sont aussi disponibles en texte. Les trains numérotés ne dépendent pas de leur couleur seule. Les boutons conservent leur focus pendant les mises à jour ; les touches 1 à 4 donnent accès à tous les aiguillages. Une cadence de 1,5 s est facultative, désactivée en mouvement réduit. Échap met en pause ; une page masquée suspend aussi la cadence.

Dans les deux derniers scénarios, un détour ajoute une gare avant de rejoindre la voie directe. Le joueur doit tenir compte de la distance réelle : si le premier convoi passe par le détour et le second par le chemin direct, ils peuvent atteindre la même convergence au même créneau. Une mauvaise gare est une impasse immédiate, sans retour automatique. Les limites de 6, 10 et 12 créneaux bornent le parcours. La collision est traitée avant l'enregistrement d'une arrivée, même si deux trains allaient atteindre une destination.

## Vérification indépendante

- Oracle déterministe comparant les transitions atteignables avec le moteur, sans réutiliser ses fonctions de déplacement : 1 113 états et 3 232 transitions sur les trois niveaux. Solutions directes en 4, 7 et 9 créneaux ; solutions avec détour en 8 et 10 ; impasses réelles sur les trois niveaux ; 16 et 72 états terminaux de collision accessibles dans les deux derniers scénarios. Vérification du cas synthétique de collision sur segment avant arrivée, des actions invalides, des limites, des pauses et de l'absence de mutation d'état.
- Navigateur Chromium avec bac à sable activé sur boucle locale uniquement, aux tailles 320, 390, 430 et 1280 px. Victoires réelles des trois scénarios, victoires avec détour, impasses, convergences, commandes clavier et tactiles, focus, réinitialisation, cadence et mouvement réduit. Pas d'appel réseau externe ni de ressource distante.
- Illustration vectorielle originale montrant les rails qui convergent et deux convois. Rasterisée en Chromium à 320 × 180 et comparée aux 118 illustrations présentes dans le catalogue et les archives du point de départ. Aucun doublon exact ; différence moyenne RGB avec la plus proche : 30,93/255. SVG sans image externe, script, lien ni traitement réseau.
- Source et manifeste inspectés avant exécution. Le commit de soumission contient une signature PGP RSA (clé B5690EEEBB952194), mais la clé publique n'était pas disponible dans l'environnement indépendant et le connecteur GitHub ne retournait pas le champ de vérification. La signature n'est donc pas attestée cryptographiquement ici ; le SHA de soumission 5422e8355e916d7e79b8af1c28c98176ecc49f56 a bien été retrouvé.

```sh
node tests/aiguillages_du_soir_logic.cjs
python -m unittest discover -s tests -p test_aiguillages_du_soir.py -v
python tests/aiguillages_du_soir_browser.py
```

La revue utilise uniquement Chromium émulé et des données de test ; navigateur Safari et téléphone physique restent à contrôler. Le paquet demeure `preflight-only`, `publication_allowed: false` jusqu'à décision distincte de publication. Aucun ajout au registre des jeux publics par ce candidat.

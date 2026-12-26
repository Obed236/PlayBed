# Aiguillages du soir

Candidat autonome soumis en quarantaine. Un plan ferroviaire miniature contient trois scénarios, comptés comme trois niveaux d’une seule création. La partie reste locale, sans réseau, stockage distant ou ressource tierce.

## Relecture locale

Depuis la racine du dépôt :

```sh
python -m http.server 8765 --bind 127.0.0.1 --directory studio/games/aiguillages-du-soir
```

Ouvrir http://127.0.0.1:8765/. Vérifier les quatre tailles du navigateur, le toucher, les commandes clavier, la réduction d’animation et les avertissements de collision ou d’impasse.

## Parcours déterministes

Le moteur contient son propre oracle. Chaque niveau peut être résolu par une suite finie de bascules et de créneaux. Le test Node vérifie les solutions ainsi que les priorités d’incident.

Parcours de revue recommandés :

- Premier créneau : garder l’aiguillage à gauche pour Étoile, puis passer à droite avant Boréal.
- Croisement clair : acheminer Aurore à gauche, Cendre au milieu, puis Horizon à droite.
- La gare des retours : séparer Atelier, Bastion, Cèdre et Dune en basculant les aiguillages aux créneaux correspondants.

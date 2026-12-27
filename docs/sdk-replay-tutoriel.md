# Premiers pas avec les traces synthétiques du SDK v0.3

Ce tutoriel décrit les modules de développement v0.3 présents dans la
copie du dépôt. Leur présence ne signifie pas que le site expose une API
de replay ou que le moteur SDK est servi par PlayBed. Les imports et
exemples s'utilisent uniquement dans la copie locale de développement.

Le but est de décrire un scénario de test sur papier, puis de vérifier et
de comparer cette description. Le SDK ne lance pas un jeu et ne rejoue
pas les événements.

## 1. Écrire deux exemples de test

Depuis la racine de la copie locale, ouvre Python et copie ce bloc. Les
deux chaînes contiennent du JSON écrit à la main. Aucun appareil,
utilisateur ou jeu n'a fourni ces données.

```python
TRACE_A_JSON = '''{
  "schema": "playbed.sdk.replay/1",
  "seed": 43157,
  "metadata": {"case": "case-12", "input": "mixed", "mode": "demo", "viewport": "390"},
  "events": [
    {"tick": 0, "type": "key", "action": "down", "key": "ArrowRight"},
    {"tick": 8, "type": "key", "action": "up", "key": "ArrowRight"},
    {"tick": 12, "type": "touch", "action": "down", "pointer_id": 1, "x": 127, "y": 54},
    {"tick": 16, "type": "touch", "action": "move", "pointer_id": 1, "x": 148, "y": 54},
    {"tick": 20, "type": "touch", "action": "up", "pointer_id": 1, "x": 148, "y": 54}
  ],
  "expected": {"outcome": "complete", "final_score": 19}
}'''

TRACE_B_JSON = '''{
  "schema": "playbed.sdk.replay/1",
  "seed": 43157,
  "metadata": {"case": "case-12", "input": "mixed", "mode": "demo", "viewport": "390"},
  "events": [
    {"tick": 0, "type": "key", "action": "down", "key": "ArrowRight"},
    {"tick": 8, "type": "key", "action": "up", "key": "ArrowRight"},
    {"tick": 12, "type": "touch", "action": "down", "pointer_id": 1, "x": 127, "y": 54},
    {"tick": 16, "type": "touch", "action": "move", "pointer_id": 1, "x": 173, "y": 54},
    {"tick": 20, "type": "touch", "action": "up", "pointer_id": 1, "x": 148, "y": 54}
  ],
  "expected": {"outcome": "complete", "final_score": 21}
}'''
```

A et B ont la même graine numérique et le même scénario fictif.
B modifie seulement la coordonnée horizontale d'un mouvement tactile
et le score attendu. Un tick est ici un compteur logique arbitraire,
pas une heure ni nécessairement une durée en millisecondes. Les ticks
doivent être non décroissants ; l'ordre de la liste distingue les
événements placés au même tick.

Le score et le résultat sont des attentes écrites par le développeur.
Ils ne sont pas des résultats mesurés.

## 2. Valider le texte

```python
from sdk.replay_trace import validate_trace, TraceValidationError
from sdk.trace_diff import load_trace, compare_json_traces, compare_traces

try:
    trace_a = load_trace(TRACE_A_JSON)
    trace_b = load_trace(TRACE_B_JSON)
except TraceValidationError:
    print("Description synthétique invalide : vérifie les champs.")
else:
    print("Deux descriptions valides selon le schéma.")
```

`load_trace` accepte une chaîne JSON, contrôle les limites avant de la
décoder, refuse les clés dupliquées et valide les champs. Pour un objet
Python natif déjà construit, `validate_trace(trace_a)` retourne un nouvel
objet validé, aux champs normalisés.

La validation contrôle le format, les bornes, le vocabulaire et l'ordre
des ticks. Elle ne vérifie pas qu'un jeu accepte ces commandes, que les
appuis et relâchements sont appariés, ni que le résultat attendu est
correct.

## 3. Comparer les descriptions

```python
difference = compare_json_traces(TRACE_A_JSON, TRACE_B_JSON)
print(difference["equal"])
print(difference["report"])
print(difference["publication_allowed"])
print(difference["candidate_executed"])
```

Résultat attendu :

```text
False
Traces différentes : 2 différence(s).
- events[3].x : différent
- expected['final_score'] : différent
False
False
```

Le rapport indique les champs qui diffèrent, mais pas leurs anciennes
ou nouvelles valeurs. Les positions des événements commencent à zéro.
La comparaison s'effectue index par index, sans tenter de réaligner
une séquence après une insertion ou suppression. Un écart de longueur
est indiqué séparément.

Pour vérifier l'égalité d'objets déjà construits :

```python
identiques = compare_traces(trace_a, validate_trace(trace_a))
print(identiques["equal"])                # True
print(identiques["publication_allowed"])  # False
print(identiques["candidate_executed"])   # False
```

Les deux descriptions sont revalidées à chaque comparaison. Une
description invalide produit aussi `equal: false`, mais avec un rapport
de comparaison impossible. Le texte du rapport distingue une entrée
invalide d'une différence entre deux traces valides.

Une égalité de traces signifie seulement que les descriptions
normalisées sont égales. Elle ne prouve ni le déterminisme réel d'un
moteur, ni une victoire, ni la réussite de tests fonctionnels.

## 4. Garder la démarche sûre

- Écris les événements de test à la main, avec des codes de commande
  nommés, des entiers dans les bornes et les seuls champs documentés.
- Ne lis, n'importe et ne colle aucun journal d'interaction réel.
  Aucun texte saisi, identifiant de compte, session ou appareil,
  coordonnée de personne, chemin de fichier ni donnée de télémétrie.
- N'utilise pas le rapport comme outil d'anonymisation. Les données
  normalisées contiennent encore les valeurs fournies et la validation
  ne peut pas certifier leur provenance synthétique.
- Ne soumets pas de nom de fichier ou de flux au SDK : son API accepte
  seulement du texte ou des objets natifs. Elle ne lit et n'écrit
  aucun fichier, n'accède pas au réseau, ne collecte pas de données et
  n'exécute aucun code candidat.
- Le texte JSON est limité à 2 Mio, la profondeur à 8 et les événements
  à 10 000. Le rapport comparatif est limité à 200 lignes et 16 000 octets
  UTF-8 ; il signale explicitement sa troncature.

Pour les champs et limites exactes, voir [référence du format](../sdk/REPLAY.md).
Les tests dédiés lisent les deux exemples de cette documentation et
les transmettent aux API réelles :

```sh
python -m unittest discover -s tests -p test_sdk_replay_tutoriel.py -v
```

Ce test local lit uniquement le présent document de référence. Aucun
fichier de trace externe n'est chargé par le SDK et aucun candidat
n'est exécuté.


## 5. Vérifier un résultat à pas fixes, uniquement dans un test

Les exemples A/B précédents décrivent des attentes ; aucun des deux
n'est joué. Pour comprendre la différence entre une trace valide et un
résultat réellement vérifié, utilise la fixture inventée
[`pas-fixes.json`](../sdk/examples/replay/pas-fixes.json) et le test
`tests/sdk_replay_fixed_ticks.cjs`. Aucune donnée réelle n'est enregistrée.

Règle connue du test, sans interface et sans jeu de catalogue :

- Sept positions entières 0 à 6. Départ : graine 31 modulo 7, soit 3.
- Douze ticks 0 à 11 exactement, au pas choisi de 0,1. Les événements
  du tick sont appliqués dans l'ordre de la liste avant le déplacement.
- Direction droite ou gauche maintenue : avance d'une position par tick ;
  les deux directions ensemble s'annulent. Bord 0 ou 6 infranchissable.
- Deux points seulement si une action déplace le curseur vers la
  position 5. Un tick sans déplacement n'ajoute rien à ce score.

Oracle indépendant calculé sur papier :

| Tick | Entrée maintenue après les événements | Position | Score |
| --- | --- | ---: | ---: |
| 0 | Droite | 4 | 0 |
| 1 | Droite | 5 | 2 |
| 2 | Gauche | 4 | 2 |
| 3 | Aucune | 4 | 2 |
| 4 | Les deux | 4 | 2 |
| 5 | Droite | 5 | 4 |
| 6 | Droite | 6 | 4 |
| 7 | Droite (bord) | 6 | 4 |
| 8 | Gauche | 5 | 6 |
| 9 | Gauche | 4 | 6 |
| 10 | Aucune | 4 | 6 |
| 11 | Aucune (appui puis relâchement) | 4 | 6 |

Attendu : `complete`, score 6. Les douze mises à jour sont testées
deux fois : par douze pas unitaires et par cinq groupes de 2, 3, 1, 2 et
4 pas. Les historiques exacts doivent être identiques. Aucun timer réel
ni horloge système n'est utilisé. Le test emploie la boucle à pas fixes
`PB.createLoop().tick(dt)` et les entrées abstraites `PB.createInput()`
du moteur local de confiance. La graine détermine simplement le départ ;
ce test n'a pas besoin d'un générateur aléatoire.

En inversant les deux événements du dernier tick, la droite demeure
maintenue pour ce dernier déplacement : position 5 et score 8.
L'ordre de deux événements au même tick change donc le résultat de cette
règle. Les deux descriptions restent valides ; la comparaison indique
les champs différents, sans annoncer que le résultat est correct. Un
score arbitraire de 99 serait lui aussi structurellement valide.
**Seul le test de règle, confronté à l'oracle, vérifie ces scores.**

Depuis la racine :

```sh
node tests/sdk_replay_fixed_ticks.cjs
python -m unittest discover -s tests -p test_sdk_replay_fixed_ticks.py -v
```

Le test Node lit uniquement la fixture fixe du dépôt, ne reçoit aucun
argument ni chemin libre et n'importe aucun candidat. Python transmet
le texte à l'API de validation, puis compare le résultat de la simulation
au tableau d'oracle. La lecture de la fixture appartient aux tests,
jamais au SDK de traces. Pas de replay générique, de réseau, de stockage,
de télémétrie, de route publique ou de publication ; pas de garantie
sur le déterminisme ou les règles d'un autre jeu.

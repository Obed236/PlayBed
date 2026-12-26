# PlayBed SDK v0.3 : traces de replay déterministes

Outil développeur uniquement. Aucun nouveau jeu, aucun changement du moteur,
du runtime, du Studio, du catalogue ou de la CI. Aucune télémétrie, aucune
donnée personnelle, aucun accès réseau, aucune exécution de code candidat.

## Objectif

Décrire, valider et comparer des traces d'entrée synthétiques reproductibles :
une graine, une suite bornée d'événements abstraits clavier/tactile à ticks
monotones, et un résultat attendu. Une trace valide doit pouvoir être rejouée
de façon déterministe par n'importe quel hôte qui respecte la graine et l'ordre
des événements ; ce SDK ne rejoue rien lui-même.

## Format (playbed.sdk.replay/1)

```json
{
  "schema": "playbed.sdk.replay/1",
  "seed": 12345,
  "metadata": {"nom": "trace-exemple-01"},
  "events": [
    {"tick": 0, "type": "key", "action": "down", "key": "ArrowLeft"},
    {"tick": 40, "type": "touch", "action": "down", "pointer_id": 1, "x": 320, "y": 240},
    {"tick": 55, "type": "touch", "action": "up", "pointer_id": 1, "x": 322, "y": 241}
  ],
  "expected": {"outcome": "pause_ouverte", "final_score": 0, "notes": "scénario menu"}
}
```

## Bornes strictes (tout dépassement est rejeté)

| Champ | Règle |
| --- | --- |
| `schema` | exactement `playbed.sdk.replay/1` |
| `seed` | entier `0..2147483647` (les booléens sont refusés) |
| `events` | liste de 0 à 10 000 événements |
| `tick` | entier `0..10^12`, non décroissant d'un événement au suivant |
| `type` | `key` ou `touch` uniquement |
| `action` (clé) | `down` ou `up` |
| `action` (tactile) | `down`, `move` ou `up` |
| `key` | chaîne 1..128 caractères, sans caractère NUL |
| `pointer_id` | entier `0..255` |
| `x`, `y` | entiers `0..100000` |
| `metadata` | 0..16 paires clé/valeur, chaînes bornées |
| `expected` | champs autorisés : `outcome`, `final_score`, `notes` |
| racine | champs autorisés uniquement, aucun champ supplémentaire |

Champs d'un événement `key` : `tick`, `type`, `action`, `key`.
Champs d'un événement `touch` : `tick`, `type`, `action`, `pointer_id`, `x`, `y`.
Tout champ supplémentaire est rejeté (validation stricte, pas de tolérance).

## Utilisation

```python
from sdk.replay_trace import validate_trace, TraceValidationError
from sdk.trace_diff import compare_json_traces, load_trace

trace = load_trace(open("trace.json", encoding="utf-8").read())

resultat = compare_json_traces(texte_a, texte_b)
print(resultat["report"])   # lisible, borné à 200 lignes
print(resultat["equal"])    # True si identiques champ par champ
```

En cas d'invalidité, `TraceValidationError` indique le chemin JSON exact
(exemple : `events[3].tick: tick non monotone (12 < 40)`). La comparaison ne
lève pas : si une trace est invalide, le rapport le dit explicitement.

## Tests

`tests/test_sdk_replay_trace.py` : schéma, bornes, monotonie, champs interdits,
booléens refusés, cas valides limites.

`tests/test_sdk_trace_diff.py` : traces identiques, différences par champ,
longueurs différentes, traces invalides, troncature du rapport.

Aucun de ces tests n'accède au réseau, à la base, à un navigateur ou au code
de jeu : tout est auto-contenu en mémoire.

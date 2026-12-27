# PlayBed SDK v0.3 : traces de replay déterministes

Outil développeur uniquement. Aucun nouveau jeu, changement du moteur, du
runtime, du Studio, du catalogue ou de la CI. Ces modules ne lisent ni
n'écrivent de fichiers, n'accèdent à aucun réseau, ne capturent aucune
entrée, n'enregistrent aucune télémétrie et n'exécutent aucun code candidat.

## Objectif et périmètre

Décrire, valider et comparer des tests écrits avec des données synthétiques :
une graine numérique, une suite d'événements abstraits à ticks non
décroissants et éventuellement un résultat attendu. Le schéma ne garantit
pas que le moteur d'un jeu est déterministe, que des événements sont
légaux pour ce jeu, ni que le résultat attendu est correct. Ce SDK ne rejoue
rien lui-même.

Ne jamais fournir de véritables journaux d'interaction, mots saisis,
identifiants, coordonnées de personnes, informations de compte, session,
appareil ou navigateur. Même un schéma borné et un rapport sans valeurs
ne certifient pas la provenance des nombres ou des séquences. Seules des
données de test construites explicitement par le développeur sont admises.

## Format (playbed.sdk.replay/1)

Le schéma v1 est un format de développement local et non une API publique.
Son vocabulaire est volontairement restreint : les métadonnées et le résultat n'acceptent plus de texte libre,
et les touches sont des codes physiques ou des commandes nommées, jamais
une chaîne saisie. Le champ `notes` n'existe pas dans ce format.

```json
{
  "schema": "playbed.sdk.replay/1",
  "seed": 12345,
  "metadata": {"case": "case-1", "input": "mixed", "mode": "solo", "viewport": "390"},
  "events": [
    {"tick": 0, "type": "key", "action": "down", "key": "ArrowLeft"},
    {"tick": 12, "type": "key", "action": "up", "key": "ArrowLeft"},
    {"tick": 40, "type": "touch", "action": "down", "pointer_id": 1, "x": 320, "y": 240},
    {"tick": 55, "type": "touch", "action": "up", "pointer_id": 1, "x": 322, "y": 241}
  ],
  "expected": {"outcome": "paused", "final_score": 0}
}
```

## Bornes et vocabulaire

| Champ | Règle |
| --- | --- |
| texte JSON | chaîne uniquement, maximum 2 Mio UTF-8, profondeur 8 et structure bornée avant décodage |
| `schema` | exactement `playbed.sdk.replay/1` |
| `seed` | entier 0..2147483647 |
| `events` | liste de 0 à 10 000 événements |
| `tick` | entier 0..10^12, non décroissant ; l'ordre de la liste distingue les ticks égaux |
| `type` | `key` ou `touch` |
| `action` (clavier) | `down` ou `up` |
| `action` (tactile) | `down`, `move` ou `up` |
| `key` | commandes nommées (`ArrowLeft`, `Space`, `Enter`, etc.) ou codes `KeyA` à `KeyZ`, `Digit0` à `Digit9`, `Numpad0` à `Numpad9` ; liste exacte `ALLOWED_KEYS` |
| `pointer_id` | entier synthétique 0..255 |
| `x`, `y` | entiers synthétiques 0..100000 |
| `metadata` | objet facultatif, clés fixes : `case` (`case-` + 1 à 6 chiffres), `input` (`keyboard`, `touch`, `mixed`), `mode` (`solo`, `local`, `demo`), `viewport` (`320`, `390`, `430`, `1280`) |
| `expected` | objet facultatif, uniquement `outcome` (vocabulaire fini `ALLOWED_OUTCOMES`) et `final_score` (entier 0..2147483647) |

Les objets ne permettent aucun champ supplémentaire. Les champs obligatoires
ne peuvent pas manquer. Les doublons de clés JSON, nombres flottants,
NaN/Infinity, entiers hors bornes, booléens là où un entier est attendu,
surrogates Unicode invalides, valeurs hors vocabulaire et objets Python
personnalisés sont refusés. Les chaînes admises sont uniquement des
identifiants de test prédéfinis.

Champs d'un événement `key` : `tick`, `type`, `action`, `key`.
Champs d'un événement `touch` : `tick`, `type`, `action`,
`pointer_id`, `x`, `y`. Le format impose l'ordre chronologique, mais ne
vérifie pas les paires down/up ni les règles propres à un jeu.

## Utilisation, sans fichier ni exécution

```python
from sdk.replay_trace import validate_trace, TraceValidationError
from sdk.trace_diff import compare_json_traces, compare_traces, load_trace

texte_a = '{"schema":"playbed.sdk.replay/1","seed":1,"events":[]}'
texte_b = '{"schema":"playbed.sdk.replay/1","seed":2,"events":[]}'
trace = load_trace(texte_a)
resultat = compare_json_traces(texte_a, texte_b)
print(resultat["report"])
print(resultat["equal"])
```

`validate_trace` accepte des types Python natifs correspondant au JSON
et renvoie un nouvel objet à ordre des champs canonique. Pour une entrée
textuelle, utiliser `load_trace`, qui applique les limites avant décodage,
refuse les clés dupliquées et valide ensuite le schéma.
`compare_traces` revalide les objets fournis ; `compare_json_traces`
charge puis valide les deux textes. Il n'y a pas de chemin de fichier,
ni de lecture depuis un flux.

En cas d'invalidité, `TraceValidationError` indique un chemin de champ
défini par le schéma lorsque disponible : par exemple
`events[3].tick: tick non monotone`. Les valeurs, clés inconnues, fragments
JSON et chemins du système ne sont pas répétés. Le rapport comparatif
indique les différences par champ, présence/absence ou longueur, sans
reproduire leurs valeurs. Il reste déterministe, compte toutes les différences
sur les positions communes, représente un écart de longueur par une ligne
et est limité à 200 lignes et 16 000 octets UTF-8, avec marqueur explicite de
troncature. Une entrée invalide donne `equal: false`, pas une égalité. Les champs
`publication_allowed` et `candidate_executed` restent toujours `false`,
même quand les traces sont égales.

La validation ne constitue pas un contrôle de sécurité, une garantie
d'anonymisation ou une autorisation de publier un jeu. Les limites de
taille/profondeur concernent le texte transmis à ce module, pas la mémoire
qu'un appelant a déjà utilisée pour créer ses objets Python.

## Tests

```sh
python -m unittest discover -s tests -p 'test_sdk*trace*.py' -v
```

Les tests de validation et de comparaison couvrent les bornes, le schéma,
la monotonie, les contrôles d'ingestion, les différences canoniques, la
troncature et l'absence de fuite des valeurs. Le SDK lui-même ne charge
aucun fichier. Les tests n'accèdent ni au réseau, ni à une base de données,
ni à un navigateur, ni au code d'un jeu candidat.

Le [tutoriel](../docs/sdk-replay-tutoriel.md) ajoute une démonstration
distincte : le test Node lit une seule fixture JSON écrite à la main dans
le dépôt et applique une règle de test connue via la boucle à pas fixe
du moteur SDK local. Le test Python valide la description et compare
l'historique effectivement calculé à un oracle indépendant. Cette
simulation est exclusivement dans `tests/`, pas dans ces modules de
description ou dans le runtime public.

```sh
node tests/sdk_replay_fixed_ticks.cjs
python -m unittest discover -s tests -p test_sdk_replay_fixed_ticks.py -v
```

Le nombre de ticks, le pas et l'application des événements sont définis
par ce test, non par le schéma de trace. Aucun lien entre les ticks et
l'heure, et aucun déterminisme d'un jeu réel, ne sont inférés du JSON.

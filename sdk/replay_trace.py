"""PlayBed SDK v0.3 : trace de replay déterministe (schéma et validation stricte).

Outil développeur uniquement. Aucun accès réseau, aucune télémétrie, aucune
donnée personnelle, aucune exécution de code candidat. Ce module ne lit ni
n'écoute rien : il valide une structure JSON déjà chargée en mémoire.

Format (versionné) :
{
  "schema": "playbed.sdk.replay/1",
  "seed": 12345,
  "metadata": {"nom": "trace-sDebug-01"},           # optionnel
  "events": [
    {"tick": 0, "type": "key", "action": "down", "key": "ArrowLeft"},
    {"tick": 12, "type": "touch", "action": "move", "pointer_id": 1, "x": 320, "y": 240}
  ],
  "expected": {"outcome": "menu_close", "final_score": 0, "notes": "..."}  # optionnel
}

Limites volontaires (bornées) : nombre d'événements, amplitude des ticks,
taille des chaînes, nombre de métadonnées. Tout dépassement est rejeté.
"""

from __future__ import annotations

from typing import Any, Dict, List, Tuple

SCHEMA_VERSION = "playbed.sdk.replay/1"

MAX_EVENTS = 10_000
MAX_TICK = 1_000_000_000_000  # ticks monotones, en unités internes
MAX_SEED = 2_147_483_647
MAX_FIELD = 128
MAX_METADATA = 16
MAX_METADATA_VALUE = 256
MAX_COORD = 100_000
MAX_EXPECTED_FIELDS = 16
MAX_NOTES = 1_000

ALLOWED_EVENT_TYPES = ("key", "touch")
ALLOWED_KEY_ACTIONS = ("down", "up")
ALLOWED_TOUCH_ACTIONS = ("down", "move", "up")

ALLOWED_EXPECTED_KEYS = ("outcome", "final_score", "notes")


class TraceValidationError(ValueError):
    """Erreur de validation avec chemin JSON exact (ex. "events[3].tick")."""

    def __init__(self, path: str, message: str) -> None:
        super().__init__(f"{path}: {message}")
        self.path = path
        self.message = message


def _is_int(value: Any) -> bool:
    # bool est un sous-type de int en Python : on le refuse explicitement.
    return isinstance(value, int) and not isinstance(value, bool)


def _check_string(path: str, value: Any, max_len: int) -> str:
    if not isinstance(value, str):
        raise TraceValidationError(path, "chaîne attendue")
    if len(value) < 1:
        raise TraceValidationError(path, "chaîne vide interdite")
    if len(value) > max_len:
        raise TraceValidationError(path, f"chaîne trop longue (> {max_len})")
    if "\x00" in value:
        raise TraceValidationError(path, "caractère NUL interdit")
    return value


def _validate_event(index: int, event: Any) -> Dict[str, Any]:
    path = f"events[{index}]"
    if not isinstance(event, dict):
        raise TraceValidationError(path, "objet attendu")

    tick = event.get("tick")
    if not _is_int(tick):
        raise TraceValidationError(path + ".tick", "entier attendu")
    if tick < 0 or tick > MAX_TICK:
        raise TraceValidationError(path + ".tick", f"tick hors bornes (0..{MAX_TICK})")

    event_type = event.get("type")
    if event_type not in ALLOWED_EVENT_TYPES:
        raise TraceValidationError(
            path + ".type", f"type inconnu ({event_type!r}), attendu parmi {ALLOWED_EVENT_TYPES}"
        )

    normalized: Dict[str, Any] = {"tick": tick, "type": event_type}

    if event_type == "key":
        action = event.get("action")
        if action not in ALLOWED_KEY_ACTIONS:
            raise TraceValidationError(
                path + ".action", f"action clé inconnue ({action!r}), attendu parmi {ALLOWED_KEY_ACTIONS}"
            )
        key = _check_string(path + ".key", event.get("key"), MAX_FIELD)
        normalized["action"] = action
        normalized["key"] = key
        allowed_keys = {"tick", "type", "action", "key"}
    else:
        action = event.get("action")
        if action not in ALLOWED_TOUCH_ACTIONS:
            raise TraceValidationError(
                path + ".action", f"action tactile inconnue ({action!r}), attendu parmi {ALLOWED_TOUCH_ACTIONS}"
            )
        pointer_id = event.get("pointer_id")
        if not _is_int(pointer_id) or pointer_id < 0 or pointer_id > 255:
            raise TraceValidationError(path + ".pointer_id", "pointer_id entier attendu (0..255)")
        for axis in ("x", "y"):
            coord = event.get(axis)
            if not _is_int(coord) or coord < 0 or coord > MAX_COORD:
                raise TraceValidationError(
                    path + "." + axis, f"coordonnée {axis} entière attendue (0..{MAX_COORD})"
                )
            normalized[axis] = coord
        normalized["action"] = action
        normalized["pointer_id"] = pointer_id
        allowed_keys = {"tick", "type", "action", "pointer_id", "x", "y"}

    extra = set(event.keys()) - allowed_keys
    if extra:
        raise TraceValidationError(path, f"champs interdits : {sorted(extra)}")
    return normalized


def _validate_expected(expected: Any) -> Dict[str, Any]:
    if not isinstance(expected, dict):
        raise TraceValidationError("expected", "objet attendu")
    if len(expected) > MAX_EXPECTED_FIELDS:
        raise TraceValidationError("expected", f"trop de champs (> {MAX_EXPECTED_FIELDS})")
    unknown = set(expected.keys()) - set(ALLOWED_EXPECTED_KEYS)
    if unknown:
        raise TraceValidationError("expected", f"champs interdits : {sorted(unknown)}")

    normalized: Dict[str, Any] = {}
    for key in ALLOWED_EXPECTED_KEYS:
        if key not in expected:
            continue
        value = expected[key]
        if key in ("outcome", "notes"):
            limit = MAX_NOTES if key == "notes" else MAX_FIELD
            normalized[key] = _check_string("expected." + key, value, limit)
        elif key == "final_score":
            if not _is_int(value) or value < 0 or value > MAX_SEED:
                raise TraceValidationError(
                    "expected.final_score", f"entier attendu (0..{MAX_SEED})"
                )
            normalized[key] = value
    return normalized


def _validate_metadata(metadata: Any) -> Dict[str, str]:
    if not isinstance(metadata, dict):
        raise TraceValidationError("metadata", "objet attendu")
    if len(metadata) > MAX_METADATA:
        raise TraceValidationError("metadata", f"trop de métadonnées (> {MAX_METADATA})")
    normalized: Dict[str, str] = {}
    for key, value in metadata.items():
        key_str = _check_string("metadata.<clé>", key, MAX_FIELD)
        value_str = _check_string("metadata." + key_str, value, MAX_METADATA_VALUE)
        normalized[key_str] = value_str
    return normalized


def validate_trace(raw: Any) -> Dict[str, Any]:
    """Valide strictement une trace chargée depuis JSON et renvoie sa forme normalisée.

    Lève TraceValidationError (avec le chemin exact) au premier défaut trouvé.
    """
    if not isinstance(raw, dict):
        raise TraceValidationError("", "objet JSON racine attendu")

    unknown = set(raw.keys()) - {"schema", "seed", "metadata", "events", "expected"}
    if unknown:
        raise TraceValidationError("", f"champs racine interdits : {sorted(unknown)}")

    if raw.get("schema") != SCHEMA_VERSION:
        raise TraceValidationError(
            "schema", f"version de schéma inattendue ({raw.get('schema')!r}), attendu {SCHEMA_VERSION!r}"
        )

    seed = raw.get("seed")
    if not _is_int(seed):
        raise TraceValidationError("seed", "entier attendu")
    if seed < 0 or seed > MAX_SEED:
        raise TraceValidationError("seed", f"graine hors bornes (0..{MAX_SEED})")

    events_raw = raw.get("events")
    if not isinstance(events_raw, list):
        raise TraceValidationError("events", "liste attendue")
    if len(events_raw) > MAX_EVENTS:
        raise TraceValidationError("events", f"trop d'événements (> {MAX_EVENTS})")

    events: List[Dict[str, Any]] = []
    previous_tick = -1
    for index, event in enumerate(events_raw):
        normalized_event = _validate_event(index, event)
        if normalized_event["tick"] < previous_tick:
            raise TraceValidationError(
                f"events[{index}].tick",
                f"tick non monotone ({normalized_event['tick']} < {previous_tick})",
            )
        previous_tick = normalized_event["tick"]
        events.append(normalized_event)

    metadata = _validate_metadata(raw.get("metadata", {}))
    expected = _validate_expected(raw.get("expected", {}))

    return {
        "schema": SCHEMA_VERSION,
        "seed": seed,
        "metadata": metadata,
        "events": events,
        "expected": expected,
    }


def trace_summary(trace: Dict[str, Any]) -> Tuple[int, int, int]:
    """(seed, nombre d'événements, dernier tick) d'une trace déjà validée."""
    last_tick = trace["events"][-1]["tick"] if trace["events"] else 0
    return trace["seed"], len(trace["events"]), last_tick

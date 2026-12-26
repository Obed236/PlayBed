"""PlayBed SDK v0.3: strict schema for synthetic deterministic replay traces.

Developer-only data. This module reads no files, captures no input, executes
no candidate code and does not replay a trace. Use authored synthetic fixtures,
not real input logs or user/device/session information.
"""
from __future__ import annotations

import re
from typing import Any, Dict, Tuple

SCHEMA_VERSION = "playbed.sdk.replay/1"
MAX_EVENTS = 10_000
MAX_TICK = 1_000_000_000_000
MAX_SEED = 2_147_483_647
MAX_COORD = 100_000
MAX_METADATA = 4
MAX_EXPECTED_FIELDS = 2
MAX_FIELD = 32

ALLOWED_EVENT_TYPES = ("key", "touch")
ALLOWED_KEY_ACTIONS = ("down", "up")
ALLOWED_TOUCH_ACTIONS = ("down", "move", "up")
ALLOWED_EXPECTED_KEYS = ("outcome", "final_score")
ALLOWED_OUTCOMES = frozenset({
    "ok", "ko", "playing", "won", "lost", "draw", "complete", "paused",
    "menu_open", "menu_close", "pause_ouverte", "timeout",
})
ALLOWED_KEYS = frozenset({
    "ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown", "Space", "Enter", "Escape",
    "Tab", "Backspace", "Delete", "Home", "End", "PageUp", "PageDown",
    "ShiftLeft", "ShiftRight", "ControlLeft", "ControlRight", "AltLeft", "AltRight",
    *(f"Key{letter}" for letter in "ABCDEFGHIJKLMNOPQRSTUVWXYZ"),
    *(f"Digit{digit}" for digit in range(10)),
    *(f"Numpad{digit}" for digit in range(10)),
})
_METADATA_KEYS = ("case", "input", "mode", "viewport")
_METADATA_OPTIONS = {
    "input": frozenset({"keyboard", "touch", "mixed"}),
    "mode": frozenset({"solo", "local", "demo"}),
    "viewport": frozenset({"320", "390", "430", "1280"}),
}
_CASE = re.compile(r"case-[0-9]{1,6}\Z")


class TraceValidationError(ValueError):
    """Validation failure with bounded, schema-defined path and message."""

    def __init__(self, path: str, message: str) -> None:
        super().__init__(f"{path}: {message}" if path else message)
        self.path = path
        self.message = message


def _is_int(value: Any) -> bool:
    # Plain JSON types only; no bool or user-defined subclass methods.
    return type(value) is int


def _object(path: str, value: Any, allowed, limit: int) -> dict:
    if type(value) is not dict:
        raise TraceValidationError(path, "objet attendu")
    if len(value) > limit:
        raise TraceValidationError(path, "trop de champs")
    if any(type(key) is not str for key in value):
        raise TraceValidationError(path, "clé texte attendue")
    if any(key not in allowed for key in value):
        # Never reproduce an unknown input key or arbitrary value.
        raise TraceValidationError(path, "champ non autorisé")
    return value


def _enum(path: str, value: Any, allowed) -> str:
    if type(value) is not str or len(value) > MAX_FIELD or value not in allowed:
        raise TraceValidationError(path, "valeur hors vocabulaire synthétique")
    return value


def _int(path: str, value: Any, maximum: int) -> int:
    if not _is_int(value) or not 0 <= value <= maximum:
        raise TraceValidationError(path, f"entier attendu (0..{maximum})")
    return value


def _validate_event(index: int, event: Any) -> Dict[str, Any]:
    path = f"events[{index}]"
    event = _object(path, event, {"tick", "type", "action", "key", "pointer_id", "x", "y"}, 6)
    tick = _int(path + ".tick", event.get("tick"), MAX_TICK)
    event_type = _enum(path + ".type", event.get("type"), ALLOWED_EVENT_TYPES)
    normalized: Dict[str, Any] = {"tick": tick, "type": event_type}
    if event_type == "key":
        _object(path, event, {"tick", "type", "action", "key"}, 4)
        normalized["action"] = _enum(path + ".action", event.get("action"), ALLOWED_KEY_ACTIONS)
        normalized["key"] = _enum(path + ".key", event.get("key"), ALLOWED_KEYS)
    else:
        _object(path, event, {"tick", "type", "action", "pointer_id", "x", "y"}, 6)
        normalized["action"] = _enum(path + ".action", event.get("action"), ALLOWED_TOUCH_ACTIONS)
        normalized["pointer_id"] = _int(path + ".pointer_id", event.get("pointer_id"), 255)
        normalized["x"] = _int(path + ".x", event.get("x"), MAX_COORD)
        normalized["y"] = _int(path + ".y", event.get("y"), MAX_COORD)
    return normalized


def _validate_expected(expected: Any) -> Dict[str, Any]:
    expected = _object("expected", expected, ALLOWED_EXPECTED_KEYS, MAX_EXPECTED_FIELDS)
    normalized: Dict[str, Any] = {}
    if "outcome" in expected:
        normalized["outcome"] = _enum("expected.outcome", expected["outcome"], ALLOWED_OUTCOMES)
    if "final_score" in expected:
        normalized["final_score"] = _int("expected.final_score", expected["final_score"], MAX_SEED)
    return normalized


def _validate_metadata(metadata: Any) -> Dict[str, str]:
    metadata = _object("metadata", metadata, _METADATA_KEYS, MAX_METADATA)
    normalized = {}
    for key in _METADATA_KEYS:
        if key not in metadata:
            continue
        value = metadata[key]
        if key == "case":
            if type(value) is not str or len(value) > 11 or _CASE.fullmatch(value) is None:
                raise TraceValidationError("metadata.case", "identifiant de scénario synthétique attendu")
            normalized[key] = value
        else:
            normalized[key] = _enum("metadata." + key, value, _METADATA_OPTIONS[key])
    return normalized


def validate_trace(raw: Any) -> Dict[str, Any]:
    """Accept only the bounded plain-JSON shape; return canonical field order.

    This validates data structure, not the semantics of any game or replay.
    """
    raw = _object("", raw, {"schema", "seed", "metadata", "events", "expected"}, 5)
    schema = _enum("schema", raw.get("schema"), (SCHEMA_VERSION,))
    seed = _int("seed", raw.get("seed"), MAX_SEED)
    events_raw = raw.get("events")
    if type(events_raw) is not list:
        raise TraceValidationError("events", "liste attendue")
    if len(events_raw) > MAX_EVENTS:
        raise TraceValidationError("events", f"trop d'événements (> {MAX_EVENTS})")
    metadata = _validate_metadata(raw.get("metadata", {}))
    expected = _validate_expected(raw.get("expected", {}))
    events, previous_tick = [], -1
    for index, event in enumerate(events_raw):
        normalized = _validate_event(index, event)
        if normalized["tick"] < previous_tick:
            raise TraceValidationError(f"events[{index}].tick", "tick non monotone")
        previous_tick = normalized["tick"]
        events.append(normalized)
    return {"schema": schema, "seed": seed, "metadata": metadata, "events": events, "expected": expected}


def trace_summary(trace: Dict[str, Any]) -> Tuple[int, int, int]:
    """Summary of a trace after validating it; intended for synthetic fixtures."""
    trace = validate_trace(trace)
    last_tick = trace["events"][-1]["tick"] if trace["events"] else 0
    return trace["seed"], len(trace["events"]), last_tick

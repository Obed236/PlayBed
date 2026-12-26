"""PlayBed SDK v0.3: bounded and redacted synthetic trace comparison.

No file IO, browser, network, telemetry, runtime integration or candidate
execution. The report names only schema-defined fields, not input values.
"""
from __future__ import annotations

import json
from typing import Any, Dict, Optional

from sdk.replay_trace import MAX_EVENTS, MAX_TICK, SCHEMA_VERSION, TraceValidationError, validate_trace

MAX_JSON_BYTES = 2 * 1024 * 1024
MAX_JSON_DEPTH = 8
MAX_OBJECT_FIELDS = 16
MAX_JSON_TOKENS = MAX_EVENTS*16+1024
MAX_REPORT_LINES = 200
MAX_REPORT_BYTES = 16_000

_EVENT_FIELD_ORDER = ("tick", "type", "action", "key", "pointer_id", "x", "y")
_MISSING = object()


def _reject_json(_token=None):
    raise TraceValidationError("", "JSON invalide : nombre non autorisé")


def _parse_int(token):
    # Reject huge integer tokens before converting them to Python integers.
    if len(token) - int(token.startswith("-")) > len(str(MAX_TICK)):
        raise TraceValidationError("", "JSON invalide : entier hors bornes")
    value = int(token)
    if abs(value) > MAX_TICK:
        raise TraceValidationError("", "JSON invalide : entier hors bornes")
    return value


def _object_pairs(pairs):
    if len(pairs) > MAX_OBJECT_FIELDS:
        raise TraceValidationError("", "JSON invalide : trop de champs")
    result = {}
    for key, value in pairs:
        if key in result:
            raise TraceValidationError("", "JSON invalide : clé dupliquée")
        result[key] = value
    return result


def _check_text(raw_json):
    # Bound before encoding or invoking the JSON decoder.
    if type(raw_json) is not str:
        raise TraceValidationError("", "JSON invalide : texte attendu")
    if len(raw_json) > MAX_JSON_BYTES:
        raise TraceValidationError("", "JSON invalide : taille maximale dépassée")
    # Single bounded pre-scan: count UTF-8 bytes without allocating an
    # encoded copy, track JSON nesting/commas outside strings and cap
    # structural tokens before the decoder constructs Python containers.
    byte_count, stack, quoted, escaped, tokens = 0, [], False, False, 0
    for ch in raw_json:
        code = ord(ch)
        if 0xD800 <= code <= 0xDFFF:
            raise TraceValidationError("", "JSON invalide : encodage")
        byte_count += 1 if code <= 0x7F else 2 if code <= 0x7FF else 3 if code <= 0xFFFF else 4
        if byte_count > MAX_JSON_BYTES:
            raise TraceValidationError("", "JSON invalide : taille maximale dépassée")
        if quoted:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                quoted = False
            continue
        if ch == '"':
            quoted = True
            continue
        if ch in "{[]},:":
            tokens += 1
            if tokens > MAX_JSON_TOKENS:
                raise TraceValidationError("", "JSON invalide : trop de structures")
        if ch in "{[":
            stack.append(["}" if ch == "{" else "]", 0])
            if len(stack) > MAX_JSON_DEPTH:
                raise TraceValidationError("", "JSON invalide : structure trop profonde")
        elif ch in "}]":
            if not stack or stack[-1][0] != ch:
                raise TraceValidationError("", "JSON invalide : structure incorrecte")
            stack.pop()
        elif ch == "," and stack:
            stack[-1][1] += 1
            limit = MAX_OBJECT_FIELDS if stack[-1][0] == "}" else MAX_EVENTS
            if stack[-1][1] >= limit:
                raise TraceValidationError("", "JSON invalide : trop d'éléments")
    if quoted or stack:
        raise TraceValidationError("", "JSON invalide : structure incorrecte")


def load_trace(raw_json: str) -> Dict[str, Any]:
    """Load bounded JSON text and validate it, without echoing input fragments."""
    _check_text(raw_json)
    try:
        raw = json.loads(raw_json, object_pairs_hook=_object_pairs,
                         parse_int=_parse_int, parse_float=_reject_json,
                         parse_constant=_reject_json)
    except TraceValidationError:
        raise
    except (ValueError, TypeError, UnicodeError, RecursionError, OverflowError):
        raise TraceValidationError("", "JSON invalide : syntaxe") from None
    return validate_trace(raw)


def _result(equal, report):
    return {"equal": equal, "report": report, "publication_allowed": False,
            "candidate_executed": False}


class _Report:
    def __init__(self):
        self.lines = []
        self.total = 0
        self.bytes = 0

    def add(self, field, reason="différent"):
        self.total += 1
        line = f"- {field} : {reason}"
        # Reserve one line for the header, one for a truncation marker.
        # All fields/reasons passed here are internal, bounded strings.
        if len(self.lines) < MAX_REPORT_LINES-2 and self.bytes+len(line.encode('utf-8'))+1 <= MAX_REPORT_BYTES-512:
            self.lines.append(line)
            self.bytes += len(line.encode('utf-8'))+1

    def finish(self, event_count):
        if not self.total:
            return _result(True, f"Traces identiques (schema {SCHEMA_VERSION}, {event_count} événements).")
        lines = [f"Traces différentes : {self.total} différence(s).", *self.lines]
        if len(self.lines) < self.total:
            lines.append(f"- ... rapport tronqué ({self.total-len(self.lines)} différences non affichées)")
        return _result(False, "\n".join(lines))


def _compare_fields(report, a, b, order, prefix, brackets=False):
    for key in order:
        va, vb = a.get(key, _MISSING), b.get(key, _MISSING)
        if va != vb:
            field = f"{prefix}[{key!r}]" if brackets else f"{prefix}.{key}"
            reason = "absent dans A" if va is _MISSING else "absent dans B" if vb is _MISSING else "différent"
            report.add(field, reason)


def _compare_normalized(a, b):
    report = _Report()
    if a["seed"] != b["seed"]:
        report.add("seed")
    _compare_fields(report, a["metadata"], b["metadata"], sorted(set(a["metadata"])|set(b["metadata"])), "metadata", True)
    events_a, events_b = a["events"], b["events"]
    if len(events_a) != len(events_b):
        report.add("events", "longueurs différentes")
    for index, (ea, eb) in enumerate(zip(events_a, events_b)):
        _compare_fields(report, ea, eb, _EVENT_FIELD_ORDER, f"events[{index}]")
    _compare_fields(report, a["expected"], b["expected"], sorted(set(a["expected"])|set(b["expected"])), "expected", True)
    return report.finish(len(events_a))


def _compare(a, b, loader):
    errors = []
    normalized = []
    for label, raw in (("A", a), ("B", b)):
        try:
            normalized.append(loader(raw))
        except TraceValidationError as exc:
            # Paths and messages come exclusively from the schema/decoder,
            # never from arbitrary field names, values, exception repr or paths.
            errors.append(f"- trace {label} : {exc}")
    if errors:
        return _result(False, "\n".join(["Comparaison impossible : trace invalide.", *errors, f"(limite événements : {MAX_EVENTS})"]))
    return _compare_normalized(*normalized)


def compare_traces(trace_a: Dict[str, Any], trace_b: Dict[str, Any]) -> Dict[str, Any]:
    """Validate both plain data objects before comparing; no bypass path."""
    return _compare(trace_a, trace_b, validate_trace)


def compare_json_traces(json_a: str, json_b: str) -> Dict[str, Any]:
    """Load, validate and compare two bounded JSON strings."""
    return _compare(json_a, json_b, load_trace)

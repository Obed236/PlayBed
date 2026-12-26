"""PlayBed SDK v0.3 : comparaison lisible de deux traces de replay.

Charge et valide deux traces (schéma playbed.sdk.replay/1), les compare champ
par champ (graine, métadonnées, événements, résultat attendu) et produit un
rapport texte lisible limité en taille. Aucun réseau, aucune exécution.
"""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

from sdk.replay_trace import (
    MAX_EVENTS,
    SCHEMA_VERSION,
    TraceValidationError,
    validate_trace,
)

MAX_REPORT_LINES = 200

_EVENT_FIELD_ORDER = ("tick", "type", "action", "key", "pointer_id", "x", "y")


def load_trace(raw_json: str) -> Dict[str, Any]:
    """Charge une trace depuis une chaîne JSON puis la valide strictement."""
    try:
        raw = json.loads(raw_json)
    except (ValueError, TypeError) as exc:
        raise TraceValidationError("", f"JSON invalide ({exc})") from exc
    return validate_trace(raw)


def diff_events(
    events_a: List[Dict[str, Any]], events_b: List[Dict[str, Any]], max_lines: int
) -> List[str]:
    """Compare les listes d'événements, en longueur puis champ par champ."""
    lines: List[str] = []
    if len(events_a) != len(events_b):
        lines.append(
            f"- events : longueurs différentes ({len(events_a)} vs {len(events_b)} événements)"
        )

    common = min(len(events_a), len(events_b))
    differences = 0
    for index in range(common):
        ea, eb = events_a[index], events_b[index]
        if ea == eb:
            continue
        differences += 1
        for field in _EVENT_FIELD_ORDER:
            va, vb = ea.get(field, "<absent>"), eb.get(field, "<absent>")
            if va != vb:
                if len(lines) >= max_lines:
                    lines.append(f"- ... rapport tronqué (plus de {max_lines} lignes)")
                    return lines
                lines.append(
                    f"- events[{index}].{field} : {va!r} (trace A) vs {vb!r} (trace B)"
                )
                break
    if len(events_a) == len(events_b) and differences == 0:
        return []
    return lines


def compare_traces(
    trace_a: Dict[str, Any], trace_b: Dict[str, Any]
) -> Dict[str, Any]:
    """Compare deux traces déjà validées et renvoie un rapport structuré."""
    lines: List[str] = []
    equal = True

    if trace_a["schema"] != trace_b["schema"]:
        equal = False
        lines.append(
            f"- schema : {trace_a['schema']!r} (A) vs {trace_b['schema']!r} (B)"
        )

    if trace_a["seed"] != trace_b["seed"]:
        equal = False
        lines.append(f"- seed : {trace_a['seed']} (A) vs {trace_b['seed']} (B)")

    meta_a, meta_b = trace_a["metadata"], trace_b["metadata"]
    for key in sorted(set(meta_a) | set(meta_b)):
        va, vb = meta_a.get(key), meta_b.get(key)
        if va != vb:
            equal = False
            if len(lines) < MAX_REPORT_LINES:
                lines.append(
                    f"- metadata[{key!r}] : {va!r} (A) vs {vb!r} (B)"
                )

    event_lines = diff_events(trace_a["events"], trace_b["events"], MAX_REPORT_LINES - len(lines))
    if event_lines:
        equal = False
        lines.extend(event_lines)

    if trace_a["expected"] != trace_b["expected"]:
        equal = False
        exp_a, exp_b = trace_a["expected"], trace_b["expected"]
        for key in sorted(set(exp_a) | set(exp_b)):
            va, vb = exp_a.get(key), exp_b.get(key)
            if va != vb:
                lines.append(f"- expected[{key!r}] : {va!r} (A) vs {vb!r} (B)")

    header = (
        "Traces identiques (schema {}, seed {}, {} événements).".format(
            SCHEMA_VERSION, trace_a["seed"], len(trace_a["events"])
        )
        if equal
        else "Traces différentes : {} lignes de différence.".format(len(lines))
    )
    report = "\n".join([header] + lines[: MAX_REPORT_LINES - 1])
    return {"equal": equal, "report": report}


def compare_json_traces(json_a: str, json_b: str) -> Dict[str, Any]:
    """Charge, valide puis compare deux traces données en JSON texte.

    Si l'une des deux est invalide, le rapport l'indique explicitement.
    """
    error_a: Optional[str] = None
    error_b: Optional[str] = None
    try:
        trace_a: Optional[Dict[str, Any]] = load_trace(json_a)
    except TraceValidationError as exc:
        trace_a = None
        error_a = str(exc)
    try:
        trace_b: Optional[Dict[str, Any]] = load_trace(json_b)
    except TraceValidationError as exc:
        trace_b = None
        error_b = str(exc)

    if error_a or error_b:
        lines = ["Comparaison impossible : trace invalide."]
        if error_a:
            lines.append(f"- trace A : {error_a}")
        if error_b:
            lines.append(f"- trace B : {error_b}")
        lines.append(f"(limite événements : {MAX_EVENTS})")
        return {"equal": False, "report": "\n".join(lines)}
    assert trace_a is not None and trace_b is not None
    return compare_traces(trace_a, trace_b)

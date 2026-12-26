"""Tests adversariaux et bornes du SDK v0.3 : traces de replay (playbed.sdk.replay/1).

Auto-contenu : aucun réseau, aucune base, aucun navigateur, aucune exécution
de code candidat. Conventions du dépôt : pytest, import direct du module sdk.
"""

import pytest

from sdk.replay_trace import (
    MAX_EVENTS,
    MAX_SEED,
    SCHEMA_VERSION,
    TraceValidationError,
    trace_summary,
    validate_trace,
)


def base_trace(**overrides):
    trace = {
        "schema": SCHEMA_VERSION,
        "seed": 42,
        "events": [
            {"tick": 0, "type": "key", "action": "down", "key": "Space"},
            {"tick": 10, "type": "touch", "action": "down", "pointer_id": 1, "x": 10, "y": 20},
        ],
        "expected": {"outcome": "ok", "final_score": 3},
    }
    trace.update(overrides)
    return trace


# --- traces valides -------------------------------------------------------

def test_trace_valide_se_normalize_sans_modification():
    normalized = validate_trace(base_trace())
    assert normalized["schema"] == SCHEMA_VERSION
    assert normalized["seed"] == 42
    assert len(normalized["events"]) == 2
    assert normalized["expected"]["outcome"] == "ok"


def test_trace_vide_est_valide():
    normalized = validate_trace({"schema": SCHEMA_VERSION, "seed": 0, "events": []})
    assert normalized["events"] == []
    assert normalized["expected"] == {}
    assert trace_summary(normalized) == (0, 0, 0)


def test_ticks_egaux_sont_acceptes():
    trace = base_trace()
    trace["events"][1]["tick"] = 0  # non décroissant, égalité permise
    assert validate_trace(trace)["events"][1]["tick"] == 0


def test_bornes_maximales_acceptees():
    trace = base_trace()
    trace["seed"] = MAX_SEED
    trace["events"] = [
        {"tick": 10**12, "type": "touch", "action": "move", "pointer_id": 255, "x": 100000, "y": 100000},
        {"tick": 10**12, "type": "key", "action": "up", "key": "A" * 128},
    ]
    trace["metadata"] = {f"m{i}": "v" for i in range(16)}
    normalized = validate_trace(trace)
    assert normalized["seed"] == MAX_SEED


# --- erreurs racine -------------------------------------------------------

def test_racine_non_objet_rejetee():
    with pytest.raises(TraceValidationError) as err:
        validate_trace([1, 2])
    assert err.value.path == ""


def test_champ_racine_inconnu_rejete():
    with pytest.raises(TraceValidationError) as err:
        validate_trace(base_trace(telometrie=True))
    assert "telometrie" in err.value.message


def test_schema_inconnu_rejete():
    with pytest.raises(TraceValidationError) as err:
        validate_trace(base_trace(schema="playbed.sdk.replay/2"))
    assert err.value.path == "schema"


def test_schema_absent_rejete():
    trace = base_trace()
    del trace["schema"]
    with pytest.raises(TraceValidationError):
        validate_trace(trace)


# --- graine ---------------------------------------------------------------

def test_seed_flottant_rejete():
    with pytest.raises(TraceValidationError) as err:
        validate_trace(base_trace(seed=1.5))
    assert err.value.path == "seed"


def test_seed_booleen_rejete():
    with pytest.raises(TraceValidationError) as err:
        validate_trace(base_trace(seed=True))
    assert err.value.path == "seed"


def test_seed_negatif_rejete():
    with pytest.raises(TraceValidationError):
        validate_trace(base_trace(seed=-1))


def test_seed_trop_grand_rejete():
    with pytest.raises(TraceValidationError):
        validate_trace(base_trace(seed=MAX_SEED + 1))


def test_seed_absent_rejete():
    trace = base_trace()
    del trace["seed"]
    with pytest.raises(TraceValidationError):
        validate_trace(trace)


# --- événements -----------------------------------------------------------

def test_events_non_liste_rejete():
    with pytest.raises(TraceValidationError) as err:
        validate_trace(base_trace(events={"tick": 0}))
    assert err.value.path == "events"


def test_evenement_non_objet_rejete():
    with pytest.raises(TraceValidationError) as err:
        validate_trace(base_trace(events=["tick"]))
    assert err.value.path == "events[0]"


def test_tick_negatif_rejete():
    trace = base_trace()
    trace["events"][0]["tick"] = -1
    with pytest.raises(TraceValidationError) as err:
        validate_trace(trace)
    assert err.value.path == "events[0].tick"


def test_tick_flottant_rejete():
    trace = base_trace()
    trace["events"][0]["tick"] = 0.5
    with pytest.raises(TraceValidationError):
        validate_trace(trace)


def test_tick_non_monotone_rejete():
    trace = base_trace()
    trace["events"][1]["tick"] = trace["events"][0]["tick"] - 1
    with pytest.raises(TraceValidationError) as err:
        validate_trace(trace)
    assert err.value.path == "events[1].tick"
    assert "non monotone" in err.value.message


def test_type_inconnu_rejete():
    trace = base_trace()
    trace["events"][0]["type"] = "mouse"
    with pytest.raises(TraceValidationError) as err:
        validate_trace(trace)
    assert err.value.path == "events[0].type"


def test_action_clavier_inconnue_rejetee():
    trace = base_trace()
    trace["events"][0]["action"] = "press"
    with pytest.raises(TraceValidationError):
        validate_trace(trace)


def test_action_tactile_inconnue_rejetee():
    trace = base_trace()
    trace["events"][1]["action"] = "hover"
    with pytest.raises(TraceValidationError):
        validate_trace(trace)


def test_cle_absente_rejetee():
    trace = base_trace()
    del trace["events"][0]["key"]
    with pytest.raises(TraceValidationError) as err:
        validate_trace(trace)
    assert err.value.path == "events[0].key"


def test_cle_vide_rejetee():
    trace = base_trace()
    trace["events"][0]["key"] = ""
    with pytest.raises(TraceValidationError):
        validate_trace(trace)


def test_cle_trop_longue_rejetee():
    trace = base_trace()
    trace["events"][0]["key"] = "A" * 129
    with pytest.raises(TraceValidationError):
        validate_trace(trace)


def test_cle_avec_nul_rejetee():
    trace = base_trace()
    trace["events"][0]["key"] = "A\x00B"
    with pytest.raises(TraceValidationError):
        validate_trace(trace)


def test_champ_evenement_supplementaire_rejete():
    trace = base_trace()
    trace["events"][0]["shift"] = True
    with pytest.raises(TraceValidationError) as err:
        validate_trace(trace)
    assert "shift" in err.value.message


def test_pointer_id_hors_bornes_rejete():
    trace = base_trace()
    trace["events"][1]["pointer_id"] = 256
    with pytest.raises(TraceValidationError) as err:
        validate_trace(trace)
    assert err.value.path == "events[1].pointer_id"


def test_coordonee_negatives_rejetees():
    trace = base_trace()
    trace["events"][1]["x"] = -1
    with pytest.raises(TraceValidationError) as err:
        validate_trace(trace)
    assert err.value.path == "events[1].x"


def test_coordonee_flottante_rejetee():
    trace = base_trace()
    trace["events"][1]["y"] = 240.0
    with pytest.raises(TraceValidationError):
        validate_trace(trace)


def test_trop_evenements_rejetes():
    trace = base_trace()
    trace["events"] = [
        {"tick": i, "type": "key", "action": "down", "key": "A"} for i in range(MAX_EVENTS + 1)
    ]
    with pytest.raises(TraceValidationError) as err:
        validate_trace(trace)
    assert err.value.path == "events"


# --- metadata et expected --------------------------------------------------

def test_metadata_non_chaine_rejetee():
    with pytest.raises(TraceValidationError) as err:
        validate_trace(base_trace(metadata={"version": 3}))
    assert err.value.path.startswith("metadata.")


def test_metadata_trop_nombreuse_rejetee():
    with pytest.raises(TraceValidationError):
        validate_trace(base_trace(metadata={f"m{i}": "v" for i in range(17)}))


def test_expected_champ_inconnu_rejete():
    with pytest.raises(TraceValidationError) as err:
        validate_trace(base_trace(expected={"outcome": "ok", "capture": True}))
    assert "capture" in err.value.message


def test_expected_score_negatif_rejete():
    with pytest.raises(TraceValidationError) as err:
        validate_trace(base_trace(expected={"final_score": -5}))
    assert err.value.path == "expected.final_score"


def test_expected_non_objet_rejete():
    with pytest.raises(TraceValidationError) as err:
        validate_trace(base_trace(expected=["ok"]))
    assert err.value.path == "expected"


def test_metadata_vide_par_defaut():
    assert validate_trace(base_trace())["metadata"] == {}

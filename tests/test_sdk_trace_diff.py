"""Tests du comparateur de traces SDK v0.3 (sdk/trace_diff.py).

Auto-contenu : aucun réseau, aucune base, aucun navigateur, aucune exécution
de code candidat.
"""

import json

import unittest

from sdk.replay_trace import SCHEMA_VERSION, TraceValidationError, validate_trace
from sdk.trace_diff import compare_json_traces, compare_traces, load_trace


def make_json(**overrides):
    trace = {
        "schema": SCHEMA_VERSION,
        "seed": 7,
        "metadata": {"case": "case-1"},
        "events": [
            {"tick": 0, "type": "key", "action": "down", "key": "Space"},
            {"tick": 5, "type": "touch", "action": "down", "pointer_id": 1, "x": 10, "y": 20},
        ],
        "expected": {"outcome": "ok", "final_score": 2},
    }
    trace.update(overrides)
    return json.dumps(trace)


class ReplayTests(unittest.TestCase):
    def test_load_trace_valide(self):
        trace = load_trace(make_json())
        assert trace["seed"] == 7
        assert len(trace["events"]) == 2


    def test_load_trace_invalide_leve_avec_chemin(self):
        with self.assertRaises(TraceValidationError) as err:
            load_trace('{"schema": "autre", "seed": 1, "events": []}')
        assert err.exception.path == "schema"


    def test_load_json_casse_leve(self):
        with self.assertRaises(TraceValidationError) as err:
            load_trace('{"schema": ')
        assert "JSON invalide" in err.exception.message


    def test_comparaison_identiques(self):
        result = compare_json_traces(make_json(), make_json())
        assert result["equal"] is True
        assert "identiques" in result["report"]


    def test_comparaison_seed_differents(self):
        result = compare_json_traces(make_json(), make_json(seed=8))
        assert result["equal"] is False
        assert "seed" in result["report"]
        assert "7" not in result["report"] and "8" not in result["report"]


    def test_comparaison_champ_evenement(self):
        modified = json.loads(make_json())
        modified["events"][1]["y"] = 21
        result = compare_traces(load_trace(make_json()), load_trace(json.dumps(modified)))
        assert result["equal"] is False
        assert "events[1].y" in result["report"]


    def test_comparaison_longueurs_differentes(self):
        shorter = json.loads(make_json())
        shorter["events"].pop()
        result = compare_traces(load_trace(make_json()), load_trace(json.dumps(shorter)))
        assert result["equal"] is False
        assert "longueurs différentes" in result["report"]


    def test_comparaison_evenement_supprime_non_masque(self):
        shorter = json.loads(make_json())
        shorter["events"].pop()
        result = compare_traces(load_trace(json.dumps(shorter)), load_trace(make_json()))
        assert result["equal"] is False


    def test_comparaison_metadata_differente(self):
        result = compare_json_traces(make_json(), make_json(metadata={"case": "case-2"}))
        assert result["equal"] is False
        assert "metadata" in result["report"]


    def test_comparaison_expected_different(self):
        result = compare_json_traces(make_json(), make_json(expected={"outcome": "ko"}))
        assert result["equal"] is False
        assert "expected['outcome']" in result["report"]


    def test_comparaison_avec_trace_invalide_ne_leve_pas(self):
        result = compare_json_traces(make_json(), '{"schema": "autre", "seed": 1}')
        assert result["equal"] is False
        assert "trace invalide" in result["report"]
        assert "trace B" in result["report"]


    def test_comparaison_deux_traces_invalides(self):
        result = compare_json_traces('[]', '{"schema": "autre"}')
        assert result["equal"] is False
        assert "trace A" in result["report"] and "trace B" in result["report"]


    def test_rapport_borne(self):
        many = {
            "schema": SCHEMA_VERSION,
            "seed": 1,
            "events": [
                {"tick": i, "type": "key", "action": "down", "key": "KeyA"}
                for i in range(300)
            ],
        }
        other = dict(many)
        other["events"] = [
            {"tick": i, "type": "key", "action": "down", "key": "KeyB"}
            for i in range(300)
        ]
        result = compare_traces(validate_trace(many), validate_trace(other))
        assert result["equal"] is False
        assert len(result["report"].splitlines()) <= 200
        assert "tronqué" in result["report"]


    def test_rapport_ne_contient_pas_de_donnee_hors_traces(self):
        result = compare_json_traces(make_json(), make_json(seed=9))
        for ligne in result["report"].splitlines():
            assert "http" not in ligne

if __name__ == "__main__":
    unittest.main()

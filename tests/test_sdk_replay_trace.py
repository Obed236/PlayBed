"""Tests adversariaux et bornes du SDK v0.3 : traces de replay (playbed.sdk.replay/1).

Auto-contenu : aucun réseau, aucune base, aucun navigateur, aucune exécution
de code candidat. Conventions du dépôt : unittest, import direct du module sdk.
"""

import unittest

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

class ReplayTests(unittest.TestCase):
    def test_trace_valide_se_normalize_sans_modification(self):
        normalized = validate_trace(base_trace())
        assert normalized["schema"] == SCHEMA_VERSION
        assert normalized["seed"] == 42
        assert len(normalized["events"]) == 2
        assert normalized["expected"]["outcome"] == "ok"


    def test_trace_vide_est_valide(self):
        normalized = validate_trace({"schema": SCHEMA_VERSION, "seed": 0, "events": []})
        assert normalized["events"] == []
        assert normalized["expected"] == {}
        assert trace_summary(normalized) == (0, 0, 0)


    def test_ticks_egaux_sont_acceptes(self):
        trace = base_trace()
        trace["events"][1]["tick"] = 0  # non décroissant, égalité permise
        assert validate_trace(trace)["events"][1]["tick"] == 0


    def test_bornes_maximales_acceptees(self):
        trace = base_trace()
        trace["seed"] = MAX_SEED
        trace["events"] = [
            {"tick": 10**12, "type": "touch", "action": "move", "pointer_id": 255, "x": 100000, "y": 100000},
            {"tick": 10**12, "type": "key", "action": "up", "key": "KeyZ"},
        ]
        trace["metadata"] = {"case":"case-999999","mode":"solo","input":"mixed","viewport":"1280"}
        normalized = validate_trace(trace)
        assert normalized["seed"] == MAX_SEED


    # --- erreurs racine -------------------------------------------------------

    def test_racine_non_objet_rejetee(self):
        with self.assertRaises(TraceValidationError) as err:
            validate_trace([1, 2])
        assert err.exception.path == ""


    def test_champ_racine_inconnu_rejete(self):
        with self.assertRaises(TraceValidationError) as err:
            validate_trace(base_trace(telometrie=True))
        assert "telometrie" not in err.exception.message


    def test_schema_inconnu_rejete(self):
        with self.assertRaises(TraceValidationError) as err:
            validate_trace(base_trace(schema="playbed.sdk.replay/2"))
        assert err.exception.path == "schema"


    def test_schema_absent_rejete(self):
        trace = base_trace()
        del trace["schema"]
        with self.assertRaises(TraceValidationError):
            validate_trace(trace)


    # --- graine ---------------------------------------------------------------

    def test_seed_flottant_rejete(self):
        with self.assertRaises(TraceValidationError) as err:
            validate_trace(base_trace(seed=1.5))
        assert err.exception.path == "seed"


    def test_seed_booleen_rejete(self):
        with self.assertRaises(TraceValidationError) as err:
            validate_trace(base_trace(seed=True))
        assert err.exception.path == "seed"


    def test_seed_negatif_rejete(self):
        with self.assertRaises(TraceValidationError):
            validate_trace(base_trace(seed=-1))


    def test_seed_trop_grand_rejete(self):
        with self.assertRaises(TraceValidationError):
            validate_trace(base_trace(seed=MAX_SEED + 1))


    def test_seed_absent_rejete(self):
        trace = base_trace()
        del trace["seed"]
        with self.assertRaises(TraceValidationError):
            validate_trace(trace)


    # --- événements -----------------------------------------------------------

    def test_events_non_liste_rejete(self):
        with self.assertRaises(TraceValidationError) as err:
            validate_trace(base_trace(events={"tick": 0}))
        assert err.exception.path == "events"


    def test_evenement_non_objet_rejete(self):
        with self.assertRaises(TraceValidationError) as err:
            validate_trace(base_trace(events=["tick"]))
        assert err.exception.path == "events[0]"


    def test_tick_negatif_rejete(self):
        trace = base_trace()
        trace["events"][0]["tick"] = -1
        with self.assertRaises(TraceValidationError) as err:
            validate_trace(trace)
        assert err.exception.path == "events[0].tick"


    def test_tick_flottant_rejete(self):
        trace = base_trace()
        trace["events"][0]["tick"] = 0.5
        with self.assertRaises(TraceValidationError):
            validate_trace(trace)


    def test_tick_non_monotone_rejete(self):
        trace = base_trace()
        trace["events"][0]["tick"] = 2
        trace["events"][1]["tick"] = 1
        with self.assertRaises(TraceValidationError) as err:
            validate_trace(trace)
        assert err.exception.path == "events[1].tick"
        assert "non monotone" in err.exception.message


    def test_type_inconnu_rejete(self):
        trace = base_trace()
        trace["events"][0]["type"] = "mouse"
        with self.assertRaises(TraceValidationError) as err:
            validate_trace(trace)
        assert err.exception.path == "events[0].type"


    def test_action_clavier_inconnue_rejetee(self):
        trace = base_trace()
        trace["events"][0]["action"] = "press"
        with self.assertRaises(TraceValidationError):
            validate_trace(trace)


    def test_action_tactile_inconnue_rejetee(self):
        trace = base_trace()
        trace["events"][1]["action"] = "hover"
        with self.assertRaises(TraceValidationError):
            validate_trace(trace)


    def test_cle_absente_rejetee(self):
        trace = base_trace()
        del trace["events"][0]["key"]
        with self.assertRaises(TraceValidationError) as err:
            validate_trace(trace)
        assert err.exception.path == "events[0].key"


    def test_cle_vide_rejetee(self):
        trace = base_trace()
        trace["events"][0]["key"] = ""
        with self.assertRaises(TraceValidationError):
            validate_trace(trace)


    def test_cle_trop_longue_rejetee(self):
        trace = base_trace()
        trace["events"][0]["key"] = "A" * 129
        with self.assertRaises(TraceValidationError):
            validate_trace(trace)


    def test_cle_avec_nul_rejetee(self):
        trace = base_trace()
        trace["events"][0]["key"] = "A\x00B"
        with self.assertRaises(TraceValidationError):
            validate_trace(trace)


    def test_champ_evenement_supplementaire_rejete(self):
        trace = base_trace()
        trace["events"][0]["shift"] = True
        with self.assertRaises(TraceValidationError) as err:
            validate_trace(trace)
        assert "shift" not in err.exception.message


    def test_pointer_id_hors_bornes_rejete(self):
        trace = base_trace()
        trace["events"][1]["pointer_id"] = 256
        with self.assertRaises(TraceValidationError) as err:
            validate_trace(trace)
        assert err.exception.path == "events[1].pointer_id"


    def test_coordonee_negatives_rejetees(self):
        trace = base_trace()
        trace["events"][1]["x"] = -1
        with self.assertRaises(TraceValidationError) as err:
            validate_trace(trace)
        assert err.exception.path == "events[1].x"


    def test_coordonee_flottante_rejetee(self):
        trace = base_trace()
        trace["events"][1]["y"] = 240.0
        with self.assertRaises(TraceValidationError):
            validate_trace(trace)


    def test_trop_evenements_rejetes(self):
        trace = base_trace()
        trace["events"] = [
            {"tick": i, "type": "key", "action": "down", "key": "A"} for i in range(MAX_EVENTS + 1)
        ]
        with self.assertRaises(TraceValidationError) as err:
            validate_trace(trace)
        assert err.exception.path == "events"


    # --- metadata et expected --------------------------------------------------

    def test_metadata_non_chaine_rejetee(self):
        with self.assertRaises(TraceValidationError) as err:
            validate_trace(base_trace(metadata={"version": 3}))
        assert err.exception.path == "metadata"


    def test_metadata_trop_nombreuse_rejetee(self):
        with self.assertRaises(TraceValidationError):
            validate_trace(base_trace(metadata={f"m{i}": "v" for i in range(17)}))


    def test_expected_champ_inconnu_rejete(self):
        with self.assertRaises(TraceValidationError) as err:
            validate_trace(base_trace(expected={"outcome": "ok", "capture": True}))
        assert "capture" not in err.exception.message


    def test_expected_score_negatif_rejete(self):
        with self.assertRaises(TraceValidationError) as err:
            validate_trace(base_trace(expected={"final_score": -5}))
        assert err.exception.path == "expected.final_score"


    def test_expected_non_objet_rejete(self):
        with self.assertRaises(TraceValidationError) as err:
            validate_trace(base_trace(expected=["ok"]))
        assert err.exception.path == "expected"


    def test_metadata_vide_par_defaut(self):
        assert validate_trace(base_trace())["metadata"] == {}

if __name__ == "__main__":
    unittest.main()

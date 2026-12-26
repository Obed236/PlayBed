"""Adversarial v0.3 tests: synthetic in-memory data only, no candidate execution."""
import json
import unittest
from unittest.mock import patch

from sdk.replay_trace import (
    ALLOWED_KEYS, MAX_EVENTS, MAX_SEED, MAX_TICK, SCHEMA_VERSION,
    TraceValidationError, trace_summary, validate_trace,
)
from sdk.trace_diff import (
    MAX_JSON_BYTES, MAX_JSON_DEPTH, MAX_REPORT_BYTES, MAX_REPORT_LINES,
    compare_json_traces, compare_traces, load_trace,
)

SECRET="SYNTHETIC_SECRET_DO_NOT_ECHO_/tmp/private/user@example.invalid"
def fixture(**overrides):
    trace={"schema":SCHEMA_VERSION,"seed":123,
           "metadata":{"case":"case-1","input":"mixed","mode":"solo","viewport":"390"},
           "events":[{"tick":0,"type":"key","action":"down","key":"ArrowLeft"},
                     {"tick":5,"type":"touch","action":"down","pointer_id":1,"x":12,"y":13}],
           "expected":{"outcome":"won","final_score":3}}
    trace.update(overrides)
    return trace

class TraceAdversarialTests(unittest.TestCase):
    def assert_invalid_json(self, text):
        with self.assertRaises(TraceValidationError) as err:
            load_trace(text)
        self.assertNotIn(SECRET,str(err.exception))
        result=compare_json_traces(json.dumps(fixture()),text)
        self.assertFalse(result["equal"])
        self.assertFalse(result["publication_allowed"])
        self.assertFalse(result["candidate_executed"])
        self.assertIn("trace invalide",result["report"])
        self.assertNotIn(SECRET,result["report"])
        return result

    def test_duplicate_keys_at_every_level(self):
        for text in (
            json.dumps(fixture()).replace('"seed": 123','"seed": 123, "seed": 5'),
            json.dumps(fixture()).replace('"tick": 0','"tick": 0, "tick": 1'),
            json.dumps(fixture()).replace('"case": "case-1"','"case": "case-1", "case": "case-2"'),
            json.dumps({"schema":SCHEMA_VERSION,"seed":1,"events":[]})[:-1]+
                f', "{SECRET}": 1, "{SECRET}": 2}}',
        ):
            with self.subTest():
                result=self.assert_invalid_json(text)
                self.assertIn("clé dupliquée",result["report"])

    def test_nonfinite_float_and_huge_integers_rejected(self):
        for token in ("NaN","Infinity","-Infinity","1.0","1e309","-0.0","9"*100_000):
            with self.subTest(token=token[:20]):
                self.assert_invalid_json(json.dumps(fixture()).replace('"seed": 123','"seed": '+token))

    def test_oversized_and_deep_rejected_before_decoder(self):
        for text in (" "*(MAX_JSON_BYTES+1),"é"*(MAX_JSON_BYTES//2+1),"["*(MAX_JSON_DEPTH+1)+"]"*(MAX_JSON_DEPTH+1),"[" + ",".join("0" for _ in range(MAX_EVENTS+1)) + "]","{" + ",".join(f'"k{i}":0' for i in range(17)) + "}"):
            with self.subTest():
                with patch("sdk.trace_diff.json.loads",side_effect=AssertionError("decoder should not run")):
                    with self.assertRaises(TraceValidationError):load_trace(text)

    def test_depth_scan_respects_escaped_quotes_and_brackets(self):
        text=json.dumps(fixture(expected={"outcome":"\\"+('"'+"["*20)}))
        result=self.assert_invalid_json(text)
        self.assertIn("expected.outcome",result["report"])
        self.assertNotIn("profonde",result["report"])

    def test_non_string_and_subclasses_refused_without_hooks(self):
        class EvilStr(str):
            def __len__(self):raise AssertionError("hook")
            def __repr__(self):raise AssertionError("hook")
        class EvilDict(dict):
            def __len__(self):raise AssertionError("hook")
        class Evil:
            def __repr__(self):raise AssertionError("hook")
            def __eq__(self,other):raise AssertionError("hook")
        for raw in (b"{}",bytearray(b"{}"),EvilStr("{}"),None,[]):
            with self.assertRaises(TraceValidationError):load_trace(raw)
        for raw in (EvilDict(fixture()),fixture(seed=Evil()),fixture(schema=Evil()),
                    fixture(events=[{"tick":0,"type":Evil()}])):
            with self.assertRaises(TraceValidationError):validate_trace(raw)
            self.assertFalse(compare_traces(fixture(),raw)["equal"])

    def test_unicode_controls_surrogates_and_free_text_rejected(self):
        for text in (SECRET,"\u202eabc","\u200d","\x00","é","a\n","\ud800"):
            for raw in (fixture(metadata={"case":text}),fixture(expected={"outcome":text}),
                        fixture(events=[{"tick":0,"type":"key","action":"down","key":text}])):
                with self.subTest():
                    result=compare_traces(fixture(),raw)
                    self.assertFalse(result["equal"])
                    self.assertNotIn(SECRET,result["report"])
        self.assert_invalid_json(json.dumps(fixture())+"\ud800")
        self.assert_invalid_json(json.dumps(fixture(metadata={"case":"\ud800"})))

    def test_unknown_keys_and_notes_never_echoed(self):
        for raw in (fixture(**{SECRET:1}),fixture(metadata={SECRET:"x"}),
                    fixture(expected={"notes":SECRET}),fixture(events=[{"tick":0,"type":"key","action":"down","key":"Space",SECRET:1}])):
            result=compare_traces(fixture(),raw)
            self.assertFalse(result["equal"])
            self.assertNotIn(SECRET,result["report"])
            self.assertNotIn(SECRET,str(result))
        self.assert_invalid_json(SECRET) # not treated as a path

    def test_every_integer_rejects_bool_and_invalid_types(self):
        fields=(("seed",),("expected","final_score"),("events",0,"tick"),
                ("events",1,"pointer_id"),("events",1,"x"),("events",1,"y"))
        for path in fields:
            for value in (True,False,1.0,float("nan"),[],{},-1,10**20):
                raw=fixture();parent=raw
                for key in path[:-1]:parent=parent[key]
                parent[path[-1]]=value
                with self.subTest(path=path,value=value):
                    with self.assertRaises(TraceValidationError):validate_trace(raw)

    def test_all_physical_codes_and_canonical_order(self):
        trace=fixture(events=[{"tick":0,"key":key,"action":"down","type":"key"} for key in sorted(ALLOWED_KEYS)])
        normalized=validate_trace(trace)
        self.assertEqual(len(normalized["events"]),len(ALLOWED_KEYS))
        reordered={key:trace[key] for key in reversed(tuple(trace))}
        reordered["metadata"]={key:trace["metadata"][key] for key in reversed(tuple(trace["metadata"]))}
        self.assertEqual(json.dumps(validate_trace(reordered)),json.dumps(normalized))
        self.assertTrue(compare_traces(trace,reordered)["equal"])
        reverse=fixture(events=list(reversed(trace["events"])))
        self.assertFalse(compare_traces(trace,reverse)["equal"])

    def test_raw_direct_comparison_and_summary_cannot_bypass(self):
        raw=fixture(expected={"notes":SECRET})
        self.assertFalse(compare_traces(fixture(),raw)["equal"])
        with self.assertRaises(TraceValidationError):trace_summary(raw)
        self.assertEqual(trace_summary(fixture()),(123,2,5))

    def test_report_values_redacted_and_all_fields_compared(self):
        a,b=fixture(),fixture()
        b["seed"]=456
        b["metadata"]["case"]="case-654321"
        b["events"][0]["key"]="KeyQ";b["events"][0]["action"]="up"
        b["events"][1]["pointer_id"]=8;b["events"][1]["x"]=98765
        b["expected"]["outcome"]="lost";b["expected"]["final_score"]=65432
        first=compare_traces(a,b);second=compare_json_traces(json.dumps(a),json.dumps(b))
        self.assertEqual(first,second);self.assertFalse(first["equal"])
        for field in ("seed","metadata['case']","events[0].key","events[0].action","events[1].pointer_id","events[1].x","expected['outcome']","expected['final_score']"):
            self.assertIn(field,first["report"])
        for value in ("456","case-654321","KeyQ","ArrowLeft","98765","65432","lost"):
            self.assertNotIn(value,first["report"])

    def test_maximum_events_diff_bound_marker_and_determinism(self):
        events=[{"tick":MAX_TICK,"type":"touch","action":"down","pointer_id":255,"x":100000,"y":100000} for _ in range(MAX_EVENTS)]
        a=fixture(seed=MAX_SEED,events=events)
        b=fixture(seed=0,events=[dict(e,x=0,y=0) for e in events])
        self.assertEqual(len(load_trace(json.dumps(a))["events"]),MAX_EVENTS)
        result=compare_json_traces(json.dumps(a),json.dumps(b))
        self.assertFalse(result["equal"])
        self.assertIn("20001 différence(s)",result["report"])
        self.assertIn("tronqué",result["report"])
        self.assertLessEqual(len(result["report"].splitlines()),MAX_REPORT_LINES)
        self.assertLessEqual(len(result["report"].encode("utf-8")),MAX_REPORT_BYTES)
        self.assertEqual(result,compare_traces(a,b))

    def test_no_file_network_or_subprocess_calls(self):
        a,b=json.dumps(fixture()),json.dumps(fixture(seed=9))
        with patch("builtins.open",side_effect=AssertionError("file IO")),             patch("os.open",side_effect=AssertionError("file IO")),             patch("socket.socket.connect",side_effect=AssertionError("network")),             patch("subprocess.Popen",side_effect=AssertionError("execution")):
            self.assertFalse(compare_json_traces(a,b)["equal"])
            equal=compare_json_traces(a,a)
            self.assertTrue(equal["equal"])
            self.assertFalse(equal["publication_allowed"])
            self.assertFalse(equal["candidate_executed"])

if __name__=="__main__":unittest.main()

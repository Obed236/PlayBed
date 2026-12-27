"""A fixed synthetic replay fixture + independent hand-calculated oracle."""
import copy
import json
import re
from pathlib import Path
import subprocess
import unittest

from sdk.replay_trace import validate_trace
from sdk.trace_diff import compare_json_traces, compare_traces, load_trace

ROOT=Path(__file__).resolve().parents[1]
FIXTURE=ROOT/"sdk/examples/replay/pas-fixes.json"
TEST=ROOT/"tests/sdk_replay_fixed_ticks.cjs"

# Literal independent oracle: derived on paper from the 12 tick table.
# No SDK implementation or JS simulation is used to calculate these values.
POSITIONS=[4,5,4,4,4,5,6,6,5,4,4,4]
SCORES=[0,2,2,2,2,4,4,4,6,6,6,6]


class FixedTicksTest(unittest.TestCase):
    def assert_report_only(self, report):
        self.assertIs(report["publication_allowed"],False)
        self.assertIs(report["candidate_executed"],False)

    def test_trace_validation_and_same_tick_order_are_not_simulation(self):
        raw=FIXTURE.read_text(encoding="utf-8")
        trace=load_trace(raw)
        self.assertEqual(trace["expected"],{"outcome":"complete","final_score":6})
        same=compare_json_traces(raw,raw)
        self.assertTrue(same["equal"])
        self.assert_report_only(same)
        variant=copy.deepcopy(trace)
        variant["events"][10],variant["events"][11]=variant["events"][11],variant["events"][10]
        variant["expected"]["final_score"]=8
        self.assertEqual(validate_trace(variant),variant)
        different=compare_traces(trace,variant)
        self.assertFalse(different["equal"])
        self.assert_report_only(different)
        self.assertEqual(different["report"],(
            "Traces différentes : 3 différence(s).\n"
            "- events[10].action : différent\n"
            "- events[11].action : différent\n"
            "- expected['final_score'] : différent"
        ))
        # A wrong expected score is still structurally valid. Only an
        # independent simulation oracle can disprove its semantic claim.
        wrong=copy.deepcopy(trace)
        wrong["expected"]["final_score"]=99
        self.assertEqual(validate_trace(wrong),wrong)
        self.assertTrue(compare_traces(wrong,wrong)["equal"])
        self.assert_report_only(compare_traces(wrong,wrong))

    def test_fixed_step_demo_matches_independent_expected_history(self):
        # The published tutorial describes the same independent table.
        # Read only this fixed repository document, never execute a block.
        doc=(ROOT/"docs/sdk-replay-tutoriel.md").read_text(encoding="utf-8")
        rows=[tuple(map(int, row)) for row in re.findall(
            r"^\| (\d+) \| [^|]+ \| (\d+) \| (\d+) \|$",doc,re.M)]
        self.assertEqual(rows,list(zip(range(12),POSITIONS,SCORES)))
        trace=load_trace(FIXTURE.read_text(encoding="utf-8"))
        result=subprocess.run(["node",str(TEST)],check=True,capture_output=True,text=True,timeout=10)
        values=json.loads(result.stdout)
        expected={
            "ticks":12,"positions":POSITIONS,"scores":SCORES,
            "outcome":"complete","final_score":6,
        }
        self.assertEqual(values["regular"],expected)
        self.assertEqual(values["grouped"],expected)
        self.assertEqual(trace["expected"],{"outcome":values["regular"]["outcome"],
                                             "final_score":values["regular"]["final_score"]})
        self.assertEqual(values["variant"],{
            "ticks":12,"positions":POSITIONS[:-1]+[5],"scores":SCORES[:-1]+[8],
            "outcome":"complete","final_score":8,
        })

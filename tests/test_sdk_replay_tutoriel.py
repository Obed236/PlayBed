"""Check the exact synthetic examples in the developer tutorial using SDK v0.3."""
import ast
import copy
from pathlib import Path
import re
import unittest

from sdk.replay_trace import TraceValidationError, validate_trace
from sdk.trace_diff import compare_json_traces, compare_traces, load_trace

DOCUMENT = Path(__file__).resolve().parents[1] / "docs" / "sdk-replay-tutoriel.md"


def documented_examples():
    """Parse only string literals, never execute a documentation code block."""
    document = DOCUMENT.read_text(encoding="utf-8")
    blocks = re.findall(r"^\`\`\`python\n(.*?)^\`\`\`$", document, flags=re.MULTILINE | re.DOTALL)
    examples = {}
    for block in blocks:
        tree = ast.parse(block)
        for node in tree.body:
            if (
                isinstance(node, ast.Assign)
                and len(node.targets) == 1
                and isinstance(node.targets[0], ast.Name)
                and node.targets[0].id in {"TRACE_A_JSON", "TRACE_B_JSON"}
            ):
                name = node.targets[0].id
                if name in examples:
                    raise AssertionError(f"Duplicate documented example: {name}")
                if not isinstance(node.value, ast.Constant) or type(node.value.value) is not str:
                    raise AssertionError("Synthetic examples must be literal JSON text")
                examples[name] = node.value.value
    if set(examples) != {"TRACE_A_JSON", "TRACE_B_JSON"}:
        raise AssertionError("Two documented synthetic examples required")
    return examples["TRACE_A_JSON"], examples["TRACE_B_JSON"]


DIFFERENCE_REPORT = (
    "Traces différentes : 2 différence(s).\n"
    "- events[3].x : différent\n"
    "- expected['final_score'] : différent"
)


class ReplayTutorielTest(unittest.TestCase):
    def assert_never_executes(self, result):
        self.assertIs(result["publication_allowed"], False)
        self.assertIs(result["candidate_executed"], False)

    def test_exact_documented_examples_are_valid_and_comparable(self):
        text_a, text_b = documented_examples()
        a, b = load_trace(text_a), load_trace(text_b)
        self.assertEqual(len(a["events"]), 5)
        self.assertEqual(len(b["events"]), 5)
        self.assertEqual(a["seed"], b["seed"])
        self.assertEqual(a["metadata"], b["metadata"])
        self.assertEqual({e["type"] for e in a["events"]}, {"key", "touch"})

        expected_b = copy.deepcopy(a)
        expected_b["events"][3]["x"] = b["events"][3]["x"]
        expected_b["expected"]["final_score"] = b["expected"]["final_score"]
        self.assertEqual(b, expected_b)
        self.assertNotEqual(a["events"][3]["x"], b["events"][3]["x"])
        self.assertNotEqual(a["expected"]["final_score"], b["expected"]["final_score"])

        result = compare_json_traces(text_a, text_b)
        self.assertFalse(result["equal"])
        self.assertEqual(result["report"], DIFFERENCE_REPORT)
        self.assertIn(DIFFERENCE_REPORT, DOCUMENT.read_text(encoding="utf-8"))
        self.assertEqual(result, compare_traces(a, b))
        self.assert_never_executes(result)
        for value in (a["seed"], a["events"][3]["x"], b["events"][3]["x"],
                      a["expected"]["final_score"], b["expected"]["final_score"]):
            self.assertNotIn(str(value), result["report"])

    def test_canonical_equality_still_disallows_publication_and_execution(self):
        text_a, _ = documented_examples()
        a = load_trace(text_a)
        before = copy.deepcopy(a)
        reordered = dict(reversed(list(a.items())))
        reordered["metadata"] = dict(reversed(list(a["metadata"].items())))
        reordered["events"] = [dict(reversed(list(e.items()))) for e in a["events"]]
        normalized = validate_trace(reordered)
        self.assertEqual(normalized, a)
        self.assertEqual(a, before)
        self.assertIsNot(normalized, reordered)
        result = compare_traces(a, normalized)
        self.assertTrue(result["equal"])
        self.assertEqual(result, compare_json_traces(text_a, text_a))
        self.assert_never_executes(result)
        self.assertNotIn(str(a["seed"]), result["report"])

    def test_invalid_synthetic_examples_are_rejected_without_echoing_input(self):
        text_a, _ = documented_examples()
        a = load_trace(text_a)
        invalid = copy.deepcopy(a)
        invalid["events"][2]["tick"] = 1  # lower than the preceding tick
        with self.assertRaisesRegex(TraceValidationError, r"events\[2\]\.tick: tick non monotone"):
            validate_trace(invalid)

        result = compare_traces(a, invalid)
        self.assertFalse(result["equal"])
        self.assertIn("Comparaison impossible : trace invalide.", result["report"])
        self.assertIn("events[2].tick: tick non monotone", result["report"])
        self.assert_never_executes(result)

        # A fictional sentinel illustrates refusal of unknown text, not a
        # real log fragment or user value.
        sentinel = "SYNTHETIC_ONLY_DO_NOT_ECHO"
        malformed = text_a.replace('"case-12"', f'"{sentinel}"', 1)
        result = compare_json_traces(text_a, malformed)
        self.assertFalse(result["equal"])
        self.assertIn("metadata.case", result["report"])
        self.assertNotIn(sentinel, result["report"])
        self.assert_never_executes(result)

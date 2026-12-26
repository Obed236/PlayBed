"""Run the actual first-party rules, and verify this title's sealed package."""
from pathlib import Path
import subprocess
import unittest

from studio.pipeline import validate_package


class CascadeTests(unittest.TestCase):
    def test_exact_game_and_provenance(self):
        root = Path(__file__).resolve().parents[1]
        candidate = validate_package(root / "studio/games/mots-en-cascade")
        self.assertEqual(candidate["origin"], "original")
        self.assertEqual(candidate["slug"], "mots-en-cascade")
        self.assertFalse(candidate["publication_allowed"])
        subprocess.run(["node", str(root / "tests/mots_en_cascade_logic.cjs")],
                       check=True, timeout=30, cwd=root)

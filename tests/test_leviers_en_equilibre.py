"""Verification of candidate package, independent rule oracle and actual DOM handlers."""
import json
from pathlib import Path
import subprocess
import unittest

from studio.pipeline import validate_package

ROOT=Path(__file__).resolve().parents[1]
GAME=ROOT/"studio/games/leviers-en-equilibre"


class LeviersEnEquilibreTests(unittest.TestCase):
    def test_scoped_sealed_candidate(self):
        manifest=json.loads((GAME/"manifest.json").read_text())
        self.assertEqual(manifest["slug"],GAME.name)
        self.assertEqual(manifest["origin"]["type"],"original")
        result=validate_package(GAME)
        self.assertEqual(result["status"],"preflight-only")
        self.assertFalse(result["publication_allowed"])
        self.assertTrue((ROOT/"docs/originals-art/leviers-en-equilibre.svg").is_file())

    def test_unique_puzzles_and_immutable_rules(self):
        subprocess.run(["node", str(ROOT/"tests/leviers_en_equilibre_logic.cjs")],
                       check=True,timeout=30)

    def test_real_ui_dom_handlers(self):
        subprocess.run(["node", str(ROOT/"tests/leviers_en_equilibre_dom.cjs")],
                       check=True,timeout=30)

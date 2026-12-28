"""Sealed candidate, exhaustive oracle and production DOM interactions."""
import json
from pathlib import Path
import subprocess
import unittest
from studio.pipeline import validate_package

ROOT=Path(__file__).resolve().parents[1]
GAME=ROOT/"studio/games/recto-verso-des-sommes"


class RectoVersoTests(unittest.TestCase):
    def test_scoped_sealed_candidate(self):
        manifest=json.loads((GAME/"manifest.json").read_text())
        self.assertEqual(manifest["slug"],GAME.name)
        self.assertEqual(manifest["origin"]["type"],"original")
        check=validate_package(GAME)
        self.assertEqual(check["status"],"preflight-only")
        self.assertFalse(check["publication_allowed"])
        self.assertTrue((ROOT/"docs/originals-art/recto-verso-des-sommes.svg").is_file())

    def test_exhaustive_independent_oracle(self):
        subprocess.run(["node",str(ROOT/"tests/recto_verso_des_sommes_logic.cjs")],
                       check=True,timeout=30)

    def test_real_ui_dom(self):
        subprocess.run(["node",str(ROOT/"tests/recto_verso_des_sommes_dom.cjs")],
                       check=True,timeout=30)

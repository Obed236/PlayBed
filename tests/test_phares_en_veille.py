"""Candidate package, independent exhaustive oracle and production DOM."""
import json
from pathlib import Path
import subprocess
import unittest
from studio.pipeline import validate_package

ROOT=Path(__file__).resolve().parents[1]
GAME=ROOT/"studio/games/phares-en-veille"


class PharesEnVeilleTests(unittest.TestCase):
    def test_scoped_sealed_candidate(self):
        manifest=json.loads((GAME/"manifest.json").read_text())
        self.assertEqual(manifest["slug"],GAME.name)
        self.assertEqual(manifest["origin"]["type"],"original")
        check=validate_package(GAME)
        self.assertEqual(check["status"],"preflight-only")
        self.assertFalse(check["publication_allowed"])
        self.assertTrue((ROOT/"docs/originals-art/phares-en-veille.svg").is_file())

    def test_exhaustive_independent_oracle(self):
        subprocess.run(["node",str(ROOT/"tests/phares_en_veille_logic.cjs")],
                       check=True,timeout=30)

    def test_real_ui_dom(self):
        subprocess.run(["node",str(ROOT/"tests/phares_en_veille_dom.cjs")],
                       check=True,timeout=30)

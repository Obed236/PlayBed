import subprocess
from pathlib import Path
import unittest
from studio.pipeline import validate_package

ROOT=Path(__file__).resolve().parents[1]
class GrandPlongeonTest(unittest.TestCase):
    def test_candidate_package(self):
        info=validate_package(ROOT/'studio/games/grand-plongeon')
        self.assertFalse(info['publication_allowed'])
        self.assertEqual(info['slug'],'grand-plongeon')
    def test_independent_rules_oracle(self):
        subprocess.run(['node',str(ROOT/'tests/grand_plongeon_logic.cjs')],check=True,cwd=ROOT)

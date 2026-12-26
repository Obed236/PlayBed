import subprocess
from pathlib import Path
import unittest
from studio.pipeline import validate_package
ROOT=Path(__file__).resolve().parents[1]
class SignauxDuPortTest(unittest.TestCase):
    def test_candidate_package(self):
        info=validate_package(ROOT/'studio/games/signaux-du-port')
        self.assertFalse(info['publication_allowed'])
        self.assertEqual(info['slug'],'signaux-du-port')
    def test_independent_rules_oracle(self):
        subprocess.run(['node',str(ROOT/'tests/signaux_du_port_oracle.cjs')],check=True,cwd=ROOT)

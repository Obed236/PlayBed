"""Candidate unit gate: sealed package and actual logic/DOM scripts."""
from pathlib import Path
import subprocess
import unittest
from studio.pipeline import validate_package

class SabliersEnRelaisTests(unittest.TestCase):
    def test_candidate(self):
        root=Path(__file__).resolve().parents[1]
        package=validate_package(root/'studio/games/sablier-de-brume')
        self.assertEqual(package['slug'],'sablier-de-brume')
        self.assertFalse(package['publication_allowed'])
        for test in ('sablier_de_brume_logic.cjs','sablier_de_brume_dom.cjs'):
            subprocess.run(['node',str(root/'tests'/test)],cwd=root,check=True,timeout=60)

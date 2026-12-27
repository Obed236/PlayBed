"""Local candidate: sealed package and independent engine/DOM regression."""
import subprocess
import unittest
from pathlib import Path
from studio.pipeline import validate_package

class DuelDeNimTests(unittest.TestCase):
    def test_candidate(self):
        root=Path(__file__).resolve().parents[1]
        result=validate_package(root/'studio/games/duel-de-nim')
        self.assertEqual(result['slug'],'duel-de-nim')
        self.assertFalse(result['publication_allowed'])
        for name in ('duel_de_nim_logic.cjs','duel_de_nim_dom.cjs'):
            subprocess.run(['node',str(root/'tests'/name)],check=True,timeout=20)

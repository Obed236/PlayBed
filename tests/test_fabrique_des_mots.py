"""Check actual first-party rules and sealed package, not the publication registry."""
from pathlib import Path
import subprocess
import unittest

from studio.pipeline import validate_package


class FabriqueTests(unittest.TestCase):
    def test_exact_game_and_provenance(self):
        root=Path(__file__).resolve().parents[1]
        candidate=validate_package(root/"studio/games/fabrique-des-mots")
        self.assertEqual(candidate["origin"],"original")
        self.assertEqual(candidate["slug"],"fabrique-des-mots")
        self.assertFalse(candidate["publication_allowed"])
        subprocess.run(["node", str(root/"tests/fabrique_des_mots_logic.cjs")],
                       check=True,timeout=30,cwd=root)

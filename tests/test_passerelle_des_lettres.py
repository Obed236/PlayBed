"""Check actual first-party rules and sealed package, not the publication registry."""
from pathlib import Path
import subprocess
import unittest

from studio.pipeline import validate_package


class PasserelleTests(unittest.TestCase):
    def test_exact_game_and_provenance(self):
        root=Path(__file__).resolve().parents[1]
        candidate=validate_package(root/"studio/games/passerelle-des-lettres")
        self.assertEqual(candidate["origin"],"original")
        self.assertEqual(candidate["slug"],"passerelle-des-lettres")
        self.assertFalse(candidate["publication_allowed"])
        subprocess.run(["node", str(root/"tests/passerelle_des_lettres_logic.cjs")],
                       check=True,timeout=30,cwd=root)

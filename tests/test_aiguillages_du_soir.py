"""Check the isolated submitted engine and sealed package."""
from pathlib import Path
import subprocess
import unittest

from studio.pipeline import validate_package

class AiguillagesTests(unittest.TestCase):
    def test_exact_game_and_provenance(self):
        root=Path(__file__).resolve().parents[1]
        folder=root/"studio/games/aiguillages-du-soir"
        candidate=validate_package(folder)
        self.assertEqual(candidate["origin"],"original")
        self.assertEqual(candidate["slug"],"aiguillages-du-soir")
        self.assertFalse(candidate["publication_allowed"])
        subprocess.run(["node",str(root/"tests/aiguillages_du_soir_logic.cjs")],
                       check=True,timeout=30,cwd=root)

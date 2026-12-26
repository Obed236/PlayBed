"""Check the real submitted first-party engine and the game's own sealed package."""
from pathlib import Path
import subprocess
import unittest

from studio.pipeline import validate_package


class ForgeTests(unittest.TestCase):
    def test_exact_game_and_provenance(self):
        root = Path(__file__).resolve().parents[1]
        folder = root / "studio/games/forge-des-marees"
        candidate = validate_package(folder)
        self.assertEqual(candidate["origin"], "original")
        self.assertEqual(candidate["slug"], "forge-des-marees")
        self.assertFalse(candidate["publication_allowed"])
        subprocess.run(["node", str(root / "tests/forge_des_marees_logic.cjs")],
                       check=True, timeout=30, cwd=root)

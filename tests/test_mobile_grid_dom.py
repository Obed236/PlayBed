"""Run the dense grid engines and actual UI DOM regression tests in CI."""
from pathlib import Path
import subprocess
import unittest


class MobileGridDomTests(unittest.TestCase):
    def test_grid_engines_and_shared_state(self):
        tests = Path(__file__).resolve().parent
        for name in ("brain_games_logic.cjs", "classic_puzzle_logic.cjs", "nonogram_sector_dom.cjs", "sudoku_block_dom.cjs"):
            with self.subTest(script=name):
                subprocess.run(["node", str(tests / name)], check=True, timeout=30)

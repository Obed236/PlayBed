"""Run JavaScript engine tests through the same module as the browser."""
from pathlib import Path
import shutil
import subprocess
import unittest


class SportsArcadeMechanicsTest(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "Node.js is required for JavaScript rules tests")
    def test_engines(self):
        subprocess.run(["node", str(Path(__file__).with_name("sports_arcade_logic.cjs"))], check=True)

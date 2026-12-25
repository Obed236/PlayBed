"""Execute the browser's own game engines with Node when available."""
from pathlib import Path
import shutil
import subprocess
import unittest


class MoreArcadeMechanicsTest(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "Node.js is required for JavaScript rules tests")
    def test_engines(self):
        subprocess.run(["node", str(Path(__file__).with_name("more_arcade_logic.cjs"))], check=True)

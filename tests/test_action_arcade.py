"""Pure game mechanics are tested in the same JavaScript used by the browser."""
import shutil
import subprocess
from pathlib import Path
import unittest


class ArcadeMechanicsTest(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "Node.js is required for JavaScript rules tests")
    def test_action_arcade_engines(self):
        subprocess.run(["node", str(Path(__file__).with_name("action_arcade_logic.cjs"))], check=True)

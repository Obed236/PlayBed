"""Run game rules from the actual browser JavaScript module."""
from pathlib import Path
import shutil
import subprocess
import unittest


class SportClassicsMechanicsTest(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "Node.js is required for JavaScript rules tests")
    def test_engines(self):
        subprocess.run(["node", str(Path(__file__).with_name("sport_classics_logic.cjs"))], check=True)

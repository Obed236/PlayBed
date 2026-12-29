"""Run the isolated Studio candidate's targeted Node tests."""
import subprocess
import unittest
from pathlib import Path


class PointDeFuiteTests(unittest.TestCase):
    def test_candidate(self):
        script = Path(__file__).with_name("point_de_fuite_logic.cjs")
        result = subprocess.run(
            ["node", "--test", str(script)],
            capture_output=True,
            text=True,
            timeout=60,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

"""Run the real local UI handlers against a minimal offline DOM fixture."""
from pathlib import Path
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]


class StudioTextAccessibility(unittest.TestCase):
    def test_text_alternatives_and_focus(self):
        for script in ('encre_rives_dom.cjs', 'studio_text_a11y.cjs'):
            with self.subTest(script=script):
                subprocess.run(['node', str(ROOT / 'tests' / script)], cwd=ROOT, check=True, timeout=30)


if __name__ == '__main__':
    unittest.main()

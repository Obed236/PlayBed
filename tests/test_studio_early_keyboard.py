"""Exercise reviewed keyboard UI handlers in an offline DOM fixture."""
from pathlib import Path
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]


class StudioEarlyKeyboardTests(unittest.TestCase):
    def test_focus_and_shortcut_scope(self):
        subprocess.run(['node', str(ROOT / 'tests/studio_early_keyboard_dom.cjs')],
                       cwd=ROOT, check=True, timeout=30)


if __name__ == '__main__':
    unittest.main()

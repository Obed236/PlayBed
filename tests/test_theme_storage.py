"""Verify theme fallback without modifying other local browser data."""
from pathlib import Path
import subprocess
import unittest


class ThemeStorageTests(unittest.TestCase):
    def test_theme_fallback_and_memory_init(self):
        subprocess.run(["node", str(Path(__file__).with_name("theme_storage_dom.cjs"))], check=True, timeout=15)

    def test_studio_read_only_theme_bridge(self):
        subprocess.run(["node", str(Path(__file__).with_name("studio_theme_dom.cjs"))], check=True, timeout=15)

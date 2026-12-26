"""Dedicated candidate preflight and independent offline rules/UI tests."""
from pathlib import Path
import subprocess
import unittest
from xml.etree import ElementTree as ET
from studio.pipeline import validate_package


class RicochetsDuQuaiTests(unittest.TestCase):
    def test_candidate_package_and_rules(self):
        root = Path(__file__).resolve().parents[1]
        folder = root / 'studio/games/ricochets-du-quai'
        package = validate_package(folder)
        self.assertEqual(package['slug'], 'ricochets-du-quai')
        self.assertEqual(package['status'], 'preflight-only')
        self.assertFalse(package['publication_allowed'])
        self.assertEqual(package['origin'], 'original')
        for path in folder.glob('*.js'):
            subprocess.run(['node', '--check', str(path)], cwd=root, check=True, timeout=10)
        svg = (root / 'docs/originals-art/ricochets-du-quai.svg').read_text()
        art = ET.fromstring(svg)
        self.assertEqual(art.attrib['viewBox'], '0 0 320 180')
        self.assertEqual(art.attrib['aria-hidden'], 'true')
        self.assertEqual(art.attrib['focusable'], 'false')
        for forbidden in ('<script', '<image', '<foreignobject', 'href=', 'onload=', 'javascript:'):
            self.assertNotIn(forbidden, svg.lower())
        for path in ('ricochets_du_quai_logic.cjs', 'ricochets_du_quai_dom.cjs'):
            subprocess.run(['node', str(root / 'tests' / path)], cwd=root, check=True, timeout=120)

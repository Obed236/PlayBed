"""Validate the single quarantined sport candidate, not an official ruleset."""
from pathlib import Path
import subprocess
import unittest
from xml.etree import ElementTree as ET
from studio.pipeline import validate_package

class TempoFleuretTest(unittest.TestCase):
    def test_exact_game_and_provenance(self):
        root=Path(__file__).resolve().parents[1]
        package=validate_package(root/'studio/games/tempo-du-fleuret')
        self.assertEqual(package['slug'],'tempo-du-fleuret')
        self.assertEqual(package['origin'],'original')
        self.assertEqual(package['status'],'preflight-only')
        self.assertFalse(package['publication_allowed'])
        cover=(root/'docs/originals-art/tempo-du-fleuret.svg').read_text()
        art=ET.fromstring(cover)
        self.assertEqual(art.attrib['viewBox'],'0 0 320 180')
        self.assertEqual(art.attrib['aria-hidden'],'true')
        self.assertEqual(art.attrib['focusable'],'false')
        for forbidden in ('<script','<image','<foreignobject','href=','onload=','javascript:'):
            self.assertNotIn(forbidden,cover.lower())
        subprocess.run(['node',str(root/'tests/tempo_du_fleuret_logic.cjs')],check=True,cwd=root,timeout=30)

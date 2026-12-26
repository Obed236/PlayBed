"""Validate the single quarantined arcade candidate and original cover."""
from pathlib import Path
import subprocess
import unittest
from xml.etree import ElementTree as ET
from studio.pipeline import validate_package

class SkateDunesTest(unittest.TestCase):
    def test_exact_game_and_provenance(self):
        root=Path(__file__).resolve().parents[1]
        bundle=validate_package(root/'studio/games/skate-des-dunes')
        self.assertEqual(bundle['slug'],'skate-des-dunes')
        self.assertEqual(bundle['origin'],'original')
        self.assertEqual(bundle['status'],'preflight-only')
        self.assertFalse(bundle['publication_allowed'])
        cover=(root/'docs/originals-art/skate-des-dunes.svg').read_text()
        art=ET.fromstring(cover)
        self.assertEqual(art.attrib['viewBox'],'0 0 320 180')
        self.assertEqual(art.attrib['aria-hidden'],'true')
        self.assertEqual(art.attrib['focusable'],'false')
        for forbidden in ('<script','<image','<foreignobject','href=','onload=','javascript:'):
            self.assertNotIn(forbidden,cover.lower())
        subprocess.run(['node',str(root/'tests/skate_des_dunes_logic.cjs')],check=True,cwd=root,timeout=30)

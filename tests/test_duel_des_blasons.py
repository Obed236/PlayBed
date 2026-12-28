"""Candidate package, independent game tree and production DOM handlers."""
import json
from pathlib import Path
import subprocess
import re
import xml.etree.ElementTree as ET
import unittest

from studio.pipeline import validate_package

ROOT=Path(__file__).resolve().parents[1]
GAME=ROOT/"studio/games/duel-des-blasons"


class DuelDesBlasonsTests(unittest.TestCase):
    def test_scoped_sealed_candidate(self):
        manifest=json.loads((GAME/"manifest.json").read_text())
        self.assertEqual(manifest["slug"],GAME.name)
        self.assertEqual(manifest["origin"]["type"],"original")
        check=validate_package(GAME)
        self.assertEqual(check["status"],"preflight-only")
        self.assertFalse(check["publication_allowed"])
        self.assertTrue((ROOT/"docs/originals-art/duel-des-blasons.svg").is_file())

    def test_copy_and_inline_cover_identifiers(self):
        html=(GAME/"index.html").read_text()
        self.assertIn("Tours joués",html)
        self.assertNotIn("Cartes jouées",html)
        self.assertIn("Le trajet inverse reste autorisé",html)
        manifest=json.loads((GAME/"manifest.json").read_text())
        self.assertIn("Joue trois tours",manifest["objective"])
        self.assertTrue(any("trajet inverse" in rule for rule in manifest["rules"]))
        cover=ROOT/"docs/originals-art/duel-des-blasons.svg"
        svg=ET.parse(cover).getroot()
        ids=[e.attrib["id"] for e in svg.iter() if "id" in e.attrib]
        self.assertEqual(len(ids),len(set(ids)))
        self.assertTrue(ids and all(i.startswith("duel-des-blasons-") for i in ids))
        self.assertTrue(set(svg.attrib["aria-labelledby"].split())<=set(ids))
        self.assertTrue(set(re.findall(r"url\(#([^)]*)\)",cover.read_text()))<=set(ids))

    def test_independent_tree_and_legal_moves(self):
        subprocess.run(["node", str(ROOT/"tests/duel_des_blasons_logic.cjs")],
                       check=True,timeout=30)

    def test_ui_dom(self):
        subprocess.run(["node", str(ROOT/"tests/duel_des_blasons_dom.cjs")],
                       check=True,timeout=30)

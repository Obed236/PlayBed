"""Validate the quarantined passage-race candidate and independent rules."""
from pathlib import Path
import subprocess
import unittest
from xml.etree import ElementTree as ET
from studio.pipeline import validate_package


class DuelDesPassagesTest(unittest.TestCase):
    def test_exact_package_and_rules(self):
        root = Path(__file__).resolve().parents[1]
        folder = root / "studio/games/duel-des-passages"
        package = validate_package(folder)
        self.assertEqual(package["slug"], "duel-des-passages")
        self.assertEqual(package["origin"], "original")
        self.assertEqual(package["status"], "preflight-only")
        self.assertFalse(package["publication_allowed"])
        for path in folder.glob("*.js"):
            subprocess.run(["node", "--check", str(path)], cwd=root, check=True, timeout=10)
        cover = (root / "docs/originals-art/duel-des-passages.svg").read_text()
        art = ET.fromstring(cover)
        self.assertEqual(art.attrib["viewBox"], "0 0 320 180")
        self.assertEqual(art.attrib["aria-hidden"], "true")
        self.assertEqual(art.attrib["focusable"], "false")
        for forbidden in ("<script", "<image", "<foreignobject", "href=", "onload=", "javascript:"):
            self.assertNotIn(forbidden, cover.lower())
        subprocess.run(["node", str(root / "tests/duel_des_passages_logic.cjs")],
                       check=True, cwd=root, timeout=120)

        subprocess.run(["node", str(root / "tests/duel_des_passages_dom.cjs")],
                       check=True, cwd=root, timeout=10)

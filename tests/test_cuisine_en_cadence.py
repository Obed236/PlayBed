"""Check actual first-party rules, sealed package and cover without publication."""
from pathlib import Path
import subprocess
import unittest
from xml.etree import ElementTree as ET

from studio.pipeline import validate_package


class CuisineTests(unittest.TestCase):
    def test_exact_game_and_provenance(self):
        root=Path(__file__).resolve().parents[1]
        folder=root/"studio/games/cuisine-en-cadence"
        candidate=validate_package(folder)
        self.assertEqual(candidate["origin"],"original")
        self.assertEqual(candidate["slug"],"cuisine-en-cadence")
        self.assertFalse(candidate["publication_allowed"])
        html=(folder/"index.html").read_text()
        self.assertIn("default-src 'none'; script-src 'self'; style-src 'self'",html)
        self.assertNotIn("unsafe-inline",html)
        cover=root/"docs/originals-covers/cuisine-en-cadence.svg"
        svg=ET.parse(cover).getroot()
        self.assertEqual(svg.attrib["viewBox"],"0 0 320 180")
        self.assertEqual(svg.attrib["aria-hidden"],"true")
        for node in svg.iter():
            self.assertNotIn(node.tag.rsplit("}",1)[-1],{"script","image","foreignObject"})
            self.assertFalse(any(key.rsplit("}",1)[-1].lower().startswith("on") or key.rsplit("}",1)[-1]=="href" for key in node.attrib))
        subprocess.run(["node", str(root/"tests/cuisine_en_cadence_logic.cjs")],
                       check=True,timeout=60,cwd=root)

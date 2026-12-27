"""Sealed candidate and offline independent oracle/UI, without application writes."""
from pathlib import Path
import subprocess
import unittest
from xml.etree import ElementTree as ET
from studio.pipeline import validate_package
from sdk.verify_candidate import verify


class ImprimerieDesMotsTests(unittest.TestCase):
    def test_candidate_package_and_rules(self):
        root = Path(__file__).resolve().parents[1]
        folder = root / "studio/games/imprimerie-des-mots"
        package = validate_package(folder)
        self.assertEqual(package["slug"], "imprimerie-des-mots")
        self.assertEqual(package["status"], "preflight-only")
        self.assertFalse(package["publication_allowed"])
        self.assertEqual(package["origin"], "original")
        for path in folder.glob("*.js"):
            subprocess.run(["node", "--check", str(path)], cwd=root, check=True, timeout=10)
        svg = (root / "docs/originals-art/imprimerie-des-mots.svg").read_text()
        art = ET.fromstring(svg)
        self.assertEqual(art.attrib["viewBox"], "0 0 320 180")
        self.assertEqual(art.attrib["aria-hidden"], "true")
        self.assertEqual(art.attrib["focusable"], "false")
        for forbidden in ("<script", "<image", "<foreignobject", "href=", "onload=", "javascript:"):
            self.assertNotIn(forbidden, svg.lower())
        for path in ("imprimerie_des_mots_logic.cjs", "imprimerie_des_mots_dom.cjs"):
            subprocess.run(["node", str(root / "tests" / path)], cwd=root, check=True, timeout=120)
        report = verify(folder)
        self.assertEqual(report["checks"], {"pipeline": "passed", "html-profile": "passed",
                                             "raster-profile": "not-applicable"})
        self.assertEqual(report["raster_assets"], [])
        self.assertEqual(report["raster_pixels"], 0)
        self.assertEqual(report["findings"], [])
        self.assertFalse(report["candidate_executed"])
        self.assertFalse(report["publication_allowed"])

"""Sealed source-only checks for eclat-repere; no registry changes."""
import hashlib
import json
from pathlib import Path
import subprocess
import unittest
from xml.etree import ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]
GAME=ROOT/"studio/games/eclat-repere"

class SourceTests(unittest.TestCase):
    def test_rules(self):
        r=subprocess.run(["node", str(ROOT/"tests/eclat_repere_logic.cjs")] , capture_output=True,text=True,timeout=60)
        self.assertEqual(r.returncode,0,r.stdout+r.stderr)
        self.assertIn("6 niveaux",r.stdout)
    def test_dom(self):
        r=subprocess.run(["node", str(ROOT/"tests/eclat_repere_dom.cjs")] , capture_output=True,text=True,timeout=60)
        self.assertEqual(r.returncode,0,r.stdout+r.stderr)
        self.assertIn("6 niveaux gagnés",r.stdout)
    def test_manifest(self):
        manifest=json.loads((GAME/"manifest.json").read_text())
        self.assertEqual(manifest["slug"],"eclat-repere")
        self.assertEqual(manifest["design_id"],"flash-cellule-observation-rapide")
        self.assertEqual(set(manifest["files"]),{"index.html","game.js","rules.js","style.css"})
        for name,expected in manifest["files"].items():
            self.assertEqual(hashlib.sha256((GAME/name).read_bytes()).hexdigest(),expected,name)
            self.assertNotIn("localStorage",(GAME/name).read_text())
            self.assertNotIn("fetch(",(GAME/name).read_text())
    def test_identity_accessibility_cover(self):
        html=(GAME/"index.html").read_text()
        css=(GAME/"style.css").read_text()
        for marker in ('role="status"','aria-live="polite"','<details>','id="start"','id="reset"','type="button"',"default-src 'none'"):
            self.assertIn(marker,html)
        for marker in ('#f4f4f1','#151619','#ffcf39','min-height:44px',':focus-visible','[data-theme=light]','[data-theme=dark]'):
            self.assertIn(marker,css)
        svg=ET.parse(ROOT/"docs/eclat-repere-couverture.svg").getroot()
        tags=[x.tag.rsplit("}",1)[-1] for x in svg.iter()]
        self.assertNotIn("script",tags)
        self.assertNotIn("text",tags)  # abstract artwork, no level clues
        self.assertEqual(tags.count("title"),1)
        self.assertNotIn("image",tags)
        # Anti-divulgation (Neo 8192705335) : motif abstrait, aucune grille jouable ni cible positionnée
        self.assertEqual(tags.count("rect"),1)  # fond uniquement, pas de cases
        svg_text=(ROOT/"docs/eclat-repere-couverture.svg").read_text()
        self.assertNotIn(' x="238"',svg_text)
        self.assertNotIn(' y="148"',svg_text)

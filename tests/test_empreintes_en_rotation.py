"""Candidate-only seal, mechanics and DOM proof."""
import hashlib
import json
from pathlib import Path
import subprocess
import unittest
ROOT=Path(__file__).resolve().parents[1]
GAME=ROOT/"studio/games/empreintes-en-rotation"
class EmpreintesTests(unittest.TestCase):
    def run_node(self,name,expected):
        result=subprocess.run(["node",str(ROOT/"tests"/name)],capture_output=True,text=True,timeout=60)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr);self.assertIn(expected,result.stdout)
    def test_rules(self):self.run_node("empreintes_en_rotation_logic.cjs","12800 transformations")
    def test_dom(self):self.run_node("empreintes_en_rotation_dom.cjs","six victoires")
    def test_seal(self):
        manifest=json.loads((GAME/"manifest.json").read_text())
        self.assertEqual(set(manifest["files"]),{"index.html","game.js","rules.js","style.css"})
        for name,expected in manifest["files"].items():
            self.assertEqual(hashlib.sha256((GAME/name).read_bytes()).hexdigest(),expected,name)
            self.assertNotIn("localStorage",(GAME/name).read_text())
    def test_accessibility_and_cover(self):
        html=(GAME/"index.html").read_text();css=(GAME/"style.css").read_text()
        for marker in ('role="status"','aria-live="polite"','<details>','id="primary"','id="reset"','type="button"'):self.assertIn(marker,html)
        for marker in ('#f4f4f1','#151619','#ffcf39','min-height:44px',':focus-visible','[data-theme=light]','[data-theme=dark]'):self.assertIn(marker,css)
        svg=(ROOT/"docs/empreintes-en-rotation-couverture.svg").read_text()
        self.assertIn("Empreintes en rotation",svg);self.assertNotIn("<script",svg)

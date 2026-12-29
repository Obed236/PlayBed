"""Candidate-only seal, rules, DOM and UI contract."""
import hashlib
import json
from pathlib import Path
import subprocess
import unittest

ROOT=Path(__file__).resolve().parents[1]
GAME=ROOT/"studio/games/binomes-du-calcul"
class BinomesTests(unittest.TestCase):
    def run_node(self,name,expected):
        result=subprocess.run(["node",str(ROOT/"tests"/name)],capture_output=True,text=True,timeout=60)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        self.assertIn(expected,result.stdout)
    def test_rules(self):
        self.run_node("binomes_du_calcul_logic.cjs","13104 permutations")
    def test_dom(self):
        self.run_node("binomes_du_calcul_dom.cjs","six victoires")
    def test_seal(self):
        manifest=json.loads((GAME/"manifest.json").read_text())
        self.assertEqual(set(manifest["files"]),{"index.html","game.js","rules.js","style.css"})
        for name,expected in manifest["files"].items():
            self.assertEqual(hashlib.sha256((GAME/name).read_bytes()).hexdigest(),expected,name)
            self.assertNotIn("localStorage",(GAME/name).read_text())
    def test_accessibility_and_cover(self):
        html=(GAME/"index.html").read_text();css=(GAME/"style.css").read_text()
        for marker in ('role="status"','aria-live="polite"','<details>','id="check"','id="reset"','type="button"'):
            self.assertIn(marker,html)
        for marker in ('#f4f4f1','#151619','#ffcf39','min-height:44px',':focus-visible','[data-theme=light]','[data-theme=dark]'):
            self.assertIn(marker,css)
        svg=(ROOT/"docs/binomes-du-calcul-couverture.svg").read_text()
        self.assertIn("Binômes du calcul",svg);self.assertNotIn("<script",svg)

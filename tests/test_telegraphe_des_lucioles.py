"""Sealed candidate checks, independent of production registration."""
import hashlib
import json
from pathlib import Path
import subprocess
import unittest

ROOT=Path(__file__).resolve().parents[1]
GAME=ROOT/"studio/games/telegraphe-des-lucioles"

class TelegrapheSourceTests(unittest.TestCase):
    def test_rules(self):
        r=subprocess.run(["node",str(ROOT/"tests/telegraphe_des_lucioles_logic.cjs")],
                         capture_output=True,text=True,timeout=60)
        self.assertEqual(r.returncode,0,r.stdout+r.stderr)
        self.assertIn("144 affectations",r.stdout)
    def test_seal(self):
        manifest=json.loads((GAME/"manifest.json").read_text())
        self.assertEqual(set(manifest["files"]),{"index.html","game.js","rules.js","style.css"})
        for name,expected in manifest["files"].items():
            self.assertEqual(hashlib.sha256((GAME/name).read_bytes()).hexdigest(),expected,name)
            self.assertNotIn("localStorage",(GAME/name).read_text())
    def test_accessibility_and_cover_contract(self):
        html=(GAME/"index.html").read_text()
        css=(GAME/"style.css").read_text()
        for marker in ('role="status"','aria-live="polite"','<details>','id="check"','id="reset"','type="button"'):
            self.assertIn(marker,html)
        for marker in ('#f4f4f1','#151619','#ffcf39','min-height:44px',':focus-visible','[data-theme=light]','[data-theme=dark]'):
            self.assertIn(marker,css)
        svg=(ROOT/"docs/telegraphe-des-lucioles-couverture.svg").read_text()
        self.assertIn("Télégraphe des lucioles",svg)
        self.assertNotIn("<script",svg)

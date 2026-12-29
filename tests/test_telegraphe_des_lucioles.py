"""Sealed candidate checks, independent of production registration."""
import hashlib
import json
from pathlib import Path
import subprocess
import unittest
from xml.etree import ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]
GAME=ROOT/"studio/games/telegraphe-des-lucioles"

class TelegrapheSourceTests(unittest.TestCase):
    def test_rules(self):
        r=subprocess.run(["node",str(ROOT/"tests/telegraphe_des_lucioles_logic.cjs")],
                         capture_output=True,text=True,timeout=60)
        self.assertEqual(r.returncode,0,r.stdout+r.stderr)
        self.assertIn("144 affectations",r.stdout)
    def test_dom_focus_after_won_undo(self):
        r=subprocess.run(["node",str(ROOT/"tests/telegraphe_des_lucioles_dom.cjs")],
                         capture_output=True,text=True,timeout=60)
        self.assertEqual(r.returncode,0,r.stdout+r.stderr)
        self.assertIn("six annulations avec restitution focus",r.stdout)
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

    def test_schematic_no_solution_leak(self):
        svg=ROOT/"docs/telegraphe-des-lucioles-couverture.svg"
        xml=ET.fromstring(svg.read_text().replace(' xmlns="http://www.w3.org/2000/svg"',''))
        template=(ROOT/"templates/game_cover.html").read_text()
        fragment=template.split("{% elif slug == 'telegraphe-des-lucioles' %}",1)[1].split("{% elif",1)[0].strip()
        for art in (xml,ET.fromstring(fragment)):
            self.assertEqual(len([r for r in art.iter("rect") if r.get("rx")=="12"]),3)
            # All three input lamps are neutral in one group, not a 0/1 solution.
            inputs=[g for g in art.iter("g") if any(c.get("cx")=="92" for c in g.findall("circle"))]
            self.assertEqual(len(inputs),1)
            self.assertEqual(inputs[0].get("fill"),"#444955")
            self.assertEqual(len([c for c in inputs[0].findall("circle") if c.get("cx")=="92"]),3)
            self.assertFalse(any((t.text or "").isdigit() for t in art.iter("text")))
            self.assertIn("aucun circuit jouable",ET.tostring(art,encoding="unicode"))

"""Sealed source-only checks for etoiles-des-secteurs; no registry changes."""
import hashlib
import json
from pathlib import Path
import subprocess
import unittest
from xml.etree import ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]
GAME=ROOT/"studio/games/etoiles-des-secteurs"

class SourceTests(unittest.TestCase):
    def test_rules(self):
        r=subprocess.run(["node", str(ROOT/"tests/etoiles_des_secteurs_logic.cjs")], capture_output=True,text=True,timeout=60)
        self.assertEqual(r.returncode,0,r.stdout+r.stderr)
        self.assertIn("6 solutions uniques",r.stdout)
    def test_dom(self):
        r=subprocess.run(["node", str(ROOT/"tests/etoiles_des_secteurs_dom.cjs")],capture_output=True,text=True,timeout=60)
        self.assertEqual(r.returncode,0,r.stdout+r.stderr)
        self.assertIn("6 victoires/annulations avec focus",r.stdout)
    def test_manifest(self):
        manifest=json.loads((GAME/"manifest.json").read_text())
        self.assertEqual(set(manifest["files"]),{"index.html","game.js","rules.js","style.css"})
        for name,expected in manifest["files"].items():
            self.assertEqual(hashlib.sha256((GAME/name).read_bytes()).hexdigest(),expected,name)
            self.assertNotIn("localStorage",(GAME/name).read_text())
            self.assertNotIn("fetch(",(GAME/name).read_text())
    def test_identity_accessibility_cover(self):
        html=(GAME/"index.html").read_text()
        css=(GAME/"style.css").read_text()
        for marker in ('role="status"','aria-live="polite"','<details>','id="check"','id="reset"','type="button"',"default-src 'none'"):
            self.assertIn(marker,html)
        for marker in ('#f4f4f1','#151619','#ffcf39','min-height:44px',':focus-visible','[data-theme=light]','[data-theme=dark]'):
            self.assertIn(marker,css)
        svg=ET.parse(ROOT/"docs/etoiles-des-secteurs-couverture.svg").getroot()
        tags=[x.tag.rsplit("}",1)[-1] for x in svg.iter()]
        self.assertNotIn("script",tags)
        self.assertNotIn("text",tags)  # abstract artwork, no numeric or textual level clues
        self.assertEqual(tags.count("title"),1)
        self.assertNotIn("image",tags)

    def test_used_and_unused_sector_contrast(self):
        import re
        css=(GAME/"style.css").read_text()
        # The used-sector selector is the only used-state rule and defines both colors.
        rules=re.findall(r"([^{}]+)\{([^{}]*)\}",css)
        used=[style for selector,style in rules if "data-used=true" in selector]
        self.assertEqual(len(used),1)
        self.assertIn("background:#e3efdf",used[0])
        self.assertIn("color:#163d23",used[0])
        def lum(color):
            rgb=[int(color[i:i+2],16)/255 for i in (0,2,4)]
            linear=[v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in rgb]
            return sum(c*k for c,k in zip(linear,(.2126,.7152,.0722)))
        def contrast(a,b):
            x,y=sorted((lum(a),lum(b)))
            return (y+.05)/(x+.05)
        for selector,style in rules:
            if ".sector[data-region=" not in selector and "data-used=true" not in selector:
                continue
            bg=re.search(r"background:#([0-9a-f]{6})",style).group(1)
            fg=re.search(r"color:#([0-9a-f]{6})",style).group(1)
            self.assertGreaterEqual(contrast(bg,fg),4.5,selector)
        self.assertGreaterEqual(contrast("e3efdf","163d23"),4.5)

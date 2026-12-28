"""Verification of candidate package, independent rule oracle and actual DOM handlers."""
import json
import re
from pathlib import Path
import subprocess
import unittest

from studio.pipeline import validate_package

ROOT=Path(__file__).resolve().parents[1]
GAME=ROOT/"studio/games/leviers-en-equilibre"


class LeviersEnEquilibreTests(unittest.TestCase):
    def test_scoped_sealed_candidate(self):
        manifest=json.loads((GAME/"manifest.json").read_text())
        self.assertEqual(manifest["slug"],GAME.name)
        self.assertEqual(manifest["origin"]["type"],"original")
        result=validate_package(GAME)
        self.assertEqual(result["status"],"preflight-only")
        self.assertFalse(result["publication_allowed"])
        self.assertTrue((ROOT/"docs/originals-art/leviers-en-equilibre.svg").is_file())

    def test_control_and_lever_outline_contrast(self):
        # Essential non-text outline and pivot must reach 3:1 against both
        # the card and the surrounding surface in both themes.
        css=(GAME/"style.css").read_text()
        dark=re.search(r":root\{([^}]+)\}",css).group(1)
        fallback=re.search(r"@media\(prefers-color-scheme:light\)\{:root:not\(\[data-theme\]\)\{([^}]+)\}\}",css).group(1)
        light=re.search(r":root\[data-theme=light\]\{([^}]+)\}",css).group(1)
        self.assertEqual(fallback,light)
        self.assertIn("color-scheme:dark;",dark)
        self.assertIn("color-scheme:light;",light)
        self.assertIn(":root[data-theme=dark]{color-scheme:dark}",css)
        roots=(dark,light)

        def luminance(hex_color):
            values=[int(hex_color[i:i+2],16)/255 for i in (0,2,4)]
            linear=[v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in values]
            return sum(v*c for v,c in zip(linear,(.2126,.7152,.0722)))

        for root in roots:
            values=dict(re.findall(r"--(bg|card|line|focus):#([0-9a-f]{6}|[0-9a-f]{3})(?:;|$)",root))
            values={name: "".join(c*2 for c in value) if len(value)==3 else value
                    for name,value in values.items()}
            self.assertEqual(set(values),{"bg","card","line","focus"})
            for background in ("bg","card"):
                low,high=sorted((luminance(values["line"]),luminance(values[background])))
                self.assertGreaterEqual((high+.05)/(low+.05),3,(values,background))
                low,high=sorted((luminance(values["focus"]),luminance(values[background])))
                self.assertGreaterEqual((high+.05)/(low+.05),3,(values,background,"focus"))

    def test_unique_puzzles_and_immutable_rules(self):
        subprocess.run(["node", str(ROOT/"tests/leviers_en_equilibre_logic.cjs")],
                       check=True,timeout=30)

    def test_real_ui_dom_handlers(self):
        subprocess.run(["node", str(ROOT/"tests/leviers_en_equilibre_dom.cjs")],
                       check=True,timeout=30)

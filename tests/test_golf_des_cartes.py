"""Wrapper Python : logique Golf des cartes et manifeste scellé."""
import hashlib
import json
import pathlib
import subprocess
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
GAME = ROOT / "studio" / "games" / "golf-des-cartes"


class GolfDesCartesTest(unittest.TestCase):
    def test_node_logic(self):
        result = subprocess.run(
            ["node", str(ROOT / "tests" / "golf_des_cartes_logic.cjs")],
            capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0,
                         result.stdout + result.stderr)
        self.assertIn("OK", result.stdout)

    def test_node_dom(self):
        result = subprocess.run(
            ["node", str(ROOT / "tests" / "golf_des_cartes_dom.cjs")],
            capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0,
                         result.stdout + result.stderr)
        self.assertIn("OK", result.stdout)

    def test_manifest_sealed(self):
        manifest = json.loads((GAME / "manifest.json").read_text("utf-8"))
        self.assertEqual(manifest["slug"], "golf-des-cartes")
        self.assertEqual(manifest["category"], "cartes")
        for rule in manifest["rules"]:
            self.assertLessEqual(len(rule), 200)
        self.assertEqual(set(manifest["files"]),
                         {"game.js", "index.html", "rules.js",
                          "style.css"})
        for name, expected in manifest["files"].items():
            actual = hashlib.sha256((GAME / name).read_bytes()).hexdigest()
            self.assertEqual(actual, expected, name)

    def test_cover_svg_no_emoji_no_long_dash(self):
        html = (GAME / "index.html").read_text("utf-8")
        self.assertIn('<svg class="cover"', html)
        self.assertEqual(html.count('class="cover-card"'), 6)
        cover = (ROOT / "docs" / "golf-des-cartes-couverture.svg") \
            .read_text("utf-8")
        self.assertEqual(cover.count('class="cover-card"'), 6)
        self.assertIn("six cartes", cover)
        browser = (ROOT / "tests" / "golf_des_cartes_browser.py") \
            .read_text("utf-8")
        self.assertIn("from sandboxed_chromium import launch", browser)
        self.assertNotIn("chromium.launch", browser)
        css = (GAME / "style.css").read_text("utf-8")
        self.assertIn("min-height: 44px", css)
        for name in ("index.html", "game.js", "rules.js", "style.css"):
            text = (GAME / name).read_text("utf-8")
            self.assertNotIn("\u2014", text, name)
            self.assertNotIn("\u26f3", text, name)

    def test_no_external_resource_no_money(self):
        html = (GAME / "index.html").read_text("utf-8")
        self.assertNotIn("http://", html)
        self.assertNotIn("https://", html)
        js = (GAME / "game.js").read_text("utf-8") + \
            (GAME / "rules.js").read_text("utf-8")
        for banned in ("wallet", "fetch(", "XMLHttpRequest"):
            self.assertNotIn(banned, js)


if __name__ == "__main__":
    unittest.main()

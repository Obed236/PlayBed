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

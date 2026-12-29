import hashlib
import json
import pathlib
import subprocess
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
GAME = ROOT / "studio" / "games" / "vigies-du-marche"


class VigiesTest(unittest.TestCase):
    def test_logic(self):
        out = subprocess.run(
            ["node", str(ROOT / "tests" / "vigies_du_marche_logic.cjs")],
            capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertIn("OK", out.stdout)

    def test_manifest_sealed(self):
        manifest = json.loads((GAME / "manifest.json").read_text())
        self.assertEqual(manifest["slug"], "vigies-du-marche")
        self.assertEqual(manifest["design_id"], "couverture-graphe-gardiens-voisinage-minimum")
        for name, digest in manifest["files"].items():
            actual = hashlib.sha256((GAME / name).read_bytes()).hexdigest()
            self.assertEqual(actual, digest, name)

    def test_no_external_refs(self):
        for name in ("index.html", "game.js", "rules.js", "style.css"):
            text = (GAME / name).read_text()
            self.assertNotIn("http://", text, name)
            self.assertNotIn("https://", text, name)

    def test_touch_targets_and_theme(self):
        css = (GAME / "style.css").read_text()
        self.assertIn("min-height: 44px", css)
        self.assertIn('data-theme="light"', css)
        self.assertIn('data-theme="dark"', css)

    def test_cover_leaks_no_solution(self):
        html = (GAME / "index.html").read_text()
        for word in ('Poivrons', 'Melons', 'Citrons', 'Chocolat'):
            self.assertNotIn(word, html)

    def test_dom_simulated(self):
        out = subprocess.run(
            ["node", str(ROOT / "tests" / "vigies_du_marche_dom.cjs")],
            capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertIn("DOM OK", out.stdout)

    def test_neutral_palette(self):
        css = (GAME / "style.css").read_text()
        html = (GAME / "index.html").read_text()
        for token in ("#151619", "#f4f4f1", "#ffcf39"):
            self.assertIn(token, css)
        for banned in ("#43265e", "#2b1a3e", "#fff7e6", "#fdeeda"):
            self.assertNotIn(banned, css)
            self.assertNotIn(banned, html)

    def test_no_inline_style_in_markup(self):
        rules = (GAME / "rules.js").read_text()
        self.assertNotIn('style="', rules)


if __name__ == "__main__":
    unittest.main()

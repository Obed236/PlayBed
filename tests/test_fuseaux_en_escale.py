"""Wrapper Python : logique Fuseaux en escale et manifeste scellé."""
import hashlib
import json
import pathlib
import subprocess
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
GAME = ROOT / "studio" / "games" / "fuseaux-en-escale"


class FuseauxEnEscaleTest(unittest.TestCase):
    def test_node_logic(self):
        result = subprocess.run(
            ["node", str(ROOT / "tests" /
                         "fuseaux_en_escale_logic.cjs")],
            capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0,
                         result.stdout + result.stderr)
        self.assertIn("OK", result.stdout)

    def test_node_dom(self):
        result = subprocess.run(
            ["node", str(ROOT / "tests" /
                         "fuseaux_en_escale_dom.cjs")],
            capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0,
                         result.stdout + result.stderr)
        self.assertIn("OK", result.stdout)

    def test_manifest_sealed(self):
        manifest = json.loads((GAME / "manifest.json").read_text("utf-8"))
        self.assertEqual(manifest["slug"], "fuseaux-en-escale")
        self.assertEqual(manifest["category"], "logique")
        for rule in manifest["rules"]:
            self.assertLessEqual(len(rule), 200)
        self.assertEqual(set(manifest["files"]),
                         {"game.js", "index.html", "rules.js",
                          "style.css"})
        for name, expected in manifest["files"].items():
            actual = hashlib.sha256((GAME / name).read_bytes()).hexdigest()
            self.assertEqual(actual, expected, name)

    def test_cover_and_ui_constraints(self):
        html = (GAME / "index.html").read_text("utf-8")
        self.assertIn('<svg class="cover"', html)
        self.assertEqual(html.count('class="cover-arc"'), 2)
        cover = (ROOT / "docs" / "fuseaux-en-escale-couverture.svg") \
            .read_text("utf-8")
        self.assertEqual(cover.count('class="cover-arc"'), 2)
        self.assertIn("horloges", cover)
        browser = (ROOT / "tests" / "fuseaux_en_escale_browser.py") \
            .read_text("utf-8")
        self.assertIn("from sandboxed_chromium import launch", browser)
        self.assertNotIn("chromium.launch", browser)
        css = (GAME / "style.css").read_text("utf-8")
        self.assertIn("min-height: 44px", css)
        self.assertNotIn("scale(", css)
        # Plateau stable : place de Suivant réservée, hauteur du
        # statut réservée à chaque largeur.
        self.assertIn(".controls button[hidden]", css)
        self.assertIn("visibility: hidden", css)
        self.assertIn("#info { min-height: 6.8em", css)
        # Barre budget réservée sur trois lignes (320 px,
        # « (dépassé) ») et scénarios niveaux 4/5 du test
        # navigateur : budget dépassé, défaite, reset.
        self.assertIn("min-height: 3.9em", css)
        self.assertIn("check_budget_defeat_reset", browser)
        self.assertIn("assert_rects_stable", browser)
        game = (GAME / "game.js").read_text("utf-8")
        self.assertIn("escale max ", game)
        self.assertIn("maximum du niveau", game)
        self.assertIn("minimum du niveau", game)
        for width in ("320", "390", "430", "1280"):
            self.assertIn(width, browser)
        for name in ("index.html", "game.js", "rules.js", "style.css"):
            text = (GAME / name).read_text("utf-8")
            self.assertNotIn("\u2014", text, name)
            self.assertNotIn("http://", text, name)
            self.assertNotIn("https://", text, name)
            self.assertNotIn("localStorage", text, name)


if __name__ == "__main__":
    unittest.main()

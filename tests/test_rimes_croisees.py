"""Wrapper Python : logique Rimes croisées et manifeste scellé."""
import hashlib
import json
import pathlib
import subprocess
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
GAME = ROOT / "studio" / "games" / "rimes-croisees"


class RimesCroiseesTest(unittest.TestCase):
    def test_node_logic(self):
        result = subprocess.run(
            ["node", str(ROOT / "tests" /
                         "rimes_croisees_logic.cjs")],
            capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0,
                         result.stdout + result.stderr)
        assert "OK" in result.stdout

    def test_node_dom(self):
        result = subprocess.run(
            ["node", str(ROOT / "tests" /
                         "rimes_croisees_dom.cjs")],
            capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0,
                         result.stdout + result.stderr)
        assert "OK" in result.stdout

    def test_manifest_sealed(self):
        manifest = json.loads((GAME / "manifest.json").read_text("utf-8"))
        assert manifest["slug"] == "rimes-croisees"
        assert manifest["category"] == "lettres"
        for rule in manifest["rules"]:
            assert len(rule) <= 200
        assert set(manifest["files"]) == {
            "game.js", "index.html", "rules.js", "style.css"}
        for name, expected in manifest["files"].items():
            actual = hashlib.sha256((GAME / name).read_bytes()).hexdigest()
            assert actual == expected, name

    def test_cover_and_ui_constraints(self):
        html = (GAME / "index.html").read_text("utf-8")
        assert '<svg class="cover"' in html
        assert html.count('class="cover-arc"') == 2
        cover = (ROOT / "docs" / "rimes-croisees-couverture.svg") \
            .read_text("utf-8")
        assert cover.count('class="cover-arc"') == 2
        assert "ABAB" in cover
        # Revue Vega : disques AB de rayon 20 (centres espacés
        # de 42), police réduite et lettres recentrées, dans
        # la couverture en ligne comme dans le SVG autonome.
        for svg in (html, cover):
            assert svg.count('r="20"') == 4
            assert 'r="30"' not in svg
            assert 'font-size="28"' in svg
            for y, letter in ((62, "A"), (104, "B"),
                              (156, "A"), (198, "B")):
                assert f'y="{y}" fill="#2b1a3e">{letter}' in svg
        browser = (ROOT / "tests" / "rimes_croisees_browser.py") \
            .read_text("utf-8")
        assert "from sandboxed_chromium import launch" in browser
        assert "chromium.launch" not in browser
        css = (GAME / "style.css").read_text("utf-8")
        assert "min-height: 44px" in css
        assert "scale(" not in css
        # Theme explicite Neo : clair/sombre, repli OS sans
        # attribut seulement, color-scheme conforme.
        assert ':root[data-theme="light"]' in css
        assert ':root[data-theme="dark"]' in css
        assert ":root:not([data-theme])" in css
        assert "@media (prefers-color-scheme: light)" in css
        assert "color-scheme: light" in css
        assert "color-scheme: dark" in css
        for token in ("--bg-1", "--surface", "--text",
                      "--border", "--focus"):
            assert token in css
        assert "--bg-1: #f4f4f1" in css
        assert "--bg-1: #151619" in css
        assert "--accent: #ffcf39" in css
        assert "background: linear-gradient" not in css
        assert ".primary-slot button { grid-area: 1 / 1; }" in css
        assert ".controls button[hidden]" in css
        assert "visibility: hidden" in css
        assert "#info { min-height: 6.8em" in css
        game = (GAME / "game.js").read_text("utf-8")
        assert "schéma ABAB" in game
        for width in ("320", "390", "430", "1280"):
            assert width in browser
        for name in ("index.html", "game.js", "rules.js", "style.css"):
            text = (GAME / name).read_text("utf-8")
            assert "—" not in text, name
            assert "http://" not in text, name
            assert "https://" not in text, name
            assert "localStorage" not in text, name


if __name__ == "__main__":
    unittest.main()

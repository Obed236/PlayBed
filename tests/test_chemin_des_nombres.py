"""Wrapper Python : logique Chemin des nombres et manifeste scellé."""
import hashlib
import json
import pathlib
import subprocess
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
GAME = ROOT / "studio" / "games" / "chemin-des-nombres"


class CheminDesNombresTest(unittest.TestCase):
    def test_node_logic(self):
        result = subprocess.run(
            ["node", str(ROOT / "tests" /
                         "chemin_des_nombres_logic.cjs")],
            capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0,
                         result.stdout + result.stderr)
        assert "OK" in result.stdout

    def test_node_dom(self):
        result = subprocess.run(
            ["node", str(ROOT / "tests" /
                         "chemin_des_nombres_dom.cjs")],
            capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0,
                         result.stdout + result.stderr)
        assert "OK" in result.stdout

    def test_manifest_sealed(self):
        manifest = json.loads((GAME / "manifest.json").read_text("utf-8"))
        assert manifest["slug"] == "chemin-des-nombres"
        assert manifest["category"] == "logique"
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
        assert html.count('class="cover-path"') == 1
        cover = (ROOT / "docs" / "chemin-des-nombres-couverture.svg") \
            .read_text("utf-8")
        assert cover.count('class="cover-path"') == 1
        assert "Chemin des nombres" in cover
        browser = (ROOT / "tests" / "chemin_des_nombres_browser.py") \
            .read_text("utf-8")
        assert "from sandboxed_chromium import launch" in browser
        assert "chromium.launch" not in browser
        css = (GAME / "style.css").read_text("utf-8")
        assert "min-height: 44px" in css
        assert "min-width: 44px" in css
        assert "scale(" not in css
        # Theme explicite Neo : clair/sombre, repli OS sans
        # attribut seulement, color-scheme conforme.
        assert ':root[data-theme="light"]' in css
        assert ':root[data-theme="dark"]' in css
        assert ":root:not([data-theme])" in css
        assert "@media (prefers-color-scheme: light)" in css
        assert "color-scheme: light" in css
        assert "color-scheme: dark" in css
        for token in ("--bg", "--surface", "--text",
                      "--border", "--focus"):
            assert token in css
        # Charte PlayBed : fond/cadres neutres, CTA jaune.
        assert "--bg: #f4f4f1" in css  # clair neutre
        assert "--bg: #151619" in css  # sombre neutre
        assert "--accent: #ffcf39" in css
        for violet in ("#43265e", "#2b1a3e", "#fff7e6",
                       "#fdeeda", "#fbbf24"):
            assert violet not in css
        assert ".controls button[hidden]" in css
        assert "visibility: hidden" in css
        assert "#info { min-height: 6.8em" in css
        assert "prefers-reduced-motion" in css
        game = (GAME / "game.js").read_text("utf-8")
        assert "Nombre suggéré" in game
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

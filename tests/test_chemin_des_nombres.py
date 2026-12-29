"""Wrapper Python : logique Chemin des nombres et manifeste scellé."""
import hashlib
import json
import pathlib
import re
import xml.etree.ElementTree as ET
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

    def test_cover_never_reveals_any_level_solution(self):
        path = ROOT / "templates" / "game_cover.html"
        template = path.read_text("utf-8")
        selected = template.split("{% elif slug == 'chemin-des-nombres' %}", 1)[1].split("{% elif", 1)[0].strip()
        html = (GAME / "index.html").read_text("utf-8")
        embedded = re.search(r'<svg class="cover".*?</svg>', html, re.S).group(0)
        standalone = (ROOT / "docs" / "chemin-des-nombres-couverture.svg").read_text("utf-8").replace(' xmlns="http://www.w3.org/2000/svg"', '')
        for raw in (embedded, standalone, selected):
            cover = ET.fromstring(raw)
            self.assertIn("Exemple partiel", raw)
            self.assertNotIn("1 à 16", raw)
            cells = [r for r in cover.iter("rect") if r.get("width") == "48" and r.get("height") == "48"]
            self.assertEqual(len(cells), 9)  # all playable levels start at 4 × 4
            centers = {(int(r.get("x")) + 24, int(r.get("y")) + 24) for r in cells}
            path_nodes = list(cover.iter("polyline"))
            self.assertEqual(len(path_nodes), 1)
            points = [tuple(map(int, coords.split(","))) for coords in path_nodes[0].get("points").split()]
            self.assertEqual(len(points), 4)
            self.assertEqual(len(set(points)), 4)
            self.assertTrue(set(points) <= centers)
            self.assertTrue(all(max(abs(a[0]-b[0]), abs(a[1]-b[1])) == 48 for a,b in zip(points, points[1:])))
            values = [t for t in cover.iter("text") if (t.text or "").isdigit()]
            self.assertEqual([t.text for t in values], ["1", "2", "3", "4"])
            self.assertEqual([(int(t.get("x")), int(t.get("y")) - 6) for t in values], points)
            self.assertEqual(len(list(cover.iter("circle"))), 4)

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
        for token in ("--bg-1", "--surface", "--text",
                      "--border", "--focus"):
            assert token in css
        assert "--bg-1: #f4f4f1" in css  # cadre clair neutre
        assert "--bg-1: #151619" in css  # cadre sombre neutre
        assert "--accent: #ffcf39" in css  # jaune PlayBed
        assert "background: linear-gradient" not in css
        assert ".primary-slot button { grid-area: 1 / 1; }" in css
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

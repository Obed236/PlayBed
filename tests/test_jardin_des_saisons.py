"""Wrapper Python : logique Jardin des saisons et manifeste scellé."""
import hashlib
import json
import pathlib
import subprocess
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
GAME = ROOT / "studio" / "games" / "jardin-des-saisons"


class JardinDesSaisonsTest(unittest.TestCase):
    def test_node_logic(self):
        result = subprocess.run(
            ["node", str(ROOT / "tests" / "jardin_des_saisons_logic.cjs")],
            capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("OK", result.stdout)

    def test_node_dom(self):
        result = subprocess.run(
            ["node", str(ROOT / "tests" / "jardin_des_saisons_dom.cjs")],
            capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("OK", result.stdout)

    def test_manifest_sealed(self):
        manifest = json.loads((GAME / "manifest.json").read_text("utf-8"))
        self.assertEqual(manifest["slug"], "jardin-des-saisons")
        for rule in manifest["rules"]:
            self.assertLessEqual(len(rule), 200)
        for name, expected in manifest["files"].items():
            actual = hashlib.sha256((GAME / name).read_bytes()).hexdigest()
            self.assertEqual(actual, expected, name)

    def test_no_external_resource(self):
        html = (GAME / "index.html").read_text("utf-8")
        self.assertNotIn("http://", html)
        self.assertNotIn("https://", html)


if __name__ == "__main__":
    unittest.main()

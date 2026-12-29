import hashlib
import json
import pathlib
import subprocess
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
GAME = ROOT / "studio" / "games" / "acrostiche-du-phare"


class AcrosticheTest(unittest.TestCase):
    def test_logic(self):
        out = subprocess.run(
            ["node", str(ROOT / "tests" / "acrostiche_du_phare_logic.cjs")],
            capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertIn("OK", out.stdout)

    def test_manifest_sealed(self):
        manifest = json.loads((GAME / "manifest.json").read_text())
        self.assertEqual(manifest["slug"], "acrostiche-du-phare")
        for name, digest in manifest["files"].items():
            actual = hashlib.sha256((GAME / name).read_bytes()).hexdigest()
            self.assertEqual(actual, digest, name)

    def test_no_external_refs(self):
        for name in ("index.html", "game.js", "rules.js", "style.css"):
            text = (GAME / name).read_text()
            self.assertNotIn("http://", text, name)
            self.assertNotIn("https://", text, name)


if __name__ == "__main__":
    unittest.main()

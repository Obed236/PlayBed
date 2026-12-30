import hashlib
import json
import pathlib
import re
import subprocess
import unicodedata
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

    def test_cover_does_not_disclose_answers(self):
        # La couverture montre un exemple abstrait : aucun mot des
        # niveaux, aucun mot cache, ni dans le SVG ni dans son
        # libelle accessible.
        rules = (GAME / "rules.js").read_text()
        targets = re.findall(r"target: '([^']+)'", rules)
        level_words = set()
        for row in re.findall(r"\['[^']+', '([^']+)', '([^']+)'\]", rules):
            level_words.update(row)

        def norm(word):
            stripped = "".join(
                c for c in unicodedata.normalize("NFD", word)
                if unicodedata.category(c) != "Mn")
            return stripped.upper()

        html = (GAME / "index.html").read_text()
        svg = html[html.index("<svg"):html.index("</svg>")]
        texts = re.findall(r"<text[^>]*>([^<]+)</text>", svg)
        initials = [t for t in texts if len(t) == 1]
        suffixes = [t for t in texts if len(t) > 1]
        self.assertEqual(len(initials), len(suffixes))
        cover_words = [i + s for i, s in zip(initials, suffixes)]
        for word in cover_words:
            self.assertNotIn(norm(word),
                             {norm(w) for w in level_words}, word)
        self.assertNotIn(norm("".join(initials)),
                         {norm(t) for t in targets})
        label = re.search(r'aria-label="([^"]+)"', svg).group(1)
        for target in targets:
            self.assertNotIn(norm(target), norm(label), target)

    def test_keyboard_and_focus_guards(self):
        game = (GAME / "game.js").read_text()
        # Ctrl+Maj+Z / Alt et les champs de formulaire ne sont pas
        # interceptes ; annulation seulement si elle est utile.
        self.assertIn("!event.shiftKey", game)
        self.assertIn("!event.altKey", game)
        self.assertIn("tag !== 'SELECT'", game)
        self.assertIn("state.history.length > 0", game)
        # Focus restitue apres choix, victoire, annulation et
        # passage au niveau suivant.
        self.assertIn("focusWord(i, word)", game)
        self.assertIn("(nextBtn.hidden ? resetBtn : nextBtn).focus()", game)
        self.assertIn("levelSelect.focus()", game)

    def test_no_external_refs(self):
        for name in ("index.html", "game.js", "rules.js", "style.css"):
            text = (GAME / name).read_text()
            self.assertNotIn("http://", text, name)
            self.assertNotIn("https://", text, name)


if __name__ == "__main__":
    unittest.main()

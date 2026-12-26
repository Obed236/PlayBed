"""Tests du générateur de squelettes du SDK PlayBed."""
import json
from pathlib import Path
import tempfile
import unittest

from sdk.scaffold import ScaffoldError, build_manifest, check_inputs, create_scaffold


class SdkScaffoldTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def scaffold(self, slug="mon-jeu", target=None, **kwargs):
        base = dict(slug=slug, title="Mon Jeu", category="logique",
                    design_id="mecanique-unique", author="PlayBed Studio")
        base.update(kwargs)
        if target is None:
            target = self.root / slug
        return create_scaffold(target=target, **base)

    def test_genere_les_fichiers_attendus(self):
        created = self.scaffold()
        self.assertEqual(created,
                         ["engine.js", "game.js", "index.html", "manifest.json", "style.css"])
        manifest = json.loads(
            (self.root / "mon-jeu" / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["schema"], 1)
        self.assertEqual(manifest["slug"], "mon-jeu")
        self.assertEqual(manifest["origin"]["type"], "original")
        self.assertEqual(manifest["files"], {})
        self.assertIn("PB", (self.root / "mon-jeu" / "engine.js").read_text(encoding="utf-8"))

    def test_refuse_dossier_existant(self):
        self.scaffold()
        with self.assertRaises(ScaffoldError):
            self.scaffold()

    def test_refuse_slug_invalide(self):
        with self.assertRaises(ScaffoldError):
            self.scaffold(slug="Mon Jeu")

    def test_refuse_categorie_inconnue(self):
        with self.assertRaises(ScaffoldError):
            self.scaffold(category="divers")

    def test_refuse_nom_dossier_different(self):
        with self.assertRaises(ScaffoldError):
            self.scaffold(target=self.root / "autre-nom")

    def test_refuse_repertoire_reserve(self):
        with self.assertRaises(ScaffoldError):
            self.scaffold(target=self.root / "static" / "mon-jeu")

    def test_refuse_titre_trop_court(self):
        with self.assertRaises(ScaffoldError):
            self.scaffold(title="ab")

    def test_design_id_valide_requis(self):
        with self.assertRaises(ScaffoldError):
            self.scaffold(design_id="Mecanique Unique")
        check_inputs("mon-jeu", "Mon Jeu", "logique", "mecanique-unique", "PlayBed Studio")

    def test_manifest_conforme_au_schema(self):
        manifest = build_manifest("mon-jeu", "Mon Jeu", "logique",
                                  "mecanique-unique", "PlayBed Studio")
        self.assertEqual(set(manifest), {"schema", "slug", "title", "category", "design_id",
                                         "objective", "rules", "controls", "origin", "files"})


if __name__ == "__main__":
    unittest.main()

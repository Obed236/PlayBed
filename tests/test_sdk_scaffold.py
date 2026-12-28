"""Tests du générateur de squelettes du SDK PlayBed."""
import json
from contextlib import redirect_stdout, redirect_stderr
import io
from pathlib import Path
import tempfile
import unittest

from sdk.scaffold import ScaffoldError, build_manifest, check_inputs, create_scaffold, main
from studio.pipeline import PackageError, validate_package, inventory
from studio.seal import seal
from sdk.verify_candidate import verify


class SdkScaffoldTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()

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
        self.assertEqual(manifest["origin"]["rights_note"], "")
        self.assertEqual(manifest["origin"]["author"], "PlayBed Studio")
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

    def test_titre_html_echappe_et_csp(self):
        title = 'Jeu <img src="https://example.invalid/x" onerror="alert(1)">'
        self.scaffold(title=title)
        folder = self.root / "mon-jeu"
        html = (folder / "index.html").read_text()
        self.assertNotIn('<img src=', html)
        self.assertIn('&lt;img src=', html)
        self.assertIn("connect-src 'none'", html)
        self.assertEqual(json.loads((folder / 'manifest.json').read_text())['title'], title)

    def test_refuse_traversee_et_liens_parents(self):
        safe = self.root / 'sortie'; safe.mkdir()
        reserved = self.root / 'static'; reserved.mkdir()
        (safe / 'alias').symlink_to(reserved, target_is_directory=True)
        (self.root / 'alias').symlink_to(safe, target_is_directory=True)
        for target in (safe/'..'/'mon-jeu', safe/'alias'/'mon-jeu', self.root/'alias'/'mon-jeu'):
            with self.subTest(target=target), self.assertRaises(ScaffoldError):
                self.scaffold(target=target)
        self.assertFalse((reserved/'mon-jeu').exists())
        self.assertFalse((safe/'mon-jeu').exists())

    def test_refuse_cible_lien_meme_cassee_et_preserve_existant(self):
        target = self.root/'mon-jeu'
        target.symlink_to(self.root/'absent', target_is_directory=True)
        with self.assertRaises(ScaffoldError): self.scaffold()
        target.unlink(); target.mkdir(); marker=target/'marker.txt'; marker.write_text('intact')
        with self.assertRaises(ScaffoldError): self.scaffold()
        self.assertEqual(marker.read_text(), 'intact')
        self.assertEqual({p.name for p in target.iterdir()}, {'marker.txt'})

    def test_moteur_alternatif_uniquement_si_identique(self):
        engine = Path(__file__).resolve().parents[1]/'sdk'/'engine.js'
        alternative = self.root/'engine.js'; alternative.write_bytes(engine.read_bytes())
        self.scaffold(engine_path=alternative)
        self.assertEqual((self.root/'mon-jeu'/'engine.js').read_bytes(), engine.read_bytes())
        alternative.write_text('fetch("https://example.invalid/")')
        with self.assertRaises(ScaffoldError): self.scaffold(slug='autre-jeu',engine_path=alternative)
        self.assertFalse((self.root/'autre-jeu').exists())
        alias = self.root/'linked.js'; alias.symlink_to(engine)
        with self.assertRaises(ScaffoldError): self.scaffold(slug='trois',engine_path=alias)

    def test_squelette_non_qualifie_puis_pipeline_quarantaine(self):
        self.scaffold()
        folder=self.root/'mon-jeu'
        # Sealing alone is insufficient; an unmodified demo must not pass.
        seal(folder)
        with self.assertRaises(PackageError): validate_package(folder)
        path=folder/'manifest.json'; manifest=json.loads(path.read_text())
        manifest.update(objective='Objectif fictif de vérification du pipeline local.',rules=['Règle de test uniquement.'],controls=['Contrôle de test uniquement.'])
        path.write_text(json.dumps(manifest),encoding='utf-8')
        with self.assertRaisesRegex(PackageError, 'rights_note'):
            validate_package(folder)
        manifest['origin']['rights_note'] = 'Création fictive interne sans ressource tierce.'
        path.write_text(json.dumps(manifest),encoding='utf-8')
        report=validate_package(folder)
        self.assertEqual(report['status'],'preflight-only'); self.assertFalse(report['publication_allowed'])
        baseline=Path(__file__).resolve().parents[1]/'docs'/'catalogue-100.md'
        summary=inventory(self.root,baseline)
        self.assertEqual(summary['candidate_count'],1); self.assertEqual(summary['new_published'],0)

    def test_cli_sans_auteur_ne_declare_ni_auteur_ni_droits(self):
        folder = self.root / "mon-jeu"
        args = ["mon-jeu", "Mon Jeu", "logique", "mecanique-unique", "--target", str(folder)]
        with redirect_stdout(io.StringIO()) as out:
            self.assertEqual(main(args), 0)
        self.assertIn("note de droits", out.getvalue())
        path = folder / "manifest.json"
        manifest = json.loads(path.read_text())
        self.assertEqual(manifest["origin"], {"type": "original", "author": "", "rights_note": ""})
        manifest.update(objective="Objectif fictif de vérification du pipeline local.", rules=["Règle de test uniquement."], controls=["Contrôle de test uniquement."])
        path.write_text(json.dumps(manifest), encoding="utf-8")
        seal(folder)
        with self.assertRaisesRegex(PackageError, "rights_note"):
            validate_package(folder)
        self.assertEqual(verify(folder)["checks"]["pipeline"], "failed")
        manifest = json.loads(path.read_text())
        manifest["origin"]["rights_note"] = "Création fictive interne sans ressource tierce."
        path.write_text(json.dumps(manifest), encoding="utf-8")
        with self.assertRaisesRegex(PackageError, "author"):
            validate_package(folder)
        manifest["origin"]["author"] = "Auteur de la fixture"
        path.write_text(json.dumps(manifest), encoding="utf-8")
        self.assertFalse(validate_package(folder)["publication_allowed"])
        report = verify(folder)
        self.assertEqual(report["checks"]["pipeline"], "passed")
        self.assertFalse(report["publication_allowed"])

    def test_cli_auteur_explicite_preserve_et_invalide_refuse(self):
        for author in ("", " X ", "x"):
            with self.subTest(author=author), redirect_stderr(io.StringIO()):
                self.assertEqual(main(["mon-jeu", "Mon Jeu", "logique", "mecanique-unique", "--target", str(self.root / "mon-jeu"), "--author", author]), 1)
                self.assertFalse((self.root / "mon-jeu").exists())
        with redirect_stdout(io.StringIO()):
            self.assertEqual(main(["mon-jeu", "Mon Jeu", "logique", "mecanique-unique", "--target", str(self.root / "mon-jeu"), "--author", "Auteur réel"]), 0)
        self.assertEqual(json.loads((self.root / "mon-jeu" / "manifest.json").read_text())["origin"], {"type":"original", "author":"Auteur réel", "rights_note":""})

    def test_manifest_conforme_au_schema(self):
        manifest = build_manifest("mon-jeu", "Mon Jeu", "logique",
                                  "mecanique-unique", "PlayBed Studio")
        self.assertEqual(set(manifest), {"schema", "slug", "title", "category", "design_id",
                                         "objective", "rules", "controls", "origin", "files"})


if __name__ == "__main__":
    unittest.main()

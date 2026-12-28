"""Contract tests for the offline publishing preflight."""
import hashlib
from contextlib import redirect_stdout, redirect_stderr
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from studio.pipeline import PackageError, ROOT, inventory, validate_package, baseline_catalog, main
from studio.seal import seal


class StudioPipelineTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.games = self.root / "games"
        self.games.mkdir()
        self.baseline = self.root / "baseline.md"
        self.baseline.write_text("1. [Ludo](https://playbed.fr/jeux/ludo)\n"
                                 "2. [Solo ou zéro](https://playbed.fr/salles?jeu=party&party_game=solo)\n",
                                 encoding="utf-8")

    def create(self, slug="test-jeu", title="Jeu original", design="unique-mecanique", *, root=None, content="const uniqueGame = 42;"):
        folder = (self.games if root is None else root) / slug
        folder.mkdir()
        (folder / "index.html").write_text("<!doctype html><title>Jeu</title>", encoding="utf-8")
        (folder / "rules.js").write_text(content, encoding="utf-8")
        manifest = {
            "schema": 1, "slug": slug, "title": title, "category": "logique",
            "design_id": design, "objective": "Résoudre un problème original.",
            "rules": ["Choisir une destination."], "controls": ["Utiliser les boutons."],
            "origin": {"type": "original", "author": "Auteur", "rights_note": "Création originale pour PlayBed."},
            "files": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in folder.iterdir()},
        }
        self.write(folder, manifest)
        return folder, manifest

    def write(self, folder, manifest):
        (folder / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")

    def test_real_catalogue_and_pilot(self):
        report = inventory(ROOT / "studio" / "games", ROOT / "docs" / "catalogue-100.md")
        self.assertEqual(report["baseline_documented"], 100)
        self.assertGreaterEqual(report["candidate_count"], 1)
        self.assertEqual(report["new_published"], 0)
        self.assertTrue(all(not candidate["publication_allowed"] for candidate in report["candidates"]))

    def test_valid_is_not_approval(self):
        folder, _ = self.create()
        result = validate_package(folder)
        self.assertFalse(result["publication_allowed"])
        self.assertEqual(result["status"], "preflight-only")

    def test_output_deterministic(self):
        self.create()
        self.assertEqual(inventory(self.games, self.baseline), inventory(self.games, self.baseline))

    def test_seal_rebuilds_an_original_manifest(self):
        folder, _ = self.create()
        (folder / "rules.js").write_text("new original rules")
        seal(folder)
        self.assertFalse(validate_package(folder)["publication_allowed"])
        self.assertNotIn(".tmp", [p.suffix for p in folder.iterdir()])

    def test_seal_refuses_licensed_package(self):
        folder, manifest = self.create()
        manifest["origin"]["type"] = "licensed"
        self.write(folder, manifest)
        before = (folder / "manifest.json").read_bytes()
        with self.assertRaises(PackageError):
            seal(folder)
        self.assertEqual((folder / "manifest.json").read_bytes(), before)

    def test_hash_tampering(self):
        folder, _ = self.create()
        (folder / "rules.js").write_text("modified")
        with self.assertRaises(PackageError):
            validate_package(folder)

    def test_hidden_unlisted_file(self):
        folder, _ = self.create()
        (folder / "secret.txt").write_text("unknown")
        with self.assertRaises(PackageError):
            validate_package(folder)

    def test_traversal(self):
        folder, manifest = self.create()
        manifest["files"]["../secret.txt"] = "0" * 64
        self.write(folder, manifest)
        with self.assertRaises(PackageError):
            validate_package(folder)

    def test_symlink(self):
        folder, manifest = self.create()
        (folder / "rules.js").unlink()
        (folder / "rules.js").symlink_to(self.baseline)
        with self.assertRaises(PackageError):
            validate_package(folder)

    def test_symlink_package(self):
        folder, _ = self.create()
        link = self.root / folder.name
        link.symlink_to(folder)
        with self.assertRaises(PackageError):
            validate_package(link)

    def test_duplicate_json_key(self):
        folder, manifest = self.create()
        raw = json.dumps(manifest).replace('"schema": 1', '"schema": 1, "schema": 1')
        (folder / "manifest.json").write_text(raw)
        with self.assertRaises(PackageError):
            validate_package(folder)

    def test_duplicate_slug_legacy(self):
        self.create(slug="ludo")
        with self.assertRaisesRegex(PackageError, "Doublon slug"):
            inventory(self.games, self.baseline)

    def test_duplicate_name_accent_and_punctuation(self):
        self.create(title="LÚDO!")
        with self.assertRaisesRegex(PackageError, "Doublon title"):
            inventory(self.games, self.baseline)

    def test_duplicate_archive(self):
        self.create(slug="pom")
        with self.assertRaisesRegex(PackageError, "Doublon slug"):
            inventory(self.games, self.baseline)

    def test_duplicate_design(self):
        self.create()
        self.create("autre-jeu", title="Autre original")
        with self.assertRaisesRegex(PackageError, "Doublon design_id"):
            inventory(self.games, self.baseline)

    def test_same_files_even_with_different_metadata(self):
        self.create()
        self.create("autre-jeu", title="Autre original", design="different")
        with self.assertRaisesRegex(PackageError, "Doublon package_sha256"):
            inventory(self.games, self.baseline)

    def test_compare_existing_reports_only_selection_without_writes(self):
        existing = self.root / "existing"; existing.mkdir()
        self.create(root=existing, slug="existing-jeu", title="Jeu existant", design="existing-design", content="const existing = 7;")
        self.create()
        paths = {p: p.read_bytes() for root in (existing, self.games) for p in root.glob("*/*")}
        comparison = inventory(self.games, self.baseline, existing_games_dir=existing, require_candidate=True)
        self.assertEqual(comparison["candidate_count"], 1)
        self.assertEqual(comparison["compared_existing_count"], 1)
        self.assertEqual(comparison["candidates"][0]["slug"], "test-jeu")
        self.assertFalse(comparison["candidates"][0]["publication_allowed"])
        self.assertEqual(comparison["new_published"], 0)
        self.assertEqual({p: p.read_bytes() for root in (existing, self.games) for p in root.glob("*/*")}, paths)
        self.assertNotIn("compared_existing_count", inventory(self.games, self.baseline))

    def test_compare_existing_refuses_all_four_collision_keys(self):
        for collision, changes in {
            "slug": {"slug": "reference"},
            "title": {"title": "JEU RÉFÉRENCE!"},
            "design_id": {"design": "reference-design"},
            "package_sha256": {"content": "const reference = 1;"},
        }.items():
            with self.subTest(collision=collision), tempfile.TemporaryDirectory(dir=self.root) as directory:
                root = Path(directory)
                reference = root / "reference"; reference.mkdir()
                selection = root / "selection"; selection.mkdir()
                self.create(root=reference, slug="reference", title="Jeu référence", design="reference-design", content="const reference = 1;")
                values = dict(root=selection, slug="nouveau", title="Jeu nouveau", design="nouveau-design", content="const other = 2;")
                values.update(changes)
                self.create(**values)
                self.assertEqual(inventory(selection, self.baseline)["candidate_count"], 1)
                with self.assertRaisesRegex(PackageError, f"Doublon {collision}"):
                    inventory(selection, self.baseline, existing_games_dir=reference)

    def test_compare_existing_refuses_invalid_empty_and_symlink_reference(self):
        self.create()
        existing = self.root / "existing"; existing.mkdir()
        with self.assertRaisesRegex(PackageError, "référence vide"):
            inventory(self.games, self.baseline, existing_games_dir=existing)
        folder, _ = self.create(root=existing, slug="reference", title="Jeu référence", design="reference-design")
        (folder / "rules.js").write_text("modified")
        with self.assertRaisesRegex(PackageError, "empreinte"):
            inventory(self.games, self.baseline, existing_games_dir=existing)
        link = self.root / "link"; link.symlink_to(existing)
        with self.assertRaisesRegex(PackageError, "quarantaine invalide"):
            inventory(self.games, self.baseline, existing_games_dir=link)
        with self.assertRaisesRegex(PackageError, "quarantaine invalide"):
            inventory(self.games, self.baseline, existing_games_dir=self.root / "absent")

    def test_compare_existing_still_checks_reference_and_selection_against_baseline(self):
        existing = self.root / "existing"; existing.mkdir()
        bad, _ = self.create(root=existing, slug="ludo", title="Jeu existant", design="reference-design")
        self.create()
        with self.assertRaisesRegex(PackageError, "Doublon slug : ludo"):
            inventory(self.games, self.baseline, existing_games_dir=existing)
        for path in bad.iterdir():
            path.unlink()
        bad.rmdir()
        self.create(root=existing, slug="reference", title="Jeu existant", design="reference-design", content="const reference = 1;")
        self.create(slug="ludo", title="Titre distinct", design="other-design", content="const other = 2;")
        with self.assertRaisesRegex(PackageError, "Doublon slug : ludo"):
            inventory(self.games, self.baseline, existing_games_dir=existing)
        self.create(root=existing, slug="second", title="Jeu second", design="reference-design", content="const second = 1;")
        with self.assertRaisesRegex(PackageError, "Doublon design_id : second"):
            inventory(self.games, self.baseline, existing_games_dir=existing)

    def test_require_candidate_opt_in_and_cli(self):
        self.assertEqual(inventory(self.games, self.baseline)["candidate_count"], 0)
        with self.assertRaisesRegex(PackageError, "Aucun candidat"):
            inventory(self.games, self.baseline, require_candidate=True)
        existing = self.root / "studio" / "games"; existing.mkdir(parents=True)
        self.create(root=existing, slug="reference", title="Jeu référence", design="reference-design", content="const reference = 1;")
        args = ["--games", str(self.games), "--baseline", str(self.baseline)]
        with patch("studio.pipeline.ROOT", self.root):
            with redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()) as err:
                self.assertEqual(main(args + ["--compare-existing", "--require-candidate"]), 1)
            self.assertIn("Aucun candidat", err.getvalue())
            self.assertEqual(out.getvalue(), "")
            self.create()
            with redirect_stdout(io.StringIO()) as out:
                self.assertEqual(main(args + ["--compare-existing", "--require-candidate"]), 0)
            report = json.loads(out.getvalue())
            self.assertEqual(report["candidate_count"], 1)
            self.assertEqual(report["compared_existing_count"], 1)

    def test_license_evidence_required_and_still_not_approved(self):
        folder, manifest = self.create()
        manifest["origin"] = {"type": "licensed", "author": "Auteur", "license": "MIT"}
        self.write(folder, manifest)
        with self.assertRaises(PackageError):
            validate_package(folder)
        manifest["origin"].update(
            source_url="https://example.test/source", license_url="https://example.test/license",
            attribution="Auteur, MIT")
        self.write(folder, manifest)
        self.assertFalse(validate_package(folder)["publication_allowed"])
        manifest["origin"]["source_url"] = "file:///etc/passwd"
        self.write(folder, manifest)
        with self.assertRaises(PackageError):
            validate_package(folder)

    def test_oversized_file(self):
        folder, manifest = self.create()
        payload = b"x" * (2 * 1024 * 1024 + 1)
        (folder / "rules.js").write_bytes(payload)
        manifest["files"]["rules.js"] = hashlib.sha256(payload).hexdigest()
        self.write(folder, manifest)
        with self.assertRaisesRegex(PackageError, "volumineux"):
            validate_package(folder)

    def test_unsupported_format(self):
        folder, manifest = self.create()
        (folder / "run.py").write_text("pass")
        manifest["files"]["run.py"] = hashlib.sha256(b"pass").hexdigest()
        self.write(folder, manifest)
        with self.assertRaises(PackageError):
            validate_package(folder)

    def test_empty_baseline_rejected(self):
        self.baseline.write_text("")
        with self.assertRaises(PackageError):
            baseline_catalog(self.baseline)

    def test_unknown_fields_cannot_enable_publication(self):
        folder, manifest = self.create()
        manifest["publication_allowed"] = True
        self.write(folder, manifest)
        with self.assertRaises(PackageError):
            validate_package(folder)


if __name__ == "__main__":
    unittest.main()

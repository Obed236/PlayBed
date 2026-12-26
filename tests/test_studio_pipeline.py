"""Contract tests for the offline publishing preflight."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from studio.pipeline import PackageError, ROOT, inventory, validate_package, baseline_catalog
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

    def create(self, slug="test-jeu", title="Jeu original", design="unique-mecanique"):
        folder = self.games / slug
        folder.mkdir()
        (folder / "index.html").write_text("<!doctype html><title>Jeu</title>", encoding="utf-8")
        (folder / "rules.js").write_text("const uniqueGame = 42;", encoding="utf-8")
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

"""Offline developer checklist tests; candidate code is never executed."""
import json
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from sdk.verify_candidate import verify
from studio.pipeline import validate_package
from studio.seal import seal


CSP = "default-src 'none'; script-src 'self'; style-src 'self'; base-uri 'none'; form-action 'none'"
ROOT = Path(__file__).resolve().parents[1]


class VerifyCandidateTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.folder = self.root / "jeu-local"
        self.folder.mkdir()
        (self.folder / "manifest.json").write_text(json.dumps({
            "schema": 1, "slug": "jeu-local", "title": "Jeu local", "category": "logique",
            "design_id": "test-outil-local", "objective": "Tester le manifeste local.",
            "rules": ["Règle locale fictive."], "controls": ["Utiliser le clavier."],
            "origin": {"type": "original", "author": "Auteur test",
                       "rights_note": "Création originale de test."}, "files": {},
        }), encoding="utf-8")
        self.side_effect = self.root / "execution.txt"
        (self.folder / "game.js").write_text(
            f'require("fs").writeFileSync({json.dumps(str(self.side_effect))}, "EXECUTED");',
            encoding="utf-8")
        (self.folder / "style.css").write_text("body { color: black; }", encoding="utf-8")
        self.html()

    def html(self, *, policy=CSP, body='<script src="game.js"></script>',
             before='', head_extra='', file="index.html"):
        meta = '' if policy is None else f'<meta http-equiv="Content-Security-Policy" content="{policy}">'
        (self.folder / file).write_text(
            f'<!doctype html><html lang="fr"><head>{before}{meta}{head_extra}'
            f'<link rel="stylesheet" href="style.css"></head><body>{body}</body></html>',
            encoding="utf-8")
        seal(self.folder)

    def cli(self, path=None):
        return subprocess.run([sys.executable, "-m", "sdk.verify_candidate", str(path or self.folder)],
                              cwd=ROOT, capture_output=True, text=True, check=False)

    def codes(self):
        return {finding["code"] for finding in verify(self.folder)["findings"]}

    def test_deterministic_report_no_writes_or_execution(self):
        before = {p.name: (p.read_bytes(), p.stat().st_mtime_ns) for p in self.folder.iterdir()}
        first = self.cli()
        second = self.cli()
        self.assertEqual(first.returncode, 0)
        self.assertEqual(first.stdout, second.stdout)
        self.assertEqual(first.stderr, "")
        result = json.loads(first.stdout)
        self.assertEqual(result["checks"], {"pipeline": "passed", "html-profile": "passed", "raster-profile": "not-applicable"})
        self.assertEqual(result["package"], validate_package(self.folder))
        self.assertEqual(result["manifest_sha256"], sha256(before["manifest.json"][0]).hexdigest())
        self.assertFalse(result["publication_allowed"])
        self.assertFalse(result["package"]["publication_allowed"])
        self.assertFalse(result["candidate_executed"])
        self.assertGreater(len(result["manual_review_required"]), 0)
        self.assertEqual(before, {p.name: (p.read_bytes(), p.stat().st_mtime_ns) for p in self.folder.iterdir()})
        self.assertFalse(self.side_effect.exists())

    def test_package_failure_stops_markup(self):
        (self.folder / "game.js").write_text("altered")
        result = self.cli()
        self.assertEqual(result.returncode, 1)
        report = json.loads(result.stdout)
        self.assertEqual(report["checks"], {"pipeline": "failed", "html-profile": "not-run", "raster-profile": "not-run"})
        self.assertEqual(report["findings"][0]["code"], "pipeline-rejected")
        self.assertFalse(report["publication_allowed"])

    def test_links_traversal_and_undeclared_resources(self):
        for ref in ("https://example.invalid/x.js", "//evil.invalid/x.js", "data:text/javascript,alert(1)",
                    "javascript:alert(1)", "../game.js", "/game.js", "./game.js", "game.js?x=1",
                    "game.js#x", "ga%6de.js", "missing.js", "game.js&#x0a;"):
            with self.subTest(ref=ref):
                self.html(body=f'<script src="{ref}"></script>')
                self.assertIn("resource-path", self.codes())
                self.assertEqual(self.cli().returncode, 1)
        self.html(body='<a href="#help">Aide</a><script src="game.js"></script>')
        self.assertEqual(self.cli().returncode, 0)

    def test_csp_order_missing_duplicate_relaxed(self):
        for kwargs, expected in [
            (dict(policy=None), "missing-csp"),
            (dict(policy=CSP.replace("'none'","*")), "csp-required"),
            (dict(policy=CSP + "; connect-src https:"), "csp-outside-profile"),
            (dict(policy=CSP + "; script-src 'self'"), "csp-duplicate"),
            (dict(before='<script src="game.js"></script>'), "csp-order"),
            (dict(head_extra=f'<meta http-equiv="content-security-policy" content="{CSP}">'), "csp-multiple"),
        ]:
            with self.subTest(kwargs=kwargs):
                self.html(**kwargs)
                self.assertIn(expected, self.codes())
                self.assertEqual(self.cli().returncode, 1)

    def test_html_active_content_profiles(self):
        for body, expected in [
            ('<script>alert(1)</script>', "inline-script"),
            ('<script src="game.js">alert(1)</script>', "inline-script-body"),
            ('<button ONCLICK="alert(1)">Go</button>', "active-attribute"),
            ('<iframe srcdoc="x"></iframe>', "markup-outside-profile"),
            ('<script src="game.js" src="evil.js"></script>', "duplicate-attribute"),
            ('<script src="style.css"></script>', "script-extension"),
            ('<meta http-equiv="refresh" content="0;url=//evil.invalid">', "meta-http-equiv"),
        ]:
            with self.subTest(body=body):
                self.html(body=body)
                self.assertIn(expected, self.codes())
                self.assertEqual(self.cli().returncode, 1)

    def test_warning_is_not_approval(self):
        self.html(policy=CSP + "; style-src-attr 'unsafe-inline'", body='<p style="color:red">Test</p>')
        result = self.cli()
        self.assertEqual(result.returncode, 0)
        report = json.loads(result.stdout)
        self.assertEqual(report["checks"]["html-profile"], "warnings")
        self.assertEqual({f["code"] for f in report["findings"]}, {"csp-style-attr", "inline-style"})
        self.assertFalse(report["publication_allowed"])

    def test_complex_markup_warns_but_external_reference_fails(self):
        self.html(body='<svg viewBox="0 0 1 1"><path d="M0 0L1 1"/></svg>')
        self.assertIn("complex-markup", self.codes())
        self.assertEqual(self.cli().returncode, 0)
        self.html(body='<svg><use href="https://example.invalid/symbol.svg#x"/></svg>')
        self.assertIn("resource-path", self.codes())
        self.assertEqual(self.cli().returncode, 1)

    def test_every_html_file_checked(self):
        self.html(file="other.html", policy=None)
        result = json.loads(self.cli().stdout)
        self.assertTrue(any(f.get("file") == "other.html" and f["code"] == "missing-csp" for f in result["findings"]))

    def test_symbolic_link_ancestors_refused(self):
        alias = self.root / "alias"
        alias.symlink_to(self.root, target_is_directory=True)
        for path in (alias / self.folder.name, self.root / ".." / self.root.name / self.folder.name):
            with self.subTest(path=path):
                self.assertEqual(self.cli(path).returncode, 1)

    def test_invalid_utf8_reported(self):
        (self.folder / "index.html").write_bytes(b"\xff")
        seal(self.folder)
        self.assertIn("read-failed", self.codes())
        self.assertEqual(self.cli().returncode, 1)


if __name__ == "__main__":
    unittest.main()

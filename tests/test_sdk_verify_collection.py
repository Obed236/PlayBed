"""Offline collection orchestration: real checks, synthetic fixtures, no JS execution."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from sdk.verify_candidate import verify
from sdk.verify_collection import (
    _verify_collection, MAX_CANDIDATES, verify_collection,
)
from studio.pipeline import ROOT, inventory
from studio.seal import seal

CSP = "default-src 'none'; script-src 'self'; style-src 'self'; base-uri 'none'; form-action 'none'"


class CollectionTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.games = self.root / "games"
        self.games.mkdir()
        self.baseline = self.root / "baseline.md"
        self.baseline.write_text("1. [Référence](https://playbed.fr/jeux/reference)\n", encoding="utf-8")
        self.marker = self.root / "never-executed"

    def candidate(self, slug, *, body='<script src="game.js"></script>',
                  title=None, design=None, policy=CSP):
        folder = self.games / slug
        folder.mkdir()
        (folder / "manifest.json").write_text(json.dumps({
            "schema": 1, "slug": slug, "title": title or f"Jeu {slug}", "category": "logique",
            "design_id": design or slug, "objective": "Vérifier une collection fictive.",
            "rules": ["Règle fictive."], "controls": ["Utiliser le clavier."],
            "origin": {"type": "original", "author": "Auteur fictif",
                       "rights_note": "Création originale synthétique."}, "files": {},
        }), encoding="utf-8")
        (folder / "game.js").write_text(
            f'require("fs").writeFileSync({json.dumps(str(self.marker))}, "never"); // {slug}',
            encoding="utf-8")
        (folder / "index.html").write_text(
            '<!doctype html><html lang="fr"><head>'
            f'<meta http-equiv="Content-Security-Policy" content="{policy}">'
            f'</head><body>{body}</body></html>', encoding="utf-8")
        seal(folder)
        return folder

    def report(self, selected=()):
        result = _verify_collection(self.games, self.baseline, selected)
        self.assertFalse(result["publication_allowed"])
        self.assertFalse(result["candidate_executed"])
        self.assertFalse(self.marker.exists())
        self.assertEqual(result["totals"]["candidates"], len(result["candidates"]))
        self.assertEqual(sum(result["totals"]["status"].values()), len(result["candidates"]))
        for stage in result["totals"]["checks"].values():
            self.assertEqual(sum(stage.values()), len(result["candidates"]))
        for severity, total in result["totals"]["findings"].items():
            self.assertEqual(total, sum(row["finding_counts"][severity] for row in result["candidates"]))
        return result

    def test_exact_pins_totals_determinism_and_no_writes(self):
        a = self.candidate("alpha")
        b = self.candidate("beta", body='<svg viewBox="0 0 1 1"><path d="M0 0L1 1"/></svg>')
        c = self.candidate("gamma", body='<script>alert(1)</script>')
        before = {p: (p.read_bytes(), p.stat().st_mtime_ns) for folder in (a,b,c) for p in folder.iterdir()}
        whole = self.report()
        self.assertEqual(whole, self.report())
        self.assertEqual(whole["collection_pipeline"], "passed")  # not HTML approval
        self.assertEqual(whole["baseline_documented"], 1)
        self.assertEqual(whole["totals"]["status"], {"passed":1,"warnings":1,"failed":1,"not-run":0})
        for row in whole["candidates"]:
            real = verify(self.games / row["slug"])
            self.assertEqual(row["checks"], real["checks"])
            self.assertEqual(row["manifest_sha256"], real["manifest_sha256"])
            self.assertEqual(row["package_sha256"], real["package"]["package_sha256"])
            self.assertEqual(row["source_capture"], real["source_capture"])
            observed = Counter((f["severity"],f["code"]) for f in real["findings"])
            self.assertEqual(observed, {(f["severity"],f["code"]):f["count"] for f in row["findings"]})
        self.assertEqual(before, {p: (p.read_bytes(), p.stat().st_mtime_ns) for p in before})
        selected = self.report(("beta","alpha"))
        self.assertEqual(selected, self.report(("alpha","beta")))
        self.assertEqual([row["slug"] for row in selected["candidates"]], ["alpha","beta"])
        self.assertEqual(selected["selection"], "selected")

    def test_duplicate_title_design_content_and_baseline(self):
        a = self.candidate("alpha",title="Nom répété",design="partage")
        b = self.candidate("beta",title="Nom répété",design="partage")
        for field in ("title", "design_id", "package_sha256"):
            result = self.report()
            self.assertEqual(result["collection_pipeline"], "failed")
            self.assertEqual(result["totals"]["status"]["passed"],2)
            self.assertIn(f"Doublon {field}", result["collection_findings"][0]["message"])
            manifest = json.loads((b/"manifest.json").read_text())
            if field == "title":
                manifest["title"] = "Autre titre"
            elif field == "design_id":
                manifest["design_id"] = "autre-design"
                (b/"game.js").write_bytes((a/"game.js").read_bytes())
            (b/"manifest.json").write_text(json.dumps(manifest))
            seal(b)
        one = self.report(("alpha",))
        self.assertEqual(one["collection_pipeline"], "passed")  # subset only
        self.baseline.write_text("1. [Nom répété](https://playbed.fr/jeux/reference)\n")
        self.assertEqual(self.report(("alpha",))["collection_pipeline"], "failed")

    def test_invalid_missing_symlink_does_not_hide_valid_candidates(self):
        self.candidate("alpha")
        bad = self.candidate("beta")
        (bad/"game.js").write_text("tampered")
        outside = self.root/"outside"
        outside.mkdir()
        (outside/"secret.txt").write_text("never-read")
        (self.games/"gamma").symlink_to(outside, target_is_directory=True)
        result = self.report(("alpha","beta","gamma","missing"))
        self.assertEqual(result["collection_pipeline"],"not-run")
        self.assertEqual(result["totals"]["status"],{"passed":1,"warnings":0,"failed":3,"not-run":0})
        self.assertEqual(result["candidates"][1]["findings"][0]["code"],"pipeline-rejected")
        self.assertEqual(result["candidates"][2]["findings"][0]["code"],"source-capture")
        self.assertNotIn("never-read",json.dumps(result))
        self.assertNotIn(str(outside),json.dumps(result))

    def test_refuse_unsafe_selection_and_unbounded_list(self):
        self.candidate("alpha")
        for selected in (("alpha","alpha"),("../alpha",),("/tmp",),("a/b",),
                         ("a"*65,),tuple(f"a-{i}" for i in range(MAX_CANDIDATES+1))):
            with self.subTest(selected=selected[:2]):
                result=self.report(selected)
                self.assertEqual(result["collection_pipeline"],"not-run")
                self.assertEqual(result["candidates"],[])
        (self.games/"unexpected.txt").write_text("ignored prohibited input")
        self.assertEqual(self.report()["candidates"],[])
        self.assertEqual(self.report(("alpha",))["collection_pipeline"],"passed")

    def test_raster_failure_independent_of_pipeline_and_html(self):
        from test_sdk_raster_profile import png
        good=self.candidate("alpha")
        bad=self.candidate("beta")
        (good/"icon.png").write_bytes(png())
        (bad/"icon.png").write_bytes(png(4097,1))
        seal(good)
        seal(bad)
        result=self.report()
        self.assertEqual(result["collection_pipeline"],"passed")
        self.assertEqual(result["totals"]["checks"]["raster-profile"]["passed"],1)
        self.assertEqual(result["totals"]["checks"]["raster-profile"]["failed"],1)
        self.assertEqual(result["candidates"][0]["raster_pixels"],1)
        self.assertEqual(result["candidates"][1]["findings"],[
            {"severity":"error","code":"image-dimensions","count":1}
        ])

    def test_collection_size_and_capture_budget(self):
        self.candidate("alpha")
        self.candidate("beta")
        with patch("sdk.verify_collection.MAX_CANDIDATES",1):
            self.assertEqual(self.report()["collection_pipeline"],"not-run")
        with patch("sdk.verify_collection.MAX_CAPTURE_BYTES",1):
            result=self.report()
            self.assertEqual(result["totals"]["status"]["not-run"],2)
            self.assertEqual(result["collection_pipeline"],"not-run")
            self.assertTrue(all(row["findings"][0]["code"]=="collection-budget" for row in result["candidates"]))

    def test_changed_membership_rejected_and_frozen_pins(self):
        source=self.candidate("alpha")
        first=hashlib.sha256((source/"manifest.json").read_bytes()).hexdigest()

        def during_check(folder):
            (self.games/"new-entry").mkdir()
            (source/"game.js").write_text("changed")
            seal(source)
            return verify(folder)

        with patch("sdk.verify_collection.verify",side_effect=during_check):
            result=self.report()
        self.assertEqual(result["collection_pipeline"],"not-run")
        self.assertEqual(result["collection_findings"][0]["code"],"collection-changed")
        self.assertEqual(result["candidates"][0]["manifest_sha256"],first)
        self.assertNotEqual(first,hashlib.sha256((source/"manifest.json").read_bytes()).hexdigest())

    def test_baseline_link_and_root_link_refused(self):
        self.candidate("alpha")
        alias=self.root/"baseline-alias"
        alias.symlink_to(self.baseline)
        result=_verify_collection(self.games,alias)
        self.assertEqual(result["collection_pipeline"],"failed")
        self.assertEqual(result["totals"]["status"]["passed"],1)
        linked=self.root/"games-alias"
        linked.symlink_to(self.games,target_is_directory=True)
        self.assertEqual(_verify_collection(linked,self.baseline)["collection_pipeline"],"not-run")

    def test_existing_collection_matches_pipeline_and_per_candidate(self):
        result=verify_collection()
        expected=inventory(ROOT/"studio/games",ROOT/"docs/catalogue-100.md")
        self.assertEqual(result["collection_pipeline"],"passed")
        self.assertEqual(result["totals"]["candidates"],expected["candidate_count"])
        self.assertEqual(result["baseline_documented"],expected["baseline_documented"])
        for row,pkg in zip(result["candidates"],expected["candidates"]):
            self.assertEqual((row["slug"],row["package_sha256"],row["bytes"]),
                             (pkg["slug"],pkg["package_sha256"],pkg["bytes"]))
        self.assertFalse(result["candidate_executed"])

    def test_cli_selected_and_invalid_path(self):
        slug=sorted(p.name for p in (ROOT/"studio/games").iterdir())[0]
        proc=subprocess.run([sys.executable,"-m","sdk.verify_collection",slug],cwd=ROOT,
                            capture_output=True,text=True,check=False)
        self.assertEqual(proc.returncode,0,proc.stderr)
        self.assertEqual(json.loads(proc.stdout)["candidates"][0]["slug"],slug)
        proc=subprocess.run([sys.executable,"-m","sdk.verify_collection","../outside"],cwd=ROOT,
                            capture_output=True,text=True,check=False)
        self.assertEqual(proc.returncode,1)
        self.assertEqual(json.loads(proc.stdout)["candidates"],[])
        proc=subprocess.run([sys.executable,"-m","sdk.verify_collection","--games","/tmp"],cwd=ROOT,
                            capture_output=True,text=True,check=False)
        self.assertEqual(proc.returncode,2)


if __name__ == "__main__":
    unittest.main()

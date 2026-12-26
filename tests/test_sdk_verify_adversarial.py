"""Adversarial author-checklist regression tests; never execute candidate code."""
import json
import os
from pathlib import Path
import stat
import tempfile
import unittest
from unittest.mock import patch

from sdk import candidate_snapshot as capture
from sdk import verify_candidate as checker
from studio.pipeline import validate_package
from studio.seal import seal

CSP="default-src 'none'; script-src 'self'; style-src 'self'; base-uri 'none'; form-action 'none'"
META='<meta http-equiv="Content-Security-Policy" content="'+CSP+'">'

class AdversarialVerifyTests(unittest.TestCase):
    def setUp(self):
        temporary=tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root=Path(temporary.name).resolve()
        self.folder=self.root/"jeu-local"
        self.folder.mkdir()
        (self.folder/"manifest.json").write_text(json.dumps({
            "schema":1,"slug":"jeu-local","title":"Jeu local","category":"logique",
            "design_id":"test-lecture-confinee","objective":"Vérifier la lecture locale.",
            "rules":["Règle locale fictive."],"controls":["Utiliser le clavier."],
            "origin":{"type":"original","author":"Auteur test","rights_note":"Création originale de test."},"files":{}
        }),encoding="utf-8")
        (self.folder/"game.js").write_text("throw Error('Never execute');",encoding="utf-8")
        self.html()
        self.secret=self.root/"hors-dossier.txt"
        self.secret.write_text("DONNEE DE TEST HORS DOSSIER",encoding="utf-8")
        self.secret_inode=self.secret.stat().st_ino

    def html(self, source=None):
        (self.folder/"index.html").write_text(source or
            '<!doctype html><html><head>'+META+'</head><body><script src="game.js"></script></body></html>',encoding="utf-8")
        seal(self.folder)

    def verify(self):
        return checker.verify(self.folder)

    def assert_rejected(self, report, code="pipeline-rejected"):
        self.assertIn(code,{f["code"] for f in report["findings"]})
        self.assertFalse(report["publication_allowed"])
        self.assertFalse(report["candidate_executed"])
        self.assertIn("failed",report["checks"].values())

    def forbid_secret_reads(self):
        original=os.read
        def guarded(fd,size):
            self.assertNotEqual(os.fstat(fd).st_ino,self.secret_inode,"outside file bytes must not be read")
            return original(fd,size)
        return patch("sdk.candidate_snapshot.os.read",side_effect=guarded)

    def test_hardlink_rejected_before_source_bytes(self):
        target=self.folder/"game.js"
        target.unlink();os.link(self.secret,target)
        with self.forbid_secret_reads():
            report=self.verify()
        self.assert_rejected(report)
        self.assertIn("Liens physiques multiples",report["findings"][0]["message"])

    def test_symlink_and_fifo_rejected_before_read(self):
        target=self.folder/"game.js"
        target.unlink();target.symlink_to(self.secret)
        with self.forbid_secret_reads():self.assert_rejected(self.verify())
        target.unlink();os.mkfifo(target)
        self.assert_rejected(self.verify())

    def test_swap_to_symlink_after_stat_does_not_read_target(self):
        target=self.folder/"game.js";inode=target.stat().st_ino
        regular=capture.regular;swapped=False
        def race(info,limit):
            nonlocal swapped
            regular(info,limit)
            if info.st_ino==inode and not swapped:
                swapped=True;target.unlink();target.symlink_to(self.secret)
        with patch("sdk.candidate_snapshot.regular",side_effect=race),self.forbid_secret_reads():
            report=self.verify()
        self.assertTrue(swapped);self.assert_rejected(report)

    def test_swap_to_hardlink_after_stat_does_not_read_target(self):
        target=self.folder/"game.js";inode=target.stat().st_ino
        regular=capture.regular;swapped=False
        def race(info,limit):
            nonlocal swapped
            regular(info,limit)
            if info.st_ino==inode and not swapped:
                swapped=True;target.unlink();os.link(self.secret,target)
        with patch("sdk.candidate_snapshot.regular",side_effect=race),self.forbid_secret_reads():
            report=self.verify()
        self.assertTrue(swapped);self.assert_rejected(report)

    def test_parent_swap_uses_only_original_descriptor_and_refuses(self):
        source=self.folder; moved=self.root/"original";outside=self.root/"other"
        outside.mkdir();(outside/"game.js").symlink_to(self.secret)
        names=capture.names_in;swapped=False
        def race(fd):
            nonlocal swapped
            result=names(fd)
            if not swapped:
                swapped=True;source.rename(moved);source.symlink_to(outside,target_is_directory=True)
            return result
        with patch("sdk.candidate_snapshot.names_in",side_effect=race),self.forbid_secret_reads():
            report=self.verify()
        self.assertTrue(swapped);self.assert_rejected(report)

    def test_file_changes_during_read_rejected(self):
        target=self.folder/"game.js";inode=target.stat().st_ino
        original=os.read;modified=False
        def race(fd,size):
            nonlocal modified
            data=original(fd,size)
            if os.fstat(fd).st_ino==inode and not modified:
                modified=True
                with target.open("ab") as stream:stream.write(b"changed")
            return data
        with patch("sdk.candidate_snapshot.os.read",side_effect=race):
            report=self.verify()
        self.assertTrue(modified);self.assert_rejected(report)

    def test_undeclared_asset_rejected_without_opening_it(self):
        target=self.folder/"undeclared.txt"
        target.write_text("undisclosed")
        inode=target.stat().st_ino;original=os.read
        def guarded(fd,size):
            self.assertNotEqual(os.fstat(fd).st_ino,inode)
            return original(fd,size)
        with patch("sdk.candidate_snapshot.os.read",side_effect=guarded):
            self.assert_rejected(self.verify())

    def test_bounded_files_and_enumeration(self):
        target=self.folder/"game.js"
        with target.open("wb") as stream:stream.truncate(2*1024*1024+1)
        self.assert_rejected(self.verify())
        target.write_text("local")
        for i in range(35):(self.folder/f"f{i}.txt").write_text("x")
        self.assert_rejected(self.verify())

    def test_total_bundle_bound_before_last_file_open(self):
        from hashlib import sha256
        manifest=json.loads((self.folder/"manifest.json").read_text())
        for i in range(5):
            path=self.folder/f"z{i}.txt"
            with path.open("wb") as stream:stream.truncate(2*1024*1024)
            manifest["files"][path.name]=sha256(path.read_bytes()).hexdigest()
        (self.folder/"manifest.json").write_text(json.dumps(manifest),encoding="utf-8")
        inode=(self.folder/"z4.txt").stat().st_ino;original=os.read
        def guarded(fd,size):
            self.assertNotEqual(os.fstat(fd).st_ino,inode)
            return original(fd,size)
        with patch("sdk.candidate_snapshot.os.read",side_effect=guarded):
            self.assert_rejected(self.verify())

    def test_snapshot_private_cleaned_and_pipeline_reads_only_snapshot(self):
        seen=[]
        def inspect(path):
            seen.append(path)
            self.assertNotEqual(path,self.folder)
            self.assertEqual(path.name,self.folder.name)
            self.assertEqual(stat.S_IMODE(path.parent.stat().st_mode),0o700)
            self.assertTrue(all(stat.S_IMODE(p.stat().st_mode)==0o600 for p in path.iterdir()))
            return validate_package(path)
        # No network or spawned code; temp file writes allowed, original immutable.
        before={p.name:(p.read_bytes(),p.stat().st_mtime_ns) for p in self.folder.iterdir()}
        with patch("sdk.verify_candidate.validate_package",side_effect=inspect),             patch("socket.socket.connect",side_effect=AssertionError("network forbidden")),             patch("subprocess.Popen",side_effect=AssertionError("execution forbidden")):
            report=self.verify()
        self.assertEqual(report["checks"]["html-profile"],"passed")
        self.assertEqual(report["source_capture"],"bounded-private-temp-copy")
        self.assertTrue(seen and all(not p.exists() and not p.parent.exists() for p in seen))
        self.assertEqual(before,{p.name:(p.read_bytes(),p.stat().st_mtime_ns) for p in self.folder.iterdir()})

    def test_snapshot_cleanup_on_pipeline_refusal(self):
        seen=[]
        def fail(path):
            seen.append(path)
            raise ValueError("bad package")
        with patch("sdk.verify_candidate.validate_package",side_effect=fail):
            self.assert_rejected(self.verify())
        self.assertTrue(seen and not seen[0].parent.exists())

    def test_csp_in_inert_or_malformed_contexts(self):
        cases=[
            ('<!doctype html><html><head><title>'+META+'</title></head><body></body></html>',("missing-csp","csp-order")),
            ('<!doctype html><html><head><template>'+META+'</template></head><body></body></html>',"csp-order"),
            ('<!doctype html><html><head></head><head>'+META+'</head><body></body></html>',"document-structure"),
            ('<!doctype html><html><head>'+META+'<body></body></html>',"document-structure"),
            ('<!doctype html><html><head>'+META+'</head><body><script src="game.js"/></body></html>',"document-structure"),
            ('<!doctype html><html><head>'+META+'</head><body><plaintext>ignored</plaintext></body></html>',"markup-outside-profile"),
            ('<!doctype html><html><head><!-- invalid -- comment -->'+META+'</head><body></body></html>',"document-structure"),
            ('<!doctype html><html><head></head><body>'+META+'</body></html>',"csp-order"),
        ]
        for source,code in cases:
            with self.subTest(code=code,source=source):
                self.html(source)
                report=self.verify()
                if isinstance(code,tuple):
                    self.assertTrue(set(code)&{f["code"] for f in report["findings"]})
                    self.assertEqual(report["checks"]["html-profile"],"failed")
                    self.assertFalse(report["publication_allowed"])
                else:self.assert_rejected(report,code)

    def test_encoding_and_csp_ascii_whitespace(self):
        for head,code in [
            ('<meta charset="windows-1252">'+META,"document-encoding"),
            ('<meta charset="utf-8"><meta charset="utf-8">'+META,"document-encoding"),
            (META.replace("script-src ","script-src\u00a0"),"csp-required"),
            (META.replace("script-src ","script-src\x00"),"document-encoding"),
            (META.replace("Content-Security-Policy","Content-Security-Policy\u00a0"),"meta-http-equiv"),
        ]:
            with self.subTest(code=code):
                self.html('<!doctype html><html><head>'+head+'</head><body></body></html>')
                self.assert_rejected(self.verify(),code)

    def test_svg_external_functional_reference_and_active_attrs(self):
        for body,code in [
            ('<svg><path fill="url(https://example.invalid/x#y)"/></svg>',"resource-path"),
            ('<svg fill="url(https://example.invalid/x#y)"></svg>',"resource-path"),
            ('<svg><animate attributeName="href" values="https://example.invalid/"></animate></svg>',"markup-outside-profile"),
            ('<a href="#help" ping="game.js">Help</a>',"active-attribute"),
            ('<script src="game.js" type="importmap"></script>',"script-type"),
            ('<form><button>Send</button></form>',"markup-outside-profile"),
        ]:
            with self.subTest(code=code):
                self.html('<!doctype html><html><head>'+META+'</head><body>'+body+'</body></html>')
                self.assert_rejected(self.verify(),code)
        self.html('<!doctype html><html><head>'+META+'</head><body><svg><path fill="url(#local)"/></svg></body></html>')
        self.assertEqual(self.verify()["checks"]["html-profile"],"warnings")

    def test_findings_and_nesting_bounded(self):
        self.html('<!doctype html><html><head>'+META+'</head><body>'+'<button onclick="x">x</button>'*400+'</body></html>')
        report=self.verify();self.assert_rejected(report,"markup-limit")
        self.assertLessEqual(len(report["findings"]),201)
        self.html('<!doctype html><html><head>'+META+'</head><body>'+'<div>'*300+'</div>'*300+'</body></html>')
        self.assert_rejected(self.verify(),"markup-limit")

if __name__=="__main__":unittest.main()

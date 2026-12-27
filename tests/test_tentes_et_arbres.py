"""Local rule oracle, DOM, package integrity and browser source contract."""
from pathlib import Path
from hashlib import sha256
import ast
import json
import subprocess
import unittest

from studio.pipeline import validate_package

ROOT=Path(__file__).resolve().parents[1]
PACKAGE=ROOT/'studio/games/tentes-et-arbres'


class TentesEtArbresTests(unittest.TestCase):
    def test_exact_package(self):
        manifest=json.loads((PACKAGE/'manifest.json').read_text())
        self.assertEqual(sha256((PACKAGE/'manifest.json').read_bytes()).hexdigest(),
                         '9aff48980b478bd67abcc227e931e75025c155b8827e69534495736bfe6cb379')
        self.assertEqual(validate_package(PACKAGE)['package_sha256'],
                         '1616586706ab0e1c6cf1f8ae42831a8c2e4af9fad844ed9ea20ef483c6baacbe')
        self.assertEqual(manifest['category'],'logique')
        self.assertEqual(set(manifest['files']),{'index.html','game.js','rules.js','style.css'})
        self.assertIn('Adaptation du casse-tête classique',manifest['origin']['rights_note'])

    def test_logic_and_dom(self):
        for name,expected in [('tentes_et_arbres.cjs','194 indices vérifiés'),('tentes_et_arbres_dom.cjs','six victoires')]:
            with self.subTest(name=name):
                result=subprocess.run(['node',str(ROOT/'tests'/name)],capture_output=True,text=True,timeout=30)
                self.assertEqual(result.returncode,0,result.stdout+result.stderr)
                self.assertIn(expected,result.stdout)

    def test_browser_contract(self):
        source=(ROOT/'tests/tentes_et_arbres_browser.py').read_text()
        ast.parse(source)
        self.assertIn('from sandboxed_chromium import launch',source)
        self.assertIn('(320, 390, 430, 1280)',source)
        self.assertIn('stable(reference, geometry(page))',source)
        self.assertIn('127.0.0.1',source)
        self.assertIn('route.abort()',source)
        self.assertNotIn('chromium.launch',source)

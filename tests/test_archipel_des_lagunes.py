from pathlib import Path
import ast
import json
import subprocess
import sys
import unittest
from studio.pipeline import validate_package

ROOT=Path(__file__).resolve().parents[1]
PACKAGE=ROOT/'studio/games/archipel-des-lagunes'


class ArchipelDesLagunesTests(unittest.TestCase):
    def test_candidate_package(self):
        info=validate_package(PACKAGE)
        self.assertEqual(info['slug'],'archipel-des-lagunes')
        self.assertEqual(info['design_id'],'nurikabe-ilots-numerotes-mer-connexe-sans-bloc')
        self.assertFalse(info['publication_allowed'])
        m=json.loads((PACKAGE/'manifest.json').read_text())
        self.assertIn('Adaptation du casse-tête classique Nurikabe',m['origin']['rights_note'])

    def test_oracles_and_dom(self):
        for command,marker in [
            ([sys.executable,'tests/archipel_des_lagunes_oracle.py'],'Six grilles uniques'),
            (['node','tests/archipel_des_lagunes.cjs'],'381 indices et corrections'),
            (['node','tests/archipel_des_lagunes_dom.cjs'],'six victoires')]:
            with self.subTest(command=command):
                result=subprocess.run(command,cwd=ROOT,capture_output=True,text=True,timeout=30)
                self.assertEqual(result.returncode,0,result.stdout+result.stderr)
                self.assertIn(marker,result.stdout)

    def test_browser_isolated(self):
        source=(ROOT/'tests/archipel_des_lagunes_browser.py').read_text()
        ast.parse(source)
        self.assertIn('from sandboxed_chromium import launch',source)
        self.assertIn('127.0.0.1',source)
        self.assertIn('(320,390,430,1280)',source)
        self.assertIn('route.abort()',source)
        self.assertNotIn('chromium.launch',source)

"""Cribbage: sealed package, independent game oracle and actual UI handlers."""
from hashlib import sha256
from pathlib import Path
from xml.etree import ElementTree as ET
import ast
import json
import subprocess
import unittest

from studio.pipeline import validate_package
from sdk.verify_candidate import verify

ROOT=Path(__file__).resolve().parents[1]
PACKAGE=ROOT/'studio/games/cribbage'


class CribbageTests(unittest.TestCase):
    def test_package(self):
        manifest=json.loads((PACKAGE/'manifest.json').read_text())
        self.assertEqual(sha256((PACKAGE/'manifest.json').read_bytes()).hexdigest(),
                         '73a6131a0d02f2a3d7f2005a86b5c112472f202121c979558dedb281e295ec67')
        self.assertEqual(validate_package(PACKAGE)['package_sha256'],
                         '825914e27862ce016ddb8ec74f5b696a64e81f655a7b5aab7343e6ba38e5f3cd')
        self.assertEqual(manifest['category'],'cartes')
        self.assertEqual(set(manifest['files']),{'index.html','game.js','rules.js','style.css'})
        self.assertIn('Adaptation du jeu classique',manifest['origin']['rights_note'])
        report=verify(PACKAGE)
        self.assertEqual(report['checks'],{'pipeline':'passed','html-profile':'passed','raster-profile':'not-applicable'})
        self.assertFalse(report['candidate_executed']);self.assertFalse(report['publication_allowed'])

    def test_rules_and_dom(self):
        for name,expected in [('cribbage_logic.cjs','40000 scores oracle, 75 parties'),('cribbage_dom.cjs','match complet, décompte et revanche')]:
            with self.subTest(name=name):
                result=subprocess.run(['node',str(ROOT/'tests'/name)],capture_output=True,text=True,timeout=60)
                self.assertEqual(result.returncode,0,result.stdout+result.stderr)
                self.assertIn(expected,result.stdout)

    def test_browser_and_cover(self):
        source=(ROOT/'tests/cribbage_browser.py').read_text()
        ast.parse(source)
        self.assertIn('from sandboxed_chromium import launch',source)
        self.assertIn('(320,390,430,1280)',source)
        self.assertIn('stable(before,geometry(page))',source)
        self.assertIn('127.0.0.1',source)
        self.assertIn('request.abort()',source)
        self.assertNotIn('chromium.launch',source)
        cover=ROOT/'docs/originals-art/cribbage.svg'
        self.assertEqual(sha256(cover.read_bytes()).hexdigest(),'d1b834a86262a146b263c106d626a7c58eb85a73a2e774b46d6bd87fd7790474')
        svg=ET.fromstring(cover.read_text())
        self.assertEqual(svg.attrib['viewBox'],'0 0 320 180')
        for node in svg.iter():
            self.assertIn(node.tag.split('}')[-1],{'svg','defs','linearGradient','stop','rect','g','path','circle','text'})
            self.assertFalse(any('href' in key or key.startswith('on') for key in node.attrib))

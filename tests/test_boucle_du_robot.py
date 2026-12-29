import hashlib,json,subprocess,unittest
from pathlib import Path
from xml.etree import ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]
GAME=ROOT/'studio/games/boucle-du-robot'
class SourceTests(unittest.TestCase):
    def run_node(self,name):
        r=subprocess.run(['node',str(ROOT/'tests'/name)],capture_output=True,text=True,timeout=60);self.assertEqual(r.returncode,0,r.stdout+r.stderr);return r.stdout
    def test_logic(self):self.assertIn('6 ',self.run_node('boucle_du_robot_logic.cjs'))
    def test_dom_focus(self):self.assertIn('six victoires',self.run_node('boucle_du_robot_dom.cjs'))
    def test_seal(self):
        m=json.loads((GAME/'manifest.json').read_text());self.assertEqual(set(m['files']),{'index.html','game.js','style.css','rules.js'})
        for name,h in m['files'].items():self.assertEqual(hashlib.sha256((GAME/name).read_bytes()).hexdigest(),h)
    def test_contract(self):
        html=(GAME/'index.html').read_text();css=(GAME/'style.css').read_text();script=(GAME/'game.js').read_text()
        for token in ['role="status"','aria-live="polite"','<details>','id="reset"','type="button"','Content-Security-Policy']:self.assertIn(token,html)
        for token in ['#f4f4f1','#151619','#ffcf39','min-height:44px',':focus-visible','[data-theme=light]','[data-theme=dark]']:self.assertIn(token,css)
        for token in ['fetch(','localStorage','innerHTML']:self.assertNotIn(token,script)
        svg=ET.parse(ROOT/'docs/boucle-du-robot-couverture.svg').getroot();self.assertIn('sans parcours ni solution',svg.attrib['aria-label'])
        for node in svg.iter():self.assertFalse(node.tag.endswith('script'));self.assertFalse(any(c.isdigit() for c in node.text or ''))

class AccessibilityTextTests(unittest.TestCase):
    def test_text_alternatives_and_semantics(self):
        html=(GAME/'index.html').read_text()
        self.assertIn('id="board" class="gridboard" aria-hidden="true"',html)
        self.assertIn('id="program" class="program" aria-hidden="true"',html)
        for id in ('position-text','map-text','result-text'):
            self.assertIn('<p id="'+id+'"',html)
        for id in ('program-text','path-text'):
            self.assertIn('<ol id="'+id+'"',html)
        for label in ('Repères du terrain','Programme détaillé','Dernier parcours exécuté'):
            self.assertIn('<summary>'+label+'</summary>',html)
        self.assertIn('role="status" aria-live="polite"',html)

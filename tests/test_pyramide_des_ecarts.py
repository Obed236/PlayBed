import hashlib,json,subprocess,unittest
from pathlib import Path
from xml.etree import ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]
GAME=ROOT/'studio/games/pyramide-des-ecarts'
class SourceTests(unittest.TestCase):
    def test_logic(self):
        r=subprocess.run(['node',str(ROOT/'tests/pyramide_des_ecarts_logic.cjs')],capture_output=True,text=True,timeout=60)
        self.assertEqual(r.returncode,0,r.stdout+r.stderr);self.assertIn('6 niveaux uniques',r.stdout)
    def test_dom_focus(self):
        r=subprocess.run(['node',str(ROOT/'tests/pyramide_des_ecarts_dom.cjs')],capture_output=True,text=True,timeout=60)
        self.assertEqual(r.returncode,0,r.stdout+r.stderr);self.assertIn('six victoires et annulations avec focus',r.stdout)
    def test_seal(self):
        m=json.loads((GAME/'manifest.json').read_text());self.assertEqual(set(m['files']),{'index.html','game.js','style.css','rules.js'})
        for name,h in m['files'].items():self.assertEqual(hashlib.sha256((GAME/name).read_bytes()).hexdigest(),h)
    def test_contract(self):
        html=(GAME/'index.html').read_text();css=(GAME/'style.css').read_text();script=(GAME/'game.js').read_text()
        for token in ['role="status"','aria-live="polite"','<details>','id="check"','id="reset"','type="button"','Content-Security-Policy']:self.assertIn(token,html)
        for token in ['#f4f4f1','#151619','#ffcf39','min-height:44px',':focus-visible','[data-theme=light]','[data-theme=dark]']:self.assertIn(token,css)
        for token in ['fetch(','localStorage','innerHTML']:self.assertNotIn(token,script)
        svg=ET.parse(ROOT/'docs/pyramide-des-ecarts-couverture.svg').getroot()
        self.assertIn('sans valeur ni solution',svg.attrib['aria-label'])
        for node in svg.iter():
            self.assertFalse(node.tag.endswith('script'));self.assertFalse(any(c.isdigit() for c in node.text or ''))

    def test_action_columns_responsive(self):
        css=(GAME/'style.css').read_text()
        self.assertIn("repeat(auto-fit,minmax(135px,1fr))",css)
        self.assertIn("@media(max-width:600px){.actions{grid-template-columns:repeat(2,minmax(0,1fr))}}",css)
        self.assertIn(".actions button{width:100%;min-height:44px;min-width:0;white-space:normal;overflow-wrap:anywhere}",css)
        self.assertIn(".primary-slot{display:grid;grid-template-columns:minmax(0,1fr);min-width:0}",css)
        self.assertNotIn("repeat(auto-fit,minmax(90px,1fr))",css)
        for width in (320,390,430,568,667,844,932):
            pad=max(10,min(width*.03,24))
            content=min(width,760)-2*pad
            if width<=600:
                self.assertGreaterEqual((content-7)/2,135)
            else:
                self.assertGreaterEqual(content,135)

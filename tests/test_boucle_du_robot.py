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


class ResponsiveActionTests(unittest.TestCase):
    def test_action_track_minima_and_wrap(self):
        import math,re
        css=(GAME/'style.css').read_text()
        self.assertIn('main{width:min(100%,760px);margin:auto;padding:clamp(10px,3vw,24px)}',css)
        selectors=[('.actions', '.actions button', 44)]
        for grid,button,minheight in selectors:
            grid_rule=re.search(re.escape(grid)+r'\{([^}]*)\}',css).group(1)
            btn_rule=re.search(re.escape(button)+r'\{([^}]*)\}',css).group(1)
            self.assertIn('repeat(auto-fit,minmax(min(100%,135px),1fr))',grid_rule)
            self.assertIn('gap:7px',grid_rule)
            for decl in ('width:100%','min-width:44px','min-height:'+str(minheight)+'px','white-space:normal','overflow-wrap:anywhere'):
                self.assertIn(decl,btn_rule)
            # Analytical CSS grid bounds (not a browser layout test).
            for w,h in ((320,568),(390,844),(430,932),(568,320),(844,390),(932,430)):
                with self.subTest(grid=grid,width=w,height=h):
                    available=min(w,760)-2*max(10,min(24,w*.03))
                    tracks=math.floor((available+7)/(135+7))
                    self.assertGreaterEqual(tracks,2)
                    if w<=430:self.assertEqual(tracks,2)
                    width=(available-(tracks-1)*7)/tracks
                    self.assertGreaterEqual(width,135)
                    self.assertLessEqual(tracks*width+(tracks-1)*7,available+1e-8)

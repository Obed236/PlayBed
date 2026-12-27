"""Ludo touch policy, actual guest local room and unchanged move semantics."""
import json
from pathlib import Path
import re
import unittest
import test_playbed
from guest_discovery_fixture import enter_chosen_guest

app = test_playbed.app.app


class LudoTouchZoomTests(unittest.TestCase):
    def test_scoped_manipulation_and_accessible_viewport(self):
        c=app.test_client();c.environ_base['REMOTE_ADDR']='192.0.2.247'
        self.assertEqual(enter_chosen_guest(self,c,'/ludo','ludotouchqa').status_code,200)
        with c.session_transaction() as state:token=state['ludo_token']
        room=c.post('/ludo/create',data={'mode':'local','capacity':2,'token':token}).location
        page=c.get(room);self.assertEqual(page.status_code,200)
        viewport=re.search(r'<meta name="viewport" content="([^"]+)"',page.text).group(1)
        self.assertEqual(viewport,'width=device-width, initial-scale=1.0')
        self.assertNotRegex(viewport,r'user-scalable|maximum-scale|minimum-scale')
        self.assertIn('id="ludo-board"',page.text)
        self.assertIn('id="ludo-roll"',page.text)
        self.assertIn('id="ludo-fullscreen"',page.text)
        self.assertNotIn('class="pb-mobile-nav"',page.text)
        root=Path(__file__).resolve().parents[1]
        css=re.sub(r'/\*.*?\*/','',(root/'static/css/ludo.css').read_text(),flags=re.S);rule=re.search(r'([^{}]+)\{\s*touch-action\s*:\s*manipulation\s*;?\s*\}',css)
        self.assertIsNotNone(rule)
        # Every selector belongs to the Ludo table, so no page-level zoom lock.
        selectors=[part.strip() for part in rule.group(1).split(',')]
        self.assertEqual(selectors,['.ludo-table .ludo-playfield','.ludo-table .ludo-board',
                                    '.ludo-table .ludo-board .ludo-piece','.ludo-table #ludo-controls button'])
        self.assertNotRegex(css,r'touch-action\s*:\s*none')
        # Local fabricated game with one legal pawn. No changes to the engine.
        code=room.rsplit('/',1)[1]
        with test_playbed.db_connection() as conn:
            row=conn.execute('SELECT state FROM ludo_rooms WHERE code=?',(code,)).fetchone()
            data=json.loads(row['state']);data['game'].update(pieces=[[3,-1,-1,-1],[-1,-1,-1,-1]],turn=0,die=4,winner=None)
            conn.execute('UPDATE ludo_rooms SET state=? WHERE code=?',(json.dumps(data),code))
        before=c.get(room+'/state').json;self.assertEqual(before['legal'],[0])
        response=c.post(room+'/state',json={'action':'move','piece':0,'revision':before['revision']},headers={'X-Ludo-Token':token})
        self.assertEqual(response.status_code,200);after=response.json
        self.assertEqual(after['pieces'][0][0],7);self.assertEqual(after['revision'],before['revision']+1)
        self.assertEqual(after['pieces'][1],before['pieces'][1]);self.assertEqual(after['slots'],before['slots']);self.assertEqual(after['palette'],before['palette'])
        duplicate=c.post(room+'/state',json={'action':'move','piece':0,'revision':before['revision']},headers={'X-Ludo-Token':token})
        self.assertEqual(duplicate.status_code,409);self.assertEqual(c.get(room+'/state').json['pieces'],after['pieces'])

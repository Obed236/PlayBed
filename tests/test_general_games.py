import shutil, subprocess, unittest
from pathlib import Path
from flask import Flask, url_for
from general_games import GENERAL_GAMES, GENERAL_CONTENT, register_general_games
class GeneralGameRules(unittest.TestCase):
    def test_metadata_routes(self):
        app=Flask(__name__);register_general_games(app)
        self.assertEqual(len(GENERAL_GAMES),6);self.assertEqual(set(GENERAL_GAMES),set(GENERAL_CONTENT))
        with app.test_request_context():
            for slug in GENERAL_GAMES:self.assertEqual(url_for('general_game',game=slug),'/arcade/general/'+slug)
    @unittest.skipUnless(shutil.which('node'),'Node needed for rules tests')
    def test_rules(self):subprocess.run(['node',str(Path(__file__).with_name('general_games.cjs'))],check=True)

    @unittest.skipUnless(shutil.which('node'),'Node needed for DOM tests')
    def test_memory_sequence_dom(self):subprocess.run(['node',str(Path(__file__).with_name('memory_sequence_dom.cjs'))],check=True,timeout=15)

    def test_memory_sequence_authenticated_template(self):
        import test_playbed
        from guest_discovery_fixture import enter_chosen_guest
        client=test_playbed.app.app.test_client()
        client.environ_base['REMOTE_ADDR']='192.0.2.232'
        path='/arcade/general/memoire-sequentielle'
        guest=enter_chosen_guest(self, client, path, "sequenceguestqa")
        self.assertEqual(guest.status_code,200)
        self.assertIn('no-store',guest.headers['Cache-Control'])
        self.assertIn('strict-dynamic',guest.headers['Content-Security-Policy'])
        for marker in ('id="gg-presentation"','Numéros annoncés','sans record','id="gg-sequence-step" class="gg-sequence-step" role="status" aria-live="polite" aria-atomic="true"','aria-label="1, vert, haut gauche"'):
            self.assertIn(marker,guest.text)
        with client.session_transaction() as state:
            self.assertIn('guest_token',state);self.assertNotIn('handle',state)
        self.assertEqual(client.get('/compte').status_code,200)
        with client.session_transaction() as state: token=state['social_token']
        self.assertEqual(client.post('/compte/acces',data=dict(token=token,mode='register',handle='memorya11yqa',password='Local-fictitious-memory-only')).status_code,200)
        response=client.get(path)
        self.assertEqual(response.status_code,200)
        self.assertIn('strict-dynamic',response.headers['Content-Security-Policy'])
        for marker in ('id="gg-presentation"','Numéros annoncés','sans record','id="gg-sequence-step" class="gg-sequence-step" role="status" aria-live="polite" aria-atomic="true"','aria-label="1, vert, haut gauche"'):
            self.assertIn(marker,response.text)
        for game in set(GENERAL_GAMES)-{'memoire-sequentielle'}:
            other=client.get('/arcade/general/'+game)
            self.assertEqual(other.status_code,200)
            self.assertNotIn('id="gg-presentation"',other.text)

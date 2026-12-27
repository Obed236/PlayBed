"""Recent entries are enabled only by successful guest or authenticated game views."""
from pathlib import Path
import re
import subprocess
import unittest
from urllib.parse import parse_qs, urlsplit

import test_playbed
from guest_discovery_fixture import enter_chosen_guest, guest_prompt

app = test_playbed.app.app
games = test_playbed.app.GAMES


class RecentGamesTests(unittest.TestCase):
    def auth(self, client, name, next_path=None):
        page=client.get('/compte',query_string={'next':next_path} if next_path else {})
        self.assertEqual(page.status_code,200)
        self.assertNotIn('recent-games.js',page.text)
        with client.session_transaction() as state:token=state['social_token']
        data=dict(token=token,mode='register',handle=name,password='Local-fictitious-recent-only')
        if next_path:data['next']=next_path
        response=client.post('/compte/acces',data=data)
        self.assertEqual(response.status_code,200)
        self.assertNotIn('recent-games.js',response.text)
        if next_path:self.assertIn(f'href="{next_path}"',response.text)

    def test_dom_contract(self):
        subprocess.run(['node',str(Path(__file__).with_name('recent_games_dom.cjs'))],check=True,timeout=15)

    def test_abandoned_login_and_successful_game_views(self):
        client=app.test_client();client.environ_base['REMOTE_ADDR']='192.0.2.234'
        for path in ('/','/jeux','/jeux/duel-des-passages'):
            response=client.get(path);self.assertEqual(response.status_code,200);self.assertNotIn('recent-games.js',response.text)
        # Abandon a real account-only online game invitation: no guest
        # identity or recent marker may be fabricated by that failed entry.
        blocked='/start/imposteur'
        response=client.get(blocked);self.assertEqual(response.status_code,302)
        self.assertEqual(parse_qs(urlsplit(response.location).query)['next'],[blocked])
        self.assertNotIn('recent-games.js',client.get(response.location).text)
        self.assertNotIn('recent-games.js',client.get('/').text)
        with client.session_transaction() as state:self.assertNotIn('guest_token',state)
        target='/start/duel-des-passages'
        # Abandon the explicit nickname choice too: still no recent game or proof.
        choice=guest_prompt(self,client,target)
        self.assertNotIn('recent-games.js',choice.text)
        self.assertNotIn('recent-games.js',client.get('/').text)
        with client.session_transaction() as state:self.assertNotIn('guest_token',state)
        response=enter_chosen_guest(self,client,target,'recentguestplay')
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.request.path,'/arcade/originals/duel-des-passages/')
        self.assertIn('data-recent-game="duel-des-passages"',response.text)
        self.assertIn('strict-dynamic',response.headers['Content-Security-Policy'])
        with client.session_transaction() as state:
            self.assertIn('guest_token',state);self.assertNotIn('handle',state)
        self.assertNotIn('recent-games.js',client.get('/').text)
        self.auth(client,'recententryqa',target)
        response=client.get(target,follow_redirects=True)
        self.assertEqual(response.request.path,'/arcade/originals/duel-des-passages/')
        self.assertIn('data-recent-game="duel-des-passages"',response.text)
        self.assertIn('strict-dynamic',response.headers['Content-Security-Policy'])
        # All actual standalone game pages use the same validated slug;
        # room selection and invitation pages are checked separately below.
        for slug in set(games)-{'ludo','imposteur','action-verite'}:
            with self.subTest(slug=slug):
                response=client.get('/start/'+slug,follow_redirects=True)
                self.assertEqual(response.status_code,200)
                self.assertIn(f'data-recent-game="{slug}"',response.text)
                nonce=re.search(r"'nonce-([^']+)'",response.headers['Content-Security-Policy']).group(1)
                marker=rf'<script nonce="{re.escape(nonce)}" defer src="/static/js/recent-games\.js(?:\?v=[0-9a-f]+)?" data-recent-game="{re.escape(slug)}"'
                self.assertTrue(re.search(marker,response.text),slug)
                self.assertIn('no-store',response.headers['Cache-Control'])
        for path in ('/','/jeux','/jeux/sudoku','/salles?jeu=party&party_game=bingo','/ludo','/imposteur','/action-verite'):
            response=client.get(path);self.assertEqual(response.status_code,200);self.assertNotIn('recent-games.js',response.text)
        self.assertIn('<h2>Récents</h2>',client.get('/').text)
        with client.get('/static/js/recent-games.js') as asset:self.assertEqual(asset.status_code,200)

    def test_invitation_return_and_successful_membership(self):
        host,guest=app.test_client(),app.test_client()
        host.environ_base['REMOTE_ADDR']='192.0.2.235';guest.environ_base['REMOTE_ADDR']='192.0.2.236'
        self.auth(host,'recenthostqa');host.get('/ludo')
        with host.session_transaction() as state:token=state['ludo_token']
        created=host.post('/ludo/create',data=dict(token=token,mode='online',capacity=2,name='fake'))
        room=created.location;self.assertEqual(created.status_code,302)
        self.assertIn('data-recent-game="ludo"',host.get(room).text)
        response=guest.get(room);self.assertEqual(response.status_code,302)
        self.assertEqual(parse_qs(urlsplit(response.location).query)['next'],[room])
        self.auth(guest,'recentguestqa',room)
        invitation=guest.get(room);self.assertEqual(invitation.status_code,200);self.assertNotIn('recent-games.js',invitation.text)
        with guest.session_transaction() as state:token=state['ludo_token']
        joined=guest.post('/ludo/join',data=dict(token=token,code=room.rsplit('/',1)[1],name='fake'))
        self.assertEqual(joined.status_code,302);self.assertEqual(joined.location,room)
        self.assertIn('data-recent-game="ludo"',guest.get(room).text)

    def test_party_class_only_after_successful_authenticated_state(self):
        host,guest=app.test_client(),app.test_client()
        host.environ_base['REMOTE_ADDR']='192.0.2.237';guest.environ_base['REMOTE_ADDR']='192.0.2.238'
        self.auth(host,'recentpartyhostqa');self.auth(guest,'recentpartyguestqa')
        created=host.post('/action-verite/classe/creer',data={'age':18})
        self.assertEqual(created.status_code,302);room=created.location;code=room.rsplit('/',1)[1]
        self.assertEqual(guest.post('/action-verite/classe/rejoindre',data={'age':18,'code':code}).location,room)
        for client in (host,guest):
            waiting=client.get(room)
            self.assertEqual(waiting.status_code,200)
            self.assertNotIn('recent-games.js',waiting.text)  # a generic class is not Action/Vérité yet
        self.assertEqual(host.post(room+'/demarrer',data={'game':'bingo'}).status_code,302)
        for client in (host,guest):
            page=client.get(room).text
            self.assertIn('recent-games.js',page)
            self.assertNotIn('data-recent-game=',page) # no premature lobby write
            public_games=re.search(r'data-recent-party="([^"]+)"',page).group(1).split()
            self.assertIn('bingo',public_games)
            self.assertNotIn('mot',public_games)  # legacy-only ID, never evict a valid recent
        state='/party/C'+code+'/state'
        view=host.get(state).json;self.assertEqual(view['phase'],'lobby')
        started=host.post(state,json=dict(action='next',turn=0,match=view['match']))
        self.assertEqual(started.status_code,200)
        self.assertEqual(started.json['phase'],'vote')
        self.assertEqual(guest.get(state).json['game'],'bingo')
        self.assertEqual(host.post(room+'/retour').status_code,302)
        for client in (host,guest):self.assertNotIn('recent-games.js',client.get(room).text)
        self.assertEqual(host.post(room+'/demarrer',data={'game':'av'}).status_code,302)
        for client in (host,guest):
            page=client.get(room)
            self.assertEqual(page.status_code,200)
            self.assertIn('data-recent-game="action-verite"',page.text)
            self.assertNotIn('data-recent-party=',page.text)

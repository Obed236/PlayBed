"""Production guest-game policy; no historical guest-engine fixture is enabled."""
import json
import re
import secrets
import unittest
from urllib.parse import parse_qs, urlsplit

import test_playbed
from app import app, GAMES
from catalog_routes import ARCHIVED_DRILLS, party_library
from database import db_connection
from studio.originals import APPROVED


class GuestGameGates(unittest.TestCase):
    serial = 0

    def client(self):
        c = app.test_client()
        type(self).serial += 1
        c.environ_base['REMOTE_ADDR'] = f'198.51.100.{70 + type(self).serial}'
        return c

    def enter(self, client, path='/start/pom'):
        with client.session_transaction() as state:
            initial = 'guest_token' not in state
        if initial:
            first = client.get(path)
            self.assertEqual(first.status_code,302)
            self.assertEqual(urlsplit(first.location).path,'/compte/invite')
            self.assertEqual(parse_qs(urlsplit(first.location).query).get('next'),[path])
            form=client.get(first.location)
            self.assertEqual(form.status_code,200);self.assertIn('name="pseudo"',form.text)
            with client.session_transaction() as state:
                self.assertNotIn('guest_token',state); token=state['social_token']
            selected=client.post('/compte/invite',data={'token':token,'pseudo':'guest'+secrets.token_hex(4),'next':path})
            self.assertEqual(selected.status_code,302);self.assertEqual(selected.location,path)
        with client:
            r = client.get(path, follow_redirects=True)
            self.assertEqual(r.status_code, 200, path)
            self.assertFalse(r.request.path.startswith('/compte'), path)
            from guest_identity import current_guest
            guest = current_guest()
            self.assertIsNotNone(guest)
            self.assertNotIn(guest['id'], r.text)
            return guest['pseudo']

    def token(self, client, key):
        with client.session_transaction() as state:
            return state[key]

    def assert_login(self, response, path=None):
        self.assertIn(response.status_code, (302, 303, 401))
        url = response.json['login_url'] if response.status_code == 401 else response.location
        self.assertEqual(urlsplit(url).path, '/compte')
        self.assertFalse(urlsplit(url).netloc)
        if path is not None:
            self.assertEqual(parse_qs(urlsplit(url).query).get('next'), [path])

    def test_discovery_assets_and_mutations_never_bootstrap(self):
        c = self.client()
        for path in ('/', '/jeux', '/jeux/memory', '/compte', '/classement', '/manifest.webmanifest'):
            self.assertEqual(c.get(path).status_code, 200, path)
        self.assert_login(c.get('/arcade/originals/courrier-des-iles/game.js'))
        self.assert_login(c.get('/arcade/originals/not-an-approved-game/'))
        self.assert_login(c.get('/arcade/originals/not-an-approved-game/game.js'))
        self.assert_login(c.post('/api/strategy/puissance4', json={'action':'create','mode':'solo'}))
        self.assert_login(c.post('/play/pom', data={'guess':0}))
        for path in ('/ludo/12345','/salles?jeu=party&party_game=bingo','/start/imposteur'):
            first=c.get(path);self.assertEqual(first.status_code,302)
            self.assertEqual(urlsplit(first.location).path,'/compte/invite')
            self.assertEqual(parse_qs(urlsplit(first.location).query).get('next'),[path])
        self.assert_login(c.get('/profil'), '/profil')
        with c.session_transaction() as state:
            self.assertNotIn('guest_token', state)
            self.assertNotIn('handle', state)
        # A stale/invalid proof does not silently regenerate a new identity.
        with c.session_transaction() as state:
            state['guest_token'] = 'invalid-fixture-proof'
            state['pseudo'] = '@fake'
        self.assert_login(c.get('/start/pom'), '/start/pom')
        self.assert_login(c.get('/profil'), '/profil')
        with c.session_transaction() as state:
            self.assertEqual(state.get('guest_token'), 'invalid-fixture-proof')
            self.assertNotIn('handle', state)

    def test_all_safe_catalogue_titles_and_pinned_assets(self):
        c = self.client()
        pseudo = self.enter(c, '/start/pom')
        proof = self.token(c, 'guest_token')
        with app.test_request_context('/'):
            public = {**{s:m for s,m in GAMES.items() if s not in ARCHIVED_DRILLS}, **party_library()}
            eligible = {s for s,m in public.items() if set(m['modes']) & {'solo','local'}}
            online_only = set(public)-eligible
        self.assertEqual(len(eligible), len(GAMES)-len(ARCHIVED_DRILLS)-1)
        self.assertEqual(online_only, {'imposteur'} | {slug for slug in public if slug.startswith('party-')})
        for slug in sorted(eligible|set(ARCHIVED_DRILLS)):
            with self.subTest(slug=slug):
                self.assertEqual(self.enter(c, '/start/'+slug), pseudo)
        self.assertEqual(self.token(c, 'guest_token'), proof)
        for slug in APPROVED:
            self.assertEqual(c.get('/arcade/originals/'+slug+'/').status_code, 200)
            for name in ('game.js','style.css'):
                self.assertEqual(c.get('/arcade/originals/'+slug+'/'+name).status_code, 200)
            for name in ('manifest.json','index.html','unknown.js'):
                self.assertEqual(c.get('/arcade/originals/'+slug+'/'+name).status_code, 404)
        self.assert_login(c.get('/arcade/originals/not-an-approved-game/'))
        for path in ('/start/imposteur','/party','/salles','/imposteur'):
            self.assertEqual(c.get(path,follow_redirects=True).status_code,200,path)
        for slug in online_only-{'imposteur'}:
            self.assertEqual(c.get('/salles?jeu=party&party_game='+slug.removeprefix('party-')).status_code,200)
        # A verified guest has a private profile, not an authenticated account.
        self.assertEqual(c.get('/profil').status_code, 200)
        for path in ('/affronter','/defi/creer/pom','/defi-du-jour'):
            self.assert_login(c.get(path))
        for path in ('/compte/avatar','/compte/amis','/compte/nouveau-code','/affronter'):
            self.assert_login(c.post(path, json={}))
        for path in ('/party/create','/imposteur/rejoindre','/action-verite/classe/rejoindre'):
            self.assertEqual(c.post(path,json={}).status_code,403,path)
        self.assertEqual(c.get('/admin/jeux').status_code, 302)
        self.assertTrue(c.get('/admin/jeux').location.startswith('/admin/login'))
        with c.session_transaction() as state:
            self.assertNotIn('handle', state)
            self.assertNotIn('versus_player_token', state)
        self.assertEqual(c.get('/start/pom',follow_redirects=True).status_code,200)
        with c.session_transaction() as state:secret=state['current_game']['secret']
        self.assertEqual(c.post('/play/pom',data={'guess':secret}).status_code,200)
        with db_connection() as conn:
            self.assertEqual(conn.execute('SELECT COUNT(*) AS n FROM scores WHERE pseudo IN (?,?)',(pseudo,'@'+pseudo)).fetchone()['n'],0)
            self.assertEqual(conn.execute('SELECT COUNT(*) AS n FROM versus_wallets WHERE pseudo IN (?,?)',(pseudo,'@'+pseudo)).fetchone()['n'],0)
        with c.session_transaction() as state:
            self.assertNotIn('versus_player_token',state)

    def test_hybrid_apis_allow_native_online_and_keep_other_modes(self):
        guest, outsider, partner = self.client(), self.client(), self.client()
        pseudo=self.enter(guest, '/arcade/strategy/puissance4')
        other_pseudo=self.enter(partner, '/arcade/strategy/puissance4')
        self.enter(outsider, '/arcade/strategy/puissance4')
        families=(('strategy','puissance4','strategy_token','X-Strategy-Token','solo','strategy_rooms','strategy_identity'),
                  ('strategy','reversi','strategy_token','X-Strategy-Token','local','strategy_rooms','strategy_identity'),
                  ('classics','echecs','classics_token','X-Classics-Token','solo','classics_rooms','classics_identity'),
                  ('classics','dames','classics_token','X-Classics-Token','local','classics_rooms','classics_identity'),
                  ('naval-cards','bataille-navale','naval_token','X-Naval-Token','solo','strategy_rooms','strategy_identity'),
                  ('naval-cards','huit-americain','naval_token','X-Naval-Token','local','strategy_rooms','strategy_identity'),
                  ('board-plus','awale','board_plus_token','X-Board-Plus-Token','local',None,None),
                  ('abstract','hex','abstract_token','X-Abstract-Token','local',None,None))
        for family,slug,key,header,mode,table,id_key in families:
            with self.subTest(slug=slug):
                page=f'/arcade/{family}/{slug}';path=f'/api/{family}/{slug}'
                for client in (guest,partner,outsider):
                    self.assertEqual(client.get(page).status_code,200)
                headers={header:self.token(guest,key)}
                partner_headers={header:self.token(partner,key)}
                outsider_headers={header:self.token(outsider,key)}
                created=guest.post(path,json={'action':'create','mode':mode,'name':'FauxPseudo'},headers=headers)
                self.assertEqual(created.status_code,200,created.text[:200]);code=created.json['code']
                self.assertRegex(code,r'^[0-9a-f]{32}$')
                if 'players' in created.json:self.assertEqual(created.json['players'][0],pseudo+' (invité)')
                self.assertEqual(guest.get(path,query_string={'code':code}).status_code,200)
                self.assertEqual(outsider.get(path,query_string={'code':code}).status_code,404)
                self.assertEqual(guest.post(path,json={'action':'move','code':code}).status_code,403)
                online=guest.post(path,json={'action':'create','mode':'online','capacity':2,'name':'FauxPseudo'},headers=headers)
                if not table:
                    self.assertEqual(online.status_code,400)
                    self.assertEqual(guest.post(path,json={'action':'join','code':'12345'},headers=headers).status_code,400)
                    continue
                self.assertEqual(online.status_code,200,online.text[:200]);room=online.json['code']
                self.assertRegex(room,r'^\d{5}$')
                self.assertEqual(online.json['players'][0],pseudo+' (invité)')
                self.assertEqual(outsider.get(path,query_string={'code':room}).status_code,404)
                self.assertEqual(partner.post(path,json={'action':'join','code':room},headers=partner_headers).status_code,200)
                self.assertEqual(partner.get(path,query_string={'code':room}).json['players'],[pseudo+' (invité)',other_pseudo+' (invité)'])
                self.assertEqual(partner.post(path,json={'action':'join','code':room},headers=partner_headers).status_code,200)
                if slug=='huit-americain':
                    host_state=guest.get(path,query_string={'code':room}).json
                    self.assertNotEqual(partner.post(path,json={'action':'start','code':room,'revision':host_state['revision']},headers=partner_headers).status_code,200)
                    self.assertEqual(guest.post(path,json={'action':'start','code':room,'revision':host_state['revision']},headers=headers).status_code,200)
                self.assertEqual(outsider.post(path,json={'action':'join','code':room},headers=outsider_headers).status_code,404)
                self.assertEqual(outsider.post(path,json={'action':'move','code':room,'revision':1},headers=outsider_headers).status_code,404)
                partner_visible=partner.get(path,query_string={'code':room}).text
                with db_connection() as conn:
                    data=json.loads(conn.execute(f'SELECT state FROM {table} WHERE code=?',(room,)).fetchone()['state'])
                    self.assertEqual(len(data['players']),2)
                    for player in data['players']:
                        self.assertTrue(player['id'].startswith('guest-proof:'))
                        self.assertNotIn(player['id'],partner_visible)
                    self.assertEqual(data['players'][0]['name'],pseudo)
                    legacy=secrets.token_hex(16); legacy_id=secrets.token_urlsafe(24)
                    local_row=conn.execute(f'SELECT state,expires_at FROM {table} WHERE code=?',(code,)).fetchone()
                    local=json.loads(local_row['state']);local['players'][0]['id']='guest:'+legacy_id
                    conn.execute(f'UPDATE {table} SET state=? WHERE code=?',(json.dumps(local),code))
                    local['mode']='online'
                    conn.execute(f'INSERT INTO {table}(code,state,expires_at) VALUES (?,?,?)',(legacy,json.dumps(local),local_row['expires_at']))
                with guest.session_transaction() as state:state[id_key]=legacy_id
                self.assertEqual(guest.get(path,query_string={'code':code}).status_code,200)
                self.assertEqual(guest.get(path,query_string={'code':legacy}).status_code,404)
                self.assertEqual(guest.post(path,json={'action':'move','code':legacy,'revision':local['revision']},headers=headers).status_code,404)

    def test_local_and_online_ludo_uses_canonical_guest_membership(self):
        c,other,outsider=self.client(),self.client(),self.client()
        pseudo=self.enter(c,'/ludo');other_pseudo=self.enter(other,'/ludo');self.enter(outsider,'/ludo')
        token=self.token(c,'ludo_token');other_token=self.token(other,'ludo_token')
        for mode in ('solo','local'):
            made=c.post('/ludo/create',data={'mode':mode,'capacity':2,'name':'FauxPseudo','token':token})
            self.assertEqual(made.status_code,302);room=made.location;self.assertRegex(room,r'^/ludo/[A-Z2-9]{8}$')
            self.assertEqual(c.get(room).status_code,200)
            state=c.get(room+'/state').json;self.assertEqual(state['players'][0]['name'],pseudo+' (invité)');self.assertEqual(state['mode'],mode)
            self.assertEqual(other.get(room+'/state').status_code,403)
            action={'action':'roll','revision':state['revision']}
            self.assertEqual(c.post(room+'/state',json=action,headers={'X-Ludo-Token':'wrong'}).status_code,403)
            self.assertEqual(c.post(room+'/state',json=action,headers={'X-Ludo-Token':token}).status_code,200)
        made=c.post('/ludo/create',data={'mode':'online','capacity':2,'name':'FauxPseudo','token':token})
        self.assertEqual(made.status_code,302);room=made.location;self.assertRegex(room,r'^/ludo/\d{5}$')
        self.assertEqual(other.get(room).status_code,200)
        self.assertEqual(other.get(room+'/state').status_code,403)
        self.assertEqual(other.post('/ludo/join',data={'code':room.rsplit('/',1)[1],'token':other_token}).status_code,302)
        state=other.get(room+'/state').json
        self.assertEqual([p['name'] for p in state['players']],[pseudo+' (invité)',other_pseudo+' (invité)'])
        self.assertEqual(other.post(room+'/state',json={'action':'start','revision':state['revision']},headers={'X-Ludo-Token':other_token}).status_code,403)
        self.assertEqual(c.post(room+'/state',json={'action':'start','revision':state['revision']},headers={'X-Ludo-Token':token}).status_code,200)
        self.assertEqual(outsider.get(room+'/state').status_code,403)
        self.assertEqual(outsider.get(room+'/chat').status_code,403)
        self.assertEqual(outsider.post('/ludo/join',data={'code':room.rsplit('/',1)[1],'token':self.token(outsider,'ludo_token')}).status_code,409)
        self.assertEqual(other.post('/ludo/join',data={'code':room.rsplit('/',1)[1],'token':other_token}).status_code,302)
        self.assertEqual(other.get('/ludo/reprendre').location,room)
        text=other.post(room+'/chat',json={'action':'message','text':'Bonjour QA'},headers={'X-Ludo-Token':other_token})
        self.assertEqual(text.status_code,200)
        self.assertEqual(c.get(room+'/chat').json['messages'][-1]['name'],other_pseudo+' (invité)')
        self.assertEqual(outsider.post(room+'/chat',json={'action':'message','text':'Non membre'},headers={'X-Ludo-Token':self.token(outsider,'ludo_token')}).status_code,403)
        with db_connection() as conn:
            data=json.loads(conn.execute('SELECT state FROM ludo_rooms WHERE code=?',(room.rsplit('/',1)[1],)).fetchone()['state'])
        for player in data['players']:
            self.assertTrue(player['id'].startswith('guest-proof:'))
            self.assertNotIn(player['id'],c.get(room+'/state').text)
        # Replacing the proof with a stale token cannot recover the seat by name.
        with other.session_transaction() as state:state['guest_token']='invalid-fixture-proof';state['pseudo']=other_pseudo
        self.assert_login(other.get(room+'/state'))
        self.assert_login(other.get(room+'/chat'))

    def test_guest_ludo_direct_link_same_alias_not_a_seat_proof(self):
        host, stranger=self.client(),self.client()
        pseudo=self.enter(host,'/ludo')
        room=host.post('/ludo/create',data={'mode':'online','capacity':3,'token':self.token(host,'ludo_token')}).location
        first=stranger.get(room)
        self.assertEqual(first.status_code,302)
        self.assertEqual(parse_qs(urlsplit(first.location).query).get('next'),[room])
        self.assertEqual(stranger.get(first.location).status_code,200)
        result=stranger.post('/compte/invite',data={'token':self.token(stranger,'social_token'),'pseudo':pseudo,'next':room})
        self.assertEqual(result.status_code,302);self.assertEqual(result.location,room)
        self.assertEqual(stranger.get(room).status_code,200)
        self.assertEqual(stranger.get(room+'/state').status_code,403)
        self.assertEqual(stranger.post('/ludo/join',data={'token':self.token(stranger,'ludo_token'),'code':room.rsplit('/',1)[1]}).status_code,409)
        # A registered account with the same bare alias does not obtain a
        # guest's active seat or guest-owned progress merely from its name.
        from test_account_policy import AccountPolicyTests
        account=self.client()
        self.assertEqual(AccountPolicyTests().auth(account,pseudo).status_code,200)
        self.assertEqual(account.get(room+'/state').status_code,403)
        self.assertEqual(account.get(room+'/chat').status_code,403)
        self.assertEqual(host.get(room+'/state').json['you'],0)

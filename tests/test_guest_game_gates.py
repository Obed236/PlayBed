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
        self.assert_login(c.get('/ludo/12345'), '/ludo/12345')
        self.assert_login(c.get('/salles?jeu=party&party_game=bingo'), '/salles?jeu=party&party_game=bingo')
        self.assert_login(c.get('/start/imposteur'), '/start/imposteur')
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
        self.assert_login(c.get('/start/imposteur'))
        self.assert_login(c.get('/party'))
        self.assert_login(c.get('/salles'))
        for slug in online_only-{'imposteur'}:
            self.assert_login(c.get('/salles?jeu=party&party_game='+slug.removeprefix('party-')))
        # A verified guest has a private profile, not an authenticated account.
        self.assertEqual(c.get('/profil').status_code, 200)
        for path in ('/affronter','/defi/creer/pom','/defi-du-jour','/imposteur','/action-verite/classe/creer'):
            self.assert_login(c.get(path))
        for path in ('/compte/avatar','/compte/amis','/compte/nouveau-code','/affronter','/party/create','/imposteur/rejoindre','/action-verite/classe/rejoindre'):
            self.assert_login(c.post(path, json={}))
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

    def test_hybrid_apis_allow_solo_local_only(self):
        guest, outsider = self.client(), self.client()
        pseudo=self.enter(guest, '/arcade/strategy/puissance4')
        self.enter(outsider, '/arcade/strategy/puissance4')
        families=(('strategy','puissance4','strategy_token','X-Strategy-Token','solo'),
                  ('strategy','reversi','strategy_token','X-Strategy-Token','local'),
                  ('classics','echecs','classics_token','X-Classics-Token','solo'),
                  ('classics','dames','classics_token','X-Classics-Token','local'),
                  ('naval-cards','bataille-navale','naval_token','X-Naval-Token','solo'),
                  ('naval-cards','huit-americain','naval_token','X-Naval-Token','local'),
                  ('board-plus','awale','board_plus_token','X-Board-Plus-Token','local'),
                  ('abstract','hex','abstract_token','X-Abstract-Token','local'))
        for family,slug,key,header,mode in families:
            with self.subTest(slug=slug):
                page=f'/arcade/{family}/{slug}';path=f'/api/{family}/{slug}'
                self.assertEqual(guest.get(page).status_code,200)
                self.assertEqual(outsider.get(page).status_code,200)
                headers={header:self.token(guest,key)}
                created=guest.post(path,json={'action':'create','mode':mode,'name':'FauxPseudo'},headers=headers)
                self.assertEqual(created.status_code,200,created.text[:200]);code=created.json['code']
                self.assertRegex(code,r'^[0-9a-f]{32}$')
                if 'players' in created.json:self.assertEqual(created.json['players'][0],pseudo+' (invité)')
                self.assertEqual(guest.get(path,query_string={'code':code}).status_code,200)
                self.assertEqual(outsider.get(path,query_string={'code':code}).status_code,404)
                self.assertEqual(guest.post(path,json={'action':'move','code':code}).status_code,403)
                blocked=guest.post(path,json={'action':'create','mode':'online','name':'FauxPseudo'},headers=headers)
                if family in ('strategy','classics','naval-cards'):
                    self.assert_login(blocked)
                    self.assert_login(guest.post(path,json={'action':'join','code':'12345'},headers=headers))
                    self.assert_login(guest.get(path,query_string={'code':'12345'}))
                else:
                    self.assertEqual(blocked.status_code,400)
                    self.assertEqual(guest.post(path,json={'action':'join','code':'12345'},headers=headers).status_code,400)
        # Even old 32-hex online room names cannot bypass mode checks when a
        # guest's native token happens to match a legacy member entry.
        for family,slug,key,header,table,id_key in (
                ('strategy','puissance4','strategy_token','X-Strategy-Token','strategy_rooms','strategy_identity'),
                ('classics','echecs','classics_token','X-Classics-Token','classics_rooms','classics_identity'),
                ('naval-cards','bataille-navale','naval_token','X-Naval-Token','strategy_rooms','strategy_identity')):
            path=f'/api/{family}/{slug}';headers={header:self.token(guest,key)}
            local=guest.post(path,json={'action':'create','mode':'solo'},headers=headers).json['code'];legacy=secrets.token_hex(16)
            native_id=self.token(guest,id_key)
            with db_connection() as conn:
                row=conn.execute(f'SELECT state,expires_at FROM {table} WHERE code=?',(local,)).fetchone()
                data=json.loads(row['state']);data['mode']='online'
                self.assertEqual(data['players'][0]['id'],'guest:'+native_id)
                conn.execute(f'INSERT INTO {table}(code,state,expires_at) VALUES (?,?,?)',(legacy,json.dumps(data),row['expires_at']))
            self.assertEqual(guest.get(path,query_string={'code':legacy}).status_code,404)
            self.assertEqual(guest.post(path,json={'action':'move','code':legacy,'revision':data['revision']},headers=headers).status_code,404)
            with db_connection() as conn:
                self.assertEqual(json.loads(conn.execute(f'SELECT state FROM {table} WHERE code=?',(legacy,)).fetchone()['state']),data)

    def test_local_ludo_uses_canonical_guest_and_online_stays_private(self):
        c,other=self.client(),self.client()
        pseudo=self.enter(c,'/ludo');self.enter(other,'/ludo')
        token=self.token(c,'ludo_token')
        for mode in ('solo','local'):
            made=c.post('/ludo/create',data={'mode':mode,'capacity':2,'name':'FauxPseudo','token':token})
            self.assertEqual(made.status_code,302);room=made.location;self.assertRegex(room,r'^/ludo/[A-Z2-9]{8}$')
            self.assertEqual(c.get(room).status_code,200)
            state=c.get(room+'/state').json;self.assertEqual(state['players'][0]['name'],pseudo+' (invité)');self.assertEqual(state['mode'],mode)
            self.assert_login(other.get(room+'/state'))
            action={'action':'roll','revision':state['revision']}
            self.assertEqual(c.post(room+'/state',json=action,headers={'X-Ludo-Token':'wrong'}).status_code,403)
            self.assertEqual(c.post(room+'/state',json=action,headers={'X-Ludo-Token':token}).status_code,200)
        self.assert_login(c.post('/ludo/create',data={'mode':'online','capacity':2,'token':token}))
        self.assert_login(c.post('/ludo/join',data={'code':'12345','token':token}))
        self.assert_login(c.get('/ludo/12345/state'))
        self.assert_login(c.get('/ludo/12345/chat'))
        self.assert_login(c.get('/ludo/12345'),'/ludo/12345')
        # Old alphanumeric invitations are not evidence of local play. Copy a
        # truly generated guest local room into a fictitious historical online
        # room retaining the native guest membership; phase 1 must still deny.
        local_code=room.rsplit('/',1)[1]
        legacy_code='A'+''.join(secrets.choice('ABCDEFGHJKLMNPQRSTUVWXYZ23456789') for _ in range(7))
        native_id=self.token(c,'ludo_id')
        with db_connection() as conn:
            row=conn.execute('SELECT state,expires_at FROM ludo_rooms WHERE code=?',(local_code,)).fetchone()
            data=json.loads(row['state']);data['mode']='online'
            self.assertEqual(data['players'][0]['id'],'guest:'+native_id)
            conn.execute('INSERT INTO ludo_rooms(code,state,expires_at) VALUES (?,?,?)',(legacy_code,json.dumps(data),row['expires_at']))
        old='/ludo/'+legacy_code
        self.assert_login(c.get(old),old)
        self.assert_login(c.get(old+'/state'))
        self.assert_login(c.post(old+'/state',json={'action':'roll','revision':data['revision']},headers={'X-Ludo-Token':token}))
        self.assert_login(c.get(old+'/chat'))
        with db_connection() as conn:
            self.assertEqual(json.loads(conn.execute('SELECT state FROM ludo_rooms WHERE code=?',(legacy_code,)).fetchone()['state']),data)

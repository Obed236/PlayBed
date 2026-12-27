"""Admin game availability and virtual challenge transitions, on the real test DB."""
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
import secrets
from threading import Event
import unittest
from unittest.mock import patch

from werkzeug.security import generate_password_hash

import test_playbed
from app import versus
from database import DatabaseAdapter, db_connection

application = test_playbed.app.app
GAME = 'memory'
KEY = f'game_enabled:{GAME}'


class SelectOptions(HTMLParser):
    def __init__(self):
        super().__init__()
        self.active = False
        self.options = {}
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'select' and attrs.get('id') == 'versusGame':
            self.active = True
        if tag == 'option' and self.active:
            self.options[attrs['value']] = attrs
    def handle_endtag(self, tag):
        if tag == 'select':
            self.active = False


class VersusAvailabilityTests(unittest.TestCase):
    def setUp(self):
        self.nonce = secrets.token_hex(4)
        self.names = []
        with db_connection() as conn:
            self.previous = conn.execute('SELECT value,updated_at FROM admin_settings WHERE key=?',(KEY,)).fetchone()
        self.addCleanup(self.restore_setting)
        password='availability-admin-fixture-only'
        self.environment=patch.dict('os.environ',PLAYBED_ADMIN_USERNAME='availabilityadmin',
                                    PLAYBED_ADMIN_PASSWORD_HASH=generate_password_hash(password),
                                    PLAYBED_ADMIN_PASSWORD='')
        self.environment.start(); self.addCleanup(self.environment.stop)
        self.admin=application.test_client()
        self.admin.environ_base['REMOTE_ADDR']='192.0.2.246'
        self.assertEqual(self.admin.get('/admin/login').status_code,200)
        with self.admin.session_transaction() as state:login_token=state['admin_login_token']
        self.assertEqual(self.admin.post('/admin/login',data={'username':'availabilityadmin','password':password,'login_token':login_token}).status_code,302)
        with self.admin.session_transaction() as state:self.csrf=state['admin_csrf']

    def restore_setting(self):
        with db_connection() as conn:
            if self.previous:
                conn.execute('INSERT INTO admin_settings(key,value,updated_at) VALUES (?,?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value,updated_at=excluded.updated_at',
                             (KEY,self.previous['value'],self.previous['updated_at']))
            else:
                conn.execute('DELETE FROM admin_settings WHERE key=?',(KEY,))

    def player(self,index):
        name='va'+self.nonce+str(index); self.names.append(name)
        client=application.test_client(); client.environ_base['REMOTE_ADDR']=f'192.0.2.{240+index}'
        client.get('/compte')
        with client.session_transaction() as state:token=state['social_token']
        self.assertEqual(client.post('/compte/acces',data={'token':token,'handle':name,'password':'availability-fixture-only','mode':'register'}).status_code,200)
        self.assertEqual(client.get('/affronter').status_code,200)
        return client

    def toggle(self,enabled):
        return self.admin.post('/admin/jeux/statut',data={'csrf_token':self.csrf,'game':GAME,'enabled':str(int(enabled))})

    def setting(self):
        with db_connection() as conn:
            row=conn.execute('SELECT value FROM admin_settings WHERE key=?',(KEY,)).fetchone()
        return row['value'] if row else None

    def balances(self):
        with db_connection() as conn:
            return [conn.execute('SELECT balance FROM versus_wallets WHERE pseudo=?',('@'+name,)).fetchone()['balance'] for name in self.names]

    def count(self):
        with db_connection() as conn:
            return conn.execute('SELECT COUNT(*) AS n FROM versus_matches WHERE creator_name=?',('@'+self.names[0],)).fetchone()['n']

    def create(self,client,game=GAME):
        return client.post('/affronter',data={'game':game,'stake':100})

    def test_match_id_survives_urlsafe_punctuation(self):
        client = self.player(0)
        self.toggle(True)
        original = secrets.token_urlsafe

        def token(nbytes=None):
            return "qx5--X__yxY" if nbytes == 8 else original(nbytes)

        with patch("versus.secrets.token_urlsafe", side_effect=token):
            response = self.create(client)
        self.assertEqual(response.status_code, 302)
        match_id = response.location.rsplit("/", 1)[1]
        self.assertRegex(match_id, r"^[A-Za-z0-9]{10}$")
        self.assertEqual(versus.get_match(match_id)["status"], "waiting")
        client.post(response.location + "/annuler")
        self.assertEqual(self.balances(), [1000])

    def test_disabled_creation_and_other_game_available(self):
        a=self.player(0)
        self.assertEqual(self.admin.post('/admin/jeux/statut',data={'game':GAME,'enabled':'0'}).status_code,400)
        self.assertEqual(self.toggle(False).status_code,302)
        page=a.get('/affronter?jeu=memory'); self.assertEqual(page.status_code,200)
        parser=SelectOptions(); parser.feed(page.text)
        self.assertIn('disabled',parser.options[GAME]); self.assertNotIn('selected',parser.options[GAME])
        self.assertNotIn('disabled',parser.options['pom'])
        refused=self.create(a)
        self.assertEqual(refused.status_code,503)
        self.assertIn('Aucun point n’a été retiré',refused.text)
        self.assertIn('no-store',refused.headers['Cache-Control'])
        self.assertEqual(self.balances(),[1000]); self.assertEqual(self.count(),0)
        self.assertEqual(self.setting(),'0')
        self.assertEqual(a.post('/affronter',data={'game':GAME,'stake':100},headers={'Origin':'https://example.invalid'}).status_code,403)
        other=self.create(a,'pom'); self.assertEqual(other.status_code,302)
        a.post(other.location+'/annuler'); self.assertEqual(self.balances(),[1000])
        self.assertEqual(self.toggle(True).status_code,302)
        created=self.create(a); self.assertEqual(created.status_code,302)
        self.assertEqual(self.balances(),[900]); a.post(created.location+'/annuler')
        self.assertEqual(self.balances(),[1000])

    def test_waiting_refusal_reenable_playing_cancel_and_history(self):
        a,b=self.player(0),self.player(1)
        self.toggle(True); path=self.create(a).location; match_id=path.rsplit('/',1)[1]
        self.assertEqual(self.balances(),[900,1000])
        # A legacy waiting challenge may predate the materialized default.
        with db_connection() as conn:conn.execute('DELETE FROM admin_settings WHERE key=?',(KEY,))
        self.assertEqual(a.get(path).status_code,200); self.assertIsNone(self.setting())
        self.toggle(False)
        for client in (a,b):
            page=client.get(path); self.assertEqual(page.status_code,200)
            self.assertIn('temporairement indisponible',page.text)
        self.assertIn('Annuler et récupérer',a.get(path).text)
        self.assertIn('disabled>Accepter le défi',b.get(path).text)
        for _ in range(2):
            refused=b.post(path+'/accepter'); self.assertEqual(refused.status_code,302)
            self.assertIn('indisponible=1',refused.location)
        row=versus.get_match(match_id); self.assertEqual(row['status'],'waiting'); self.assertIsNone(row['opponent_token'])
        self.assertEqual(self.balances(),[900,1000]); self.assertIn(path,a.get('/affronter').text)
        self.assertEqual(a.post(path+'/annuler').status_code,302)
        self.assertEqual(versus.get_match(match_id)['status'],'cancelled'); self.assertEqual(self.balances(),[1000,1000])
        self.assertIn(path,a.get('/affronter').text)
        self.toggle(True); next_path=self.create(a).location; next_id=next_path.rsplit('/',1)[1]
        self.toggle(False); self.assertIn('indisponible=1',b.post(next_path+'/accepter').location)
        self.toggle(True); self.assertEqual(b.post(next_path+'/accepter').status_code,302)
        self.assertEqual(versus.get_match(next_id)['status'],'playing'); self.assertEqual(self.balances(),[900,900])
        self.toggle(False)
        page=b.get(next_path); self.assertEqual(page.status_code,200)
        self.assertIn('disabled>Jeu indisponible',page.text)
        self.assertIn('Annuler le défi avant de jouer',page.text)
        blocked=b.get(next_path+'/jouer'); self.assertEqual(blocked.status_code,302)
        self.assertIn('jouer_indisponible=1',blocked.location)
        self.assertIn('Ta manche n’a pas été modifiée',b.get(blocked.location).text)
        self.toggle(True); self.assertIn('Jouer ma manche',b.get(next_path).text)
        self.toggle(False); self.assertEqual(b.post(next_path+'/annuler').status_code,302)
        self.assertEqual(self.balances(),[1000,1000]); self.assertEqual(versus.get_match(next_id)['status'],'cancelled')

    def test_stale_play_link_preserves_active_memory_round(self):
        a,b=self.player(0),self.player(1)
        self.toggle(True); path=self.create(a).location; match_id=path.rsplit('/',1)[1]
        b.post(path+'/accepter')
        self.assertEqual(a.get(path+'/jouer',follow_redirects=True).status_code,200)
        self.assertEqual(a.post('/api/memory-flip',json={'index':0}).status_code,200)
        with a.session_transaction() as state:
            before=state['current_game'].copy()
            active=state['versus_active_match'].copy()
            self.assertTrue(active['started'])
            self.assertEqual(before['memory_first'],0)
        match_before=versus.get_match(match_id)
        self.assertEqual(self.balances(),[900,900])
        with db_connection() as conn:
            before_scores=conn.execute('SELECT COUNT(*) AS n FROM scores WHERE pseudo=? AND game=?',('@'+self.names[0],GAME)).fetchone()['n']
        self.toggle(False)
        for _ in range(2):
            denied=a.get(path+'/jouer')
            self.assertEqual(denied.status_code,302)
            self.assertIn('jouer_indisponible=1',denied.location)
            page=a.get(denied.location)
            self.assertEqual(page.status_code,200)
            self.assertIn('Ta manche n’a pas été modifiée',page.text)
            self.assertIn('no-store',page.headers['Cache-Control'])
            with a.session_transaction() as state:
                self.assertEqual(state['current_game'],before)
                self.assertEqual(state['versus_active_match'],active)
            self.assertEqual(self.balances(),[900,900])
            self.assertEqual(versus.get_match(match_id),match_before)
        self.assertEqual(a.post('/api/memory-flip',json={'index':1}).status_code,503)
        with db_connection() as conn:
            self.assertEqual(conn.execute('SELECT COUNT(*) AS n FROM scores WHERE pseudo=? AND game=?',('@'+self.names[0],GAME)).fetchone()['n'],before_scores)
        self.assertIn(path,a.get('/affronter').text)
        self.toggle(True)
        self.assertEqual(a.get('/play/memory').status_code,200)
        with a.session_transaction() as state:
            self.assertEqual(state['current_game'],before)
            self.assertEqual(state['versus_active_match'],active)
        pair=next(i for i,symbol in enumerate(before['memory_board']) if i!=0 and symbol==before['memory_board'][0])
        self.assertEqual(a.post('/api/memory-flip',json={'index':pair}).json['status'],'match')
        self.assertEqual(a.post(path+'/annuler').status_code,302)
        self.assertEqual(versus.get_match(match_id)['status'],'cancelled')
        self.assertEqual(self.balances(),[1000,1000])

    def test_no_read_lock_and_concurrent_first_toggle_after_create(self):
        a=self.player(0)
        with db_connection() as conn:conn.execute('DELETE FROM admin_settings WHERE key=?',(KEY,))
        self.assertIsNone(self.setting()); self.assertEqual(a.get('/affronter').status_code,200); self.assertIsNone(self.setting())
        game_locked, admin_attempted, release=Event(),Event(),Event()
        original_enabled=versus._game_enabled; original_execute=DatabaseAdapter.execute
        def hold(conn,game,lock=False):
            value=original_enabled(conn,game,lock=lock)
            if game==GAME and lock:
                self.assertTrue(value); game_locked.set(); self.assertTrue(release.wait(15))
            return value
        def execute(adapter,sql,params=()):
            if 'DO UPDATE SET value=excluded.value' in sql and params and params[:2]==(KEY,'0'):
                admin_attempted.set()
            return original_execute(adapter,sql,params)
        with patch.object(versus,'_game_enabled',hold),patch.object(DatabaseAdapter,'execute',execute):
            with ThreadPoolExecutor(max_workers=2) as pool:
                create=pool.submit(self.create,a)
                try:
                    self.assertTrue(game_locked.wait(15))
                    disable=pool.submit(self.toggle,False)
                    self.assertTrue(admin_attempted.wait(15))
                    self.assertFalse(disable.done())
                finally:release.set()
                created=create.result(timeout=30); disabled=disable.result(timeout=30)
        self.assertEqual(created.status_code,302); self.assertEqual(disabled.status_code,302)
        self.assertEqual(self.setting(),'0'); self.assertEqual(self.balances(),[900]); self.assertEqual(self.count(),1)
        self.assertEqual(self.create(a).status_code,503); self.assertEqual(self.balances(),[900]); self.assertEqual(self.count(),1)
        a.post(created.location+'/annuler'); self.assertEqual(self.balances(),[1000])

    def test_admin_toggle_before_concurrent_accept_leaves_wallet_untouched(self):
        a,b=self.player(0),self.player(1)
        self.toggle(True); path=self.create(a).location; match_id=path.rsplit('/',1)[1]
        admin_locked, accept_started, release=Event(),Event(),Event()
        original_execute=DatabaseAdapter.execute
        def execute(adapter,sql,params=()):
            result=original_execute(adapter,sql,params)
            if 'DO UPDATE SET value=excluded.value' in sql and params and params[:2]==(KEY,'0'):
                admin_locked.set(); self.assertTrue(release.wait(15))
            return result
        def accept():
            accept_started.set(); return b.post(path+'/accepter')
        with patch.object(DatabaseAdapter,'execute',execute):
            with ThreadPoolExecutor(max_workers=2) as pool:
                disable=pool.submit(self.toggle,False)
                try:
                    self.assertTrue(admin_locked.wait(15))
                    joining=pool.submit(accept)
                    self.assertTrue(accept_started.wait(15))
                    self.assertFalse(joining.done())
                finally:release.set()
                self.assertEqual(disable.result(timeout=30).status_code,302)
                result=joining.result(timeout=30)
        self.assertIn('indisponible=1',result.location); self.assertEqual(self.setting(),'0')
        self.assertEqual(self.balances(),[900,1000]); self.assertEqual(versus.get_match(match_id)['status'],'waiting')
        a.post(path+'/annuler'); self.assertEqual(self.balances(),[1000,1000])

    def test_virtual_points_disclosure_and_compact_room_actions(self):
        a,b=self.player(0),self.player(1)
        self.toggle(True)
        home=a.get('/affronter?jeu=memory').text
        disclosure='Points virtuels uniquement. Aucun argent réel'
        self.assertIn(disclosure,home)
        self.assertLess(home.index(disclosure),home.index('id="versusStake"'))
        self.assertRegex(home,r'id="versusStake"[^>]+step="10" value="100" required')
        self.assertIn('remboursée si personne ne l’accepte ou si le défi est annulé avant le début',home)
        self.assertIn('<summary>Règles du défi</summary>',home)
        path=self.create(a).location
        for client in (a,b):
            page=client.get(path)
            self.assertEqual(page.status_code,200)
            self.assertIn(disclosure,page.text)
            self.assertIn('100 pts par joueur',page.text)
            self.assertIn('En attente',page.text)
        self.assertIn('aria-label="Lien du défi" id="versusShareUrl"',a.get(path).text)
        self.assertNotIn('id="versusShareUrl"',b.get(path).text)
        self.assertIn('Accepter le défi',b.get(path).text)
        self.assertEqual(self.balances(),[900,1000])
        self.assertEqual(b.post(path+'/accepter').status_code,302)
        self.assertIn('En cours',a.get(path).text)
        self.assertNotIn('id="versusShareUrl"',a.get(path).text)
        self.assertIn('Jouer ma manche',b.get(path).text)
        self.assertEqual(self.balances(),[900,900])
        self.assertEqual(b.post(path+'/annuler').status_code,302)
        self.assertIn('Les mises ont été rendues',a.get(path).text)
        self.assertEqual(self.balances(),[1000,1000])
        self.assertIn(path,a.get('/affronter').text)

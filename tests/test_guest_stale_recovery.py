"""A stale temporary identity requires an explicit CSRF-protected restart."""
from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
import hashlib
import secrets
import unittest
from unittest.mock import patch

from werkzeug.security import generate_password_hash

import test_playbed
import guest_identity as gi
from database import db_connection

app = test_playbed.app.app


class GuestStaleRecoveryTests(unittest.TestCase):
    serial=0

    def browser(self):
        c=app.test_client();type(self).serial+=1
        c.environ_base['REMOTE_ADDR']=f'198.19.0.{type(self).serial}'
        return c

    def restart(self,c,**fields):
        page=c.get('/compte');self.assertEqual(page.status_code,200)
        with c.session_transaction() as state:csrf=state['social_token']
        return c.post('/compte/invite',data={'token':csrf,'restart_guest':'1','pseudo':'new'+secrets.token_hex(4),**fields})

    def start_guest(self,c):
        choice=c.get('/start/pom',follow_redirects=True)
        self.assertEqual(choice.request.path,'/compte/invite')
        with c.session_transaction() as state:csrf=state['social_token']
        self.assertEqual(c.post('/compte/invite',data={'token':csrf,'pseudo':'start'+secrets.token_hex(4),'next':'/start/pom'}).status_code,302)
        self.assertEqual(c.get('/start/pom',follow_redirects=True).status_code,200)

    def proof(self,c):
        with c.session_transaction() as state:
            token=state[gi.TOKEN_KEY];sid=state.sid
        return hashlib.sha256(token.encode()).hexdigest(),token,sid

    def test_invalid_proof_restarts_only_after_deliberate_choice(self):
        c=self.browser();c.get('/compte')
        with c.session_transaction() as state:
            state[gi.TOKEN_KEY]='malformed-old-proof';state['ludo_id']='old-room-token'
            state['strategy_identity']='old-native-token';state['versus_active_match']={'id':'old-match'}
            state['support_owner']='independent-support-proof';old_sid=state.sid;old_csrf=state['social_token']
        r=c.get('/start/pom',follow_redirects=True);self.assertEqual(r.request.path,'/compte')
        self.assertIn('Recommencer en invité',r.text);self.assertIn('name="restart_guest" value="1"',r.text)
        self.assertNotIn('malformed-old-proof',r.text)
        with c.session_transaction() as state:self.assertEqual(state[gi.TOKEN_KEY],'malformed-old-proof')
        self.assertEqual(c.post('/compte/invite',data={'restart_guest':'1'}).status_code,403)
        self.assertEqual(c.post('/compte/invite',data={'restart_guest':'1','token':old_csrf},headers={'Origin':'https://example.invalid'}).status_code,403)
        response=self.restart(c,next='/start/pom')
        self.assertEqual(response.status_code,302);self.assertEqual(response.location,'/start/pom')
        gid,token,sid=self.proof(c);self.assertNotEqual(token,'malformed-old-proof');self.assertNotEqual(sid,old_sid)
        with c.session_transaction() as state:
            for key in ('ludo_id','strategy_identity','versus_active_match','social_token'):
                self.assertNotIn(key,state)
            self.assertEqual(state['support_owner'],'independent-support-proof')
            self.assertNotIn('handle',state)
        with db_connection() as conn:
            self.assertIsNone(conn.execute('SELECT sid FROM web_sessions WHERE sid=?',(old_sid,)).fetchone())
            self.assertIsNotNone(conn.execute('SELECT id FROM guest_players WHERE id=?',(gid,)).fetchone())
        self.assertEqual(c.get(response.location,follow_redirects=True).status_code,200)
        profile=c.get('/profil');self.assertEqual(profile.status_code,200)
        self.assertNotIn(token,profile.text);self.assertNotIn(gid,profile.text)
        self.assertNotIn('Recommencer en invité',c.get('/compte').text)
        with c.session_transaction() as state:self.assertNotEqual(state['social_token'],old_csrf)

    def test_expired_guest_preserves_old_results_and_new_proof_is_separate(self):
        c=self.browser();self.start_guest(c)
        gid,token,sid=self.proof(c)
        with c.session_transaction() as state:secret=state['current_game']['secret']
        self.assertEqual(c.post('/play/pom',data={'guess':secret}).status_code,200)
        with db_connection() as conn:
            before=conn.execute('SELECT COUNT(*) AS n FROM guest_scores WHERE guest_id=?',(gid,)).fetchone()['n']
            conn.execute('UPDATE guest_players SET expires_at=? WHERE id=?',(gi._now()-1,gid))
        self.assertEqual(before,1)
        page=c.get('/compte');self.assertIn('Recommencer en invité',page.text)
        response=self.restart(c);self.assertEqual(response.status_code,302);self.assertEqual(response.location,'/profil')
        new_id,new_token,new_sid=self.proof(c)
        for new,old in zip((new_id,new_token,new_sid),(gid,token,sid)):self.assertNotEqual(new,old)
        with db_connection() as conn:
            self.assertEqual(conn.execute('SELECT COUNT(*) AS n FROM guest_scores WHERE guest_id=?',(gid,)).fetchone()['n'],before)
            self.assertEqual(conn.execute('SELECT COUNT(*) AS n FROM guest_scores WHERE guest_id=?',(new_id,)).fetchone()['n'],0)
        self.assertEqual(c.get('/profil').status_code,200)
        self.assertIn('Aucun score enregistré',c.get('/profil').text)

    def test_concurrent_restart_consumes_the_old_sid_once(self):
        a=self.browser();a.get('/compte')
        with a.session_transaction() as state:
            state[gi.TOKEN_KEY]='malformed-old-shared-proof';csrf=state['social_token'];sid=state.sid
        b=self.browser();cookie_name=app.config['SESSION_COOKIE_NAME']
        b.set_cookie(cookie_name,a.get_cookie(cookie_name).value)
        with db_connection() as conn:
            before={r['id'] for r in conn.execute('SELECT id FROM guest_players').fetchall()}
        gate=Barrier(2);original=gi.ensure_guest
        def together(alias=None,**kwargs):
            if kwargs.get('restart'):gate.wait(timeout=10)
            return original(alias,**kwargs)
        def post(c):return c.post('/compte/invite',data={'token':csrf,'restart_guest':'1','pseudo':'restart'+secrets.token_hex(4)})
        with patch.object(gi,'ensure_guest',together):
            with ThreadPoolExecutor(max_workers=2) as pool:
                tasks=[pool.submit(post,c) for c in (a,b)]
                results=[task.result(timeout=30) for task in tasks]
        self.assertEqual(sorted(r.status_code for r in results),[302,409])
        with db_connection() as conn:
            after={r['id'] for r in conn.execute('SELECT id FROM guest_players').fetchall()}
            self.assertIsNone(conn.execute('SELECT sid FROM web_sessions WHERE sid=?',(sid,)).fetchone())
        self.assertEqual(len(after-before),1)

    def test_valid_or_blocked_guest_cannot_reset_and_account_unaffected(self):
        c=self.browser();self.start_guest(c);gid,token,sid=self.proof(c)
        with db_connection() as conn:alias=conn.execute('SELECT pseudo FROM guest_players WHERE id=?',(gid,)).fetchone()['pseudo']
        self.assertNotIn('Recommencer en invité',c.get('/compte').text)
        self.assertEqual(self.restart(c).status_code,409);self.assertEqual(self.proof(c),(gid,token,sid))
        with db_connection() as conn:
            conn.execute('INSERT INTO admin_blocked_pseudos(pseudo,created_at) VALUES (?,?)',(alias,datetime.now(timezone.utc).isoformat()))
        try:
            page=c.get('/compte');self.assertNotIn('Recommencer en invité',page.text)
            self.assertEqual(self.restart(c).status_code,409);self.assertEqual(self.proof(c),(gid,token,sid))
        finally:
            with db_connection() as conn:conn.execute('DELETE FROM admin_blocked_pseudos WHERE pseudo=?',(alias,))
        account=self.browser();account.get('/compte')
        with account.session_transaction() as state:csrf=state['social_token']
        name='acct'+secrets.token_hex(4)
        self.assertEqual(account.post('/compte/acces',data={'token':csrf,'mode':'register','handle':name,'password':'fictitious-restart-password'}).status_code,200)
        with account.session_transaction() as state:csrf=state['social_token'];sid=state.sid
        self.assertEqual(account.post('/compte/invite',data={'token':csrf,'restart_guest':'1'}).status_code,302)
        with account.session_transaction() as state:
            self.assertEqual(state['handle'],'@'+name);self.assertEqual(state.sid,sid);self.assertNotIn(gi.TOKEN_KEY,state)
        self.assertEqual(account.get('/profil').status_code,200)

    def test_admin_session_remains_separate_when_guest_restarts(self):
        admin=self.browser();password='fictitious-admin-restart-password'
        with patch.dict('os.environ',PLAYBED_ADMIN_USERNAME='restartadmin',PLAYBED_ADMIN_PASSWORD_HASH=generate_password_hash(password),PLAYBED_ADMIN_PASSWORD=''):
            admin.get('/admin/login')
            with admin.session_transaction() as state:login_token=state['admin_login_token']
            self.assertEqual(admin.post('/admin/login',data={'username':'restartadmin','password':password,'login_token':login_token}).status_code,302)
            admin.get('/compte')
            with admin.session_transaction() as state:
                state[gi.TOKEN_KEY]='stale-admin-guest-proof';before=state['admin_csrf'];old_sid=state.sid
            self.assertEqual(self.restart(admin).status_code,302)
            with admin.session_transaction() as state:
                self.assertEqual(state['playbed_admin'],'restartadmin');self.assertEqual(state['admin_csrf'],before)
                self.assertNotEqual(state.sid,old_sid);self.assertNotIn('handle',state)
            self.assertEqual(admin.get('/admin/jeux').status_code,200)

"""Real Flask guest creation, private scores, aliases and atomic account conversion."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import secrets
from threading import Barrier, Event
import unittest
from unittest.mock import patch

import test_playbed
import core
import guest_identity as gi
from database import db_connection

application = test_playbed.app.app
PASSWORD = 'fictitious-guest-upgrade-password'


class GuestIdentityTests(unittest.TestCase):
    sequence = 0

    def setUp(self):
        self.nonce = secrets.token_hex(4)

    def client(self):
        client = application.test_client()
        type(self).sequence += 1
        client.environ_base['REMOTE_ADDR'] = f'198.18.{type(self).sequence // 200}.{1 + type(self).sequence % 200}'
        return client

    def auth(self, client, name, mode='register', **fields):
        self.assertEqual(client.get('/compte').status_code,200)
        with client.session_transaction() as state:
            token=state['social_token']
        return client.post('/compte/acces',data={'token':token,'handle':name,'password':PASSWORD,'mode':mode,**fields})

    def alias(self, client, name=None, **fields):
        self.assertEqual(client.get('/compte').status_code,200)
        with client.session_transaction() as state:token=state['social_token']
        return client.post('/compte/invite',data={'token':token,'pseudo':name or ('guest'+self.nonce),**fields})

    def proof(self,client):
        with client.session_transaction() as state:
            token=state[gi.TOKEN_KEY]; sid=state.sid
        return hashlib.sha256(token.encode('ascii')).hexdigest(),token,sid

    def private(self, guest_id):
        with db_connection() as conn:
            return [dict(row) for row in conn.execute('SELECT result_id,game,points,created_at FROM guest_scores WHERE guest_id=? ORDER BY created_at,result_id',(guest_id,)).fetchall()]

    def public(self,pseudo):
        with db_connection() as conn:
            return [dict(row) for row in conn.execute('SELECT game,points,created_at,guest_owner FROM scores WHERE pseudo=? ORDER BY created_at,game,points',(pseudo,)).fetchall()]

    def account_exists(self,name):
        with db_connection() as conn:
            return bool(conn.execute('SELECT 1 FROM player_accounts WHERE handle=?',('@'+name,)).fetchone())

    def load_game(self,client,game='pom'):
        target='/start/'+game
        first=client.get(target)
        if first.location and first.location.startswith('/compte/invite?'):
            choice=client.get(first.location)
            self.assertEqual(choice.status_code,200)
            self.assertIn('name="pseudo"',choice.text)
            self.assertNotIn('name="password"',choice.text)
            with client.session_transaction() as state:
                self.assertNotIn(gi.TOKEN_KEY,state)
                self.assertNotIn('current_game',state)
                token=state['social_token']
            selected=client.post('/compte/invite',data={'token':token,'pseudo':'guest'+self.nonce,'next':target})
            self.assertEqual(selected.status_code,302);self.assertEqual(selected.location,target)
        result=client.get(target,follow_redirects=True)
        self.assertEqual(result.status_code,200);self.assertFalse(result.request.path.startswith('/compte'))
        return result

    def score_pom(self,client):
        self.load_game(client)
        with client.session_transaction() as state:
            secret=state['current_game']['secret']; result_id=state['current_game']['result_id']
        result=client.post('/play/pom',data={'guess':secret})
        self.assertEqual(result.status_code,200)
        self.assertIn('Tu as gagné',result.text)
        return result_id

    def clone_cookie(self,client):
        other=self.client()
        name=application.config['SESSION_COOKIE_NAME']
        cookie=client.get_cookie(name)
        self.assertIsNotNone(cookie)
        other.set_cookie(name,cookie.value)
        return other

    def test_explicit_guest_entry_and_private_progress_no_identity_on_discovery(self):
        c=self.client()
        for path in ('/','/jeux','/classement','/jeux/pom','/health','/ready'):
            self.assertEqual(c.get(path).status_code,200)
        with c.session_transaction() as state:
            self.assertNotIn(gi.TOKEN_KEY,state)
        page=self.load_game(c)
        gid,token,sid=self.proof(c)
        self.assertNotIn(token,page.text); self.assertNotIn(gid,page.text)
        with db_connection() as conn:
            guest=conn.execute('SELECT pseudo,expires_at,created_at FROM guest_players WHERE id=?',(gid,)).fetchone()
        self.assertEqual(guest['pseudo'],'guest'+self.nonce)
        self.assertGreater(guest['expires_at'],guest['created_at'])
        self.assertFalse(self.account_exists(guest['pseudo']))
        with c.session_transaction() as state:self.assertNotIn('handle',state)
        self.score_pom(c); self.assertEqual(self.proof(c),(gid,token,sid))
        self.assertEqual(len(self.private(gid)),1)
        self.assertEqual(self.public(guest['pseudo']),[])
        self.assertEqual(self.public('@'+guest['pseudo']),[])
        profile=c.get('/profil'); self.assertEqual(profile.status_code,200)
        self.assertIn(guest['pseudo'],profile.text); self.assertIn('no-store',profile.headers['Cache-Control'])
        self.assertNotIn(gid,profile.text); self.assertNotIn(token,profile.text)
        self.assertNotIn(guest['pseudo'],self.client().get('/classement').text)

    def test_alias_shared_and_rename_moves_only_owner_private_scores(self):
        name='guest'+self.nonce; alt='saved'+self.nonce
        a,b=self.client(),self.client()
        for c in (a,b): self.assertEqual(self.alias(c,name).status_code,302)
        aid,_,_=self.proof(a);bid,_,_=self.proof(b)
        self.assertNotEqual(aid,bid)
        ar=self.score_pom(a);br=self.score_pom(b)
        self.assertNotEqual(ar,br)
        a_before=self.private(aid);b_before=self.private(bid)
        with db_connection() as conn:
            old=datetime.now(timezone.utc).isoformat()
            conn.execute('INSERT INTO scores(pseudo,game,points,created_at) VALUES (?,?,?,?)',(name,'pom',73,old))
        legacy=self.public(name)
        self.assertEqual(self.alias(a,'renamed'+self.nonce).status_code,302)
        self.assertEqual(self.proof(a)[0],aid); self.assertEqual(self.private(aid),a_before)
        self.assertEqual(self.private(bid),b_before)
        # Direct account registration is not reserved by a guest nickname.
        owner=self.client(); self.assertEqual(self.auth(owner,'renamed'+self.nonce).status_code,200)
        taken=self.auth(a,'renamed'+self.nonce)
        self.assertEqual(taken.status_code,400)
        self.assertEqual(self.private(aid),a_before)
        success=self.auth(a,alt);self.assertEqual(success.status_code,200)
        self.assertIn('recovery-code',success.text)
        self.assertEqual(self.private(aid),[]);self.assertEqual(self.private(bid),b_before)
        self.assertEqual(self.public(name),legacy)
        account_scores=self.public('@'+alt)
        self.assertEqual([(r['game'],r['points'],r['created_at']) for r in account_scores],[(r['game'],r['points'],r['created_at']) for r in a_before])
        self.assertTrue(all(r['guest_owner'] is None for r in account_scores))
        with a.session_transaction() as state:
            self.assertEqual(state['handle'],'@'+alt);self.assertNotIn(gi.TOKEN_KEY,state)
        with db_connection() as conn:
            claimed=conn.execute('SELECT claimed_handle FROM guest_players WHERE id=?',(aid,)).fetchone()['claimed_handle']
        self.assertEqual(claimed,'@'+alt)
        self.assertEqual(self.public('@renamed'+self.nonce),[])

    def test_csrf_same_account_alias_and_existing_login_never_merges(self):
        name='known'+self.nonce;alias='local'+self.nonce
        account=self.client(); self.assertEqual(self.auth(account,name).status_code,200)
        g=self.client(); self.assertEqual(g.post('/compte/invite',data={'pseudo':alias}).status_code,403)
        g.get('/compte')
        with g.session_transaction() as s:csrf=s['social_token']
        self.assertEqual(g.post('/compte/invite',data={'token':csrf,'pseudo':alias},headers={'Origin':'https://example.invalid'}).status_code,403)
        for invalid in ('@'+name,'x y','éxample'):
            self.assertEqual(self.alias(g,invalid).status_code,400)
            with g.session_transaction() as state:self.assertNotIn(gi.TOKEN_KEY,state)
        self.score_pom(account);account_before=self.public('@'+name)
        self.assertTrue(account_before)
        self.assertEqual(self.alias(g,name).status_code,302)
        gid,token,sid=self.proof(g);self.score_pom(g);before=self.private(gid)
        self.assertEqual(len(before),1);self.assertEqual(self.public('@'+name),account_before)
        self.assertIn(name+' (invité)',g.get('/profil').text)
        self.assertNotIn('Mon avatar',g.get('/profil').text)
        self.assertEqual(self.auth(g,name,'register').status_code,400)
        self.assertEqual(self.proof(g),(gid,token,sid));self.assertEqual(self.private(gid),before)
        self.assertEqual(self.auth(g,name,'login').status_code,400)
        self.assertEqual(self.private(gid),before)
        self.assertEqual(self.auth(g,name,'login',guest_login_confirm='1').status_code,302)
        self.assertEqual(self.public('@'+name),account_before)
        self.assertEqual(self.private(gid),before)
        with g.session_transaction() as state:
            self.assertEqual(state['handle'],'@'+name);self.assertNotIn(gi.TOKEN_KEY,state)

    def test_same_name_guest_proofs_independent_and_explicit_account_switch(self):
        owner=self.client();name='same'+self.nonce;self.assertEqual(self.auth(owner,name).status_code,200)
        first,second=self.client(),self.client()
        for c in (first,second):self.assertEqual(self.alias(c,name).status_code,302)
        aid,_,_=self.proof(first);bid,_,_=self.proof(second);self.assertNotEqual(aid,bid)
        self.score_pom(first);self.assertEqual(len(self.private(aid)),1);self.assertEqual(self.private(bid),[])
        self.assertEqual(self.public('@'+name),[])
        # A distinct available account can still claim only the verified guest proof.
        new='new'+self.nonce
        self.assertEqual(self.auth(first,new).status_code,200)
        self.assertEqual(len(self.public('@'+new)),1);self.assertEqual(self.private(aid),[])
        self.assertEqual(self.public('@'+name),[]);self.assertEqual(self.private(bid),[])
        # An authenticated browser cannot become a guest by visiting or posting
        # guest choice. It must explicitly sign out, then choose a guest alias.
        self.assertEqual(owner.get('/compte/invite?next=/start/pom').location,'/start/pom')
        with owner.session_transaction() as state:csrf=state['social_token']
        self.assertEqual(owner.post('/compte/invite',data={'token':csrf,'pseudo':name}).status_code,302)
        with owner.session_transaction() as state:self.assertEqual(state.get('handle'),'@'+name);self.assertNotIn(gi.TOKEN_KEY,state)
        self.assertEqual(owner.post('/compte/sortir',data={'token':csrf}).status_code,302)
        self.assertEqual(self.alias(owner,name).status_code,302)
        with owner.session_transaction() as state:self.assertNotIn('handle',state);self.assertIn(gi.TOKEN_KEY,state)

    def test_same_proof_two_signup_attempts_claim_once(self):
        a=self.client();self.assertEqual(self.alias(a,'race'+self.nonce).status_code,302)
        gid,_,_=self.proof(a);self.score_pom(a);before=self.private(gid)
        a.get('/compte'); b=self.clone_cookie(a)
        with a.session_transaction() as state:csrf=state['social_token']
        names=('r1'+self.nonce,'r2'+self.nonce)
        gate=Barrier(2); original=gi.lock_guest_for_claim
        def both(conn):
            gate.wait(timeout=10)
            return original(conn)
        def submit(client,name):
            return client.post('/compte/acces',data={'token':csrf,'handle':name,'password':PASSWORD,'mode':'register'})
        with patch.object(gi,'lock_guest_for_claim',both):
            with ThreadPoolExecutor(max_workers=2) as pool:
                tasks=[pool.submit(submit,c,n) for c,n in zip((a,b),names)]
                results=[task.result(timeout=30) for task in tasks]
        self.assertEqual(sorted(r.status_code for r in results),[200,409])
        winners=[n for n in names if self.account_exists(n)]
        self.assertEqual(len(winners),1)
        self.assertEqual(len(self.public('@'+winners[0])),len(before))
        self.assertEqual(self.private(gid),[])
        # A copied/stale session cannot claim or write to the already moved proof.
        with db_connection() as conn:
            self.assertEqual(conn.execute('SELECT claimed_handle FROM guest_players WHERE id=?',(gid,)).fetchone()['claimed_handle'],'@'+winners[0])

    def test_concurrent_terminal_result_is_idempotent(self):
        a=self.client();self.load_game(a)
        gid,_,_=self.proof(a)
        with a.session_transaction() as state:
            secret=state['current_game']['secret']; result_id=state['current_game']['result_id']
        b=self.clone_cookie(a); gate=Barrier(2); original=core.handle_pom
        def together(state):
            gate.wait(timeout=10);return original(state)
        with patch.object(core,'handle_pom',together):
            with ThreadPoolExecutor(max_workers=2) as pool:
                tasks=[pool.submit(c.post,'/play/pom',data={'guess':secret}) for c in (a,b)]
                self.assertEqual([t.result(timeout=30).status_code for t in tasks],[200,200])
        rows=self.private(gid);self.assertEqual(len(rows),1);self.assertEqual(rows[0]['result_id'],result_id)
        a.post('/play/pom',data={'guess':secret});self.assertEqual(self.private(gid),rows)

    def test_score_and_signup_race_is_serialized(self):
        for score_first in (True,False):
            a=self.client(); self.load_game(a)
            gid,_,_=self.proof(a)
            a.get('/compte'); b=self.clone_cookie(a)
            with a.session_transaction() as state:
                secret=state['current_game']['secret']; csrf=state['social_token']
            name=('before' if score_first else 'after')+self.nonce
            paused,other_started,release=Event(),Event(),Event()
            original_read=gi._read_guest; original_record=gi.record_score
            def hold_score_lock(conn,guest_id,lock=False):
                row=original_read(conn,guest_id,lock=lock)
                if lock and guest_id==gid and score_first and not paused.is_set():
                    paused.set();self.assertTrue(release.wait(15))
                return row
            def hold_before_score(game,points,result_id):
                if not score_first:
                    # The stale request has already authenticated and loaded its
                    # game, but does not yet hold the score/guest transaction.
                    paused.set();self.assertTrue(release.wait(15))
                return original_record(game,points,result_id)
            def signup():
                other_started.set()
                return b.post('/compte/acces',data={'token':csrf,'handle':name,'password':PASSWORD,'mode':'register'})
            def finish():return a.post('/play/pom',data={'guess':secret})
            with patch.object(gi,'_read_guest',hold_score_lock),patch.object(gi,'record_score',hold_before_score):
                with ThreadPoolExecutor(max_workers=2) as pool:
                    finishing=pool.submit(finish)
                    try:
                        self.assertTrue(paused.wait(15))
                        joining=pool.submit(signup)
                        self.assertTrue(other_started.wait(15))
                        if not score_first:
                            # No score lock held, so signup commits before the
                            # already-loaded old request tries to save a result.
                            self.assertEqual(joining.result(timeout=30).status_code,200)
                    finally:release.set()
                    self.assertEqual(finishing.result(timeout=30).status_code,200 if score_first else 409)
                    self.assertEqual(joining.result(timeout=30).status_code,200)
            self.assertEqual(self.private(gid),[])
            self.assertEqual(len(self.public('@'+name)),1 if score_first else 0)

    def test_cleanup_is_bounded_and_never_touches_historical_scores(self):
        now=gi._now();stamp=datetime.now(timezone.utc).isoformat(); marker='history'+self.nonce
        expired=[secrets.token_hex(32) for _ in range(3)]
        live=secrets.token_hex(32)
        with db_connection() as conn:
            for i,gid in enumerate(expired+[live]):
                conn.execute('INSERT INTO guest_players(id,pseudo,created_at,expires_at) VALUES (?,?,?,?)',
                    (gid,'local'+self.nonce,now-gi.RETENTION_GRACE-1000,
                     now-gi.RETENTION_GRACE-1000+i if gid!=live else now+1000))
                conn.execute('INSERT INTO guest_scores(guest_id,result_id,game,points,created_at) VALUES (?,?,?,?,?)',
                    (gid,secrets.token_hex(16),'pom',100,stamp))
            conn.execute('INSERT INTO scores(pseudo,game,points,created_at) VALUES (?,?,?,?)',(marker,'pom',73,stamp))
        historical=self.public(marker)
        with patch.object(gi,'CLEANUP_LIMIT',2):
            self.load_game(self.client())
        remaining=sum(bool(self.private(gid)) for gid in expired)
        # Other expired test fixtures may take a slot; never remove more than two.
        self.assertGreaterEqual(remaining,1)
        self.assertTrue(self.private(live));self.assertEqual(self.public(marker),historical)

    def test_expired_or_blocked_proof_cannot_rename_claim_or_play(self):
        for reason in ('expired','blocked'):
            c=self.client();name=reason+self.nonce
            self.assertEqual(self.alias(c,name).status_code,302);gid,_,_=self.proof(c);self.score_pom(c)
            before=self.private(gid)
            with db_connection() as conn:
                if reason=='expired':conn.execute('UPDATE guest_players SET expires_at=0 WHERE id=?',(gid,))
                else:conn.execute('INSERT INTO admin_blocked_pseudos(pseudo,created_at) VALUES (?,?)',(name,datetime.now(timezone.utc).isoformat()))
            try:
                self.assertEqual(self.alias(c,'other'+self.nonce).status_code,409)
                self.assertEqual(self.auth(c,'other'+self.nonce).status_code,409)
                self.assertFalse(self.account_exists('other'+self.nonce))
                self.assertIn(c.get('/profil').status_code,(302,401))
                self.assertIn(c.post('/play/pom',data={'guess':0}).status_code,(303,302,401))
                self.assertEqual(self.private(gid),before)
            finally:
                if reason=='blocked':
                    with db_connection() as conn:conn.execute('DELETE FROM admin_blocked_pseudos WHERE pseudo=?',(name,))

    def test_all_legacy_scored_games_guest_result_ids(self):
        c=self.client();self.load_game(c);gid,_,_=self.proof(c)
        for game in ('pom','pendu','vof','quiz','memory','calcul','melange','suite','pair','chrono'):
            page=self.load_game(c,game); target=page.request.path
            key='current_game' if game in ('pom','pendu','vof','quiz','memory') else 'extra_'+game
            with c.session_transaction() as state:original=dict(state[key]);rid=original['result_id']
            if game=='memory':
                board=original['memory_board']
                for symbol in dict.fromkeys(board):
                    for i,value in enumerate(board):
                        if value==symbol:self.assertEqual(c.post('/api/memory-flip',json={'index':i}).status_code,200)
            elif game=='pendu':
                for letter in set(original['word'].lower()):
                    if letter.isalpha():self.assertEqual(c.post(target,data={'letter':letter}).status_code,200)
            elif game in ('vof','quiz','calcul','suite'):
                for question in original['questions']:
                    self.assertEqual(c.post(target,data={'answer':question['answer']}).status_code,200)
            elif game=='pair':
                for number in original['numbers']:
                    self.assertEqual(c.post(target,data={'answer':'pair' if number%2==0 else 'impair'}).status_code,200)
            else:
                payload={'guess':original['secret']} if game=='pom' else {'guess':original['word']} if game=='melange' else {}
                self.assertEqual(c.post(target,data=payload).status_code,200)
            saved=[r for r in self.private(gid) if r['game']==game]
            self.assertEqual(len(saved),1,game);self.assertEqual(saved[0]['result_id'],rid)
        self.assertEqual(len(self.private(gid)),10)
        with patch.object(gi,'MAX_GUEST_RESULTS',10):
            self.load_game(c)
            with c.session_transaction() as state:secret=state['current_game']['secret']
            capped=c.post('/play/pom',data={'guess':secret})
            self.assertEqual(capped.status_code,429);self.assertIn('progression invitée est pleine',capped.text)
        self.assertEqual(len(self.private(gid)),10)

"""Explicit proof-owned guest score merge into an existing authenticated account."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from threading import Barrier, Event
import unittest
from unittest.mock import patch
from werkzeug.datastructures import MultiDict

import guest_identity as gi
import test_guest_identity as fixture
from database import db_connection


class GuestExistingMergeTests(unittest.TestCase):
    def setUp(self):
        self.h = fixture.GuestIdentityTests()
        self.h.setUp()

    def scenario(self,prefix='merge'):
        name=prefix+self.h.nonce
        # The account exists before guest entry; nickname equality confers
        # neither ownership nor access to account scores.
        account=self.h.client();self.assertEqual(self.h.auth(account,name).status_code,200)
        guest=self.h.client()
        self.assertEqual(self.h.alias(guest,name).status_code,302)
        return name,guest,account

    def choice(self,guest,name,choice='merge',**extra):
        guest.get('/compte')
        with guest.session_transaction() as state:token=state['social_token']
        return {'token':token,'handle':name,'password':fixture.PASSWORD,'mode':'login',
                'guest_login_confirm':choice,**extra}

    def assert_claim(self,gid,expected):
        with db_connection() as conn:
            row=conn.execute('SELECT claimed_handle FROM guest_players WHERE id=?',(gid,)).fetchone()
        self.assertEqual(row['claimed_handle'],expected)

    def wallet(self,handle):
        with db_connection() as conn:
            row=conn.execute('SELECT w.balance FROM account_wallets a JOIN versus_wallets w ON a.player_token=w.player_token WHERE a.handle=?',(handle,)).fetchone()
        return row['balance'] if row else None

    def test_existing_account_total_only_current_proof_and_wallet_untouched(self):
        name='merge'+self.h.nonce
        owner=self.h.client();self.assertEqual(self.h.auth(owner,name).status_code,200)
        self.h.score_pom(owner)
        guest,other=self.h.client(),self.h.client()
        for c in (guest,other):self.assertEqual(self.h.alias(c,name).status_code,302)
        gid,_,sid=self.h.proof(guest);other_id,_,_=self.h.proof(other)
        self.assertNotEqual(gid,other_id)
        for _ in range(2):self.h.score_pom(guest)
        self.h.score_pom(other)
        account='@'+name;original=self.h.public(account);points=self.h.private(gid);unrelated=self.h.private(other_id)
        self.assertEqual(len(original),1);self.assertEqual(len(points),2)
        balance=self.wallet(account);self.assertIsNotNone(balance)
        with db_connection() as conn:
            conn.execute('INSERT INTO scores(pseudo,game,points,created_at) VALUES (?,?,?,?)',(name,'pom',73,datetime.now(timezone.utc).isoformat()))
            count=conn.execute('SELECT COUNT(*) AS n FROM player_accounts').fetchone()['n']
        historical=self.h.public(name)
        data=self.choice(guest,name.upper(),next='/profil')
        stale=self.h.clone_cookie(guest)
        response=guest.post('/compte/acces',data=data)
        self.assertEqual(response.status_code,302);self.assertEqual(response.location,'/profil')
        self.assertIn('no-store',response.headers['Cache-Control'])
        with guest.session_transaction() as state:
            self.assertEqual(state.get('handle'),account);self.assertNotIn(gi.TOKEN_KEY,state);self.assertNotEqual(state.sid,sid)
        self.assert_claim(gid,account);self.assertEqual(self.h.private(gid),[]);self.assertEqual(self.h.private(other_id),unrelated)
        self.assertEqual(self.h.public(name),historical)
        expected=[(r['game'],r['points'],r['created_at']) for r in original+points]
        final=self.h.public(account)
        self.assertCountEqual([(r['game'],r['points'],r['created_at']) for r in final],expected)
        self.assertTrue(all(r['guest_owner'] is None for r in final));self.assertEqual(self.wallet(account),balance)
        with db_connection() as conn:
            self.assertEqual(conn.execute('SELECT COUNT(*) AS n FROM player_accounts').fetchone()['n'],count)
            self.assertIsNone(conn.execute('SELECT sid FROM web_sessions WHERE sid=?',(sid,)).fetchone())
        total=sum(r['points'] for r in final)
        self.assertIn(f'<span>Points cumulés</span><strong>{total}</strong>',guest.get('/profil').text)
        self.assertIn(f'<span>Points cumulés</span><strong>{total}</strong>',owner.get('/profil').text)
        self.assertEqual(stale.post('/compte/acces',data=data).status_code,403)
        self.assertEqual(self.h.public(account),final)

    def test_password_confirmation_same_alias_and_no_fallback(self):
        name,guest,owner=self.scenario()
        self.h.score_pom(guest);gid,_,sid=self.h.proof(guest);before=self.h.private(gid)
        other_name='other'+self.h.nonce;other=self.h.client();self.assertEqual(self.h.auth(other,other_name).status_code,200)
        account='@'+name;data=self.choice(guest,name)
        for bad,expected in [({**data,'password':'incorrect-password'},400),({**data,'token':'incorrect-token'},403),
                             ({**data,'handle':other_name},409),({**data,'mode':'register'},400),
                             ({k:v for k,v in data.items() if k!='guest_login_confirm'},400),
                             (MultiDict(list(data.items())+[('guest_login_confirm','1')]),400)]:
            r=guest.post('/compte/acces',data=bad);self.assertEqual(r.status_code,expected)
            self.assertEqual(self.h.private(gid),before);self.assert_claim(gid,None);self.assertEqual(self.h.public(account),[])
            self.assertEqual(self.h.public('@'+other_name),[])
            with guest.session_transaction() as state:self.assertEqual(state.sid,sid);self.assertNotIn('handle',state)
        self.assertEqual(guest.post('/compte/acces',data=data,headers={'Origin':'https://example.invalid'}).status_code,403)
        fresh=self.h.client();fresh_data=self.choice(fresh,name)
        self.assertEqual(fresh.post('/compte/acces',data=fresh_data).status_code,409)
        # The alternative is explicit and still leaves guest scores private.
        response=guest.post('/compte/acces',data={**data,'handle':other_name,'guest_login_confirm':'1'})
        self.assertEqual(response.status_code,302);self.assertEqual(self.h.private(gid),before);self.assert_claim(gid,None)
        self.assertEqual(self.h.public('@'+other_name),[])

    def test_expired_blocked_and_renamed_alias(self):
        for kind in ('expired','blocked','renamed'):
            name,guest,owner=self.scenario(kind)
            self.h.score_pom(guest);gid,_,_=self.h.proof(guest);before=self.h.private(gid);data=self.choice(guest,name)
            try:
                if kind=='expired':
                    with db_connection() as conn:conn.execute('UPDATE guest_players SET expires_at=? WHERE id=?',(gi._now()-1,gid))
                elif kind=='blocked':
                    with db_connection() as conn:conn.execute('INSERT INTO admin_blocked_pseudos(pseudo,reason,created_at) VALUES (?,?,?)',('@'+name,'fixture','2026-01-01'))
                else:
                    renamed='new'+self.h.nonce
                    self.assertEqual(self.h.alias(guest,renamed).status_code,302)
                    data=self.choice(guest,name)
                self.assertEqual(guest.post('/compte/acces',data=data).status_code,409)
                self.assert_claim(gid,None);self.assertEqual(self.h.private(gid),before);self.assertEqual(self.h.public('@'+name),[])
                if kind=='renamed':
                    account=self.h.client();self.assertEqual(self.h.auth(account,renamed).status_code,200)
                    self.assertEqual(guest.post('/compte/acces',data=self.choice(guest,renamed)).status_code,302)
                    self.assert_claim(gid,'@'+renamed);self.assertEqual(len(self.h.public('@'+renamed)),len(before))
            finally:
                if kind=='blocked':
                    with db_connection() as conn:conn.execute('DELETE FROM admin_blocked_pseudos WHERE pseudo=?',('@'+name,))

    def test_rollback_of_claim_does_not_consume_sid_or_scores(self):
        name,guest,owner=self.scenario('rollback');self.h.score_pom(guest)
        gid,_,sid=self.h.proof(guest);before=self.h.private(gid);data=self.choice(guest,name)
        original=gi.claim_guest_scores
        def fail(conn,proof,handle):
            original(conn,proof,handle)
            raise gi.GuestError('Fixture rollback')
        with patch.object(gi,'claim_guest_scores',fail):self.assertEqual(guest.post('/compte/acces',data=data).status_code,409)
        self.assert_claim(gid,None);self.assertEqual(self.h.private(gid),before);self.assertEqual(self.h.public('@'+name),[])
        with db_connection() as conn:self.assertIsNotNone(conn.execute('SELECT sid FROM web_sessions WHERE sid=?',(sid,)).fetchone())
        self.assertEqual(guest.post('/compte/acces',data=data).status_code,302)
        self.assertEqual(len(self.h.public('@'+name)),len(before));self.assert_claim(gid,'@'+name)

    def test_concurrent_merge_and_no_merge_consume_one_sid(self):
        for choices in (('merge','merge'),('merge','1')):
            name,guest,owner=self.scenario('race'+str(choices[1]=='1').lower())
            self.h.score_pom(guest);gid,_,sid=self.h.proof(guest);before=self.h.private(gid)
            data=self.choice(guest,name);other=self.h.clone_cookie(guest)
            gate=Barrier(2);original=gi.lock_guest_for_claim
            def together(conn):
                gate.wait(10);return original(conn)
            def submit(c,choice):return c.post('/compte/acces',data={**data,'guest_login_confirm':choice})
            with patch.object(gi,'lock_guest_for_claim',together):
                with ThreadPoolExecutor(max_workers=2) as pool:
                    tasks=[pool.submit(submit,c,choice) for c,choice in zip((guest,other),choices)]
                    results=[task.result(timeout=30) for task in tasks]
            self.assertEqual(sorted(r.status_code for r in results),[302,409])
            winner=choices[next(i for i,r in enumerate(results) if r.status_code==302)]
            if winner=='merge':
                self.assert_claim(gid,'@'+name);self.assertEqual(self.h.private(gid),[]);self.assertEqual(len(self.h.public('@'+name)),len(before))
            else:
                self.assert_claim(gid,None);self.assertEqual(self.h.private(gid),before);self.assertEqual(self.h.public('@'+name),[])
            loser=next(r for r in results if r.status_code==409)
            self.assertNotIn('Set-Cookie',loser.headers)
            with db_connection() as conn:self.assertIsNone(conn.execute('SELECT sid FROM web_sessions WHERE sid=?',(sid,)).fetchone())

    def test_score_race_serializes_with_existing_account_merge(self):
        for score_first in (True,False):
            name,guest,owner=self.scenario('score'+str(score_first).lower())
            self.h.load_game(guest);gid,_,_=self.h.proof(guest)
            data=self.choice(guest,name);other=self.h.clone_cookie(guest)
            with guest.session_transaction() as state:secret=state['current_game']['secret']
            paused,other_started,release=Event(),Event(),Event()
            original_read=gi._read_guest;original_record=gi.record_score
            def hold_score_lock(conn,guest_id,lock=False):
                row=original_read(conn,guest_id,lock=lock)
                if lock and guest_id==gid and score_first and not paused.is_set():
                    paused.set();self.assertTrue(release.wait(15))
                return row
            def hold_before_score(game,points,result_id):
                if not score_first:paused.set();self.assertTrue(release.wait(15))
                return original_record(game,points,result_id)
            def merge():
                other_started.set();return other.post('/compte/acces',data=data)
            with patch.object(gi,'_read_guest',hold_score_lock),patch.object(gi,'record_score',hold_before_score):
                with ThreadPoolExecutor(max_workers=2) as pool:
                    finishing=pool.submit(guest.post,'/play/pom',data={'guess':secret})
                    try:
                        self.assertTrue(paused.wait(15));joining=pool.submit(merge);self.assertTrue(other_started.wait(15))
                        if not score_first:self.assertEqual(joining.result(timeout=30).status_code,302)
                    finally:release.set()
                    self.assertEqual(finishing.result(timeout=30).status_code,200 if score_first else 409)
                    self.assertEqual(joining.result(timeout=30).status_code,302)
            self.assert_claim(gid,'@'+name);self.assertEqual(self.h.private(gid),[])
            self.assertEqual(len(self.h.public('@'+name)),1 if score_first else 0)

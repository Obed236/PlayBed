"""Concurrent challenge transitions on the real configured test database."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
import secrets
from threading import Barrier
import unittest
from unittest.mock import patch

import test_playbed
from app import versus
from database import db_connection

application = test_playbed.app.app


class VersusAtomicTests(unittest.TestCase):
    def setUp(self):
        self.names = []
        self.nonce = secrets.token_hex(4)

    def player(self, index, same=None):
        client = application.test_client()
        client.environ_base['REMOTE_ADDR'] = f'192.0.2.{230 + index}'
        client.get('/compte')
        with client.session_transaction() as state:
            token = state['social_token']
        name = same or ('vt' + self.nonce + str(index))
        if same is None:
            self.names.append(name)
        response = client.post('/compte/acces', data={
            'token':token, 'handle':name, 'password':'challenge-fixture-only',
            'mode':'login' if same else 'register',
        })
        self.assertEqual(response.status_code, 302 if same else 200)
        self.assertEqual(client.get('/affronter').status_code, 200)
        return client, name

    def balances(self):
        with db_connection() as conn:
            return {name: conn.execute('SELECT balance FROM versus_wallets WHERE pseudo=?', ('@'+name,)).fetchone()['balance']
                    for name in self.names}

    def create(self, client, stake=100):
        response = client.post('/affronter', data={'game':'pom', 'stake':stake})
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.location.startswith('/affronter/'))
        return response.location

    def simultaneous(self, first, second):
        start = Barrier(2)
        def run(action):
            start.wait(timeout=10)
            return action()
        with ThreadPoolExecutor(max_workers=2) as pool:
            tasks = [pool.submit(run, action) for action in (first, second)]
            return [task.result(timeout=30) for task in tasks]

    def both_read_initial_match(self, match_id, first, second):
        """Both HTTP requests observe the same initial unlocked match snapshot."""
        gate = Barrier(2)
        original = versus.get_match
        def read(id):
            row = original(id)
            if id == match_id:
                gate.wait(timeout=10)
            return row
        with patch.object(versus, 'get_match', read):
            return self.simultaneous(first, second)

    def test_two_acceptors_only_one_debited_and_cancel_refunds_participants(self):
        creator, owner = self.player(0)
        a, name_a = self.player(1)
        b, name_b = self.player(2)
        path = self.create(creator)
        match_id = path.rsplit('/',1)[1]
        results = self.both_read_initial_match(match_id, lambda:a.post(path+'/accepter'), lambda:b.post(path+'/accepter'))
        self.assertEqual([r.status_code for r in results], [302,302])
        match = versus.get_match(match_id)
        self.assertEqual(match['status'], 'playing')
        selected = match['opponent_name'].removeprefix('@')
        self.assertIn(selected, (name_a,name_b))
        self.assertEqual(self.balances(), {name:900 if name in (owner,selected) else 1000 for name in self.names})
        # Only the actual participants may cancel. A third party gets no refund.
        losing_client = b if selected==name_a else a
        self.assertEqual(losing_client.post(path+'/annuler').status_code,302)
        self.assertEqual(versus.get_match(match_id)['status'],'playing')
        self.assertEqual(creator.post(path+'/annuler').status_code,302)
        self.assertEqual(versus.get_match(match_id)['status'],'cancelled')
        self.assertEqual(self.balances(), {name:1000 for name in self.names})

    def test_failed_claim_rolls_back_debit_and_match_change(self):
        a, owner=self.player(0); b, opponent=self.player(1)
        path=self.create(a); match_id=path.rsplit('/',1)[1]
        # Simulate the impossible conditional-update failure after the wallet
        # debit. Both the actual SQL change and debit must roll back together.
        class FailedClaim:
            rowcount=0
        class Connection:
            def __init__(self, real): self.real=real
            def __getattr__(self,key): return getattr(self.real,key)
            def execute(self,sql,params=()):
                result=self.real.execute(sql,params)
                if 'SET opponent_token = ?' in sql: return FailedClaim()
                return result
        @contextmanager
        def wrapped():
            with db_connection() as conn: yield Connection(conn)
        with patch.object(versus,'db_connection',wrapped):
            with self.assertRaises(RuntimeError): b.post(path+'/accepter')
        match=versus.get_match(match_id)
        self.assertEqual(match['status'],'waiting')
        self.assertIsNone(match['opponent_token'])
        self.assertEqual(self.balances(),{owner:900,opponent:1000})
        b.post(path+'/accepter'); a.post(path+'/annuler')
        self.assertEqual(self.balances(),{owner:1000,opponent:1000})

    def test_double_cancel_refunds_once(self):
        a, _ = self.player(0)
        b, _ = self.player(1)
        path = self.create(a)
        self.assertEqual(b.post(path+'/accepter').status_code, 302)
        self.assertEqual(set(self.balances().values()),{900})
        match_id = path.rsplit('/',1)[1]
        results = self.both_read_initial_match(match_id, lambda:a.post(path+'/annuler'), lambda:b.post(path+'/annuler'))
        self.assertEqual([r.status_code for r in results], [302,302])
        self.assertEqual(versus.get_match(match_id)['status'],'cancelled')
        self.assertEqual(self.balances(), {name:1000 for name in self.names})
        a.post(path+'/annuler')
        self.assertEqual(self.balances(), {name:1000 for name in self.names})

    def test_two_matches_shared_wallet_cannot_overdraw(self):
        a, name_a = self.player(0)
        b, name_b = self.player(1)
        c, name_c = self.player(2)
        another, _ = self.player(3,same=name_c)
        path_a, path_b = self.create(a,1000), self.create(b,1000)
        results = self.simultaneous(lambda:c.post(path_a+'/accepter'),lambda:another.post(path_b+'/accepter'))
        self.assertEqual([r.status_code for r in results],[302,302])
        states = [versus.get_match(path.rsplit('/',1)[1])['status'] for path in (path_a,path_b)]
        self.assertEqual(sorted(states),['playing','waiting'])
        self.assertEqual(self.balances(), {name_a:0,name_b:0,name_c:0})
        self.assertTrue(any('solde=1' in r.location for r in results))
        a.post(path_a+'/annuler'); b.post(path_b+'/annuler')
        self.assertEqual(self.balances(), {name:1000 for name in self.names})

    def test_concurrent_settlement_and_expiry_are_idempotent(self):
        a, name_a = self.player(0)
        b, name_b = self.player(1)
        path=self.create(a); b.post(path+'/accepter'); match_id=path.rsplit('/',1)[1]
        # Simulate both legitimately completed scores pending settlement.
        with db_connection() as conn:
            conn.execute('UPDATE versus_matches SET creator_score=17,opponent_score=9 WHERE id=?',(match_id,))
        self.simultaneous(lambda:versus._settle_if_ready(match_id),lambda:versus._settle_if_ready(match_id))
        result=versus.get_match(match_id)
        self.assertEqual(result['status'],'finished')
        self.assertEqual(result['winner_name'],'@'+name_a)
        self.assertEqual(self.balances(),{name_a:1100,name_b:900})
        # New waiting and playing matches expire; each virtual stake returned once.
        wait=self.create(a); play=self.create(a); b.post(play+'/accepter')
        ids=[p.rsplit('/',1)[1] for p in (wait,play)]
        old=(datetime.now(timezone.utc)-timedelta(hours=73)).isoformat()
        with db_connection() as conn:
            for id in ids: conn.execute('UPDATE versus_matches SET created_at=? WHERE id=?',(old,id))
        self.simultaneous(versus.cleanup_expired_matches,versus.cleanup_expired_matches)
        self.assertEqual([versus.get_match(id)['status'] for id in ids],['cancelled','cancelled'])
        self.assertEqual(self.balances(),{name_a:1100,name_b:900})
        versus.cleanup_expired_matches()
        self.assertEqual(self.balances(),{name_a:1100,name_b:900})

    def test_failed_second_refund_rolls_back_first_credit_and_status(self):
        a, _=self.player(0); b, _=self.player(1)
        path=self.create(a); b.post(path+'/accepter'); match_id=path.rsplit('/',1)[1]
        match=versus.get_match(match_id)
        failing_token=max(match['creator_token'],match['opponent_token'])
        original=versus._change_balance
        def fail_second(conn,token,delta):
            if delta>0 and token==failing_token:
                return False
            return original(conn,token,delta)
        with patch.object(versus,'_change_balance',fail_second):
            with self.assertRaises(RuntimeError):a.post(path+'/annuler')
        self.assertEqual(versus.get_match(match_id)['status'],'playing')
        self.assertEqual(self.balances(),{name:900 for name in self.names})
        a.post(path+'/annuler')
        self.assertEqual(self.balances(),{name:1000 for name in self.names})

    def test_two_actual_rounds_finish_once(self):
        a,name_a=self.player(0); b,name_b=self.player(1)
        path=self.create(a); b.post(path+'/accepter'); match_id=path.rsplit('/',1)[1]
        answers=[]
        for client in (a,b):
            self.assertEqual(client.get(path+'/jouer',follow_redirects=True).status_code,200)
            with client.session_transaction() as state: answers.append(state['current_game']['secret'])
        results=self.simultaneous(lambda:a.post('/play/pom',data={'guess':answers[0]}),lambda:b.post('/play/pom',data={'guess':answers[1]}))
        self.assertEqual([r.status_code for r in results],[200,200])
        match=versus.get_match(match_id)
        self.assertEqual(match['status'],'finished')
        self.assertEqual(match['creator_score'],match['opponent_score'])
        self.assertIsNone(match['winner_name'])
        expected={name_a:1000+match['creator_score'],name_b:1000+match['opponent_score']}
        self.assertEqual(self.balances(),expected)
        versus._settle_if_ready(match_id)
        self.assertEqual(self.balances(),expected)

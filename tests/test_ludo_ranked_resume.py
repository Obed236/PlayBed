"""Resume links follow the actual player's finish, not only the global game end."""
import json
from pathlib import Path
import subprocess
import time
import unittest
from unittest.mock import patch

import test_account_policy as policy


class LudoRankedResumeTests(unittest.TestCase):
    serial = 0

    def account(self, name):
        client = policy.application.test_client()
        type(self).serial += 1
        client.environ_base['REMOTE_ADDR'] = f'198.18.39.{type(self).serial}'
        self.assertEqual(policy.AccountPolicyTests().auth(client,name).status_code,200)
        self.assertEqual(client.get('/ludo').status_code,200)
        return client

    def form(self,client,endpoint,**data):
        with client.session_transaction() as state:token=state['ludo_token']
        return client.post('/ludo/'+endpoint,data={'token':token,**data})

    def action(self,client,path,action,**data):
        current=client.get(path).json
        with client.session_transaction() as state:token=state['ludo_token']
        return client.post(path,json={'action':action,'revision':current['revision'],**data},headers={'X-Ludo-Token':token})

    def assert_resume(self,client,room,visible,*,lobby=False):
        for path,text in (('/', 'Reprendre le Ludo'),('/ludo','Reprendre ma partie en cours')):
            response=client.get(path)
            self.assertEqual(response.status_code,200)
            self.assertEqual(text in response.text,visible,(path,text))
            self.assertEqual('data-ludo-resume' in response.text,visible)
            self.assertEqual('js/ludo-resume.js' in response.text,visible)
            self.assertIn('no-store',response.headers['Cache-Control'])
        response=client.get('/ludo/reprendre')
        self.assertEqual(response.status_code,302)
        self.assertEqual(response.location,room if visible or lobby else '/ludo')
        self.assertIn('no-store',response.headers['Cache-Control'])

    def run_ranked_match(self,seats):
        clients=[self.account(f'rank{seats}seat{i}') for i in range(seats)]
        host=clients[0]
        response=self.form(host,'create',mode='online',capacity=seats)
        self.assertEqual(response.status_code,302);room=response.location;code=room.rsplit('/',1)[1];path=room+'/state'
        self.addCleanup(self.remove_room,code)
        for client in clients[1:]:self.assertEqual(self.form(client,'join',code=code).status_code,302)
        for client in clients:self.assert_resume(client,room,False,lobby=True)
        with patch('ludo_routes.START_DELAY',0):self.assertEqual(self.action(host,path,'start').status_code,200)
        for client in clients:self.assert_resume(client,room,True)
        # Seed a valid late-game position, then perform every final move through
        # the real server rules, revision and token guards. Nobody is pre-ranked.
        with policy.db_connection() as conn:
            data=json.loads(conn.execute('SELECT state FROM ludo_rooms WHERE code=?',(code,)).fetchone()['state'])
            finish=56
            data['game'].update(pieces=[[finish,finish,finish,finish-1] for _ in clients],turn=0,die=1,winner=None,ranking=[])
            conn.execute('UPDATE ludo_rooms SET state=? WHERE code=?',(json.dumps(data),code))
            scores=conn.execute('SELECT COUNT(*) AS n FROM scores').fetchone()['n']
        for rank,client in enumerate(clients[:-1],1):
            if rank==1:
                result=self.action(client,path,'move',piece=3)
            else:
                with patch('ludo_engine.randbelow',return_value=0):result=self.action(client,path,'roll')
            self.assertEqual(result.status_code,200,result.json)
            expected=list(range(rank));complete=rank==seats-1
            self.assertEqual(result.json['ranking'],list(range(seats)) if complete else expected)
            self.assertEqual(result.json['winner'],0 if complete else None)
            self.assertEqual(result.json['pieces'][rank-1],[finish]*4)
            self.assertTrue(any(event.get('rank')==rank for event in result.json['events']))
            with policy.db_connection() as conn:
                snapshot=conn.execute('SELECT state,expires_at FROM ludo_rooms WHERE code=?',(code,)).fetchone()
                before=(snapshot['state'],snapshot['expires_at'])
            for i,participant in enumerate(clients):
                active=not complete and i>=rank
                self.assert_resume(participant,room,active)
                spectator=participant.get(room);self.assertEqual(spectator.status_code,200)
                self.assertNotIn('js/ludo-resume.js',spectator.text)
                self.assert_resume(participant,room,active)
                if not active:
                    self.assertFalse(participant.get(path).json['can_play'])
                with participant.session_transaction() as state:self.assertEqual(state.get('ludo_last_room'),code)
            # Read-only menu/spectator requests cannot alter room, ranking or scores.
            with policy.db_connection() as conn:
                after=conn.execute('SELECT state,expires_at FROM ludo_rooms WHERE code=?',(code,)).fetchone()
                self.assertEqual((after['state'],after['expires_at']),before)
                self.assertEqual(conn.execute('SELECT COUNT(*) AS n FROM scores').fetchone()['n'],scores)
            if rank==1:
                # Older serialized match without ranking still records completed pawns.
                legacy=json.loads(before[0]);legacy['game'].pop('ranking')
                with policy.db_connection() as conn:conn.execute('UPDATE ludo_rooms SET state=? WHERE code=?',(json.dumps(legacy),code))
                try:
                    self.assert_resume(host,room,False)
                    self.assert_resume(clients[1],room,True)
                finally:
                    with policy.db_connection() as conn:conn.execute('UPDATE ludo_rooms SET state=? WHERE code=?',(before[0],code))
        with patch('ludo_routes.START_DELAY',0):new=self.action(host,path,'rematch')
        self.assertEqual(new.status_code,200);self.assertEqual(new.json['ranking'],[]);self.assertIsNone(new.json['winner'])
        self.assertEqual(new.json['pieces'],[[-1]*4 for _ in clients])
        for participant in clients:self.assert_resume(participant,room,True)
        # A wrong account with a stale room pointer cannot gain membership.
        outsider=self.account(f'rank{seats}outsider')
        with outsider.session_transaction() as state:state['ludo_last_room']=code
        self.assert_resume(outsider,room,False)
        with outsider.session_transaction() as state:self.assertNotIn('ludo_last_room',state)
        self.assertEqual(outsider.get(path).status_code,403)
        # Expiration removes only the pointer, not a room/game/score record.
        with policy.db_connection() as conn:conn.execute('UPDATE ludo_rooms SET expires_at=? WHERE code=?',(int(time.time())-1,code))
        self.assert_resume(host,room,False)
        with host.session_transaction() as state:self.assertNotIn('ludo_last_room',state)
        with policy.db_connection() as conn:self.assertIsNotNone(conn.execute('SELECT code FROM ludo_rooms WHERE code=?',(code,)).fetchone())
        # Removed room is also not resumable for a participant with its old pointer.
        self.remove_room(code)
        self.assert_resume(clients[1],room,False)
        with clients[1].session_transaction() as state:self.assertNotIn('ludo_last_room',state)

    def remove_room(self,code):
        with policy.db_connection() as conn:conn.execute('DELETE FROM ludo_rooms WHERE code=?',(code,))

    def test_three_seat_finish_and_rematch(self):
        self.run_ranked_match(3)

    def test_four_seat_finish_and_rematch(self):
        self.run_ranked_match(4)

    def test_bfcache_handler_uses_only_resume_documents(self):
        subprocess.run(['node',str(Path(__file__).with_name('ludo_resume_dom.cjs'))],check=True,timeout=10)

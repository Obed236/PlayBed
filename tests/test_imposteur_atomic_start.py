"""Private-room start and admission must serialize, including verified guests."""
from concurrent.futures import ThreadPoolExecutor
from threading import Event
from random import sample
from unittest import TestCase
from unittest.mock import patch

import test_guest_group_modes
from database import db_connection
import guest_identity


class ImposteurAtomicStart(TestCase):
    def make_room(self):
        helper=test_guest_group_modes.GuestGroupModes()
        host,_=helper.fresh('/imposteur/creer')
        made=helper.write(host,'/imposteur/creer',visibility='private',max_players=4,impostor_count=1)
        self.assertEqual(made.status_code,302)
        path=made.location;code=path.rsplit('/',1)[1]
        self.clients=[host]
        for _ in range(2):
            guest,_=helper.fresh('/imposteur')
            self.assertEqual(helper.write(guest,'/imposteur/rejoindre',code=code).location,path)
            self.clients.append(guest)
        return helper,host,path,code

    def snapshot(self,code):
        with db_connection() as conn:
            room=dict(conn.execute('SELECT status,round_no,secret_word,category,winner,result_message,updated_at,match_nonce,created_at FROM im_rooms WHERE code=?',(code,)).fetchone())
            seats=[dict(p) for p in conn.execute('SELECT player_token,role,alive,player_order FROM im_players WHERE room_code=? ORDER BY player_order',(code,)).fetchall()]
        return room,seats

    def test_join_cannot_enter_between_role_snapshot_and_committed_start(self):
        helper,host,path,code=self.make_room()
        entrant,_=helper.fresh('/imposteur')
        joining=Event();joined=Event()
        def join():
            joining.set()
            try:return helper.write(entrant,'/imposteur/rejoindre',code=code)
            finally:joined.set()
        with ThreadPoolExecutor(max_workers=1) as pool:
            future=None
            def during_role_selection(population,k):
                nonlocal future
                self.assertEqual(len(population),3)
                future=pool.submit(join)
                self.assertTrue(joining.wait(5))
                # Give the concurrent admission an opportunity to complete.
                # It must wait on the transaction, not insert an unassigned
                # seat. On the old implementation this join succeeds.
                self.assertFalse(joined.wait(.4))
                return sample(population,k)
            with patch('imposteur.rooms.sample',side_effect=during_role_selection):
                started=helper.write(host,path+'/demarrer')
            self.assertEqual(started.status_code,302)
            self.assertIsNotNone(future)
            admission=future.result(timeout=10)
        self.assertNotEqual(admission.location,path)
        with entrant.session_transaction() as state:
            self.assertNotIn(code,state.get('im_memberships',{}))
        room,seats=self.snapshot(code)
        self.assertEqual(room['status'],'playing')
        self.assertEqual(len(seats),3)
        self.assertCountEqual([p['role'] for p in seats],['citizen','impostor','citizen'])
        self.assertEqual([p['player_order'] for p in seats],[0,1,2])
        self.assertEqual(entrant.get(path+'/etat').status_code,404)

    def test_start_replay_preserves_secret_turn_and_order(self):
        helper,host,path,code=self.make_room()
        self.assertEqual(helper.write(host,path+'/demarrer').status_code,302)
        before=self.snapshot(code)
        # Repeated start cannot rerun the role/order randomizer, rewrite
        # timestamps or move the first speaker.
        with patch('imposteur.rooms.build_role_safe_order',side_effect=AssertionError('replayed launch')):
            self.assertEqual(helper.write(host,path+'/demarrer').status_code,302)
        self.assertEqual(self.snapshot(code),before)

    def test_failure_after_role_updates_rolls_back_waiting_room(self):
        helper,host,path,code=self.make_room()
        before=self.snapshot(code)
        with patch('imposteur.rooms._now',side_effect=RuntimeError('synthetic rollback')):
            with self.assertRaises(RuntimeError):
                helper.write(host,path+'/demarrer')
        self.assertEqual(self.snapshot(code),before)
        self.assertEqual(helper.write(host,path+'/demarrer').status_code,302)
        self.assertEqual(self.snapshot(code)[0]['status'],'playing')

    def all_room_data(self,code):
        with db_connection() as conn:
            return {table:[dict(r) for r in conn.execute(
                f"SELECT * FROM {table} WHERE {'code' if table=='im_rooms' else 'room_code'}=?",(code,)).fetchall()]
                for table in ('im_rooms','im_players','im_clues','im_votes','im_messages')}

    def seat_clients(self,code):
        result={}
        for client in self.clients:
            with client.session_transaction() as state:
                result[state['im_memberships'][code]]=client
        return result

    def revoke_between_guard_and_mutation(self,helper,actor,code,path,endpoint,**data):
        # The real global guard already accepted the active guest. Simulate a
        # concurrent committed claim before the endpoint acquires its lock;
        # the endpoint must reread the proof, not trust the request cache.
        from test_guest_group_modes import app
        original=app.view_functions[endpoint]
        observed=[]
        def interleave(**kwargs):
            guest=guest_identity.current_guest()
            self.assertIsNotNone(guest)
            with db_connection() as conn:
                conn.execute("UPDATE guest_players SET claimed_handle=? WHERE id=?",('@synthetic_claimed',guest['id']))
            observed.append(guest['id'])
            return original(**kwargs)
        before=self.all_room_data(code)
        with patch.dict(app.view_functions,{endpoint:interleave}):
            rejected=helper.write(actor,path,**data)
        self.assertEqual(len(observed),1)
        self.assertEqual(rejected.status_code,403)
        self.assertEqual(self.all_room_data(code),before)

    def test_consumed_proof_cannot_write_clue_vote_replay_or_chat(self):
        for action in ('indice','vote','rejouer','chat','quitter','fermer'):
            with self.subTest(action=action):
                helper,host,path,code=self.make_room()
                self.assertEqual(helper.write(host,path+'/demarrer').status_code,302)
                seats=self.snapshot(code)[1]
                clients=self.seat_clients(code)
                endpoint={'indice':'im_clue','vote':'im_vote','rejouer':'im_replay','chat':'im_chat','quitter':'im_leave','fermer':'im_close'}[action]
                actor=host;fields={}
                if action=='indice':
                    actor=clients[seats[0]['player_token']];fields={'clue':'Indice fictif'}
                elif action in ('vote','rejouer'):
                    for index,seat in enumerate(seats):
                        self.assertEqual(helper.write(clients[seat['player_token']],path+'/indice',clue='Indice fictif '+str(index)).status_code,302)
                    self.assertEqual(self.snapshot(code)[0]['status'],'voting')
                    impostor=next(p['player_token'] for p in seats if p['role']=='impostor')
                    citizen=next(p['player_token'] for p in seats if p['role']=='citizen')
                    if action=='vote':
                        actor=clients[citizen];fields={'target':impostor}
                    else:
                        for seat in seats:
                            token=seat['player_token']
                            self.assertEqual(helper.write(clients[token],path+'/vote',target=citizen if token==impostor else impostor).status_code,302)
                        self.assertEqual(self.snapshot(code)[0]['status'],'finished')
                elif action=='chat':
                    fields={'message':'Message fictif'}
                self.revoke_between_guard_and_mutation(helper,actor,code,path+'/'+action,endpoint,**fields)

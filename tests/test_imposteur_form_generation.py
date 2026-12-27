"""Old HTML forms cannot act in another round or match; speech order is private."""
from itertools import permutations
from concurrent.futures import ThreadPoolExecutor
from unittest import TestCase

import test_guest_group_modes
from database import db_connection
from imposteur.rooms import build_role_safe_order


class ImposteurForms(TestCase):
    def room(self):
        helper=test_guest_group_modes.GuestGroupModes()
        host,_=helper.fresh('/imposteur/creer')
        made=helper.write(host,'/imposteur/creer',visibility='private',max_players=3,impostor_count=1)
        self.assertEqual(made.status_code,302)
        path=made.location;code=path.rsplit('/',1)[1]
        clients=[host]
        for _ in range(2):
            guest,_=helper.fresh('/imposteur')
            self.assertEqual(helper.write(guest,'/imposteur/rejoindre',code=code).location,path)
            clients.append(guest)
        seats={}
        for client in clients:
            with client.session_transaction() as state:
                seats[state['im_memberships'][code]]=client
        return helper,host,path,code,seats

    def snapshot(self,code):
        with db_connection() as conn:
            return {table:[dict(r) for r in conn.execute(
                f"SELECT * FROM {table} WHERE {'code' if table=='im_rooms' else 'room_code'}=?",(code,)).fetchall()]
                for table in ('im_rooms','im_players','im_clues','im_votes')}

    def order(self,code):
        return sorted(self.snapshot(code)['im_players'],key=lambda p:p['player_order'])

    def marker(self,helper,c,path):
        marker=helper.im_marker(c,path)
        self.assertIsNotNone(marker)
        self.assertRegex(marker,r'^[0-9a-f]{64}$')
        return marker

    def clues(self,helper,path,code,seats):
        markers={}
        for n,p in enumerate(self.order(code)):
            token=p['player_token'];client=seats[token]
            marker=self.marker(helper,client,path+'/indice')
            markers[token]=marker
            self.assertEqual(helper.write(client,path+'/indice',im_turn=marker,clue='Indice fictif '+str(n)).status_code,302)
        self.assertEqual(self.snapshot(code)['im_rooms'][0]['status'],'voting')
        return markers

    def vote_markers(self,helper,path,seats):
        return {token:self.marker(helper,client,path+'/vote') for token,client in seats.items()}

    def finish(self,helper,path,code,seats,markers=None):
        markers=markers or self.vote_markers(helper,path,seats)
        impostor=next(p['player_token'] for p in self.order(code) if p['role']=='impostor')
        citizen=next(p['player_token'] for p in self.order(code) if p['role']=='citizen')
        for token,client in seats.items():
            self.assertEqual(helper.write(client,path+'/vote',im_turn=markers[token],target=citizen if token==impostor else impostor).status_code,302)
        self.assertEqual(self.snapshot(code)['im_rooms'][0]['status'],'finished')

    def test_room_layout_preserves_membership_forms_and_hides_active_invite(self):
        helper,host,path,code,seats=self.room()
        page=host.get(path)
        self.assertIn('data-im-phase="waiting"',page.text)
        self.assertIn('class="im-code">'+code+'</strong>',page.text)
        self.assertIn('data-invite-path="'+path+'"',page.text)
        self.assertEqual(page.text.count('id="im-copy-link"'),1)
        self.assertIn('3/3 joueurs',page.text)
        self.assertNotIn('class="im-role',page.text)
        self.assertIn('Lancer la partie',page.text)
        for client in seats.values():
            if client is not host:
                self.assertNotIn('Lancer la partie',client.get(path).text)
        self.assertEqual(helper.write(host,path+'/demarrer').status_code,302)
        for player in self.order(code):
            client=seats[player['player_token']]
            page=client.get(path)
            self.assertIn('data-im-phase="playing"',page.text)
            self.assertNotIn('id="im-copy-link"',page.text)
            self.assertNotIn('class="im-code"',page.text)
            self.assertIn('class="im-role '+player['role']+'"',page.text)
            self.assertIn('id="clue"',page.text)
            self.assertIn('id="im-chat-input"',page.text)
            self.assertIn('action="'+path+'/quitter"',page.text)
            self.assertIsNotNone(helper.im_marker(client,path+'/indice'))
        self.clues(helper,path,code,seats)
        self.assertIn('data-im-phase="voting"',host.get(path).text)
        self.assertNotIn('id="im-copy-link"',host.get(path).text)
        self.finish(helper,path,code,seats)
        page=host.get(path)
        self.assertIn('data-im-phase="finished"',page.text)
        self.assertIn('Rôles révélés',page.text)
        self.assertNotIn('id="im-copy-link"',page.text)
        self.assertIsNotNone(helper.im_marker(host,path+'/rejouer'))

    def test_round_and_match_replays_fail_without_invalidating_other_votes(self):
        helper,host,path,code,seats=self.room()
        initial=self.snapshot(code)['im_rooms'][0]
        old_start=self.marker(helper,host,path+'/demarrer')
        self.assertEqual(helper.write(host,path+'/demarrer',im_turn=old_start).status_code,302)
        match1=self.snapshot(code)['im_rooms'][0]
        self.assertNotIn(match1['match_nonce'],host.get(path).text)
        self.assertNotEqual(match1['match_nonce'],initial['match_nonce'])
        self.assertEqual(match1['created_at'],initial['created_at'])
        first=self.order(code)[0]['player_token']
        before=self.snapshot(code)
        helper.write(seats[first],path+'/indice',im_turn='',clue='Sans marqueur')
        self.assertEqual(self.snapshot(code),before)
        old_clues=self.clues(helper,path,code,seats)
        old_votes=self.vote_markers(helper,path,seats)
        state=self.snapshot(code)
        token,client=next(iter(seats.items()))
        wrong=next(v for k,v in old_votes.items() if k!=token)
        helper.write(client,path+'/vote',im_turn=wrong,target='skip')
        self.assertEqual(self.snapshot(code),state)
        # Each independent vote remains valid after another vote or chat.
        entries=list(seats.items())
        token,client=entries[0]
        self.assertEqual(helper.write(client,path+'/vote',im_turn=old_votes[token],target='skip').status_code,302)
        self.assertEqual(helper.write(entries[1][1],path+'/chat',message='Message fictif').status_code,302)
        def cast(entry):
            token,client=entry
            return helper.write(client,path+'/vote',im_turn=old_votes[token],target='skip').status_code
        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(list(pool.map(cast,entries[1:])),[302,302])
        state=self.snapshot(code)
        self.assertEqual(state['im_rooms'][0]['round_no'],2)
        self.assertEqual(len(state['im_votes']),3)
        first=self.order(code)[0]['player_token']
        helper.write(seats[first],path+'/indice',im_turn=old_clues[first],clue='Vieux indice fictif')
        self.assertEqual(self.snapshot(code),state)
        self.clues(helper,path,code,seats)
        state=self.snapshot(code)
        for token,client in seats.items():
            helper.write(client,path+'/vote',im_turn=old_votes[token],target='skip')
        self.assertEqual(self.snapshot(code),state)
        self.finish(helper,path,code,seats)
        old_replay=self.marker(helper,host,path+'/rejouer')
        self.assertEqual(helper.write(host,path+'/rejouer',im_turn=old_replay).status_code,302)
        waiting=self.snapshot(code)
        helper.write(host,path+'/demarrer',im_turn=old_start)
        self.assertEqual(self.snapshot(code),waiting)
        self.assertEqual(helper.write(host,path+'/demarrer').status_code,302)
        match2=self.snapshot(code)
        self.assertEqual(match2['im_rooms'][0]['round_no'],1)
        self.assertNotEqual(match2['im_rooms'][0]['match_nonce'],match1['match_nonce'])
        self.assertEqual(match2['im_rooms'][0]['created_at'],initial['created_at'])
        first=self.order(code)[0]['player_token']
        helper.write(seats[first],path+'/indice',im_turn=old_clues[first],clue='Vieux indice de revanche')
        self.assertEqual(self.snapshot(code),match2)
        self.clues(helper,path,code,seats)
        state=self.snapshot(code)
        for token,client in seats.items():
            helper.write(client,path+'/vote',im_turn=old_votes[token],target='skip')
        self.assertEqual(self.snapshot(code),state)
        self.finish(helper,path,code,seats)
        finished=self.snapshot(code)
        helper.write(host,path+'/rejouer',im_turn=old_replay)
        self.assertEqual(self.snapshot(code),finished)

    def test_legacy_active_room_without_nonce_can_finish(self):
        helper,host,path,code,seats=self.room()
        self.assertEqual(helper.write(host,path+'/demarrer').status_code,302)
        with db_connection() as conn:
            conn.execute('UPDATE im_rooms SET match_nonce=NULL WHERE code=?',(code,))
        before=self.snapshot(code)['im_rooms'][0]
        self.clues(helper,path,code,seats)
        self.finish(helper,path,code,seats)
        self.assertIsNone(self.snapshot(code)['im_rooms'][0]['match_nonce'])
        self.assertEqual(helper.write(host,path+'/rejouer').status_code,302)
        after=self.snapshot(code)['im_rooms'][0]
        self.assertIsNotNone(after['match_nonce'])
        self.assertEqual(after['created_at'],before['created_at'])

    def test_speaking_order_never_depends_on_role(self):
        class FixedOrder:
            def __init__(self,indices):self.indices=indices
            def shuffle(self,items):items[:]=[items[i] for i in self.indices]
        players=[dict(player_token=str(i),role='citizen',alive=1) for i in range(3)]
        positions=set()
        for perm in permutations(range(3)):
            for impostor in range(3):
                for i,p in enumerate(players):p['role']='impostor' if i==impostor else 'citizen'
                result=build_role_safe_order(players,FixedOrder(perm))
                self.assertEqual([int(p['player_token']) for p in result],list(perm))
                positions.add(next(i for i,p in enumerate(result) if p['role']=='impostor'))
        self.assertEqual(positions,{0,1,2})

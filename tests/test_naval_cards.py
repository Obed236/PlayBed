import json
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
from flask import Flask
import database
from naval_cards import (random_fleet,ship_cells,naval_reset,naval_shot,bot_target,
                         card_reset,card_move,legal_card,register_naval_cards,NAVAL_CARDS_CONTENT)

class NavalRules(unittest.TestCase):
    def test_fleet_and_victory(self):
        for _ in range(25):
            f=random_fleet()
            self.assertEqual(list(map(len,f)),[5,4,3,3,2])
            self.assertEqual(len(set(sum(f,[]))),17)
            self.assertTrue(all(0<=c<100 for s in f for c in s))
        self.assertEqual(ship_cells(9,2,False),[])
        room=dict(players=[{},{}],wins=[0,0]);naval_reset(room);room["phase"]="play"
        for cell in sum(room["fleets"][1],[]): naval_shot(room,0,cell)
        self.assertEqual(room["winner"],0)
        self.assertEqual(room["wins"],[1,0])
        with self.assertRaises(ValueError): naval_shot(room,0,cell)
    def test_bot_targets_neighbors(self):
        room=dict(players=[{},{}],wins=[0,0]);naval_reset(room)
        cell=room["fleets"][0][0][0];naval_shot(room,1,cell)
        target=bot_target(room,1)
        self.assertEqual(sum(abs(a-b) for a,b in zip(divmod(cell,10),divmod(target,10))),1)
    def test_card_rules_and_recycle(self):
        room=dict(players=[{},{}],wins=[0,0]);card_reset(room)
        all_cards=room["deck"]+room["discard"]+sum(room["hands"],[])
        self.assertEqual(sorted(all_cards),list(range(52)))
        room.update(hands=[[7,1],[13,21]],deck=[],discard=[23,0],suit=0)
        self.assertTrue(legal_card(room,7))
        with self.assertRaises(ValueError):card_move(room,0,7)
        card_move(room,0,7,2)
        self.assertEqual(room["suit"],2)
        self.assertEqual(room["hands"][0],[1])
        card_move(room,1,draw=True)
        self.assertEqual(len(room["hands"][1]),3)
        room.update(suit=0)
        card_move(room,0,1)
        self.assertEqual(room["winner"],0)

    def test_empty_deck_documented_fallback_and_tie(self):
        for counts,winner in (([10,20,21],0),([17,17,17],-1)):
            cards=list(range(1,52));hands=[]
            for n in counts:hands.append(cards[:n]);cards=cards[n:]
            room=dict(players=[{}, {}, {}],wins=[0,0,0],hands=hands,deck=[],discard=[0],
                      suit=0,phase="play",turn=0,winner=None,passes=0,last=None)
            for seat in range(3):card_move(room,seat,draw=True)
            self.assertEqual(room["phase"],"end")
            self.assertEqual(room["winner"],winner)
            self.assertEqual(room["wins"],[1,0,0] if winner==0 else [0,0,0])
            self.assertEqual(list(map(len,room["hands"])),counts)
        rules=" ".join(NAVAL_CARDS_CONTENT["huit-americain"]["rules"])
        self.assertIn("main la plus courte",rules)
        self.assertIn("manche est nulle",rules)

class NavalAPI(unittest.TestCase):
    def setUp(self):
        # This standalone Flask fixture intentionally bypasses the production
        # identity gate to exercise historic engine and privacy assertions.
        import native_room_identity
        from legacy_identity_fixture import _legacy_native_room_identity
        identity_fixture=patch.object(native_room_identity,"identity",_legacy_native_room_identity)
        identity_fixture.start();self.addCleanup(identity_fixture.stop)

        self.app=Flask(__name__);self.app.secret_key='naval-test';register_naval_cards(self.app)
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        p=patch.multiple(database,DB_PATH=Path(self.tmp.name)/'test.db',USE_POSTGRES=False);p.start();self.addCleanup(p.stop)
        database.init_db()
        self.a=self.client('Ami A');self.b=self.client('Ami B');self.c=self.client('Ami C')
    def client(self,name):
        c=self.app.test_client()
        with c.session_transaction() as s:s.update(pseudo=name,naval_token='test')
        return c
    def post(self,c,game,**data):
        return c.post('/api/naval-cards/'+game,json=data,headers={'X-Naval-Token':'test'})
    def get(self,c,g,code):
        return c.get('/api/naval-cards/'+g+'?code='+code)
    def test_naval_private(self):
        g='bataille-navale'; r=self.post(self.a,g,action='create',mode='online').json;code=r['code']
        self.assertRegex(code,r'^\d{5}$')
        self.assertEqual(self.get(self.c,g,code).status_code,404)
        b=self.post(self.b,g,action='join',code=code).json
        a=self.get(self.a,g,code).json
        self.assertNotIn('enemy_fleet',a)
        self.assertNotIn('fleets',b)
        self.assertEqual(self.post(self.c,g,action='join',code=code).status_code,404)
        a=self.post(self.a,g,action='ready',code=code,revision=a['revision']).json
        b=self.get(self.b,g,code).json
        b=self.post(self.b,g,action='ready',code=code,revision=b['revision']).json
        self.assertEqual(b['phase'],'play')
        self.assertEqual(self.post(self.b,g,action='shot',code=code,cell=0,revision=b['revision']).status_code,400)
        a=self.get(self.a,g,code).json
        a=self.post(self.a,g,action='shot',code=code,cell=0,revision=a['revision']).json
        b=self.get(self.b,g,code).json
        self.assertEqual(b['incoming'],[0]);self.assertEqual(a['turn'],1)
        self.assertEqual(self.post(self.a,g,action='shot',code=code,cell=1,revision=a['revision']-1).status_code,409)
    def test_naval_hits_are_independent_of_secret_fleet_order(self):
        g="bataille-navale"
        created=self.post(self.a,g,action="create",mode="online").json
        code=created["code"]
        self.assertEqual(self.post(self.b,g,action="join",code=code).status_code,200)
        # Both hidden fleets are legal; the same two shots touch two ships
        # without sinking either. Only the secret order of the ships differs.
        fleets=(
            [[10,11,12,13,14],[80,81,82,83],[20,21,22],[30,31,32],[40,41]],
            [[80,81,82,83,84],[10,11,12,13],[20,21,22],[30,31,32],[40,41]],
        )
        with database.db_connection() as conn:
            room=json.loads(conn.execute("SELECT state FROM strategy_rooms WHERE code=?",(code,)).fetchone()["state"])
            room.update(phase="play",placed=[True,True],turn=1,last={"seat":0,"cell":80,"result":"touché"})
            room["shots"][0]=[80,10]
        views=[]
        for fleet in fleets:
            self.assertEqual(list(map(len,fleet)),[5,4,3,3,2])
            self.assertEqual(len(set(sum(fleet,[]))),17)
            room["fleets"][1]=fleet
            with database.db_connection() as conn:
                conn.execute("UPDATE strategy_rooms SET state=? WHERE code=?",(json.dumps(room),code))
            view=self.get(self.a,g,code)
            self.assertEqual(view.status_code,200)
            views.append(view.json)
        self.assertEqual(views[0]["hits"],[10,80])
        self.assertEqual(views[0]["sunk"],[])
        self.assertNotIn("enemy_fleet",views[0])
        self.assertEqual(views[0],views[1])

    def test_cards_private_four_and_local(self):
        g='huit-americain';a=self.post(self.a,g,action='create',mode='online',capacity=4).json;code=a['code']
        d=self.client('Ami D')
        for c in [self.b,self.c,d]:self.assertEqual(self.post(c,g,action='join',code=code).status_code,200)
        a=self.get(self.a,g,code).json
        a=self.post(self.a,g,action='start',code=code,revision=a['revision']).json
        b=self.get(self.b,g,code).json
        self.assertEqual(a['counts'],[7]*4);self.assertEqual(len(set(a['hand'])&set(b['hand'])),0)
        self.assertNotIn('hands',a);self.assertNotIn('deck',a)
        self.assertEqual(self.post(self.b,g,action='draw',code=code,revision=b['revision']).status_code,400)
        a=self.post(self.a,g,action='draw',code=code,revision=a['revision']).json;self.assertEqual(a['turn'],1)
        s=self.post(self.a,g,action='create',mode='local',capacity=3).json
        s=self.post(self.a,g,action='draw',code=s['code'],revision=s['revision']).json
        self.assertEqual(s['hand_seat'],1)


class NavalCardsDOM(unittest.TestCase):
    def test_choice_resume_and_revenge(self):
        subprocess.run(["node",str(Path(__file__).with_name("naval_cards_dom.cjs"))],
                       check=True,timeout=15)

import os
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from flask import Flask
import classics_chess as c
import classics_draughts as d


def position(fen):
    rows,side,rights,ep,half,_=fen.split()
    board=[]
    for row in rows.split('/'):
        for p in row:
            board.extend(['']*int(p) if p.isdigit() else [p])
    state=dict(board=board,turn=1 if side=='w' else 2,rights='' if rights=='-' else rights,
               ep=None if ep=='-' else (8-int(ep[1]))*8+ord(ep[0])-97,halfmove=int(half),last=None,history={})
    state['history'][c.position_key(state)]=1
    return state


class ChessRules(unittest.TestCase):
    def test_perft(self):
        def perft(s,depth):
            if depth==0:return 1
            return sum(perft(c.raw_apply(s,m),depth-1) for m in c.legal(s))
        self.assertEqual([perft(c.new(),n) for n in (1,2,3)],[20,400,8902])
        special=position('r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1')
        self.assertEqual([perft(special,n) for n in (1,2)],[48,2039])

    def test_castling_and_pin(self):
        s=position('r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1')
        self.assertIn([60,62],c.legal(s));self.assertIn([60,58],c.legal(s))
        nxt=c.play(s,[60,62])
        self.assertEqual((nxt['board'][62],nxt['board'][61]),('K','R'))
        self.assertEqual(nxt['rights'],'kq')
        s=position('4kr2/8/8/8/8/8/8/R3K2R w KQ - 0 1')
        self.assertNotIn([60,62],c.legal(s));self.assertIn([60,58],c.legal(s))
        p=position('4r1k1/8/8/8/8/8/4R3/4K3 w - - 0 1')
        self.assertNotIn([52,51],c.legal(p))

    def test_en_passant_and_promotion(self):
        s=position('4k3/8/8/3pP3/8/8/8/4K3 w - d6 0 1')
        out=c.play(s,[28,19])
        self.assertEqual(out['board'][27],'');self.assertEqual(out['board'][19],'P')
        pinned=position('4r1k1/8/8/3pP3/8/8/8/4K3 w - d6 0 1')
        self.assertNotIn([28,19],c.legal(pinned))
        prom=position('4k3/P7/8/8/8/8/8/4K3 w - - 0 1')
        self.assertEqual({m[2] for m in c.legal(prom) if m[:2]==[8,0]},{'q','r','b','n'})
        self.assertEqual(c.play(prom,[8,0,'n'])['board'][0],'N')

    def test_mate_draw_repeat_and_ai(self):
        s=c.new()
        for m in ([53,45],[12,28],[54,38],[3,39]):s=c.play(s,m)
        self.assertEqual(c.result(s),(2,'Échec et mat'))
        pat=position('7k/5Q2/6K1/8/8/8/8/8 b - - 0 1')
        self.assertEqual(c.result(pat),(0,'Pat'))
        self.assertEqual(c.result(position('4k3/8/8/8/8/8/8/4K3 w - - 0 1'))[0],0)
        s=c.new()
        for _ in range(2):
            for m in ([62,45],[6,21],[45,62],[21,6]):s=c.play(s,m)
        self.assertTrue(c.claimable(s));self.assertEqual(c.result(s)[0],None)
        for _ in range(2):
            for m in ([62,45],[6,21],[45,62],[21,6]):s=c.play(s,m)
        self.assertEqual(c.result(s)[0],0)
        s=position('4k3/8/8/8/8/8/8/R3K3 w - - 150 1')
        self.assertEqual(c.result(s)[0],0)
        fresh=c.new();self.assertIn(c.ai(fresh,'difficile'),c.legal(fresh))


class DraughtsRules(unittest.TestCase):
    def pos(self,pieces):
        s=d.new();s['board']=[0]*100
        for i,v in pieces.items():s['board'][i]=v
        s['history']={d.key(s):1};return s
    def test_maximum_and_backward_capture(self):
        s=self.pos({61:1,52:-1,34:-1,65:1,56:-1})
        self.assertIn([61,43,25],d.legal(s))
        self.assertEqual(d.legal(s),[[61,43,25]])
        out=d.play(s,[61,43,25]); self.assertEqual(out['board'][25],1)
        self.assertEqual(out['board'][52],0);self.assertEqual(out['board'][34],0)
        backwards=self.pos({34:1,45:-1})
        self.assertIn([34,56],d.legal(backwards))

    def test_flying_kings_and_promotion(self):
        s=self.pos({70:2,43:-1})
        self.assertIn([70,34],d.legal(s));self.assertIn([70,7],d.legal(s))
        self.assertEqual(d.play(s,[70,7])['board'][7],2)
        prom=self.pos({12:1,98:-1})
        self.assertEqual(d.play(prom,[12,1])['board'][1],2)
        # Reaching the crown row in a capture must not promote before the chain finishes.
        s=self.pos({21:1,12:-1,14:-1})
        self.assertIn([21,3,25],d.legal(s));self.assertEqual(d.play(s,[21,3,25])['board'][25],1)
        fresh=d.new();self.assertEqual(len(d.legal(fresh)),9);self.assertIn(d.ai(fresh,'difficile'),d.legal(fresh))

    def test_draw_help_matches_engine(self):
        from classics_games import CLASSICS_CONTENT
        rules=CLASSICS_CONTENT['dames']['rules']
        self.assertIn('Trois répétitions, 25 coups de dames sans prise et certaines finales à petit matériel peuvent donner une partie nulle.',rules)
        # Engine behaviour unchanged: the three announced draw cases still draw.
        s=self.pos({70:2,29:-2});s['history'][d.key(s)]=3
        self.assertEqual(d.result(s),(0,'Trois répétitions'))
        s=self.pos({70:2,29:-2});s['kingmoves']=50
        self.assertEqual(d.result(s),(0,'25 coups de dames sans prise'))
        s=self.pos({70:2,29:-2});s['limit_type']=16;s['limit_count']=32
        self.assertEqual(d.result(s),(0,'Finale sans décision'))


class ClassicsAPI(unittest.TestCase):
    def setUp(self):
        # This standalone Flask fixture intentionally bypasses the production
        # identity gate to exercise historic engine and privacy assertions.
        import native_room_identity
        from legacy_identity_fixture import _legacy_native_room_identity
        identity_fixture=patch.object(native_room_identity,"identity",_legacy_native_room_identity)
        identity_fixture.start();self.addCleanup(identity_fixture.stop)

        import database
        from classics_games import register_classics_games
        app=Flask(__name__);app.secret_key='classics-tests';register_classics_games(app)
        self.app=app;self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        p=patch.multiple(database,DB_PATH=Path(self.temp.name)/'test.db',USE_POSTGRES=False);p.start();self.addCleanup(p.stop)
        database.init_db()
        self.a=self.client('Alice');self.b=self.client('Benoit');self.c=self.client('Claire')
    def client(self,pseudo):
        c=self.app.test_client()
        with c.session_transaction() as s:s['pseudo']=pseudo;s['classics_token']='token'
        return c
    def post(self,client,game,**data):
        return client.post('/api/classics/'+game,json=data,headers={'X-Classics-Token':'token'})
    def test_online_and_solo(self):
        for game in ('echecs','dames'):
            room=self.post(self.a,game,action='create',mode='online').json
            code=room['code'];self.assertRegex(code,r'^[0-9]{5}$')
            self.assertEqual(self.b.get('/api/classics/'+game+'?code='+code).status_code,404)
            self.assertEqual(self.post(self.b,game,action='join',code=code).status_code,200)
            self.assertEqual(self.post(self.c,game,action='join',code=code).status_code,404)
            state=self.a.get('/api/classics/'+game+'?code='+code).json
            move=state['legal'][0];rev=state['revision']
            self.assertEqual(self.post(self.b,game,action='move',code=code,move=move,revision=rev).status_code,409)
            self.assertEqual(self.post(self.a,game,action='move',code=code,move=[-1,0],revision=rev).status_code,400)
            self.assertEqual(self.a.post('/api/classics/'+game,json={'action':'move','code':code}).status_code,403)
            changed=self.post(self.a,game,action='move',code=code,move=move,revision=rev)
            self.assertEqual(changed.status_code,200)
            self.assertEqual(self.post(self.a,game,action='move',code=code,move=move,revision=rev).status_code,409)
            guest=self.b.get('/api/classics/'+game+'?code='+code).json
            self.assertEqual(guest['board'],changed.json['board'])
            self.assertEqual(self.post(self.b,game,action='resign',code=code,revision=guest['revision']).json['winner'],1)
            final=self.a.get('/api/classics/'+game+'?code='+code).json
            self.assertEqual(final['wins'],[1,0])
            again=self.post(self.a,game,action='rematch',code=code,revision=final['revision']).json
            self.assertIsNone(again['winner'])
            offer=self.post(self.a,game,action='offer_draw',code=code,revision=again['revision']).json
            self.assertEqual(offer['offer'],1)
            self.assertEqual(self.post(self.a,game,action='accept_draw',code=code,revision=offer['revision']).status_code,409)
            self.assertEqual(self.post(self.b,game,action='accept_draw',code=code,revision=offer['revision']).json['winner'],0)
            solo=self.post(self.a,game,action='create',mode='solo',level='difficile').json
            moved=self.post(self.a,game,action='move',code=solo['code'],move=solo['legal'][0],revision=solo['revision'])
            self.assertEqual(moved.status_code,200);self.assertEqual(moved.json['turn'],1)
            engine=c if game=='echecs' else d
            expected=engine.play(engine.new(),solo['legal'][0])
            frame=moved.json['motion_frames'][0]
            self.assertEqual(frame['board'],expected['board'])
            self.assertEqual(frame['last'],solo['legal'][0])
            self.assertEqual(frame['turn'],2)
            self.assertNotIn('history',frame)
            self.assertNotEqual(frame['board'],moved.json['board'])
            resumed=self.a.get('/api/classics/'+game+'?code='+solo['code']).json
            self.assertNotIn('motion_frames',resumed)
            self.assertEqual(resumed['board'],moved.json['board'])

    def test_resignation_against_bare_chess_king_is_draw(self):
        from database import db_connection
        def fixture(mode, fen, resigning=1):
            created=self.post(self.a,'echecs',action='create',mode=mode).json
            code=created['code']
            if mode=='online':
                self.assertEqual(self.post(self.b,'echecs',action='join',code=code).status_code,200)
            with db_connection() as conn:
                row=conn.execute('SELECT state FROM classics_rooms WHERE code=?',(code,)).fetchone()
                room=json.loads(row['state']);room['state']=position(fen);room['wins']=[2,3]
                self.assertIsNone(c.result(room['state'])[0])
                conn.execute('UPDATE classics_rooms SET state=? WHERE code=?',(json.dumps(room),code))
            client=self.b if mode=='online' and resigning==2 else self.a
            state=client.get('/api/classics/echecs?code='+code).json
            result=self.post(client,'echecs',action='resign',code=code,revision=state['revision'])
            self.assertEqual(result.status_code,200)
            return code,state,result.json

        white='4k3/8/8/8/8/8/8/R3K3 w - - 0 1'
        black='r3k3/8/8/8/8/8/8/4K3 b - - 0 1'
        for mode,fen,seat in (
            ('local',white,1),('local',black,2),('online',white,1),
            ('online',black.replace(' b ',' w '),2),('solo',white,1),
        ):
            with self.subTest(mode=mode,seat=seat):
                code,before,after=fixture(mode,fen,seat)
                self.assertEqual(after['winner'],0)
                self.assertEqual(after['reason'],'Le roi seul ne peut pas mater')
                self.assertEqual(after['wins'],[2,3])
                self.assertEqual(after['revision'],before['revision']+1)
                self.assertEqual(after['board'],before['board'])
                self.assertEqual(after['legal'],[])
                # A terminal match cannot be resigned twice, even if the
                # caller has the current revision.
                self.assertEqual(self.post(self.a,'echecs',action='resign',code=code,revision=after['revision']).status_code,409)
                if mode=='online':
                    opponent=self.b.get('/api/classics/echecs?code='+code).json
                    self.assertEqual((opponent['winner'],opponent['wins'],opponent['reason']),(0,[2,3],after['reason']))
                replay=self.post(self.a,'echecs',action='rematch',code=code,revision=after['revision']).json
                self.assertIsNone(replay['winner']);self.assertIsNone(replay['reason'])
                self.assertEqual(replay['board'],c.new()['board'])
                self.assertEqual(replay['wins'],[2,3])
                self.assertEqual(replay['revision'],after['revision']+1)

        # Other material can permit a mating position with cooperation.
        # Keep the original resignation rule; do not generalize the draw.
        for fen in ('r3k3/8/8/8/8/8/8/R3K3 w - - 0 1',
                    '2b1k3/8/8/8/8/8/8/R3K3 w - - 0 1',
                    '1n2k3/8/8/8/8/8/8/R3K3 w - - 0 1',
                    '4k3/p7/8/8/8/8/8/R3K3 w - - 0 1'):
            with self.subTest(fen=fen):
                _,before,after=fixture('local',fen)
                self.assertEqual(after['winner'],2)
                self.assertEqual(after['reason'],'Abandon')
                self.assertEqual(after['wins'],[2,4])
                self.assertEqual(after['revision'],before['revision']+1)

        # Draughts has no chess mating-material exception.
        room=self.post(self.a,'dames',action='create',mode='local').json
        result=self.post(self.a,'dames',action='resign',code=room['code'],revision=room['revision'])
        self.assertEqual(result.status_code,200)
        self.assertEqual((result.json['winner'],result.json['wins'],result.json['reason']),(2,[0,1],'Abandon'))

    def test_bad_values_and_rate_limit(self):
        for code in (None,[],{},5,'x'):
            self.assertEqual(self.post(self.a,'echecs',action='move',code=code).status_code,400)
        for h in ('','wrong'):
            self.assertEqual(self.a.post('/api/classics/echecs',json={'action':'create','mode':'solo'},headers={'X-Classics-Token':h}).status_code,403)
        solo=self.post(self.a,'echecs',action='create',mode='solo').json
        for _ in range(50):
            self.assertEqual(self.post(self.a,'echecs',action='move',code=solo['code'],move=[-1,0],revision=solo['revision']).status_code,400)
        self.assertEqual(self.post(self.a,'echecs',action='move',code=solo['code'],move=solo['legal'][0],revision=solo['revision']).status_code,429)

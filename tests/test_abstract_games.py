import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from flask import Flask


class AbstractRules(unittest.TestCase):
    def setUp(self):
        import abstract_games as a
        self.a=a

    def test_go_capture_suicide_ko_scoring(self):
        a=self.a;s=a.new('go')
        b=s['board'];b[39]=2
        for i in (38,30,48):b[i]=1
        for i in (41,31,49):b[i]=2
        s['history']={a.key(s):1}
        a.apply('go',s,[40])
        self.assertEqual(s['board'][39],0)
        self.assertNotIn([39],a.legal('go',s)) # exact earlier position
        suicide=a.new('go');suicide['turn']=1
        for i in (31,39,41,49):suicide['board'][i]=2
        self.assertNotIn([40],a.legal('go',suicide))
        s=a.new('go');a.apply('go',s,[-1]);a.apply('go',s,[-1])
        self.assertEqual(s['winner'],2);self.assertEqual(s['score'],[0.0,6.5])
        b=[1]*81;b[40]=0
        self.assertEqual(a.go_score(b),[81,6.5])

    def test_hex_connections(self):
        a=self.a;s=a.new('hex')
        for r in range(8):s['board'][r*9+4]=1
        a.apply('hex',s,[76]);self.assertEqual(s['winner'],1)
        b=[0]*81
        for c in range(9):b[4*9+c]=2
        self.assertTrue(a.hex_connected(b,2))
        self.assertFalse(a.hex_connected(b,1))

    def test_chinese_jump_and_camp(self):
        a=self.a;s=a.new('dames-chinoises')
        self.assertEqual(len(s['board']),121);self.assertEqual(s['board'].count(1),10)
        s['board']=[0]*121
        src=a.STAR_INDEX[(8,12)];middle=a.STAR_INDEX[(8,14)];middle2=a.STAR_INDEX[(8,18)]
        dst=a.STAR_INDEX[(8,20)]
        s['board'][src]=1;s['board'][middle]=2;s['board'][middle2]=1
        self.assertIn([src,dst],a.legal('dames-chinoises',s))
        a.apply('dames-chinoises',s,[src,dst]);self.assertEqual(s['board'][dst],1);self.assertEqual(s['board'][middle],2)

    def test_fox_capture_and_hen_direction(self):
        a=self.a;s=a.new('renard-poules')
        self.assertEqual(s['board'].count(2),13)
        src=a.CROSS_INDEX[(3,3)];dst=a.CROSS_INDEX[(5,3)]
        s['board'][dst]=0;s['board'][a.CROSS_INDEX[(0,3)]]=2
        self.assertIn([src,dst],a.legal('renard-poules',s))
        before=s['board'].count(2);a.apply('renard-poules',s,[src,dst])
        self.assertEqual(s['board'].count(2),before-1)
        for fr,to in a.legal('renard-poules',s):self.assertLessEqual(a.CROSS[to][0],a.CROSS[fr][0])

    def test_lines_action_distance_block_and_connection(self):
        a=self.a;s=a.new('lignes-action')
        self.assertEqual(s['board'].count(1),12);self.assertEqual(s['board'].count(2),12)
        s['board']=[0]*64;s['board'][0]=1;s['board'][2]=2
        # line has two pieces: can land on the enemy exactly two cells away
        self.assertIn([0,2],a.legal('lignes-action',s))
        s['board'][5]=1 # now distance 3 but cannot pass enemy at square 2
        self.assertNotIn([0,3],a.legal('lignes-action',s))
        b=[0]*64;b[0]=b[9]=b[18]=1
        self.assertTrue(a.connected(b,1));b[63]=1;self.assertFalse(a.connected(b,1))

    def test_ataxx_clone_jump_and_conversion(self):
        a=self.a;s=a.new('ataxx');b=s['board']
        b[9]=2
        a.apply('ataxx',s,[0,8]);self.assertEqual(s['board'][0],1);self.assertEqual(s['board'][8],1);self.assertEqual(s['board'][9],1)
        s['turn']=1
        a.apply('ataxx',s,[0,2]);self.assertEqual(s['board'][0],0);self.assertEqual(s['board'][2],1)

    def test_legal_bot_moves(self):
        a=self.a
        for game in a.ABSTRACT_GAMES:
            s=a.new(game)
            self.assertIn(a.bot(game,s),a.legal(game,s))


class AbstractAPI(unittest.TestCase):
    def setUp(self):
        import database
        from abstract_games import register_abstract_games
        self.app=Flask(__name__);self.app.secret_key='abstract-tests';register_abstract_games(self.app)
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        p=patch.multiple(database,DB_PATH=Path(self.tmp.name)/'test.db',USE_POSTGRES=False);p.start();self.addCleanup(p.stop);database.init_db()
        self.a=self.client('A');self.b=self.client('B')

    def client(self,key):
        c=self.app.test_client()
        with c.session_transaction() as s:s['abstract_identity']=key;s['abstract_token']='token'
        return c

    def post(self,client,game,**data):return client.post('/api/abstract/'+game,json=data,headers={'X-Abstract-Token':'token'})

    def test_modes_security_and_resume(self):
        from abstract_games import ABSTRACT_GAMES
        for game in ABSTRACT_GAMES:
            for mode in ('solo','local'):
                room=self.post(self.a,game,action='create',mode=mode).json
                code=room['code'];self.assertRegex(code,r'^[0-9a-f]{32}$')
                self.assertEqual(self.b.get('/api/abstract/'+game+'?code='+code).status_code,404)
                self.assertEqual(self.post(self.b,game,action='move',code=code,move=room['legal'][0],revision=room['revision']).status_code,404)
                self.assertEqual(self.a.post('/api/abstract/'+game,json={'action':'move'}).status_code,403)
                self.assertEqual(self.post(self.a,game,action='move',code=code,move=[999],revision=room['revision']).status_code,400)
                moved=self.post(self.a,game,action='move',code=code,move=room['legal'][0],revision=room['revision'])
                self.assertEqual(moved.status_code,200)
                self.assertEqual(self.post(self.a,game,action='move',code=code,move=room['legal'][0],revision=room['revision']).status_code,409)
                resumed=self.a.get('/api/abstract/'+game+'?code='+code).json
                self.assertEqual(resumed['state'],moved.json['state'])
                self.assertEqual(resumed['motion_frames'],[])
                if mode=='solo':
                    first=moved.json['motion_frames'][0]
                    self.assertEqual(first['last'],room['legal'][0])
                    self.assertEqual(first['turn'],2)
                    self.assertNotIn('history',first)
                else:self.assertEqual(moved.json['motion_frames'],[])

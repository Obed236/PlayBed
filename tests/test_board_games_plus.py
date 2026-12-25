import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from flask import Flask


class BoardPlusRules(unittest.TestCase):
    def setUp(self):
        import board_games_plus as b
        self.b=b

    def test_gomoku_five_and_robot(self):
        b=self.b;s=b.new('gomoku')
        for p in (112,113,114,115):s['board'][p]=1
        self.assertIn(b.bot('gomoku',dict(s,turn=2)),([111],[116]))
        b.apply('gomoku',s,[116]);self.assertEqual(s['winner'],1)
        self.assertTrue(b.gomoku_wins(s['board'],116,1))
        s=b.new('gomoku')
        for i in range(5):s['board'][i*16]=2
        self.assertTrue(b.gomoku_wins(s['board'],64,2))

    def test_awale_sow_feed_grandslam(self):
        b=self.b;s=b.new('awale')
        b.apply('awale',s,[5])
        self.assertEqual(s['board'],[4,4,4,4,4,0,5,5,5,5,4,4])
        self.assertEqual(sum(s['board'])+sum(s['captures']),48)
        board=[0]*12;board[5]=2;board[6]=1;board[7]=1;board[8]=4
        after,capture=b.sow(board,5,1)
        self.assertEqual(capture,4);self.assertEqual(after[6:9],[0,0,4])
        board[8]=0;after,capture=b.sow(board,5,1)
        self.assertEqual(capture,0);self.assertEqual(after[6:8],[2,2])
        s=b.new('awale');s['board']=[1,1,1,1,1,1]+[0]*6
        self.assertEqual(b.legal('awale',s),[[5]])
        s=b.new('awale');s['board']=[0]*12;s['board'][0]=13
        after,_=b.sow(s['board'],0,1)
        self.assertEqual(after[0],0);self.assertEqual(sum(after),13)

    def test_moulin_mill_protected_and_flying(self):
        b=self.b;s=b.new('moulin');s['board']=[0]*24
        for i in (0,1):s['board'][i]=1
        for i in (8,9,10,11):s['board'][i]=2
        moves=b.legal('moulin',s)
        self.assertIn([-1,2,11],moves);self.assertNotIn([-1,2,8],moves)
        b.apply('moulin',s,[-1,2,11]);self.assertEqual(s['board'][11],0)
        s=b.new('moulin');s['reserve']=[0,0];s['board']=[0]*24
        for i in (0,1,2):s['board'][i]=1
        for i in (8,9,10,11):s['board'][i]=2
        self.assertTrue(any(m[:2]==[0,23] for m in b.legal('moulin',s)))
        s['board'][3]=1
        self.assertFalse(any(m[:2]==[0,23] for m in b.legal('moulin',s)))

    def test_backgammon_bar_hit_use_dice_bearing(self):
        b=self.b;s=b.new('backgammon')
        self.assertEqual(sum(p for p in s['board'] if p>0),15)
        self.assertEqual(sum(-p for p in s['board'] if p<0),15)
        s.update(board=[0]*24,bar=[1,0],off=[0,0],phase='move',dice=[1,2],opening=False)
        s['board'][21]=-2
        self.assertEqual(b.bg_legal(s),[[-1,22,2]]) # when only one die can be used, use the larger
        s['board'][22]=-2;s['board'][21]=0
        self.assertEqual(b.bg_legal(s),[[-1,23,1]]) # entry before all other moves, allow both dice
        s['bar']=[0,0];s['board']=[0]*24;s['board'][7]=1;s['board'][6]=-1;s['dice']=[1]
        b.apply('backgammon',s,[7,6,1]);self.assertEqual(s['board'][6],1);self.assertEqual(s['bar'][1],1)
        s.update(board=[0]*24,bar=[0,0],off=[13,0],phase='move',turn=1,dice=[5])
        s['board'][5]=1;s['board'][3]=1
        self.assertNotIn([3,24,5],b.bg_legal(s)) # farther piece prevents overshoot
        s['dice']=[6];self.assertIn([5,24,6],b.bg_legal(s))
        s['board'][5]=0;s['off'][0]=14;s['dice']=[4]
        b.apply('backgammon',s,[3,24,4]);self.assertEqual(s['winner'],1)
        s=b.new('backgammon')
        with patch.object(b.secrets,'randbelow',side_effect=[5,2]):b.bg_roll(s)
        self.assertEqual(s['turn'],1);self.assertEqual(s['dice'],[6,3])
        s.update(phase='roll',opening=False)
        with patch.object(b.secrets,'randbelow',side_effect=[3,3]):b.bg_roll(s)
        self.assertEqual(s['dice'],[4,4,4,4])


class BoardPlusAPI(unittest.TestCase):
    def setUp(self):
        import database
        from board_games_plus import register_board_plus
        self.app=Flask(__name__);self.app.secret_key='board-tests';register_board_plus(self.app)
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        p=patch.multiple(database,DB_PATH=Path(self.tmp.name)/'test.db',USE_POSTGRES=False);p.start();self.addCleanup(p.stop);database.init_db()
        self.a=self.client('A');self.b=self.client('B')

    def client(self,key):
        c=self.app.test_client()
        with c.session_transaction() as s:s['board_plus_identity']=key;s['board_plus_token']='token'
        return c

    def post(self,client,game,**data):return client.post('/api/board-plus/'+game,json=data,headers={'X-Board-Plus-Token':'token'})

    def test_modes_security_and_resume(self):
        for game in ('gomoku','awale','backgammon','moulin'):
            for mode in ('solo','local'):
                room=self.post(self.a,game,action='create',mode=mode).json
                code=room['code'];self.assertRegex(code,r'^[0-9a-f]{32}$')
                self.assertEqual(self.b.get('/api/board-plus/'+game+'?code='+code).status_code,404)
                self.assertEqual(self.a.post('/api/board-plus/'+game,json={'action':'move'}).status_code,403)
                if game=='backgammon':
                    room=self.post(self.a,game,action='roll',code=code,revision=room['revision']).json
                    if room['state']['phase']=='roll':room=self.post(self.a,game,action='roll',code=code,revision=room['revision']).json
                self.assertEqual(self.post(self.a,game,action='move',code=code,move=[999],revision=room['revision']).status_code,400)
                if room['legal']:
                    moved=self.post(self.a,game,action='move',code=code,move=room['legal'][0],revision=room['revision'])
                    self.assertEqual(moved.status_code,200)
                    self.assertEqual(self.post(self.a,game,action='move',code=code,move=room['legal'][0],revision=room['revision']).status_code,409)
                    resumed=self.a.get('/api/board-plus/'+game+'?code='+code).json
                    self.assertEqual(resumed['state'],moved.json['state'])
                    self.assertEqual(resumed['motion_frames'],[])
                    if mode=='solo' and game!='backgammon':
                        first=moved.json['motion_frames'][0]
                        self.assertEqual(first['last'],room['legal'][0])
                        self.assertEqual(first['turn'],2)
                        self.assertNotIn('history',first)
                    else:
                        for frame in moved.json['motion_frames']:self.assertNotIn('history',frame)

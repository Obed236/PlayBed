import os
import tempfile
import unittest
from unittest.mock import patch

from flask import Flask
import database
from strategy_games import (fresh_board, legal, place, outcome, ai_move,
                            register_strategy_games, STRATEGY_GAMES)


class StrategyRules(unittest.TestCase):
    def test_puissance4_gravity_and_win(self):
        board=fresh_board("puissance4")
        for col in range(4):
            board,changed=place("puissance4",board,1,col)
            self.assertEqual(changed,[35+col])
        self.assertEqual(outcome("puissance4",board),1)
        with self.assertRaises(ValueError): place("puissance4",board,1,7)

    def test_robot_blocks_and_wins(self):
        board=fresh_board("puissance4")
        for col in (0,1,2): board,_=place("puissance4",board,1,col)
        self.assertEqual(ai_move("puissance4",board,2),3)
        board=fresh_board("puissance4")
        for col in (0,1,2): board,_=place("puissance4",board,2,col)
        self.assertEqual(ai_move("puissance4",board,2),3)

    def test_reversi_flips_and_passes(self):
        board=fresh_board("reversi")
        self.assertEqual(legal("reversi",board,1),[19,26,37,44])
        board,changed=place("reversi",board,1,19)
        self.assertIn(27,changed)
        self.assertEqual(board[3][3],1)
        self.assertEqual(sum(row.count(1) for row in board),4)
        self.assertIn(ai_move("reversi",board,2),legal("reversi",board,2))
        end=[[1]*8 for _ in range(8)]
        end[0][0]=0; end[0][1]=2
        self.assertEqual(legal("reversi",end,2),[])
        self.assertEqual(legal("reversi",end,1),[0])
        end,_=place("reversi",end,1,0)
        self.assertEqual(outcome("reversi",end),1)


class StrategyAPI(unittest.TestCase):
    def setUp(self):
        # This standalone Flask fixture intentionally bypasses the production
        # identity gate to exercise historic engine and privacy assertions.
        import native_room_identity
        from legacy_identity_fixture import _legacy_native_room_identity
        identity_fixture=patch.object(native_room_identity,"identity",_legacy_native_room_identity)
        identity_fixture.start();self.addCleanup(identity_fixture.stop)

        self.app=Flask(__name__)
        self.app.secret_key="strategy-test"
        register_strategy_games(self.app)
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        from pathlib import Path
        db_patch=patch.multiple(database,DB_PATH=Path(self.temp.name)/"test.db",USE_POSTGRES=False)
        db_patch.start()
        self.addCleanup(db_patch.stop)
        database.init_db()
        self.host=self.client("Host")
        self.guest=self.client("Guest")
        self.other=self.client("Other")

    def client(self,name):
        c=self.app.test_client()
        with c.session_transaction() as s:
            s["pseudo"]=name; s["strategy_token"]="test-token"
        return c

    def post(self,c,game,**data):
        return c.post("/api/strategy/"+game,json=data,headers={"X-Strategy-Token":"test-token"})

    def test_online_room_is_private_and_authoritative(self):
        for game in STRATEGY_GAMES:
            with self.subTest(game=game):
                r=self.post(self.host,game,action="create",mode="online")
                self.assertEqual(r.status_code,200)
                code=r.json["code"]
                self.assertRegex(code,r"^[0-9]{5}$")
                self.assertEqual(self.guest.get("/api/strategy/"+game+"?code="+code).status_code,404)
                self.assertEqual(self.post(self.guest,game,action="join",code=code).status_code,200)
                self.assertEqual(self.post(self.other,game,action="join",code=code).status_code,404)
                joined=self.host.get("/api/strategy/"+game+"?code="+code).json
                self.assertTrue(joined["ready"])
                m=joined["legal"][0]; rev=joined["revision"]
                self.assertEqual(self.post(self.guest,game,action="move",code=code,move=m,revision=rev).status_code,409)
                self.assertEqual(self.post(self.host,game,action="move",code=code,move=9999,revision=rev).status_code,400)
                self.assertEqual(self.host.post("/api/strategy/"+game,json=dict(action="move",code=code,move=m,revision=rev)).status_code,403)
                moved=self.post(self.host,game,action="move",code=code,move=m,revision=rev)
                self.assertEqual(moved.status_code,200)
                self.assertEqual(moved.json["turn"],2)
                self.assertEqual(self.post(self.host,game,action="move",code=code,move=m,revision=rev).status_code,409)
                guest=self.guest.get("/api/strategy/"+game+"?code="+code).json
                self.assertEqual(guest["board"],moved.json["board"])
                self.assertEqual(self.post(self.guest,game,action="move",code=code,move=guest["legal"][0],revision=guest["revision"]).status_code,200)
                self.assertEqual(self.post(self.other,game,action="move",code=code,move=m,revision=rev).status_code,404)

    def test_local_and_solo(self):
        for game in STRATEGY_GAMES:
            with self.subTest(game=game):
                for mode in ("local","solo"):
                    created=self.post(self.host,game,action="create",mode=mode).json
                    code=created["code"]
                    result=self.post(self.host,game,action="move",code=code,revision=created["revision"],move=created["legal"][0])
                    self.assertEqual(result.status_code,200)
                    self.assertEqual(result.json["turn"],1 if mode=="solo" else 2)
                    self.assertTrue(result.json["legal"])
                    if mode=="solo":
                        first,changed=place(game,created["board"],1,created["legal"][0])
                        frame=result.json["motion_frames"][0]
                        self.assertEqual(frame["board"],first)
                        self.assertEqual(frame["changed"],changed)
                        self.assertEqual(frame["turn"],2)
                        self.assertNotIn("motion_frames",self.host.get("/api/strategy/"+game+"?code="+code).json)
                    else:self.assertNotIn("motion_frames",result.json)

    def test_bad_input_and_move_rate_limit(self):
        for bad in (None, [], {}, 12345, "garbage"):
            self.assertEqual(self.post(self.host,"reversi",action="move",code=bad,move=0,revision=1).status_code,400)
            self.assertEqual(self.post(self.host,"reversi",action="join",code=bad).status_code,400)
        for token in ("","bad"):
            self.assertEqual(self.host.post("/api/strategy/reversi",json={"action":"create","mode":"solo"},
                headers={"X-Strategy-Token":token}).status_code,403)
        room=self.post(self.host,"reversi",action="create",mode="solo").json
        for _ in range(45):
            # Invalid moves still count; stale/malformed requests can't flood CPU.
            self.assertEqual(self.post(self.host,"reversi",action="move",code=room["code"],revision=room["revision"],move=99).status_code,400)
        self.assertEqual(self.post(self.host,"reversi",action="move",code=room["code"],revision=room["revision"],move=room["legal"][0]).status_code,429)

    def test_local_victory_and_rematch(self):
        state=self.post(self.host,"puissance4",action="create",mode="local").json
        code=state["code"]
        for col in (0,0,1,1,2,2,3):
            result=self.post(self.host,"puissance4",action="move",code=code,revision=state["revision"],move=col)
            self.assertEqual(result.status_code,200)
            state=result.json
        self.assertEqual(state["winner"],1)
        self.assertEqual(state["wins"],[1,0])
        self.assertEqual(state["legal"],[])
        new=self.post(self.host,"puissance4",action="rematch",code=code,revision=state["revision"])
        self.assertEqual(new.status_code,200)
        self.assertEqual(new.json["board"],fresh_board("puissance4"))
        self.assertEqual(new.json["wins"],[1,0])
        self.assertEqual(new.json["winner"],None)

import unittest
from party_games import PARTY_GAMES, GAMES, begin, snapshot
from party_group_games import GROUP, group_action, has_line, normalize


class GroupPartyTests(unittest.TestCase):
    def room(self, game, size=3, turn=1):
        room=dict(players={str(i):dict(name=f"P{i}",score=0) for i in range(size)},game=game,match=1,turn=turn,votes={})
        begin(room,100)
        return room

    def action(self, room, key, role, action, now=101, **fields):
        return group_action(room,snapshot(room,now,key),key,role,action,fields,now)

    def test_bingo_private_card_and_qualified_win(self):
        room=self.room("bingo",25)
        data=room["group"]
        data["cards"]["0"]=[1,2,3,7,8,9,10,11,12]
        data["draws"]=list(range(1,31))
        host=snapshot(room,100,None)
        self.assertIsNone(host["bingo_card"])
        self.assertEqual(host["bingo_draws"],[1])
        self.assertNotIn("cards",host)
        self.assertEqual(self.action(room,"0","player","bingo",100),409)
        self.assertTrue(has_line(data["cards"]["0"],[1,2,3]))
        self.assertEqual(self.action(room,"0","player","bingo",102),200)
        result=snapshot(room,130,None)
        self.assertEqual(result["phase"],"reveal")
        self.assertEqual(result["bingo_draws"],[1,2,3])
        self.assertEqual([p["gain"] for p in result["players"]],[3]+[0]*24)
        self.assertEqual(self.action(room,"1","player","bingo",103),409)

    def test_bac_original_answers_private_review(self):
        room=self.room("petitbac")
        room["group"]["letter"]="A"
        answers=[["Alice","Âne","Athènes"],["ALICE","Antilope","Anvers"],["Anne","chat","Alger"]]
        for i,answer in enumerate(answers):
            self.assertEqual(self.action(room,str(i),"player","bac",answers=answer),200)
            if i<2:
                self.assertNotIn("review",snapshot(room,101,None))
                self.assertNotIn("review",snapshot(room,101,"2"))
        result=snapshot(room,102,None)
        self.assertEqual(result["phase"],"reveal")
        self.assertEqual([p["gain"] for p in result["players"]],[5,5,4])
        self.assertEqual(self.action(room,"1","player","judge_bac",102,seat=0,category=0),409)
        self.assertEqual(self.action(room,None,"host","judge_bac",102,seat=0,category=0),200)
        self.assertEqual([p["gain"] for p in snapshot(room,102,None)["players"]],[4,6,4])
        self.assertEqual(normalize("Àlice"),normalize("ALICE"))
        self.assertEqual(self.action(room,"0","player","bac",answers=["x","y","z"]),409)

    def test_spoken_games_role_and_review(self):
        for game in ("mimes","motinterdit"):
            with self.subTest(game=game):
                room=self.room(game)
                actor=room["group"]["actor"]
                others=[k for k in room["players"] if k!=actor]
                self.assertEqual(snapshot(room,101,None)["secret"],"")
                self.assertIn(room["group"]["word"],snapshot(room,101,actor)["secret"])
                self.assertEqual(snapshot(room,101,others[0])["secret"],"")
                self.assertEqual(self.action(room,actor,"player","guess",guess=room["group"]["word"]),409)
                self.assertEqual(self.action(room,others[0],"player","guess",guess="Autre proposition"),200)
                self.assertNotIn("guess_review",snapshot(room,102,others[1]))
                self.assertEqual(self.action(room,others[1],"player","guess",guess=room["group"]["word"]),200)
                result=snapshot(room,103,None)
                self.assertEqual(result["phase"],"reveal")
                self.assertEqual(sum(r["gain"] for r in result["players"]),5)
                self.assertEqual(self.action(room,None,"host","judge_guess",103,index=0),200)
                self.assertEqual(self.action(room,None,"host","disqualify",103),200)
                self.assertEqual(sum(r["gain"] for r in snapshot(room,103,None)["players"]),0)

    def test_five_rounds_25_players(self):
        self.assertEqual(len(PARTY_GAMES),26)
        self.assertEqual(len(GAMES),15)
        for game in GROUP:
            room=self.room(game,25)
            for turn in range(1,6):
                room.update(turn=turn,votes={})
                begin(room,100)
                result=snapshot(room,200,None)
                self.assertEqual(result["phase"],"end" if turn==5 else "reveal")
                self.assertTrue(all(r["gain"]==0 for r in result["players"]))

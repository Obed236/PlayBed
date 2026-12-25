import unittest
from party_games import ALL_GAMES, GAMES, PARTY_GAMES, begin, snapshot
from party_social_games import SOCIAL, valid_strokes, settle_social


class PartySocialTest(unittest.TestCase):
    def room(self, game, size):
        return dict(players={str(i):dict(name=f"P{i}",score=0) for i in range(size)}, game=game,
                    match=1, turn=1, votes={}, deadline=0)

    def test_curated_and_legacy(self):
        self.assertEqual(len(GAMES),15)
        self.assertTrue(set(GAMES).issubset(ALL_GAMES))
        self.assertEqual(len(PARTY_GAMES),26)
        self.assertNotIn("mot", PARTY_GAMES)
        self.assertNotIn("equilibre", PARTY_GAMES)
        self.assertTrue(set(SOCIAL).issubset(PARTY_GAMES))

    def test_all_new_games_25(self):
        for game in SOCIAL:
            with self.subTest(game=game):
                room=self.room(game,25)
                for turn in range(1,6):
                    room.update(turn=turn,votes={})
                    begin(room,100)
                    host=snapshot(room,101,None)
                    self.assertEqual(host["secret"],"")
                    for key in ("answer","price","social_deck","artist","saboteur"):
                        self.assertNotIn(key,host)
                    views=[snapshot(room,101,k) for k in room["players"]]
                    if game=="dessin":
                        artist=room["social"]["artist"]
                        self.assertEqual(sum(v["can_draw"] for v in views),1)
                        self.assertTrue(all(not v["can_vote"] and not v["options"] for v in views))
                        self.assertIn("Dessine :",views[artist]["secret"])
                        room["social"]["strokes"]=[[[0,0],[1000,1000]]]
                        room["votes"][str(artist)]=0
                    elif game=="saboteur":
                        self.assertEqual(sum("Tu es le saboteur" in v["secret"] for v in views),1)
                    for key in room["players"]:
                        view=snapshot(room,102,key)
                        if view["can_vote"]: room["votes"][key]=1
                    result=snapshot(room,103,None)
                    self.assertEqual(result["phase"], "end" if turn==5 else "reveal")
                    self.assertTrue(all(0<=row["gain"]<=6 for row in result["players"]))
                    settle_social(room)
                    for player,row in zip(room["players"].values(),result["players"]):
                        player["score"]=row["score"]

    def test_draw_bounds(self):
        self.assertTrue(valid_strokes([[[0,0],[1000,1000]]]))
        for bad in [None, [], [[[0,0]]], [[[0,0],[True,100]]], [[[0,0],[1001,0]]], [["bad"]], [[[0,0],[1,1]]]*26]:
            self.assertFalse(valid_strokes(bad))

    def test_scoring_majority_and_price(self):
        room=self.room("majorite",3)
        begin(room,10)
        room["votes"]={"0":1,"1":1,"2":2}
        self.assertEqual([r["gain"] for r in snapshot(room,11,None)["players"]],[2,2,0])
        room=self.room("prix",3)
        begin(room,10)
        room["social"].update(price=10,estimates=[8,12,30],options=["8 €","12 €","30 €"])
        room["votes"]={"0":1,"1":2,"2":3}
        self.assertEqual([r["gain"] for r in snapshot(room,11,None)["players"]],[3,3,0])

    def test_auction_budget_and_tie(self):
        room=self.room("encheres",3)
        begin(room,100)
        room["social"]["reward"]=5
        room["votes"]={"0":6,"1":6,"2":3}
        result=snapshot(room,101,None)
        self.assertEqual([r["gain"] for r in result["players"]],[0,0,5])
        settle_social(room)
        self.assertEqual(room["social_budgets"],{"0":7,"1":7,"2":10})
        room.update(turn=2,votes={})
        begin(room,110)
        self.assertEqual(len(snapshot(room,111,"0")["options"]),8)
        self.assertEqual(len(snapshot(room,111,None)["options"]),13)

    def test_duel_and_clue_scoring(self):
        room=self.room("duel",3)
        begin(room,100)
        room["social"]["pairs"]=[[0,1],[2,-1]]
        room["votes"]={"0":2,"1":1,"2":3}
        self.assertEqual([r["gain"] for r in snapshot(room,101,None)["players"]],[2,0,1])
        room=self.room("indices",3)
        begin(room,100)
        self.assertNotEqual(snapshot(room,101,None)["prompt"],snapshot(room,125,None)["prompt"])
        correct=room["social"]["answer"]
        room["votes"]={k:correct for k in room["players"]}
        room["social"]["times"]={"0":25,"1":15,"2":5}
        self.assertEqual([r["gain"] for r in snapshot(room,126,None)["players"]],[3,2,1])

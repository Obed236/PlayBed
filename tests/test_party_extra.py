import unittest
from party_games import PARTY_GAMES,GAMES,begin,snapshot
from party_extra_games import EXTRA_PARTY,extra_action


class PartyExtraTests(unittest.TestCase):
    def room(self, game, size=5):
        room=dict(players={str(i):dict(name=f"P{i}",score=0) for i in range(size)},game=game,match=1,turn=1,votes={})
        begin(room,100)
        return room

    def action(self,room,key,role,action,now=101,**payload):
        return extra_action(room,snapshot(room,now,key),key,role,action,payload,now)

    def test_truths_private_and_scoring(self):
        room=self.room("verites")
        actor=room["extra_party"]["actor"]
        self.assertEqual(self.action(room,"bad","player","truth",answers=["A","B","C"],lie=2),409)
        self.assertEqual(self.action(room,actor,"player","truth",answers=["A","B","C"],lie=2),200)
        host=snapshot(room,101,"HOST")
        self.assertEqual(host["options"],["A","B","C"])
        self.assertEqual(host["secret"],"")
        self.assertNotIn("lie",host)
        for k in room["players"]:
            if k!=actor:
                self.assertEqual(snapshot(room,101,k)["secret"],"")
                room["votes"][k]=2
        self.assertEqual(sum(r["gain"] for r in snapshot(room,102,"HOST")["players"]),8)

    def test_character_private_question_and_guess(self):
        room=self.room("qui");d=room["extra_party"];actor=d["actor"]
        player=next(k for k in room["players"] if k!=actor)
        self.assertEqual(snapshot(room,101,actor)["secret"],"")
        self.assertEqual(snapshot(room,101,"HOST")["secret"],"")
        self.assertIn(d["character"],snapshot(room,101,player)["secret"])
        self.assertEqual(self.action(room,actor,"player","who_ask",guess="Est-il fictif ?"),200)
        self.assertEqual(self.action(room,actor,"player","who_answer",answer=1,question=1),409)
        self.assertEqual(self.action(room,player,"player","who_answer",answer=1,question=1),200)
        self.assertEqual(self.action(room,actor,"player","who_guess",guess=d["character"]),200)
        self.assertEqual(snapshot(room,102,"HOST")["phase"],"reveal")

    def test_chain_private_and_complete_25(self):
        room=self.room("telephone",25);d=room["extra_party"]
        keys=list(room["players"]);strokes=[[[0,0],[1000,1000]]]
        for stage in range(4):
            self.assertEqual(d["stage"],stage)
            for k in keys:
                view=snapshot(room,101,k)
                self.assertNotIn("originals",view);self.assertNotIn("history",view)
                self.assertEqual(self.action(room,k,"player","chain_draw" if stage%2==0 else "chain_text",stage=stage,
                    strokes=strokes,guess="Un chat"),200)
        result=snapshot(room,102,"HOST")
        self.assertEqual(result["phase"],"end")
        self.assertEqual(len(result["chain_results"]),25)
        self.assertTrue(all(len(c["stages"])==4 for c in result["chain_results"]))
        self.assertEqual(self.action(room,keys[0],"player","chain_draw",stage=0,strokes=strokes),409)

    def test_common_and_never_aggregate(self):
        room=self.room("motcommun",3)
        for k,word in zip(room["players"],["Été","ete","Hiver"]): self.assertEqual(self.action(room,k,"player","common",guess=word),200)
        self.assertEqual([r["gain"] for r in snapshot(room,102,"HOST")["players"]],[1,1,0])
        room=self.room("jamais",3)
        for k,i in zip(room["players"],[1,2,3]): self.assertEqual(self.action(room,k,"player","never",answer=i),200)
        result=snapshot(room,102,"HOST")
        self.assertEqual(result["never_counts"],[1,1,1])
        self.assertTrue(all(r["detail"]=="Réponse privée" and "number" not in r for r in result["players"]))

    def test_village_roles_night_day_win(self):
        room=self.room("village",5);d=room["extra_party"];keys=list(room["players"])
        wolf=next(k for k,r in d["roles"].items() if r=="Loup")
        seer=next(k for k,r in d["roles"].items() if r=="Voyante")
        guard=next(k for k,r in d["roles"].items() if r=="Protecteur")
        self.assertEqual(snapshot(room,101,"HOST")["secret"],"")
        self.assertNotIn("roles",snapshot(room,101,"HOST"))
        self.assertEqual(self.action(room,wolf,"player","village_vote",seat=keys.index(seer),stage="night",day=1),200)
        self.assertEqual(self.action(room,guard,"player","village_vote",seat=keys.index(seer),stage="night",day=1),200)
        self.assertEqual(self.action(room,seer,"player","village_vote",seat=keys.index(wolf),stage="night",day=1),200)
        self.assertEqual(self.action(room,"HOST","host","extra_advance",stage="night",day=1),200)
        self.assertEqual(len(d["alive"]),5);self.assertEqual(d["stage"],"day")
        self.assertIn("est un loup",snapshot(room,101,seer)["secret"])
        for k in keys:
            target=wolf if k!=wolf else guard
            self.assertEqual(self.action(room,k,"player","village_vote",seat=keys.index(target),stage="day",day=1),200)
        self.assertEqual(self.action(room,"HOST","host","extra_advance",stage="day",day=1),200)
        result=snapshot(room,102,"HOST")
        self.assertEqual(result["phase"],"end");self.assertIn("Village",result["prompt"])
        self.assertEqual(sum(r["gain"] for r in result["players"]),12)

    def test_catalog(self):
        self.assertEqual(len(PARTY_GAMES),26)
        self.assertEqual(len(GAMES),15)
        self.assertTrue(set(EXTRA_PARTY)<=set(PARTY_GAMES))

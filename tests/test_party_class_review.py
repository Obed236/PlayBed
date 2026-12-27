"""Equal class participation and bounded, non-self peer validation.

The pure tests verify authority and scoring. HTTP tests use real registered
fictitious accounts, an isolated database and the native class/Party routes.
"""
import copy
import json
import time
import unittest
from unittest.mock import patch

from party_games import begin, snapshot
from party_group_games import group_action, group_review_remaining


class PartyClassRulesTests(unittest.TestCase):
    def room(self, game, size=4):
        room = dict(players={str(i): dict(name=f"P{i}", score=0) for i in range(size)},
                    classroom="0000", host="0", game=game, match=1, turn=1, votes={})
        begin(room, 100)
        return room

    def action(self, room, key, role, action, now=101, **fields):
        return group_action(room, snapshot(room, now, key), key, role, action, fields, now)

    def gains(self, room, now):
        return [p["gain"] for p in snapshot(room, now, "0")["players"]]

    def test_class_bingo_captain_is_player_not_fake_host(self):
        room = self.room("bingo", 2)
        data = room["group"]
        data["cards"]["0"] = list(range(1, 10))
        data["draws"] = list(range(1, 31))
        self.assertEqual(self.action(room, "0", "captain", "bingo", 100), 409)
        self.assertEqual(self.action(room, "0", "host", "bingo", 102), 409)
        self.assertEqual(self.action(room, "bad", "player", "bingo", 102), 409)
        self.assertEqual(self.action(room, "0", "captain", "bingo", 102), 200)
        self.assertEqual(self.gains(room, 103), [3, 0])
        self.assertEqual(group_review_remaining(room, 103), 0)
        self.assertEqual(self.action(room, "1", "player", "bingo", 103), 409)

    def test_bac_peer_majority_idempotent_and_no_self_judging(self):
        room = self.room("petitbac", 3)
        room["group"]["letter"] = "A"
        answers = [["Alice", "Âne", "Athènes"], ["Alice", "Antilope", "Anvers"], ["Anne", "chat", "Alger"]]
        for i, answer in enumerate(answers):
            self.assertEqual(self.action(room, str(i), "captain" if not i else "player", "bac", 101+i, answers=answer), 200)
            if i < 2:
                self.assertNotIn("review", snapshot(room, 101+i, "2"))
        self.assertEqual(self.gains(room, 103), [5, 5, 4])
        self.assertEqual(group_review_remaining(room, 103), 30)
        before = copy.deepcopy(room)
        for key, role in [("0", "captain"), ("0", "host"), ("bad", "player"), ("1", "captain")]:
            self.assertEqual(self.action(room, key, role, "judge_bac", 104, seat=0, category=0, reject=True), 409)
        self.assertEqual(room, before)
        self.assertEqual(self.action(room, "1", "player", "judge_bac", 104, seat=0, category=0, reject=1), 400)
        for _ in range(2):
            self.assertEqual(self.action(room, "1", "player", "judge_bac", 104, seat=0, category=0, reject=True), 200)
        self.assertEqual(self.gains(room, 104), [5, 5, 4])
        peer = snapshot(room, 104, "2")["review"][0]["entries"][0]["peer"]
        self.assertEqual((peer["count"], peer["needed"], peer["mine"]), (1, 2, False))
        self.assertEqual(self.action(room, "2", "player", "judge_bac", 105, seat=0, category=0, reject=True), 200)
        self.assertEqual(self.gains(room, 105), [4, 6, 4])
        self.assertEqual(self.action(room, "1", "player", "judge_bac", 106, seat=0, category=0, reject=False), 200)
        self.assertEqual(self.gains(room, 106), [5, 5, 4])
        self.assertEqual(self.action(room, "0", "captain", "judge_bac", 107, seat=1, category=0, reject=True), 200)
        self.assertEqual(self.gains(room, 107), [5, 5, 4])
        self.assertEqual(group_review_remaining(room, 133), 0)
        self.assertEqual(self.action(room, "2", "player", "judge_bac", 133, seat=1, category=0, reject=True), 409)
        self.assertEqual(self.gains(room, 134), [5, 5, 4])

    def test_two_player_bac_automatic_without_review_deadlock(self):
        room = self.room("petitbac", 2)
        room["group"]["letter"] = "A"
        self.assertEqual(self.action(room, "0", "captain", "bac", answers=["Alice", "Âne", "Athènes"]), 200)
        self.assertEqual(self.action(room, "1", "player", "bac", answers=["Anne", "chat", "Alger"]), 200)
        self.assertEqual(self.gains(room, 101), [6, 4])
        self.assertEqual(group_review_remaining(room, 101), 0)
        self.assertIn("pas sur le sens des mots", snapshot(room, 101, "0")["rule"])
        self.assertEqual(self.action(room, "1", "player", "judge_bac", seat=0, category=0, reject=True), 409)

    def test_spoken_peer_vote_and_disqualification_rollback(self):
        for game in ("mimes", "motinterdit"):
            with self.subTest(game=game):
                room = self.room(game)
                data = room["group"]
                data["actor"] = "1"
                self.assertEqual(self.action(room, "1", "player", "guess", guess=data["word"]), 409)
                self.assertEqual(self.action(room, "0", "captain", "guess", guess="Proposition synonyme"), 200)
                self.assertEqual(self.action(room, "0", "captain", "guess", guess="Proposition synonyme"), 409)
                self.assertNotIn("guess_review", snapshot(room, 101, "2"))
                self.assertEqual(self.action(room, "0", "captain", "judge_guess", index=0, approve=True), 409)
                self.assertEqual(self.action(room, "0", "captain", "finish_group"), 409)
                self.assertEqual(self.gains(room, 160), [0, 0, 0, 0])
                for key in ("0", "1", "bad"):
                    self.assertEqual(self.action(room, key, "captain" if key=="0" else "player", "judge_guess", 160, index=0, approve=True), 409)
                for _ in range(2):
                    self.assertEqual(self.action(room, "2", "player", "judge_guess", 161, index=0, approve=True), 200)
                self.assertEqual(self.gains(room, 161), [0, 0, 0, 0])
                self.assertEqual(self.action(room, "3", "player", "judge_guess", 161, index=0, approve=True), 200)
                self.assertEqual(self.gains(room, 161), [3, 2, 0, 0])
                self.assertEqual(self.action(room, "0", "captain", "disqualify", 162, index=0, disqualify=True), 409)
                self.assertEqual(self.action(room, "1", "player", "disqualify", 162, index=0, disqualify=True), 409)
                self.assertEqual(self.action(room, "2", "player", "disqualify", 162, index=1, disqualify=True), 409)
                self.assertEqual(self.action(room, "2", "player", "disqualify", 162, index=0, disqualify=True), 200)
                self.assertEqual(self.gains(room, 162), [3, 2, 0, 0])
                self.assertEqual(self.action(room, "3", "player", "disqualify", 162, index=0, disqualify=True), 200)
                self.assertEqual(self.gains(room, 162), [0, 0, 0, 0])
                self.assertEqual(self.action(room, "2", "player", "disqualify", 163, index=0, disqualify=False), 200)
                self.assertEqual(self.gains(room, 163), [3, 2, 0, 0])
                self.assertEqual(self.action(room, "3", "player", "judge_guess", 164, index=0, approve=False), 200)
                self.assertEqual(self.gains(room, 164), [0, 0, 0, 0])
                self.assertEqual(self.action(room, "3", "player", "judge_guess", 190, index=0, approve=True), 409)

    def test_small_spoken_class_exact_automatic_no_neutral_vote(self):
        for size in (2, 3):
            for game in ("mimes", "motinterdit"):
                with self.subTest(size=size, game=game):
                    room = self.room(game, size)
                    data = room["group"]
                    data["actor"] = "1"
                    self.assertIn(data["word"], snapshot(room, 101, "1")["secret"])
                    self.assertEqual(snapshot(room, 101, "0")["secret"], "")
                    self.assertEqual(self.action(room, "0", "captain", "guess", guess=data["word"]), 200)
                    self.assertEqual(self.gains(room, 101), [3, 2] + [0]*(size-2))
                    self.assertEqual(group_review_remaining(room, 101), 0)
                    self.assertIn("moins de deux joueurs neutres", snapshot(room, 101, "0")["rule"])
                    self.assertEqual(self.action(room, "1", "player", "disqualify", index=0, disqualify=True), 409)
                    if size == 3:
                        self.assertEqual(self.action(room, "2", "player", "disqualify", index=0, disqualify=True), 409)

    def test_expiry_without_votes_final_round_and_no_captain_override(self):
        room = self.room("motinterdit", 4)
        room["turn"] = 5
        room["group"]["actor"] = "1"
        self.assertEqual(self.action(room,"0","captain","guess",guess="Une approximation"),200)
        self.assertEqual(snapshot(room,160,"0")["phase"],"end")
        self.assertEqual(group_review_remaining(room,160),30)
        self.assertEqual(self.gains(room,160),[0,0,0,0])
        self.assertEqual(group_review_remaining(room,190),0)
        self.assertEqual(self.gains(room,190),[0,0,0,0])
        self.assertEqual(self.action(room,"2","player","judge_guess",190,index=0,approve=True),409)
        self.assertEqual(self.action(room,"0","captain","judge_guess",190,index=0,approve=True),409)

    def test_exact_precedence_and_earliest_peer_approved_alternative(self):
        room = self.room("mimes", 5)
        room["group"]["actor"] = "1"
        self.assertEqual(self.action(room, "0", "captain", "guess", guess="Première proposition"), 200)
        self.assertEqual(self.action(room, "2", "player", "guess", guess="Seconde proposition"), 200)
        for k in ("3", "4"):
            self.assertEqual(self.action(room, k, "player", "judge_guess", 160, index=1, approve=True), 200)
        self.assertEqual(self.gains(room, 160), [0, 2, 3, 0, 0])
        for k in ("3", "4"):
            self.assertEqual(self.action(room, k, "player", "judge_guess", 161, index=0, approve=True), 200)
        self.assertEqual(self.gains(room, 161), [3, 2, 0, 0, 0])
        other = self.room("mimes", 5)
        other["group"]["actor"] = "1"
        self.assertEqual(self.action(other, "2", "player", "guess", guess="Proposition"), 200)
        self.assertEqual(self.action(other, "0", "captain", "guess", guess=other["group"]["word"]), 200)
        self.assertEqual(self.action(other, "3", "player", "judge_guess", 102, index=0, approve=True), 409)
        self.assertEqual(self.gains(other, 102), [3, 2, 0, 0, 0])


class PartyClassHttpTests(unittest.TestCase):
    def setUp(self):
        import test_playbed
        self.app = test_playbed.app.app
        # All identities are fictional and registered in the test database.
        self.clients = []
        for i in range(5):
            client = self.app.test_client()
            client.environ_base["REMOTE_ADDR"] = f"192.0.2.{140+i}"
            self.assertEqual(client.get("/compte").status_code, 200)
            with client.session_transaction() as state:
                csrf = state["social_token"]
            self.assertEqual(client.post("/compte/acces", data=dict(token=csrf, mode="register", handle=f"classreview{i}", password="Fictitious-review-password")).status_code, 200)
            self.clients.append(client)

    def start_class(self, game, size):
        host = self.clients[0]
        prefix = "/action-verite/classe/"
        result = host.post(prefix+"creer", data=dict(age=18))
        self.assertEqual(result.status_code, 302)
        path = result.location
        code = path.rsplit("/",1)[-1]
        for client in self.clients[1:size]:
            self.assertEqual(client.post(prefix+"rejoindre",data=dict(code=code,age=18)).location,path)
        selection = host.get(path).text
        from action_verite import PARTY_GAMES as CLASS_GAMES
        self.assertEqual(len(CLASS_GAMES),19)
        for listed in ("coffre", "bingo", "petitbac", "mimes", "motinterdit"):
            self.assertIn(listed, CLASS_GAMES)
            self.assertNotIn(f'value="{listed}"', selection)
        self.assertNotIn('telephone', CLASS_GAMES)
        self.assertNotIn('id="class-game"',selection)
        self.assertIn('Démarrer Action ou Vérité',selection)
        self.assertNotIn('jeux de classe disponibles',self.clients[1].get(path).text)
        # Ordinary catalogue/Hub Party is still selectable; the legacy class
        # engine is tested through its unchanged host-authorized POST below.
        hub=host.get('/salles?jeu=party&party_game='+game).text
        self.assertIn('data-create="party"',hub)
        for listed in ("coffre", "bingo", "petitbac", "mimes", "motinterdit", "telephone"):
            self.assertIn(f'value="{listed}"',hub)
        self.assertEqual(host.post(path+"/demarrer",data=dict(game=game)).status_code,302)
        page = host.get(path).text
        self.assertIn('data-role="captain"',page)
        self.assertIn('data-classroom="true"',page)
        for marker in ('bingo-live-number', 'bingo-live-claim'):
            self.assertIn(f'id="{marker}" class="sr-only" role="status" aria-live="polite" aria-atomic="true"',page)
        self.assertIn('id="prompt" role="status" tabindex="-1"',page)
        self.path = path
        self.state = "/party/C"+code+"/state"
        self.code = "C"+code
        self.match = host.get(self.state).json["match"]
        self.assertEqual(self.clients[size].get(self.state).status_code,403)
        self.assertEqual(self.post(0, "next", turn=0).status_code,200)
        self.assertEqual(self.post(size, "next", turn=1).status_code,403)

    def post(self, i, action, turn=1, **fields):
        return self.clients[i].post(self.state,json=dict(action=action,turn=turn,match=self.match,**fields))

    def fixture_room(self, modify):
        # Deterministic game fixtures in the isolated local database, never on a live site.
        from database import db_connection
        with db_connection() as conn:
            raw = conn.execute("SELECT state FROM party_rooms WHERE code=?",(self.code,)).fetchone()["state"]
            state = json.loads(raw)
            modify(state)
            conn.execute("UPDATE party_rooms SET state=? WHERE code=?",(json.dumps(state),self.code))

    def test_class_real_participation_and_review_commit(self):
        self.start_class("bingo", 2)
        def bingo(state):
            state["group"]["cards"][state["host"]] = list(range(1,10))
            state["group"]["draws"] = list(range(1,31))
            state["group"]["start"] = time.time()-3
        self.fixture_room(bingo)
        self.assertTrue(self.clients[0].get(self.state).json["bingo_claim"])
        result = self.post(0, "bingo")
        self.assertEqual(result.status_code, 200)
        self.assertEqual([p["score"] for p in result.json["players"]], [3,0])
        self.assertEqual(self.post(1, "bingo").status_code, 409)
        self.assertEqual(self.post(0, "next").json["turn"], 2)
        self.assertEqual(self.clients[0].get(self.state).json["players"][0]["score"], 3)

        self.start_class("petitbac", 3)
        letter = self.clients[0].get(self.state).json["letter"]
        for i in range(3):
            res = self.post(i,"bac",answers=[letter+"alpha"+str(i),letter+"beta"+str(i),letter+"gamma"+str(i)])
            self.assertEqual(res.status_code,200)
        self.assertEqual(self.post(0,"judge_bac",seat=0,category=0,reject=True).status_code,409)
        for _ in range(2):
            self.assertEqual(self.post(1,"judge_bac",seat=0,category=0,reject=True).status_code,200)
        self.assertEqual(self.clients[0].get(self.state).json["players"][0]["score"], 6)
        # The response may be lost: reload using the same session and infer
        # the already recorded vote from the authoritative view, not a local toggle.
        resumed = self.clients[1].get(self.state).json["review"][0]["entries"][0]["peer"]
        self.assertTrue(resumed["mine"])
        self.assertEqual(resumed["count"], 1)
        self.assertEqual(self.post(2,"judge_bac",seat=0,category=0,reject=True).status_code,200)
        self.assertEqual(self.clients[0].get(self.state).json["players"][0]["score"], 4)
        self.assertEqual(self.post(0,"next").status_code,409)
        # Wrong match/turn must never overwrite the score.
        self.assertEqual(self.post(2,"judge_bac",turn=0,seat=0,category=0,reject=False).status_code,409)
        self.assertEqual(self.post(2,"judge_bac",seat=0,category=0,reject=False).status_code,200)
        self.assertEqual(self.clients[0].get(self.state).json["players"][0]["score"],6)
        with patch("party.time.time", return_value=time.time()+32):
            self.assertEqual(self.post(0,"next").status_code,200)
        current=self.clients[0].get(self.state).json
        self.assertEqual(current["turn"],2)
        self.assertEqual(current["players"][0]["score"],6)
        self.assertNotIn("review",current)
        self.assertEqual(self.post(1,"judge_bac",seat=0,category=0,reject=True).status_code,409)

        for game in ("mimes", "motinterdit"):
            self.start_class(game, 4)
            def spoken(state):
                keys=list(state["players"])
                state["group"]["actor"]=keys[1]
                state["group"]["word"]="Mot exact"
            self.fixture_room(spoken)
            self.assertIn("Mot exact", self.clients[1].get(self.state).json["secret"])
            self.assertEqual(self.clients[0].get(self.state).json["secret"], "")
            self.assertEqual(self.post(0,"guess",guess="Mot exact").status_code,200)
            self.assertEqual(self.post(0,"judge_guess",index=0,approve=True).status_code,409)
            self.assertEqual(self.post(0,"disqualify",index=0,disqualify=True).status_code,409)
            self.assertEqual(self.post(1,"disqualify",index=0,disqualify=True).status_code,409)
            self.assertEqual(self.post(2,"disqualify",index=0,disqualify=True).status_code,200)
            self.assertEqual(self.post(3,"disqualify",index=0,disqualify=True).status_code,200)
            self.assertEqual([p["score"] for p in self.clients[0].get(self.state).json["players"]], [0,0,0,0])
            self.assertEqual(self.post(2,"disqualify",index=0,disqualify=False).status_code,200)
            self.assertEqual([p["score"] for p in self.clients[0].get(self.state).json["players"]], [3,2,0,0])
            self.assertEqual(self.post(0,"next").status_code,409)
            with patch("party.time.time", return_value=time.time()+32):
                self.assertEqual(self.post(0,"next").status_code,200)
            self.assertEqual([p["score"] for p in self.clients[0].get(self.state).json["players"]], [3,2,0,0])

"""Lancer avec python -m unittest discover -s tests, dans un processus dédié."""
import json
import logging
import os
from pathlib import Path
import tempfile
import time
import unittest
from datetime import datetime, timezone
from unittest.mock import patch

TEMP = tempfile.TemporaryDirectory()
os.environ.update(PLAYBED_SQLITE_PATH=str(Path(TEMP.name) / "test.db"),
                  SECRET_KEY="playbed-tests-only", SESSION_COOKIE_SECURE="0")
os.environ["DATABASE_URL"] = os.environ.get("PLAYBED_TEST_DATABASE_URL", "")

import app
import core
from database import db_connection, init_db
from engagement import leaderboard_for, rank_for

app.app.testing = True


class PlayBedTest(unittest.TestCase):
    def setUp(self):
        self.client = app.app.test_client()

    def player(self, name):
        client = app.app.test_client()
        self.assertEqual(client.post("/pseudo", data={"pseudo": name}).status_code, 302)
        return client

    def test_01_first_request(self):
        with self.assertNoLogs(app.app.logger, level=logging.ERROR):
            self.assertEqual(self.client.get("/").status_code, 200)
            self.assertEqual(self.client.get("/ready").json["status"], "ok")
            self.assertEqual(self.client.get("/health").json["version"], "4.0")

    def test_readiness(self):
        with patch.object(core, "check_schema", side_effect=RuntimeError), self.assertLogs(app.app.logger, level="ERROR"):
            self.assertEqual(self.client.get("/ready").status_code, 503)
            self.assertEqual(self.client.get("/health").status_code, 200)

    def test_games(self):
        self.assertEqual(len(app.GAMES), 12)
        client = self.player("Camille")
        with self.assertNoLogs(app.app.logger, level=logging.ERROR):
            for slug in app.GAMES:
                with self.subTest(game=slug):
                    result = client.get("/start/" + slug, follow_redirects=True)
                    self.assertEqual(result.status_code, 200)
                    self.assertNotEqual(result.request.path, "/")
            for path in ["/profil", "/classement", "/classement/periode/jour",
                         "/affronter", "/admin/login", "/contact"]:
                self.assertEqual(client.get(path).status_code, 200, path)

    def test_ranks_and_migrations(self):
        with db_connection() as conn:
            for name, points in [("Alice", 50), ("Alice", 50), ("Zoe", 100), ("Bob", 100)]:
                conn.execute("INSERT INTO scores(pseudo, game, points, created_at) VALUES (?,?,?,?)",
                             (name, "pendu", points, datetime.now(timezone.utc).isoformat()))
        init_db()
        for period in ("general", "jour", "semaine", "mois"):
            rows, records = leaderboard_for(db_connection, app.GAMES, period)
            names = [r["pseudo"] for r in rows if r["pseudo"] in ("Bob", "Zoe", "Alice")]
            self.assertEqual(names, ["Bob", "Zoe", "Alice"])
            for index, row in enumerate(rows, 1):
                self.assertEqual(rank_for(db_connection, row["pseudo"], period), index)
            self.assertEqual(records["pendu"][0]["pseudo"], "Bob")
            self.assertLessEqual(len(records["pendu"]), 5)
        self.assertEqual(self.client.get("/joueur/Alice").status_code, 200)

    def test_security_and_assets(self):
        config = app.app.config
        self.assertEqual(config["MAX_FORM_PARTS"], 200)
        self.assertEqual(config["MAX_FORM_MEMORY_SIZE"], 131072)
        self.assertEqual(config["MAX_CONTENT_LENGTH"], 1048576)
        worker = self.client.get("/service-worker.js").text
        files = json.loads(worker.split("self.playbedAssets=")[1].split(";")[0])
        self.assertIn("/static/offline.html", files)
        self.assertTrue(any("mobile-drawer.js?v=" in path for path in files))
        for path in files:
            with self.client.get(path) as asset:
                self.assertEqual(asset.status_code, 200, path)
                self.assertNotIn("Set-Cookie", asset.headers)

    def test_rooms(self):
        creator = self.player("Leo")
        guest = self.player("Lina")
        for create, data, join in [
            ("/imposteur/creer", {"visibility": "private", "max_players": 5, "impostor_count": 1},
             "/imposteur/rejoindre"),
            ("/action-verite/classe/creer", {"name": "Leo", "age": 20},
             "/action-verite/classe/rejoindre"),
        ]:
            with self.subTest(create=create):
                result = creator.post(create, data=data)
                self.assertEqual(result.status_code, 302)
                room = result.location
                code = room.split("/")[-1]
                response = guest.post(join, data={"code": code, "name": "Lina", "age": 20},
                                      follow_redirects=True)
                self.assertEqual(response.request.path, room)
                self.assertEqual(response.status_code, 200)
                self.assertIn("Lina", creator.get(room).text)
                self.assertTrue(guest.get(room + "/etat").json["updated_at"])

    def test_imposteur_start(self):
        creator = self.player("Chris")
        room = creator.post("/imposteur/creer", data={
            "visibility": "private", "max_players": 3, "impostor_count": 1
        }).location
        code = room.split("/")[-1]
        for name in ("Jean", "Rose"):
            self.player(name).post("/imposteur/rejoindre", data={"code": code})
        self.assertEqual(creator.post(room + "/demarrer", follow_redirects=True).status_code, 200)
        with db_connection() as conn:
            row = conn.execute("SELECT status, round_no FROM im_rooms WHERE code = ?", (code,)).fetchone()
            self.assertEqual((row["status"], row["round_no"]), ("playing", 1))

    def test_versus_tie(self):
        one, two = self.player("Olivier"), self.player("Sarah")
        match = one.post("/affronter", data={"game": "pom", "stake": 100}).location
        two.post(match + "/accepter")
        for player in (one, two):
            player.get(match + "/jouer", follow_redirects=True)
            with player.session_transaction() as state:
                guess = state["current_game"]["secret"]
            player.post("/play/pom", data={"guess": guess})
        result = app.versus.get_match(match.split("/")[-1])
        self.assertEqual(result["status"], "finished")
        self.assertEqual(result["creator_score"], result["opponent_score"])
        self.assertIsNone(result["winner_name"])

    def test_versus(self):
        one, two = self.player("Noe"), self.player("Ava")
        result = one.post("/affronter", data={"game": "quiz", "stake": 100})
        self.assertEqual(result.status_code, 302)
        match = result.location
        self.assertEqual(two.post(match + "/accepter").status_code, 302)
        self.assertEqual(one.post(match + "/annuler").status_code, 302)
        self.assertEqual(app.versus.get_match(match.split("/")[-1])["status"], "cancelled")
        with db_connection() as conn:
            rows = conn.execute("SELECT balance FROM versus_wallets WHERE pseudo IN ('Noe','Ava')").fetchall()
            self.assertEqual([r["balance"] for r in rows], [1000, 1000])

    def test_score_once_and_logout(self):
        client = self.player("Nina")
        client.get("/start/pom", follow_redirects=True)
        with client.session_transaction() as state:
            answer = state["current_game"]["secret"]
        for _ in range(2):
            self.assertEqual(client.post("/play/pom", data={"guess": answer}).status_code, 200)
        with db_connection() as conn:
            row = conn.execute("SELECT COUNT(*) AS n FROM scores WHERE pseudo = ?", ("Nina",)).fetchone()
            self.assertEqual(row["n"], 1)
        client.get("/logout")
        self.assertEqual(client.get("/profil").status_code, 302)

    def test_maintenance(self):
        with db_connection() as conn:
            conn.execute("INSERT INTO admin_settings (key, value, updated_at) VALUES (?, ?, ?)",
                         ("maintenance_mode", "1", datetime.now(timezone.utc).isoformat()))
        try:
            self.assertEqual(self.client.get("/").status_code, 503)
            self.assertEqual(self.client.get("/ready").status_code, 200)
        finally:
            with db_connection() as conn:
                conn.execute("DELETE FROM admin_settings WHERE key = ?", ("maintenance_mode",))

    def test_home_selection(self):
        response = self.client.post("/pseudo", data={"pseudo": "Lina", "jeu": "memory"},
                                    follow_redirects=True)
        self.assertEqual(response.request.path, "/play/memory")
        with self.client.session_transaction() as session:
            board = session["current_game"]["memory_board"]
            self.assertCountEqual(board, "ABCDEFGH" * 2)
        flip = self.client.post("/api/memory-flip", json={"index": 0})
        self.assertEqual(flip.json["icon"], board[0])

    def test_party(self):
        host = self.client
        path = host.post("/party/create").location
        code = path.split("/")[-1]
        self.assertIn(b"<svg", host.get(path + "/qr").data)
        state = path + "/state"

        def post(client, turn, number=None):
            return client.post(state, json=dict(action="vote" if number else "next",
                                                turn=turn, match=1, number=number))

        self.assertEqual(post(host, 0).status_code, 409)
        phones = [app.app.test_client() for _ in range(26)]
        self.assertEqual(phones[0].get(state).status_code, 403)
        for i, phone in enumerate(phones):
            response = phone.post("/party/join", data=dict(code=code, name=f"Joueur{i}"))
            self.assertEqual(response.status_code, 302 if i < 25 else 409)
        self.assertEqual(post(phones[0], 0).status_code, 403)
        self.assertEqual(post(host, 0).json["phase"], "vote")
        self.assertEqual(post(host, 0).status_code, 409)
        for turn in range(1, 6):
            self.assertEqual(post(phones[0], turn, 10).status_code, 400)
            self.assertEqual(post(phones[0], turn, 8).json["mine"], 8)
            self.assertEqual(post(phones[0], turn, 7).status_code, 409)
            view = host.get(state).json
            self.assertIsNone(view["mine"])
            self.assertNotIn("number", view["players"][0])
            for phone in phones[1:25]:
                post(phone, turn, 9)
            result = host.get(state).json
            self.assertEqual(result["phase"], "end" if turn == 5 else "reveal")
            self.assertEqual([p["score"] for p in result["players"]], [8 * turn] + [0] * 24)
            after = post(host, turn).json
        self.assertEqual(after["phase"], "lobby")
        self.assertEqual(after["match"], 2)
        self.assertEqual(after["players"][0]["score"], 0)

    def test_party_timeout(self):
        path = self.client.post("/party/create").location
        code = path.split("/")[-1]
        state = path + "/state"
        phones = [app.app.test_client() for _ in range(2)]
        for phone, name in zip(phones, ("Mina", "Paul")):
            phone.post("/party/join", data=dict(code=code, name=name))
        self.client.post(state, json=dict(action="next", turn=0, match=1))
        vote = dict(action="vote", number=4, turn=1, match=1)
        phones[0].post(state, json=vote)
        with patch("party.time.time", return_value=time.time() + 21):
            self.assertEqual(phones[1].post(state, json=vote).status_code, 409)
            view = self.client.get(state).json
            self.assertEqual(view["phase"], "reveal")
            self.assertEqual([p["score"] for p in view["players"]], [4, 0])
        with db_connection() as conn:
            conn.execute("UPDATE party_rooms SET expires_at = 0 WHERE code = ?", (code,))
        self.assertEqual(self.client.get(state).status_code, 404)

    def test_accounts_and_friends(self):
        def form(client, endpoint, **fields):
            client.get("/compte")
            with client.session_transaction() as state:
                fields["token"] = state["social_token"]
            return client.post("/compte/" + endpoint, data=fields)

        a, b = self.client, app.app.test_client()
        password = "test-playbed-only"
        for client, handle in ((a, "Maya"), (b, "Ivan")):
            response = form(client, "acces", mode="register", handle=handle, password=password)
            self.assertEqual(response.status_code, 200)
            self.assertIn("@" + handle.lower(), client.get("/compte").text)
        self.assertEqual(a.post("/compte/avatar", data={"avatar": "5"}).status_code, 403)
        self.assertEqual(form(a, "avatar", avatar=5).status_code, 302)
        self.assertIn("#ff9bce", b.get("/joueur/@maya").text)
        self.assertNotIn("googletagmanager.com", a.get("/compte").text)
        self.assertEqual(form(a, "amis", action="add", handle="MAYA").status_code, 400)
        self.assertEqual(form(a, "amis", action="add", handle="@ivan").status_code, 302)
        self.assertEqual(form(a, "amis", action="accept", handle="ivan").status_code, 403)
        self.assertIn("Accepter", b.get("/compte").text)
        self.assertEqual(form(b, "amis", action="accept", handle="maya").status_code, 302)
        self.assertIn("Retirer", a.get("/compte").text)
        path = a.post("/party/create").location
        code = path.split("/")[-1]
        self.assertEqual(form(b, "amis", action="invite", handle="maya", code=code).status_code, 403)
        self.assertEqual(form(a, "amis", action="invite", handle="ivan", code=code).location, path)
        self.assertIn(path, b.get("/compte").text)
        b.post("/party/join", data=dict(code=code, name="Maya"))
        self.assertEqual(a.get(path + "/state").json["players"][0]["name"], "@ivan")
        form(b, "amis", action="remove", handle="maya")
        self.assertNotIn(path, b.get("/compte").text)
        self.assertNotIn("@ivan", a.get("/compte").text)
        a.post("/pseudo", data=dict(pseudo="Maya"))
        self.assertIn("@maya", a.get("/profil").text)
        form(a, "sortir")
        self.assertEqual(a.get("/profil").status_code, 302)
        self.assertEqual(form(a, "acces", handle="maya", password=password+"1").status_code, 400)
        self.assertEqual(form(a, "acces", handle="@Maya", password=password).status_code, 302)
        with a.session_transaction() as state:
            self.assertEqual(state["avatar"], 5)
        with db_connection() as conn:
            row = conn.execute("SELECT password_hash FROM player_accounts WHERE handle='@maya'").fetchone()
            self.assertNotIn(password, row["password_hash"])

    def test_party_modes(self):
        for game in ("alibi", "double", "mot", "amis"):
            with self.subTest(game=game):
                self.client.environ_base["REMOTE_ADDR"] = "192.0.2.10"
                path = self.client.post("/party/create", data={"game": game}).location
                state = path + "/state"
                phones = [app.app.test_client() for _ in range(3)]
                for i, phone in enumerate(phones):
                    phone.environ_base["REMOTE_ADDR"] = f"192.0.2.{i+1}"
                    phone.post("/party/join", data=dict(code=path.split("/")[-1], name=f"Test{i}"))
                for turn in range(1, 13):
                    view = self.client.post(state, json=dict(action="next", turn=turn-1, match=1)).json
                    self.assertEqual(view["game"], game)
                    self.assertEqual(view["secret"], "")
                    self.assertNotIn("agents", view)
                    self.assertNotIn("deck", view)
                    private = [phone.get(state).json for phone in phones]
                    if game == "alibi":
                        self.assertEqual(sum("bluffes" in v["secret"] for v in private), 1)
                        self.assertEqual(phones[0].post(state, json=dict(action="vote", number=1,
                                         turn=turn, match=1)).status_code, 400)
                    if game == "double":
                        self.assertEqual(sum("Fais gagner" in v["secret"] for v in private), 2)
                    for i, phone in enumerate(phones):
                        if private[i]["can_vote"]:
                            choice = (i+1) % 3 + 1 if game == "alibi" else 1
                            self.assertEqual(phone.post(state, json=dict(action="vote", number=choice,
                                             turn=turn, match=1)).status_code, 200)
                    view = self.client.get(state).json
                    self.assertIn(view["phase"], ("reveal", "end"))
                    if game == "amis":
                        self.assertEqual(sum(p["gain"] for p in view["players"]), 2)
                    if view["phase"] == "end":
                        break
                self.assertEqual(view["phase"], "end")

    def test_password_recovery(self):
        def form(client, endpoint, **fields):
            client.get("/compte")
            with client.session_transaction() as state:
                fields["token"] = state["social_token"]
            return client.post("/compte/" + endpoint, data=fields)

        owner, reset = self.client, app.app.test_client()
        original = "Mot-de-passe-initial"
        password = "Mot-de-passe-remplace"
        response = form(owner, "acces", mode="register", handle="aicha", password=original)
        code = response.text.split('id="recovery-code">')[1].split("<")[0]
        self.assertNotIn(code, owner.get("/compte").text)
        fields = dict(handle="@aicha", password=password, confirm=password)
        self.assertEqual(form(reset, "recuperer", code="incorrect", **fields).status_code, 400)
        self.assertEqual(form(reset, "recuperer", code=code, **fields).status_code, 200)
        self.assertEqual(form(reset, "recuperer", code=code, **fields).status_code, 400)
        self.assertNotIn("@aicha", owner.get("/compte").text)
        self.assertEqual(form(reset, "acces", handle="aicha", password=original).status_code, 400)
        self.assertEqual(form(reset, "acces", handle="aicha", password=password).status_code, 302)
        self.assertIn('id="recovery-code"', form(reset, "nouveau-code", password=password).text)

    def test_classroom(self):
        prefix = "/action-verite/classe/"
        host = self.client
        path = host.post(prefix+"creer", data=dict(name="Capitaine", age=18)).location
        code = path.split("/")[-1]
        phones = [host]
        for i in range(25):
            phone = app.app.test_client()
            response = phone.post(prefix+"rejoindre", data=dict(name=f"Eleve{i}", age=16, code=code))
            if i < 24:
                self.assertEqual(response.location, path)
                phones.append(phone)
            else:
                self.assertIn("déjà 25 joueurs", response.text)
        self.assertIn("25/25", host.get(path).text)
        state = "/party/C"+code+"/state"
        host.post(path+"/demarrer", data={"game": "coffre"})
        self.assertIn('data-role="captain"', host.get(path).text)
        self.assertEqual(phone.get(state).status_code, 403)
        match = host.get(state).json["match"]
        self.assertEqual(phones[1].post(path+"/retour").status_code, 403)
        host.post(state, json=dict(action="next", turn=0, match=match))
        for client in phones:
            response = client.post(state, json=dict(action="vote", number=1, turn=1, match=match))
            self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["phase"], "reveal")
        self.assertEqual([p["score"] for p in response.json["players"]], [1]*25)
        host.post(path+"/retour")
        self.assertEqual(host.get(state).status_code, 404)
        self.assertIn("25/25", phones[1].get(path).text)
        host.post(path+"/demarrer")
        self.assertEqual(host.get(path+"/etat").json["status"], "playing")

    def test_all_games_25(self):
        from party_games import begin, snapshot, GAMES
        self.assertEqual(len(GAMES), 15)
        for game in GAMES:
            with self.subTest(game=game):
                players = {str(i): dict(name=f"Joueur{i}", score=0) for i in range(25)}
                room = dict(players=players, game=game, match=1)
                for turn in range(1, 26):
                    room.update(turn=turn, votes={})
                    begin(room, 100)
                    for i, key in enumerate(players):
                        view = snapshot(room, 106, key)
                        if view["can_vote"]:
                            number = i % len(view["options"]) + 1
                            room["votes"][key] = number if number != view["banned"] else number % 25 + 1
                            if game in ("feu", "pile"):
                                room["challenge"]["times"][key] = i / 10
                    result = snapshot(room, 200, None)
                    self.assertIn(result["phase"], ("reveal", "end"))
                    for p, row in zip(players.values(), result["players"]):
                        p.update(score=row["score"], out=row.get("out", False))
                    if result["phase"] == "end":
                        break
                self.assertEqual(result["phase"], "end")
                if game == "amis":
                    self.assertEqual(turn, 25)

    def test_pom(self):
        state = core.new_game("pom")
        with app.app.test_request_context(method="POST", data={"guess": state["secret"]}):
            core.handle_pom(state)
        self.assertTrue(state["finished"])
        self.assertEqual(state["attempts"], 1)

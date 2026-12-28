"""Real local HTTP rooms plus production JS in a modeled DOM, no legacy identity.

The Node client forwards each mutation to this isolated test server once,
discards its successful response before application JS sees it, then polls.
No real browser, network interruption, seeded board, or production user.
"""
import json
from pathlib import Path
import subprocess
from threading import Thread
import unittest
from unittest.mock import patch

from werkzeug.serving import make_server
import test_guest_game_gates as guest_fixture

app = guest_fixture.app
SCRIPT = Path(__file__).with_name("guest_lost_response_dom.cjs")


class GuestLostResponse(unittest.TestCase):
    def setUp(self):
        self.guests = guest_fixture.GuestGameGates()
        self.server = make_server("127.0.0.1", 0, app, threaded=True)
        self.worker = Thread(target=self.server.serve_forever, daemon=True)
        self.worker.start()
        self.addCleanup(self.close_server)

    def close_server(self):
        self.server.shutdown()
        self.worker.join()
        self.server.server_close()

    def players(self, page):
        players = [self.guests.client(), self.guests.client()]
        for player in players:
            self.guests.enter(player, page)
        return players

    def json_ok(self, response):
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.is_json)
        return response.json

    def drive(self, game, path, code, players, token_key):
        name = app.config["SESSION_COOKIE_NAME"]
        # The test runner sees only the two fictitious guests' real cookies.
        # Neither the application nor the process receives production data.
        config = {
            "origin": f"http://127.0.0.1:{self.server.server_port}",
            "game": game, "path": path, "code": code,
            "players": [
                {"cookie": name + "=" + p.get_cookie(name).value,
                 "token": self.guests.token(p, token_key),
                 "ip": p.environ_base["REMOTE_ADDR"]}
                for p in players
            ],
        }
        result = subprocess.run(["node", str(SCRIPT)], input=json.dumps(config),
                                text=True, capture_output=True, timeout=40)
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        return json.loads(result.stdout)

    def test_classics_lost_committed_move(self):
        for game in ("echecs", "dames"):
            with self.subTest(game=game):
                a, b = self.players("/arcade/classics/" + game)
                path = "/api/classics/" + game

                def post(client, **data):
                    return self.json_ok(client.post(path, json=data, headers={
                        "X-Classics-Token": self.guests.token(client, "classics_token"),
                    }))

                code = post(a, action="create", mode="online")["code"]
                post(b, action="join", code=code)
                initial = self.json_ok(a.get(path, query_string={"code": code}))
                result = self.drive(game, path, code, (a, b), "classics_token")
                final = self.json_ok(a.get(path, query_string={"code": code}))
                self.assertEqual(final["revision"], initial["revision"] + 2)
                self.assertEqual(final["board"], result["board"])
                self.assertEqual(final["turn"], 1)
                self.assertEqual(result["posts"], [1, 1])

    def test_ludo_lost_committed_roll_and_move(self):
        a, b = self.players("/ludo")
        created = a.post("/ludo/create", data={
            "mode": "online", "capacity": 2, "token": self.guests.token(a, "ludo_token"),
        })
        self.assertEqual(created.status_code, 302)
        room = created.location
        code = room.rsplit("/", 1)[1]
        joined = b.post("/ludo/join", data={
            "code": code, "token": self.guests.token(b, "ludo_token"),
        })
        self.assertEqual(joined.status_code, 302)
        path = room + "/state"
        before = self.json_ok(a.get(path))
        with patch("ludo_routes.START_DELAY", 0):
            initial = self.json_ok(a.post(path, json={
                "action": "start", "revision": before["revision"],
            }, headers={"X-Ludo-Token": self.guests.token(a, "ludo_token")}))
        # Only the random number is deterministic, not the room or movement.
        with patch("ludo_engine.randbelow", return_value=5):
            result = self.drive("ludo", path, code, (a, b), "ludo_token")
        final = self.json_ok(a.get(path))
        self.assertEqual(final["revision"], initial["revision"] + 2)
        self.assertEqual(final["pieces"], result["pieces"])
        self.assertEqual(result["posts"], [2, 0])
        events = [e for e in final["events"] if e["revision"] > initial["revision"]]
        self.assertEqual([e["kind"] for e in events], ["roll", "move"])
        self.assertEqual([e["revision"] for e in events],
                         [initial["revision"] + 1, initial["revision"] + 2])

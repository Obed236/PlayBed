"""Active native rooms through real, explicit guest onboarding (no legacy fixture)."""
import unittest
from unittest.mock import patch

import test_guest_game_gates as guest_fixture

app = guest_fixture.app
CLASSICS_FIELDS = (
    "code", "mode", "ready", "seat", "board", "turn", "revision", "players",
    "wins", "offer", "winner", "last", "legal",
)
LUDO_FIELDS = (
    "revision", "you", "host", "mode", "capacity", "players", "started",
    "turn", "die", "last_die", "pieces", "legal", "can_play", "palette",
    "slots", "ranking", "wins", "events", "winner",
)


def snapshot(view, fields):
    return {field: view[field] for field in fields}


class GuestActiveResume(unittest.TestCase):
    def setUp(self):
        # Reuse the production guest form helper, not its historical fixtures.
        self.guests = guest_fixture.GuestGameGates()

    def reopen(self, client):
        fresh = self.guests.client()
        fresh.environ_base["REMOTE_ADDR"] = client.environ_base["REMOTE_ADDR"]
        name = app.config["SESSION_COOKIE_NAME"]
        fresh.set_cookie(name, client.get_cookie(name).value)
        return fresh

    def json_ok(self, response):
        self.assertEqual(response.status_code, 200, response.text[:200])
        self.assertTrue(response.is_json)
        return response.json

    def test_classics_active_guest_resume(self):
        for game in ("echecs", "dames"):
            with self.subTest(game=game):
                path = "/arcade/classics/" + game
                api = "/api/classics/" + game
                a, b = self.guests.client(), self.guests.client()
                names = [self.guests.enter(c, path) for c in (a, b)]

                def post(client, **data):
                    return client.post(api, json=data, headers={
                        "X-Classics-Token": self.guests.token(client, "classics_token"),
                    })

                code = self.json_ok(post(a, action="create", mode="online"))["code"]
                self.json_ok(post(b, action="join", code=code))

                def state(client):
                    return self.json_ok(client.get(api, query_string={"code": code}))

                start = state(a)
                self.assertEqual(start["players"], [name + " (invité)" for name in names])
                self.assertEqual((start["seat"], state(b)["seat"]), (1, 2))
                self.assertEqual(start["mode"], "online")
                move = [65, 56] if game == "dames" else start["legal"][0]
                self.assertIn(move, start["legal"])
                after = self.json_ok(post(a, action="move", code=code, move=move,
                                          revision=start["revision"]))
                self.assertNotEqual(after["board"], start["board"])
                self.assertEqual(after["revision"], start["revision"] + 1)
                self.assertEqual(after["turn"], 2)

                # Reopen both seats without performing a join/create again.
                before = [state(c) for c in (a, b)]
                reopened = [self.reopen(c) for c in (a, b)]
                for client, expected in zip(reopened, before):
                    page = client.get(path + "?resume=1")
                    self.assertEqual(page.status_code, 200)
                    self.assertIn(f'data-resume="{code}"', page.text)
                    self.assertEqual(snapshot(state(client), CLASSICS_FIELDS),
                                     snapshot(expected, CLASSICS_FIELDS))
                a, b = reopened
                stale = post(a, action="move", code=code, move=move,
                             revision=start["revision"])
                self.assertEqual(stale.status_code, 409)
                self.assertEqual(snapshot(state(a), CLASSICS_FIELDS),
                                 snapshot(after, CLASSICS_FIELDS))

                opponent = state(b)
                self.assertTrue(opponent["legal"])
                second_move = [36, 47] if game == "dames" else opponent["legal"][0]
                self.assertIn(second_move, opponent["legal"])
                second = self.json_ok(post(b, action="move", code=code,
                                           move=second_move,
                                           revision=opponent["revision"]))
                both = state(a)
                self.assertEqual(both["board"], second["board"])
                self.assertEqual(both["revision"], after["revision"] + 1)
                self.assertEqual(both["turn"], 1)
                new = self.reopen(a)
                self.assertIn(f'data-resume="{code}"', new.get(path + "?resume=1").text)
                self.assertEqual(snapshot(state(new), CLASSICS_FIELDS),
                                 snapshot(both, CLASSICS_FIELDS))

                if game == "dames":
                    # The exact real opening used by the browser test leads
                    # to a mandatory two-jump sequence; prove it over HTTP as
                    # well, without seeding a position or a guest identity.
                    self.assertIn([63, 54], both["legal"])
                    third = self.json_ok(post(new, action="move", code=code,
                                               move=[63, 54], revision=both["revision"]))
                    capture = state(b)
                    self.assertIn([47, 65, 43], capture["legal"])
                    revived = self.reopen(b)
                    self.assertEqual(revived.get(path + "?resume=1").status_code, 200)
                    self.assertEqual(snapshot(state(revived), CLASSICS_FIELDS),
                                     snapshot(capture, CLASSICS_FIELDS))
                    done = self.json_ok(post(revived, action="move", code=code,
                                              move=[47, 65, 43], revision=capture["revision"]))
                    self.assertEqual(done["revision"], third["revision"] + 1)
                    self.assertEqual(state(new)["board"], done["board"])

    def test_ludo_online_guest_pending_die_resume(self):
        a, b = self.guests.client(), self.guests.client()
        names = [self.guests.enter(c, "/ludo") for c in (a, b)]
        create = a.post("/ludo/create", data={
            "mode": "online", "capacity": 2, "token": self.guests.token(a, "ludo_token"),
        })
        self.assertEqual(create.status_code, 302)
        room = create.location
        code = room.rsplit("/", 1)[1]
        join = b.post("/ludo/join", data={
            "code": code, "token": self.guests.token(b, "ludo_token"),
        })
        self.assertEqual(join.status_code, 302)
        self.assertEqual(join.location, room)

        def state(client):
            return self.json_ok(client.get(room + "/state"))

        def post(client, **data):
            return client.post(room + "/state", json=data, headers={
                "X-Ludo-Token": self.guests.token(client, "ludo_token"),
            })

        with patch("ludo_routes.START_DELAY", 0):
            self.json_ok(post(a, action="start", revision=state(a)["revision"]))
        start = state(a)
        self.assertTrue(start["started"])
        self.assertEqual((start["you"], state(b)["you"]), (0, 1))
        self.assertEqual([p["name"] for p in start["players"]],
                         [name + " (invité)" for name in names])
        # Only the random die is controlled; all room/game states are created
        # and changed by the real routes, with no seeded board or session.
        with patch("ludo_engine.randbelow", return_value=5):
            pending = self.json_ok(post(a, action="roll", revision=start["revision"]))
        self.assertEqual(pending["revision"], start["revision"] + 1)
        self.assertEqual((pending["die"], pending["last_die"]), (6, 6))
        self.assertEqual(sorted(pending["legal"]), [0, 1, 2, 3])
        self.assertTrue(pending["can_play"])

        before = [state(c) for c in (a, b)]
        a, b = [self.reopen(c) for c in (a, b)]
        for client, expected in zip((a, b), before):
            resume = client.get("/ludo/reprendre")
            self.assertEqual(resume.status_code, 302)
            self.assertEqual(resume.location, room)
            page = client.get(room)
            self.assertEqual(page.status_code, 200)
            self.assertIn(f'data-ludo-room="{code}"', page.text)
            self.assertEqual(snapshot(state(client), LUDO_FIELDS),
                             snapshot(expected, LUDO_FIELDS))
        self.assertFalse(state(b)["can_play"])
        self.assertEqual(post(a, action="roll", revision=start["revision"]).status_code, 409)
        self.assertEqual(snapshot(state(a), LUDO_FIELDS), snapshot(pending, LUDO_FIELDS))

        piece = pending["legal"][0]
        moved = self.json_ok(post(a, action="move", piece=piece, revision=pending["revision"]))
        self.assertEqual(moved["revision"], pending["revision"] + 1)
        self.assertEqual(moved["pieces"][0][piece], 0)
        self.assertEqual(moved["pieces"][1], pending["pieces"][1])
        self.assertEqual(post(a, action="move", piece=piece, revision=pending["revision"]).status_code, 409)
        self.assertEqual(snapshot(state(a), LUDO_FIELDS), snapshot(moved, LUDO_FIELDS))
        self.assertEqual(state(b)["pieces"], moved["pieces"])
        self.assertEqual(state(b)["revision"], moved["revision"])

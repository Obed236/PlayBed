"""Integration checks for one authenticated PlayBed identity."""
from datetime import datetime, timezone
import unittest

import test_playbed

app = test_playbed.app
db_connection = test_playbed.db_connection


class IdentityTests(unittest.TestCase):
    _next_client_ip = 145

    def register_or_login(self, client, pseudo, mode="register"):
        # The production rate limiter is shared across the suite. Give each
        # simulated device its own test address, like real separate browsers.
        if not client.environ_base.get("REMOTE_ADDR", "").startswith("198.51.100."):
            type(self)._next_client_ip += 1
            client.environ_base["REMOTE_ADDR"] = f"198.51.100.{type(self)._next_client_ip}"
        client.get("/compte", follow_redirects=True)
        with client.session_transaction() as state:
            csrf = state["social_token"]
        return client.post("/compte/acces", data={
            "handle": pseudo, "password": "un-mot-de-passe-solide",
            "mode": mode, "token": csrf,
        })

    def score_game(self, client):
        self.assertEqual(client.get("/start/pom", follow_redirects=True).status_code, 200)
        with client.session_transaction() as state:
            guess = state["current_game"]["secret"]
        response = client.post("/play/pom", data={"guess": guess})
        self.assertEqual(response.status_code, 200)
        self.assertIn("points-earned", response.text)

    def test_guest_upgrade_uses_session_proof_not_nickname(self):
        owner, other = app.app.test_client(), app.app.test_client()
        name = "IdentityGuest"
        for index, client in enumerate((owner, other), 1):
            # A pre-upgrade session has a server-generated proof and its own
            # guest score. New visitors cannot create such a guest session.
            proof = "legacy-session-proof-" + str(index)
            with client.session_transaction() as state:
                state["pseudo"] = name
                state["guest_progress"] = proof
            with db_connection() as conn:
                conn.execute("INSERT INTO scores(pseudo,game,points,created_at,guest_owner) VALUES (?,?,?,?,?)",
                             (name, "pom", 100, datetime.now(timezone.utc).isoformat(), proof))
            self.assertEqual(client.get("/start/pom").status_code, 302)
        old_score = 73
        with db_connection() as conn:
            conn.execute("INSERT INTO scores(pseudo,game,points,created_at) VALUES (?,?,?,?)",
                         (name, "pom", old_score, datetime.now(timezone.utc).isoformat()))
        self.assertIn('value="identityguest"', owner.get("/compte").text)
        self.assertEqual(self.register_or_login(owner, name).status_code, 200)
        with db_connection() as conn:
            account_rows = conn.execute("SELECT points FROM scores WHERE pseudo=?",
                                        ("@identityguest",)).fetchall()
            guest_rows = conn.execute("SELECT points,guest_owner FROM scores WHERE pseudo=?",
                                      (name,)).fetchall()
        self.assertEqual(len(account_rows), 1)
        self.assertEqual(len(guest_rows), 2)
        self.assertTrue(any(row["points"] == old_score and row["guest_owner"] is None
                            for row in guest_rows))
        self.assertTrue(any(row["guest_owner"] for row in guest_rows))
        profile = owner.get("/profil")
        self.assertIn("@identityguest", profile.text)
        self.assertIn("Mon avatar, mes amis", profile.text)
        self.assertNotIn("googletagmanager.com", profile.text)
        self.assertIn("no-store", profile.headers["Cache-Control"])
        self.assertIn("@identityguest", owner.get("/classement").text)
        self.assertIn("@identityguest", owner.get("/joueur/@identityguest").text)
        self.assertEqual(other.get("/profil").status_code, 302)
        self.assertEqual(other.get("/joueur/" + name).status_code, 404)
        self.assertIn(">IdentityGuest<", other.get("/classement").text)
        self.assertNotIn("/joueur/IdentityGuest", other.get("/classement").text)

    def test_account_wallet_and_pseudo_survive_multiple_devices(self):
        first, second = app.app.test_client(), app.app.test_client()
        name = "unifiedwallet"
        self.assertEqual(self.register_or_login(first, name).status_code, 200)
        self.score_game(first)
        self.assertEqual(self.register_or_login(second, name, mode="login").status_code, 302)
        for client in (first, second):
            self.assertEqual(client.get("/profil").status_code, 200)
        with first.session_transaction() as first_state, second.session_transaction() as second_state:
            token = first_state["versus_player_token"]
            self.assertEqual(second_state["versus_player_token"], token)
            # Even a stale pseudo field must not override an authenticated identity.
            second_state["pseudo"] = "SomeGuest"
        with db_connection() as conn:
            balance = conn.execute("SELECT balance FROM versus_wallets WHERE player_token=?",
                                   (token,)).fetchone()["balance"]
        self.assertGreater(balance, 1000)
        self.assertIn(f"<strong>{balance}</strong>", second.get("/profil").text)
        second.post("/pseudo", data={"pseudo": "OtherName"})
        self.score_game(second)
        with db_connection() as conn:
            rows = conn.execute("SELECT * FROM versus_wallets WHERE pseudo=?", ("@" + name,)).fetchall()
            self.assertEqual(len(rows), 1)
            self.assertGreater(rows[0]["balance"], balance)
            scores = conn.execute("SELECT COUNT(*) AS n FROM scores WHERE pseudo=?", ("@" + name,)).fetchone()
            self.assertEqual(scores["n"], 2)

    def test_reserved_pseudo_sends_to_account_without_granting_identity(self):
        owner, newcomer = app.app.test_client(), app.app.test_client()
        self.assertEqual(self.register_or_login(owner, "therealone").status_code, 200)
        result = newcomer.post("/pseudo", data={"pseudo": "TherealOne", "jeu": "pom"})
        self.assertEqual(result.status_code, 302)
        self.assertIn("/compte?", result.location)
        landing = newcomer.get(result.location)
        self.assertIn('value="therealone"', landing.text)
        self.assertIn('name="jeu" value="pom"', landing.text)
        with newcomer.session_transaction() as state:
            self.assertNotIn("handle", state)
            self.assertNotIn("pseudo", state)
        self.assertEqual(self.register_or_login(newcomer, "therealone").status_code, 400)
        self.assertEqual(self.register_or_login(newcomer, "therealone", "login").status_code, 302)
        self.assertEqual(newcomer.get("/compte").location, "/profil#compte")
        profile = newcomer.get("/profil")
        self.assertIn("@therealone", profile.text)

    def test_avatar_sync_is_not_limited_to_profile_page(self):
        first, second = app.app.test_client(), app.app.test_client()
        self.assertEqual(self.register_or_login(first, "identityavatar").status_code, 200)
        self.assertEqual(self.register_or_login(second, "identityavatar", "login").status_code, 302)
        profile = first.get("/profil")
        for label in ("Max", "Milo", "Sacha", "Léo", "Alex", "Iris"):
            self.assertIn(label, profile.text)
        with first.session_transaction() as state:
            token = state["social_token"]
        self.assertEqual(first.post("/compte/avatar", data={"token": token, "avatar": 4}).status_code, 302)
        # Second device joins a room without opening the account page first.
        second.get("/ludo")
        with second.session_transaction() as state:
            self.assertEqual(state["avatar"], 4)
            self.assertEqual(state["pseudo"], "@identityavatar")
            token = state["ludo_token"]
        result = second.post("/ludo/create", data={"token": token, "name": "BadName", "mode": "online", "capacity": 2})
        self.assertEqual(result.status_code, 302)
        room = second.get(result.location + "/state")
        self.assertEqual(room.json["players"][0]["name"], "@identityavatar")
        self.assertEqual(room.json["players"][0]["avatar"], 4)

    def test_connected_player_uses_account_pseudo_in_classrooms(self):
        client = app.app.test_client()
        self.assertEqual(self.register_or_login(client, "identityclass").status_code, 200)
        result = client.post("/action-verite/classe/creer", data={"name": "OtherName", "age": 20})
        self.assertEqual(result.status_code, 302)
        code = result.location.rsplit("/", 1)[-1]
        with db_connection() as conn:
            row = conn.execute("SELECT name FROM av_players WHERE room_code=?", (code,)).fetchone()
        self.assertEqual(row["name"], "@identityclass")


if __name__ == "__main__":
    unittest.main()

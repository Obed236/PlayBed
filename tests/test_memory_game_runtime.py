"""Disable a game through the real admin form while a player has it open."""
from pathlib import Path
import hashlib
import time
import secrets
import subprocess
import unittest
from unittest.mock import patch

from werkzeug.security import generate_password_hash

import test_playbed

application = test_playbed.app.app
db_connection = test_playbed.db_connection


class MemoryRuntimeTests(unittest.TestCase):
    def player(self, addr):
        client = application.test_client()
        client.environ_base["REMOTE_ADDR"] = addr
        client.get("/compte")
        with client.session_transaction() as state:
            token = state["social_token"]
        resp = client.post("/compte/acces", data={
            "handle": "mem" + secrets.token_hex(5), "password": "memory-fixture-only",
            "mode": "register", "token": token,
        })
        self.assertEqual(resp.status_code, 200)
        return client

    def test_existing_game_paused_and_resumed_without_losing_state_or_score(self):
        admin = application.test_client()
        admin.environ_base["REMOTE_ADDR"] = "192.0.2.192"
        password = "admin-memory-fixture-only"
        environment = {"PLAYBED_ADMIN_USERNAME": "memoryadmin",
                       "PLAYBED_ADMIN_PASSWORD_HASH": generate_password_hash(password),
                       "PLAYBED_ADMIN_PASSWORD": ""}
        with patch.dict("os.environ", environment):
            self.assertEqual(admin.get("/admin/login").status_code, 200)
            with admin.session_transaction() as state:
                token = state["admin_login_token"]
            self.assertEqual(admin.post("/admin/login", data={
                "username": "memoryadmin", "password": password, "login_token": token,
            }).status_code, 302)
            with admin.session_transaction() as state:
                csrf = state["admin_csrf"]

            def toggle(enabled):
                response = admin.post("/admin/jeux/statut", data={
                    "csrf_token": csrf, "game": "memory", "enabled": str(int(enabled)),
                })
                self.assertEqual(response.status_code, 302)

            def score_count():
                with db_connection() as conn:
                    return conn.execute(
                        "SELECT COUNT(*) AS n FROM scores WHERE game = ? AND pseudo = ?",
                        ("memory", player_name)).fetchone()["n"]

            with db_connection() as conn:
                existing = conn.execute("SELECT value FROM admin_settings WHERE key=?",
                                        ("game_enabled:memory",)).fetchone()
            try:
                toggle(True)
                player = self.player("192.0.2.193")
                other = self.player("192.0.2.194")
                self.assertEqual(player.get("/start/memory", follow_redirects=True).status_code, 200)
                with player.session_transaction() as state:
                    board = state["current_game"]["memory_board"]
                    player_name = state["handle"]
                # Seven matched pairs, plus the first card of the final pair.
                indices = [i for symbol in "ABCDEFGH" for i, card in enumerate(board) if card == symbol]
                for index in indices[:-1]:
                    result = player.post("/api/memory-flip", json={"index": index})
                    self.assertEqual(result.status_code, 200)
                    self.assertFalse(result.json["finished"])
                with player.session_transaction() as state:
                    before = dict(state["current_game"])
                self.assertEqual(score_count(), 0)
                toggle(False)
                guest = application.test_client()
                guest.environ_base["REMOTE_ADDR"] = "192.0.2.197"
                denied_guest = guest.post("/api/memory-flip", json={"index": 0})
                self.assertEqual(denied_guest.status_code, 401)
                self.assertIn("login_url", denied_guest.json)
                self.assertEqual(guest.post("/api/memory-flip", json={"index": 0},
                                            headers={"Origin": "https://example.invalid"}).status_code, 403)
                self.assertEqual(player.get("/play/memory").status_code, 503)
                self.assertEqual(player.post("/api/memory-flip", json={"index": indices[-1]},
                                             headers={"Origin": "https://example.invalid"}).status_code, 403)
                # A pre-filled bucket exercises the real rate limiter without
                # sending 180 artificial requests or affecting the active player.
                bucket = hashlib.sha256(b"memory-flip|192.0.2.194").hexdigest()
                with db_connection() as conn:
                    conn.execute(
                        "INSERT INTO security_rate_limits(bucket_key,window_start,hits) VALUES (?,?,?) "
                        "ON CONFLICT(bucket_key) DO UPDATE SET window_start=excluded.window_start,hits=excluded.hits",
                        (bucket, int(time.time()), 180))
                try:
                    limited = other.post("/api/memory-flip", json={"index": 0})
                    self.assertEqual(limited.status_code, 429)
                    self.assertEqual(limited.json["error"], "rate_limited")
                    self.assertIn("Retry-After", limited.headers)
                finally:
                    with db_connection() as conn:
                        conn.execute("DELETE FROM security_rate_limits WHERE bucket_key=?", (bucket,))
                for _ in range(2):
                    denied = player.post("/api/memory-flip", json={"index": indices[-1]})
                    self.assertEqual(denied.status_code, 503)
                    self.assertEqual(denied.json["error"], "game_disabled")
                    self.assertFalse(denied.json["ok"])
                    self.assertIn("indisponible", denied.json["message"])
                    self.assertIn("no-store", denied.headers["Cache-Control"])
                with player.session_transaction() as state:
                    self.assertEqual(state["current_game"], before)
                self.assertEqual(score_count(), 0)
                self.assertEqual(player.post("/api/memory-score", json={"points": 999}).status_code, 410)
                for path in ("/health", "/ready", "/classement", "/salles", "/profil",
                             "/play/pom", "/jeux/memory"):
                    self.assertEqual(other.get(path).status_code, 200, path)
                toggle(True)
                self.assertEqual(player.get("/play/memory").status_code, 200)
                result = player.post("/api/memory-flip", json={"index": indices[-1]})
                self.assertEqual(result.status_code, 200)
                self.assertTrue(result.json["finished"])
                self.assertGreater(result.json["points"], 0)
                self.assertEqual(score_count(), 1)
                self.assertEqual(player.post("/api/memory-flip", json={"index": indices[-1]}).status_code, 200)
                self.assertEqual(score_count(), 1)
                self.assertEqual(application.test_client().post("/api/memory-flip", json={"index":0}).status_code,401)
            finally:
                if existing:
                    toggle(existing["value"] != "0")
                else:
                    with db_connection() as conn:
                        conn.execute("DELETE FROM admin_settings WHERE key=?", ("game_enabled:memory",))

    def test_open_memory_ui(self):
        subprocess.run(["node", str(Path(__file__).with_name("memory_runtime_dom.cjs"))], check=True, timeout=15)

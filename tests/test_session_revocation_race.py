"""Deterministic local in-flight request races; no real user data."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
import json
import secrets
from threading import Event
import unittest
from unittest.mock import patch

from werkzeug.security import generate_password_hash

import core
import test_playbed
from server_session import ServerSideSession

application = test_playbed.app.app
db_connection = test_playbed.db_connection


class SessionRevocationRaceTests(unittest.TestCase):
    def setUp(self):
        self.cookie_name = application.config["SESSION_COOKIE_NAME"]
        self.nonce = secrets.token_hex(4)
        self.password = "fake-session-race-password"
        self.address = 210

    def browser(self, cookie=None):
        client = application.test_client()
        self.address += 1
        client.environ_base["REMOTE_ADDR"] = f"192.0.2.{self.address}"
        if cookie:
            client.set_cookie(self.cookie_name, cookie)
        return client

    def auth(self, client, name, password=None, mode="register"):
        client.get("/compte", follow_redirects=True)
        with client.session_transaction() as state:
            token = state["social_token"]
            old_sid = state.sid
        result = client.post("/compte/acces", data={
            "handle": name, "password": password or self.password, "mode": mode, "token": token,
        })
        self.assertEqual(result.status_code, 200 if mode == "register" else 302)
        with client.session_transaction() as state:
            self.assertNotEqual(state.sid, old_sid)
            self.assertEqual(state["handle"], "@" + name)
            self.assertTrue(self.row(state.sid))
        self.assertFalse(self.row(old_sid))
        return result

    def row(self, sid):
        with db_connection() as conn:
            return conn.execute("SELECT data,expires_at FROM web_sessions WHERE sid=?", (sid,)).fetchone()

    def prepare(self, owner):
        self.assertEqual(owner.get("/start/pom", follow_redirects=True).status_code, 200)
        owner.get("/compte", follow_redirects=True)
        with owner.session_transaction() as state:
            return state.sid, owner.get_cookie(self.cookie_name).value, state["current_game"]["secret"], state["social_token"]

    def private(self, response):
        self.assertIn("no-store", response.headers.get("Cache-Control", ""))
        self.assertIn("Cookie", response.vary)

    def delayed_finish(self, stale, answer, revoke):
        entered, release = Event(), Event()
        original = core.save_score

        def paused(game, points):
            entered.set()
            if not release.wait(10):
                raise AssertionError("Fixture waited for revocation")
            return original(game, points)

        with patch.object(core, "save_score", paused), ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(stale.post, "/play/pom", data={"guess": answer})
            try:
                self.assertTrue(entered.wait(10))
                revoke()
            finally:
                release.set()
            response = future.result(timeout=20)
        self.assertEqual(response.status_code, 200)
        self.private(response)
        self.assertNotIn("Set-Cookie", response.headers)
        return response

    def test_inflight_player_finish_cannot_resurrect_signed_cookie_after_logout(self):
        owner = self.browser()
        name = "out" + self.nonce
        self.auth(owner, name)
        sid, cookie, answer, token = self.prepare(owner)
        stale = self.browser(cookie)

        def logout():
            result = owner.post("/compte/sortir", data={"token": token})
            self.assertEqual(result.status_code, 302)
            self.private(result)
            self.assertIn("Max-Age=0", result.headers.get("Set-Cookie", ""))
            self.assertFalse(self.row(sid))

        self.delayed_finish(stale, answer, logout)
        self.assertFalse(self.row(sid))
        replay = self.browser(cookie).get("/profil")
        self.assertEqual(replay.status_code, 302)
        self.assertTrue(replay.location.startswith("/compte"))
        self.private(replay)

    def test_expired_session_cannot_be_extended_by_an_inflight_response(self):
        owner = self.browser()
        self.auth(owner, "exp" + self.nonce)
        sid, cookie, answer, _ = self.prepare(owner)
        stale = self.browser(cookie)
        expired = (datetime.now(timezone.utc) - timedelta(minutes=5)).isoformat()

        def expire():
            with db_connection() as conn:
                conn.execute("UPDATE web_sessions SET expires_at=? WHERE sid=?", (expired, sid))

        self.delayed_finish(stale, answer, expire)
        row = self.row(sid)
        # Opportunistic cleanup may have removed it, but never refreshes it.
        if row:
            self.assertEqual(row["expires_at"], expired)
        replay = self.browser(cookie).get("/profil")
        self.assertEqual(replay.status_code, 302)
        self.private(replay)
        self.assertFalse(self.row(sid))

    def test_recovery_revokes_old_sid_even_if_another_tab_finishes(self):
        owner = self.browser()
        name = "rec" + self.nonce
        register = self.auth(owner, name)
        recovery = register.text.split('id="recovery-code">')[1].split("<")[0]
        sid, cookie, answer, _ = self.prepare(owner)
        stale, reset = self.browser(cookie), self.browser()
        replacement = "replacement-fake-password"

        def revoke():
            reset.get("/compte")
            with reset.session_transaction() as state:
                token = state["social_token"]
            result = reset.post("/compte/recuperer", data={
                "handle": name, "code": recovery, "token": token,
                "password": replacement, "confirm": replacement,
            })
            self.assertEqual(result.status_code, 200)
            self.assertEqual(owner.get("/profil").status_code, 302)
            self.assertFalse(self.row(sid))

        self.delayed_finish(stale, answer, revoke)
        self.assertFalse(self.row(sid))
        self.assertEqual(self.browser(cookie).get("/profil").status_code, 302)
        self.auth(reset, name, replacement, "login")
        self.assertEqual(reset.get("/profil").status_code, 200)

    def test_admin_logout_rotates_sid_and_keeps_player_without_stale_admin_fields(self):
        owner = self.browser()
        player = "adm" + self.nonce
        self.auth(owner, player)
        username = "s" + self.nonce[:6]
        admin_id = secrets.token_hex(16)
        now = datetime.now(timezone.utc).isoformat()
        with db_connection() as conn:
            conn.execute(
                "INSERT INTO admin_accounts(id,username,email,password_hash,permissions_json,created_at,updated_at) "
                "VALUES (?,?,?,?,?,?,?)",
                (admin_id, username, f"test:{admin_id}", generate_password_hash(self.password),
                 json.dumps(["games"]), now, now))
        owner.get("/admin/login")
        with owner.session_transaction() as state:
            login_token, before_admin = state["admin_login_token"], state.sid
        login = owner.post("/admin/login", data={
            "username": username, "password": self.password, "login_token": login_token,
        })
        self.assertEqual(login.status_code, 302)
        self.private(login)
        with owner.session_transaction() as state:
            sid, csrf = state.sid, state["admin_csrf"]
            self.assertNotEqual(sid, before_admin)
            self.assertTrue(state.permanent)
            self.assertEqual(state["handle"], "@" + player)
        self.assertFalse(self.row(before_admin))
        cookie = owner.get_cookie(self.cookie_name).value
        stale_get, stale_post = self.browser(cookie), self.browser(cookie)
        arrived = [Event(), Event()]
        release = Event()
        original_get = application.view_functions["admin_dashboard"]
        original_post = application.view_functions["admin_game_status"]

        def pause_after(view, signal):
            def run():
                response = view()
                signal.set()
                if not release.wait(10):
                    raise AssertionError("Fixture waited for admin logout")
                return response
            return run

        with db_connection() as conn:
            previous = conn.execute("SELECT value FROM admin_settings WHERE key=?", ("game_enabled:quiz",)).fetchone()
        try:
            with patch.dict(application.view_functions, {
                "admin_dashboard": pause_after(original_get, arrived[0]),
                "admin_game_status": pause_after(original_post, arrived[1]),
            }), ThreadPoolExecutor(max_workers=2) as pool:
                a = pool.submit(stale_get.get, "/admin")
                b = pool.submit(stale_post.post, "/admin/jeux/statut",
                                data={"csrf_token": csrf, "game": "quiz", "enabled": "1"})
                try:
                    self.assertTrue(all(signal.wait(10) for signal in arrived))
                    logout = owner.post("/admin/logout", data={"csrf_token": csrf})
                    self.assertEqual(logout.status_code, 302)
                    self.private(logout)
                    self.assertFalse(self.row(sid))
                    with owner.session_transaction() as state:
                        new_sid = state.sid
                        self.assertNotEqual(new_sid, sid)
                        self.assertEqual(state["handle"], "@" + player)
                        self.assertNotIn("playbed_admin", state)
                finally:
                    release.set()
                for response, code in ((a.result(timeout=20), 200), (b.result(timeout=20), 302)):
                    self.assertEqual(response.status_code, code)
                    self.private(response)
                    self.assertNotIn("Set-Cookie", response.headers)
            self.assertFalse(self.row(sid))
            self.assertTrue(self.row(new_sid))
            self.assertEqual(owner.get("/profil").status_code, 200)
            self.assertEqual(owner.get("/admin").status_code, 302)
            old = self.browser(cookie)
            self.assertEqual(old.get("/admin").status_code, 302)
            self.assertEqual(old.get("/profil").status_code, 302)
        finally:
            with db_connection() as conn:
                if previous:
                    conn.execute("UPDATE admin_settings SET value=? WHERE key=?", (previous["value"], "game_enabled:quiz"))
                else:
                    conn.execute("DELETE FROM admin_settings WHERE key=?", ("game_enabled:quiz",))

    def test_new_sid_collision_cannot_replace_existing_payload(self):
        owner = self.browser()
        self.auth(owner, "col" + self.nonce)
        with owner.session_transaction() as state:
            sid = state.sid
        before = self.row(sid)["data"]
        # The SID is provided only by this internal fixture, never by HTTP.
        with application.test_request_context("/profil"):
            fresh = ServerSideSession({"handle": "@different"}, sid=sid, new=True)
            response = application.response_class("fixture")
            application.session_interface.save_session(application, fresh, response)
            self.assertNotIn("Set-Cookie", response.headers)
        self.assertEqual(self.row(sid)["data"], before)
        self.assertEqual(owner.get("/profil").status_code, 200)

    def test_expired_snapshot_does_not_delete_a_concurrently_renewed_row(self):
        owner = self.browser()
        self.auth(owner, "ren" + self.nonce)
        with owner.session_transaction() as state:
            sid = state.sid
        cookie = owner.get_cookie(self.cookie_name).value
        old = (datetime.now(timezone.utc) - timedelta(seconds=1)).isoformat()
        future = (datetime.now(timezone.utc) + timedelta(hours=2)).isoformat()
        with db_connection() as conn:
            conn.execute("UPDATE web_sessions SET expires_at=? WHERE sid=?", (old, sid))
        entered, release = Event(), Event()
        interface = application.session_interface

        class Connection:
            def __init__(self, real):
                self.real = real

            def __getattr__(self, key):
                return getattr(self.real, key)

            def execute(self, query, params=()):
                if "DELETE FROM web_sessions WHERE sid = ? AND expires_at = ?" in query and params[0] == sid:
                    entered.set()
                    if not release.wait(10):
                        raise AssertionError("Fixture waited for concurrent renewal")
                return self.real.execute(query, params)

        @contextmanager
        def wrapped():
            with db_connection() as conn:
                yield Connection(conn)

        with patch.object(interface, "db_connection", wrapped), ThreadPoolExecutor(max_workers=1) as pool:
            reader = self.browser(cookie)
            work = pool.submit(reader.get, "/profil")
            try:
                self.assertTrue(entered.wait(10))
                # Simulate another request that renewed just before the old
                # expiry observation was acted on. The snapshot is now stale.
                with db_connection() as conn:
                    conn.execute("UPDATE web_sessions SET expires_at=? WHERE sid=?", (future, sid))
            finally:
                release.set()
            result = work.result(timeout=20)
        self.assertEqual(result.status_code, 200)
        self.private(result)
        self.assertTrue(self.row(sid))

    def test_late_empty_session_sends_no_cookie_after_sid_already_revoked(self):
        owner = self.browser()
        self.auth(owner, "emp" + self.nonce)
        with owner.session_transaction() as state:
            sid = state.sid
        cookie = owner.get_cookie(self.cookie_name).value
        with db_connection() as conn:
            conn.execute("DELETE FROM web_sessions WHERE sid=?", (sid,))
        with application.test_request_context("/profil", headers={"Cookie": self.cookie_name + "=" + cookie}):
            stale = ServerSideSession({}, sid=sid, new=False)
            response = application.response_class("fixture")
            application.session_interface.save_session(application, stale, response)
            self.assertNotIn("Set-Cookie", response.headers)
        self.assertFalse(self.row(sid))

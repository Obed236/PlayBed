"""Privacy and cache regressions against production's Flask entry point."""
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import secrets
import subprocess
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from werkzeug.security import generate_password_hash

import test_playbed
from studio.originals import MANIFESTS

application = test_playbed.app.app


class PwaCachePrivacyTests(unittest.TestCase):
    def assert_private(self, response):
        self.assertIn("private", response.cache_control)
        self.assertIn("no-store", response.cache_control)
        self.assertIn("Cookie", response.vary)
        self.assertNotIn("public", response.cache_control)

    def register(self, handle, ip):
        client = application.test_client()
        client.environ_base["REMOTE_ADDR"] = ip
        self.assert_private(client.get("/compte"))
        with client.session_transaction() as state:
            token = state["social_token"]
        page = client.post("/compte/acces", data={
            "handle": handle, "password": "cache-qa-only-" + handle,
            "token": token, "mode": "register",
        })
        self.assertEqual(page.status_code, 200)
        self.assertIn(b'id="recovery-code"', page.data)
        self.assert_private(page)
        return client

    def test_public_personalized_pages_and_account_switch(self):
        alice = self.register("pwacacha", "198.51.100.161")
        bob = self.register("pwacachb", "198.51.100.162")
        guest = application.test_client()
        guest.environ_base["REMOTE_ADDR"] = "198.51.100.163"
        paths = ("/", "/jeux", "/classement", "/jeux/courrier-des-iles")
        for path in paths:
            with self.subTest(path=path):
                a, b, outsider = (client.get(path, base_url="https://localhost") for client in (alice,bob,guest))
                for response, own, other in ((a,b"pwacacha",b"pwacachb"), (b,b"pwacachb",b"pwacacha")):
                    self.assertEqual(response.status_code, 200)
                    self.assert_private(response)
                    self.assertIn(own, response.data)
                    self.assertNotIn(other, response.data)
                    self.assertIn("max-age=", response.headers["Strict-Transport-Security"])
                    self.assertIn("nonce-", response.headers["Content-Security-Policy"])
                self.assertEqual(outsider.status_code, 200)
                self.assertIn("Cookie", outsider.vary)
                self.assertNotIn(b"pwacacha", outsider.data)
                self.assertNotIn(b"pwacachb", outsider.data)
                if path == "/jeux/courrier-des-iles":
                    self.assertIn(b"https://playbed.fr/jeux/courrier-des-iles", outsider.data)
                    self.assertNotIn("noindex", outsider.headers.get("X-Robots-Tag", ""))
        for path in ("/profil", "/compte", "/defi-du-jour", "/salles", "/ludo", "/start/courrier-des-iles",
                     "/arcade/originals/courrier-des-iles/", "/arcade/originals/courrier-des-iles/game.js", "/introuvable-pwa-test"):
            with self.subTest(path=path):
                response = alice.get(path)
                self.assert_private(response)
        self.assert_private(guest.get("/profil"))
        self.assertEqual(guest.get("/profil").status_code, 302)
        admin = guest.get("/admin/login")
        self.assert_private(admin)
        self.assertIn("noindex", admin.headers["X-Robots-Tag"])
        self.assertEqual(admin.headers["X-Frame-Options"], "DENY")
        # A failed mutation and logout cannot be retained or replayed by a cache.
        wrong = alice.post("/compte/avatar", data={"avatar": "999"})
        self.assertEqual(wrong.status_code, 403)
        self.assert_private(wrong)
        with alice.session_transaction() as state:
            token = state["social_token"]
        response = alice.post("/compte/sortir", data={"token": token})
        self.assertEqual(response.status_code, 302)
        self.assert_private(response)
        logged_out = alice.get("/jeux")
        self.assertIn("Cookie", logged_out.vary)
        self.assertNotIn(b"pwacacha", logged_out.data)
        self.assert_private(alice.get("/profil"))
        # Login using the same browser with the second identity.
        alice.get("/compte")
        with alice.session_transaction() as state:
            token = state["social_token"]
        response = alice.post("/compte/acces", data={
            "handle": "pwacachb", "password": "cache-qa-only-pwacachb",
            "mode": "login", "token": token,
        })
        self.assertEqual(response.status_code, 302)
        self.assert_private(response)
        final = alice.get("/jeux")
        self.assert_private(final)
        self.assertIn(b"pwacachb", final.data)
        self.assertNotIn(b"pwacacha", final.data)

    def test_invariant_resources_and_pwa_versions_unchanged(self):
        client = self.register("pwacachstatic", "198.51.100.164")
        worker = client.get("/service-worker.js")
        manifest = client.get("/manifest.webmanifest")
        self.assertEqual(worker.headers["Service-Worker-Allowed"], "/")
        self.assertEqual(worker.headers["Cache-Control"], "no-cache")
        self.assertEqual(manifest.headers["Cache-Control"], "no-cache")
        self.assertEqual(manifest.mimetype, "application/manifest+json")
        self.assertEqual(manifest.json["id"], "/")
        shell = json.loads(worker.text.split("self.playbedShell=")[1].split(";")[0])
        assets = json.loads(worker.text.split("self.playbedAssets=")[1].split(";")[0])
        self.assertTrue(all(path.startswith("/static/") for path in assets))
        self.assertTrue(set(shell).issubset(assets))
        self.assertTrue(all(icon["src"] in shell for icon in manifest.json["icons"]))
        for path in shell:
            with self.subTest(asset=path):
                with client.get(path) as response:
                    self.assertEqual(response.status_code, 200)
                    self.assertFalse(response.cache_control.no_store)
                    self.assertNotIn("Set-Cookie", response.headers)
                    self.assertNotIn("Cookie", response.vary)
                    self.assertNotIn(b"pwacachstatic", response.data)
                    if "?v=" in path:
                        self.assertEqual(parse_qs(urlsplit(path).query)["v"][0],
                                         sha256(response.data).hexdigest()[:12])
        for path in ("/sitemap.xml", "/robots.txt", "/ads.txt", "/health", "/ready", "/favicon.ico"):
            with client.get(path) as response:
                self.assertEqual(response.status_code, 200)
                self.assertFalse(response.cache_control.no_store)
                self.assertNotIn(b"pwacachstatic", response.data)
        ready = client.get("/arcade/originals/courrier-des-iles/game.js")
        self.assert_private(ready)
        self.assertEqual(sha256(ready.data).hexdigest(), MANIFESTS["courrier-des-iles"]["files"]["game.js"])

    def test_cookie_lifecycle_and_invariant_resources_for_permanent_admin(self):
        cookie_name = application.config["SESSION_COOKIE_NAME"]
        anonymous = application.test_client()
        anonymous.environ_base["REMOTE_ADDR"] = "198.51.100.166"
        for path in ("/", "/jeux"):
            page = anonymous.get(path)
            self.assertEqual(page.status_code, 200)
            self.assertIn("Cookie", page.vary)
            self.assertNotIn("Set-Cookie", page.headers)
            self.assertIsNone(anonymous.get_cookie(cookie_name))
        invalid = application.test_client()
        invalid.environ_base["REMOTE_ADDR"] = "198.51.100.167"
        invalid.set_cookie(cookie_name, "invalid-test-cookie")
        invalid_resource = invalid.get("/manifest.webmanifest")
        self.assertEqual(invalid_resource.status_code, 200)
        self.assertNotIn("Cookie", invalid_resource.vary)
        self.assertNotIn("Set-Cookie", invalid_resource.headers)
        self.assertEqual(invalid.get_cookie(cookie_name).value, "invalid-test-cookie")
        deleted = invalid.get("/jeux")
        self.assertEqual(deleted.status_code, 200)
        self.assert_private(deleted)
        self.assertIn("Max-Age=0", deleted.headers["Set-Cookie"])
        self.assertIsNone(invalid.get_cookie(cookie_name))
        # A real, local delegated administrator gets a permanent session.
        ident = secrets.token_hex(4)
        username = "pwa" + ident
        password = "only-fake-pwa-admin-password"
        now = datetime.now(timezone.utc).isoformat()
        with test_playbed.db_connection() as conn:
            conn.execute(
                """INSERT INTO admin_accounts(id,username,email,password_hash,permissions_json,created_at,updated_at)
                   VALUES (?,?,?,?,?,?,?)""",
                (ident, username, f"test:{ident}", generate_password_hash(password),
                 json.dumps(["reports"]), now, now),
            )
        admin = application.test_client()
        admin.environ_base["REMOTE_ADDR"] = "198.51.100.168"
        login = admin.get("/admin/login")
        self.assert_private(login)
        self.assertIn("Set-Cookie", login.headers)
        with admin.session_transaction() as state:
            login_token = state["admin_login_token"]
            old_sid = state.sid
        result = admin.post("/admin/login", data={
            "username": username, "password": password, "login_token": login_token,
        })
        self.assertEqual(result.status_code, 302)
        self.assert_private(result)
        self.assertIn("Set-Cookie", result.headers)
        with admin.session_transaction() as state:
            self.assertTrue(state.permanent)
            self.assertNotEqual(state.sid, old_sid)
            sid = state.sid
            csrf = state["admin_csrf"]
        with test_playbed.db_connection() as conn:
            before = conn.execute("SELECT updated_at FROM web_sessions WHERE sid=?", (sid,)).fetchone()["updated_at"]
        invariants = ("/manifest.webmanifest", "/service-worker.js", "/sitemap.xml",
                      "/robots.txt", "/ads.txt", "/health", "/ready", "/favicon.ico",
                      "/static/offline.html")
        for path in invariants:
            for client in (admin, anonymous):
                with self.subTest(path=path, admin=client is admin):
                    with client.get(path) as resource:
                        self.assertEqual(resource.status_code, 200)
                        self.assertNotIn("Set-Cookie", resource.headers)
                        self.assertNotIn("Cookie", resource.vary)
                        self.assertFalse(resource.cache_control.no_store)
                        self.assertNotIn(username.encode(), resource.data)
        with test_playbed.db_connection() as conn:
            after = conn.execute("SELECT updated_at FROM web_sessions WHERE sid=?", (sid,)).fetchone()["updated_at"]
        self.assertEqual(before, after)
        dynamic = admin.get("/admin")
        self.assertEqual(dynamic.status_code, 200)
        self.assert_private(dynamic)
        self.assertIn("Set-Cookie", dynamic.headers)
        self.assertIn("max-age=0", dynamic.headers["Cache-Control"])
        public_dynamic = admin.get("/jeux")
        self.assert_private(public_dynamic)
        self.assertIn("Set-Cookie", public_dynamic.headers)
        logout = admin.post("/admin/logout", data={"csrf_token": csrf})
        self.assertEqual(logout.status_code, 302)
        self.assert_private(logout)
        self.assertIn("Set-Cookie", logout.headers)
        self.assertEqual(admin.get("/admin").status_code, 302)

    def test_invariant_errors_no_store_and_conditional_success_unchanged(self):
        client = application.test_client()
        client.environ_base["REMOTE_ADDR"] = "198.51.100.169"
        for path, status in (("/static/nonexistent-pwa-asset.js", 404), ("/ready", 503)):
            with self.subTest(path=path):
                with patch("core.check_schema", side_effect=RuntimeError("test unavailable")):
                    if status == 503:
                        with self.assertLogs(application.logger, level="ERROR"):
                            result = client.get(path)
                    else:
                        result = client.get(path)
                self.assertEqual(result.status_code, status)
                self.assertTrue(result.cache_control.no_store)
                self.assertNotIn("Cookie", result.vary)
                self.assertNotIn("Set-Cookie", result.headers)
        with client.get("/static/css/style.css") as asset:
            etag = asset.headers["ETag"]
            policy = asset.headers["Cache-Control"]
        with client.get("/static/css/style.css", headers={"If-None-Match": etag}) as conditional:
            self.assertEqual(conditional.status_code, 304)
            self.assertEqual(conditional.headers["Cache-Control"], policy)
            self.assertNotIn("Cookie", conditional.vary)
            self.assertNotIn("Set-Cookie", conditional.headers)

    def test_dynamic_throttling_and_unavailability_preserve_status_and_retry(self):
        from database import DatabaseAdapter
        address = "198.51.100.170"
        def report():
            client = application.test_client()
            client.environ_base["REMOTE_ADDR"] = address
            self.assertEqual(client.get("/contact").status_code, 200)
            with client.session_transaction() as state:
                token = state["support_csrf"]
            return client, {"csrf_token":token,"category":"bug","message":"Rapport fictif QA cache"}
        execute = DatabaseAdapter.execute
        def fail_bucket(adapter, query, params=()):
            if "INSERT INTO security_rate_limits" in query:
                raise RuntimeError("Simulated rate limit outage")
            return execute(adapter, query, params)
        client, data = report()
        with patch.object(DatabaseAdapter, "execute", fail_bucket), self.assertLogs(application.logger, level="ERROR"):
            result = client.post("/contact-administrateur", data=data)
        self.assertEqual(result.status_code, 503)
        self.assertGreater(int(result.headers["Retry-After"]), 0)
        self.assert_private(result)
        for _ in range(5):
            client, data = report()
            accepted = client.post("/contact-administrateur", data=data)
            self.assertEqual(accepted.status_code, 302)
            self.assert_private(accepted)
        client,data=report()
        result=client.post("/contact-administrateur",data=data)
        self.assertEqual(result.status_code,429)
        self.assertGreater(int(result.headers["Retry-After"]),0)
        self.assert_private(result)

    def test_service_worker_cache_storage_failure_simulation(self):
        root = Path(__file__).resolve().parents[1]
        subprocess.run(["node", str(root / "tests/pwa_cache_worker.cjs")],
                       cwd=root, check=True, timeout=15)

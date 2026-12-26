"""Defensive regressions for host validation and shared support throttling."""
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
import time
import unittest
from unittest.mock import patch

import test_playbed
from database import DatabaseAdapter, db_connection

app = test_playbed.app.app


class SecuritySupportTests(unittest.TestCase):
    def client(self, address):
        client = app.test_client()
        client.environ_base["REMOTE_ADDR"] = address
        return client

    def contact_data(self, client, message="Demande fictive de contrôle"):
        self.assertEqual(client.get("/contact").status_code, 200)
        with client.session_transaction() as state:
            token = state["support_csrf"]
        return {"csrf_token": token, "category": "bug", "message": message}

    def report_count(self, marker):
        with db_connection() as conn:
            return conn.execute(
                "SELECT COUNT(*) AS n FROM admin_reports WHERE reason = ?", (marker,)
            ).fetchone()["n"]

    def test_bad_host_is_plain_400_and_valid_host_keeps_csp(self):
        client = self.client("192.0.2.221")
        for path, method in (("/", "GET"), ("/admin/login", "GET"),
                             ("/contact-administrateur", "POST"), ("/health", "HEAD")):
            with self.subTest(path=path, method=method):
                result = client.open(path, method=method, headers={"Host": "invalid.example"})
                self.assertEqual(result.status_code, 400)
                self.assertEqual(result.mimetype, "text/plain")
                self.assertNotIn("invalid.example", result.text)
                self.assertIn("no-store", result.headers["Cache-Control"])
                self.assertEqual(result.headers["X-Content-Type-Options"], "nosniff")
                self.assertIn("object-src 'none'", result.headers["Content-Security-Policy"])
        forwarded = client.get("/", headers={"X-Forwarded-Host": "invalid.example"})
        self.assertEqual(forwarded.status_code, 400)
        self.assertNotIn("invalid.example", forwarded.text)
        good = client.get("/", base_url="https://playbed.fr")
        self.assertEqual(good.status_code, 200)
        self.assertIn('data-playbed-csp-events=', good.text)
        self.assertIn("strict-dynamic", good.headers["Content-Security-Policy"])
        self.assertIn("Strict-Transport-Security", good.headers)

    def test_fresh_sessions_and_both_forms_share_budget(self):
        address = "192.0.2.222"
        marker = "Demande fictive anti-abus A"
        for _ in range(5):
            client = self.client(address)
            response = client.post("/contact-administrateur", data=self.contact_data(client, marker))
            self.assertEqual(response.status_code, 302)
        fresh = self.client(address)
        blocked = fresh.post("/contact-administrateur", data=self.contact_data(fresh, marker))
        self.assertEqual(blocked.status_code, 429)
        self.assertGreater(int(blocked.headers["Retry-After"]), 0)
        self.assertIn("no-store", blocked.headers["Cache-Control"])
        self.assertEqual(fresh.post("/signaler", data={}).status_code, 429)
        self.assertEqual(self.report_count(marker), 5)
        other = self.client("192.0.2.223")
        self.assertEqual(other.post("/contact-administrateur", data=self.contact_data(other, marker)).status_code, 302)
        self.assertEqual(self.report_count(marker), 6)

    def test_legitimate_authenticated_report_and_csrf(self):
        reporter = self.client("192.0.2.227")
        target = self.client("192.0.2.228")
        for client, handle in ((reporter, "auditreporter"), (target, "audittarget")):
            self.assertEqual(client.get("/compte").status_code, 200)
            with client.session_transaction() as state:
                token = state["social_token"]
            created = client.post("/compte/acces", data={
                "token": token, "handle": handle, "mode": "register",
                "password": "Fictitious-security-check",
            })
            self.assertEqual(created.status_code, 200)
        self.assertEqual(reporter.get("/joueur/@audittarget").status_code, 200)
        with reporter.session_transaction() as state:
            token = state["public_report_csrf"]
        marker = "Signalement fictif autorisé"
        data = {"target_type": "player", "target_value": "@audittarget", "reason": marker}
        self.assertEqual(reporter.post("/signaler", data=data).status_code, 400)
        self.assertEqual(self.report_count(marker), 0)
        data["csrf_token"] = token
        self.assertEqual(reporter.post("/signaler", data=data).status_code, 302)
        self.assertEqual(self.report_count(marker), 1)
        # Existing session cooldown must still prevent a duplicate insertion.
        self.assertEqual(reporter.post("/signaler", data=data).status_code, 302)
        self.assertEqual(self.report_count(marker), 1)

    def test_hourly_budget_and_window_expiry(self):
        address = "192.0.2.224"
        marker = "Demande fictive anti-abus B"
        base = int(time.time())
        with patch("security.time") as clock:
            for minute in range(4):
                clock.time.return_value = base + minute * 61
                for _ in range(5):
                    client = self.client(address)
                    self.assertEqual(client.post("/contact-administrateur", data=self.contact_data(client, marker)).status_code, 302)
            clock.time.return_value = base + 244
            client = self.client(address)
            self.assertEqual(client.post("/contact-administrateur", data=self.contact_data(client, marker)).status_code, 429)
            self.assertEqual(self.report_count(marker), 20)
            clock.time.return_value = base + 3601
            client = self.client(address)
            self.assertEqual(client.post("/contact-administrateur", data=self.contact_data(client, marker)).status_code, 302)
        self.assertEqual(self.report_count(marker), 21)

    def test_parallel_requests_cannot_overrun_shared_budget(self):
        address = "192.0.2.225"
        marker = "Demande fictive anti-abus C"
        clients = [(c, self.contact_data(c, marker)) for c in (self.client(address) for _ in range(8))]
        gate = Barrier(len(clients), timeout=10)

        def submit(pair):
            client, data = pair
            gate.wait()
            return client.post("/contact-administrateur", data=data).status_code

        with ThreadPoolExecutor(max_workers=len(clients)) as executor:
            statuses = list(executor.map(submit, clients))
        self.assertEqual(sorted(statuses), [302] * 5 + [429] * 3)
        self.assertEqual(self.report_count(marker), 5)

    def test_throttle_unavailable_does_not_accept_messages(self):
        client = self.client("192.0.2.226")
        marker = "Demande fictive anti-abus D"
        data = self.contact_data(client, marker)
        execute = DatabaseAdapter.execute

        def fail_bucket(adapter, query, params=()):
            if "INSERT INTO security_rate_limits" in query:
                raise RuntimeError("Simulated rate limit outage")
            return execute(adapter, query, params)

        with patch.object(DatabaseAdapter, "execute", fail_bucket), self.assertLogs(app.logger, "ERROR"):
            result = client.post("/contact-administrateur", data=data)
        self.assertEqual(result.status_code, 503)
        self.assertIn("Retry-After", result.headers)
        self.assertEqual(self.report_count(marker), 0)
        self.assertEqual(client.post("/contact-administrateur", data=data).status_code, 302)
        self.assertEqual(self.report_count(marker), 1)

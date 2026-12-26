"""Verify migration, deletion of the legacy environment secret, and login."""
import os
import unittest
from unittest.mock import patch

from werkzeug.security import generate_password_hash

import test_playbed
from primary_admin_credentials import initialize_primary_admin, primary_credentials_valid

application = test_playbed.app.app
db_connection = test_playbed.db_connection


class PrimaryAdminCredentialsTests(unittest.TestCase):
    def setUp(self):
        with db_connection() as conn:
            row = conn.execute("SELECT * FROM primary_admin_credential WHERE slot=1").fetchone()
            self.previous = dict(row) if row else None
            conn.execute("DELETE FROM primary_admin_credential")
        self.addCleanup(self.restore)
        self.password = "local-test-only-primary-pass"
        self.env = patch.dict(os.environ, {
            "PLAYBED_ADMIN_USERNAME": "primarymigration",
            "PLAYBED_ADMIN_PASSWORD": self.password,
            "PLAYBED_ADMIN_PASSWORD_HASH": "",
        })
        self.env.start()
        self.addCleanup(self.env.stop)

    def restore(self):
        with db_connection() as conn:
            conn.execute("DELETE FROM primary_admin_credential")
            if self.previous:
                conn.execute("INSERT INTO primary_admin_credential(slot,username,password_hash) VALUES (?,?,?)",
                             (self.previous["slot"], self.previous["username"], self.previous["password_hash"]))

    def test_hash_migrates_once_then_login_without_legacy_secret(self):
        with self.assertLogs(application.logger, level="WARNING") as logs:
            first = initialize_primary_admin(db_connection, application.logger)
        self.assertIn("legacy_env=present", logs.output[0])
        self.assertNotIn(self.password, logs.output[0])
        self.assertNotIn(first, logs.output[0])
        self.assertTrue(first.startswith("scrypt:"))
        self.assertNotIn(self.password, first)
        self.assertEqual(initialize_primary_admin(db_connection), first)
        with db_connection() as conn:
            row = conn.execute("SELECT * FROM primary_admin_credential WHERE slot=1").fetchone()
            self.assertEqual(row["password_hash"], first)

        os.environ.pop("PLAYBED_ADMIN_PASSWORD")
        with self.assertLogs(application.logger, level="WARNING") as logs:
            self.assertEqual(initialize_primary_admin(db_connection, application.logger), first)
        self.assertIn("legacy_env=absent", logs.output[0])
        self.assertFalse(primary_credentials_valid(db_connection, "primarymigration", self.password+"!"))
        self.assertFalse(primary_credentials_valid(db_connection, "someoneelse", self.password))
        self.assertTrue(primary_credentials_valid(db_connection, "primarymigration", self.password))
        client = application.test_client()
        client.environ_base["REMOTE_ADDR"] = "192.0.2.198"
        page = client.get("/admin/login")
        self.assertEqual(page.status_code, 200)
        with client.session_transaction() as state:
            login_token = state["admin_login_token"]
        result = client.post("/admin/login", data={"username":"primarymigration",
                             "password":self.password,"login_token":login_token})
        self.assertEqual(result.status_code, 302)
        page = client.get("/admin/parametres")
        self.assertEqual(page.status_code, 200)
        self.assertIn("protégé par une empreinte",page.text)
        self.assertNotIn(first,page.text)
        self.assertNotIn(self.password,page.text)

    def test_explicit_hash_authoritative_no_plaintext_fallback(self):
        replacement = "replacement-local-test-only"
        explicit = generate_password_hash(replacement,method="scrypt")
        os.environ["PLAYBED_ADMIN_PASSWORD_HASH"] = explicit
        self.assertEqual(initialize_primary_admin(db_connection), explicit)
        self.assertFalse(primary_credentials_valid(db_connection,"primarymigration",self.password))
        self.assertTrue(primary_credentials_valid(db_connection,"primarymigration",replacement))

    def test_saved_hash_not_authorized_for_different_username(self):
        initialize_primary_admin(db_connection)
        os.environ.pop("PLAYBED_ADMIN_PASSWORD")
        os.environ["PLAYBED_ADMIN_USERNAME"] = "differentuser"
        self.assertFalse(primary_credentials_valid(db_connection,"differentuser",self.password))
        self.assertFalse(primary_credentials_valid(db_connection,"primarymigration",self.password))

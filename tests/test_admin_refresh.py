"""Administrative HTTP entry points: identities, roles, support and authorization."""
import json
from datetime import datetime, timezone, timedelta
import secrets
import unittest
from unittest.mock import patch

from werkzeug.security import generate_password_hash

import test_playbed

application = test_playbed.app.app
db_connection = test_playbed.db_connection


class AdminRefreshTests(unittest.TestCase):
    def setUp(self):
        self.environment = patch.dict("os.environ", {
            "PLAYBED_ADMIN_USERNAME": "adminrefresh",
            "PLAYBED_ADMIN_PASSWORD": "fake-secret-for-admin-tests-only",
            "PLAYBED_ADMIN_PASSWORD_HASH": "",
        })
        self.environment.start()
        self.addCleanup(self.environment.stop)
        self.nonce = secrets.token_hex(4)
        self.now = datetime.now(timezone.utc).isoformat()
        self.password = "fake-secret-for-admin-tests-only"
        self.super = application.test_client()
        self.super.environ_base["REMOTE_ADDR"] = "192.0.2.111"

    def login(self, client, username="adminrefresh", password=None):
        self.assertEqual(client.get("/admin/login").status_code, 200)
        with client.session_transaction() as state:
            login_token = state["admin_login_token"]
            old_sid = state.sid
        result = client.post("/admin/login", data={
            "username": username, "password": password or self.password, "login_token": login_token,
        })
        self.assertEqual(result.status_code, 302)
        with client.session_transaction() as state:
            self.assertNotEqual(state.sid, old_sid)
            self.assertIn("admin_csrf", state)
        return result

    def post(self, client, endpoint, **fields):
        with client.session_transaction() as state:
            fields["csrf_token"] = state["admin_csrf"]
        return client.post(endpoint, data=fields)

    def player_account(self, client, handle):
        client.get("/compte")
        with client.session_transaction() as state:
            token = state["social_token"]
        resp = client.post("/compte/acces", data={
            "handle": handle, "password": self.password, "token": token, "mode": "register"
        })
        self.assertEqual(resp.status_code, 200)

    def test_account_without_scores_search_and_detail(self):
        user = application.test_client()
        user.environ_base["REMOTE_ADDR"] = "192.0.2.114"
        name = "newadmin" + self.nonce
        self.player_account(user, name)
        self.login(self.super)
        page = self.super.get("/admin/utilisateurs", query_string={"q": name, "type": "account"})
        self.assertEqual(page.status_code, 200)
        self.assertIn("@" + name, page.text)
        self.assertIn("1 résultat", page.text)
        detail = self.super.get("/admin/utilisateurs/detail", query_string={"pseudo": "@" + name})
        self.assertEqual(detail.status_code, 200)
        self.assertIn("Compte PlayBed", detail.text)
        self.assertNotIn("scrypt:", detail.text)
        self.assertNotIn(self.password, detail.text)
        guests = self.super.get("/admin/utilisateurs", query_string={"q": name, "type": "guest"})
        self.assertIn("Aucun pseudo trouvé", guests.text)
        archive = name + "legacy"
        with db_connection() as conn:
            conn.execute("INSERT INTO scores(pseudo,game,points,created_at) VALUES (?,?,?,?)",
                         (archive, "pom", 12, self.now))
        default = self.super.get("/admin/utilisateurs", query_string={"q": name})
        self.assertIn("@" + name, default.text)
        self.assertNotIn(archive, default.text)
        historical = self.super.get("/admin/utilisateurs", query_string={"q": name, "type":"guest"})
        self.assertIn(archive, historical.text)
        self.assertIn("Ancien", historical.text)

    def test_delegated_dashboard_respects_permissions(self):
        username = "t" + self.nonce[:6]
        sensitive = "Confidentiel-" + self.nonce
        with db_connection() as conn:
            conn.execute(
                """INSERT INTO admin_accounts(id,username,email,password_hash,permissions_json,created_at,updated_at)
                   VALUES (?,?,?,?,?,?,?)""",
                (self.nonce, username, f"test:{self.nonce}", generate_password_hash(self.password),
                 json.dumps(["reports"]), self.now, self.now),
            )
            conn.execute("INSERT INTO admin_logs(id,actor,action,details,created_at) VALUES (?,?,?,?,?)",
                         (self.nonce, "other-admin", "test-entry", sensitive, self.now))
            conn.execute("INSERT INTO scores(pseudo, game, points, created_at) VALUES (?,?,?,?)",
                         (sensitive, "pom", 12, self.now))
        delegated = application.test_client()
        delegated.environ_base["REMOTE_ADDR"] = "192.0.2.112"
        self.login(delegated, username)
        page = delegated.get("/admin")
        self.assertEqual(page.status_code, 200)
        self.assertIn("Demandes en attente", page.text)
        self.assertNotIn(sensitive, page.text)
        self.assertNotIn("Journal administrateur", page.text)
        self.assertNotIn("Derniers scores", page.text)
        self.assertNotIn("Comptes joueurs", page.text)
        for route in ("/admin/utilisateurs", "/admin/scores", "/admin/journal", "/admin/administrateurs"):
            self.assertEqual(delegated.get(route).status_code, 403, route)
        self.assertEqual(delegated.get("/admin/signalements").status_code, 200)
        self.assertIn("no-store", page.headers["Cache-Control"])

    def test_delegated_password_change_revokes_all_old_logins_only(self):
        self.login(self.super)
        username = "a" + self.nonce[:6]
        other_name = "b" + self.nonce[:6]
        for name in (username, other_name):
            self.post(self.super, "/admin/administrateurs/ajouter", username=name,
                      password=self.password, permissions="reports")
        with db_connection() as conn:
            row = conn.execute("SELECT id,password_hash FROM admin_accounts WHERE username=?", (username,)).fetchone()
            account_id, old_hash = row["id"], row["password_hash"]
        first, second, unrelated = (application.test_client() for _ in range(3))
        for client, address in zip((first, second, unrelated), ("192.0.2.121", "192.0.2.122", "192.0.2.123")):
            client.environ_base["REMOTE_ADDR"] = address
        # First browser also has a separately authenticated player account.
        player_name = "player" + self.nonce
        self.player_account(first, player_name)
        self.login(first, username)
        self.login(second, username)
        self.login(unrelated, other_name)
        old_tokens = []
        for client in (first, second):
            self.assertEqual(client.get("/admin/signalements").status_code, 200)
            with client.session_transaction() as state:
                self.assertEqual(state["admin_account_id"], account_id)
                self.assertNotEqual(state["admin_credential_version"], old_hash)
                self.assertNotIn(old_hash, str(dict(state)))
                old_tokens.append(state["admin_csrf"])
        self.assertNotEqual(old_tokens[0], old_tokens[1])

        update = dict(id=account_id, username=username, active="1", permissions="reports")
        # A settings-only change neither rotates the hash nor signs the user out.
        self.assertEqual(self.post(self.super, "/admin/administrateurs/modifier", **update).status_code, 302)
        for client in (first, second):
            self.assertEqual(client.get("/admin/signalements").status_code, 200)
        replacement = "new-password-" + self.nonce
        self.assertEqual(self.super.post("/admin/administrateurs/modifier", data={**update, "new_password":replacement}).status_code, 400)
        self.assertEqual(first.get("/admin/signalements").status_code, 200)
        self.assertEqual(self.post(self.super, "/admin/administrateurs/modifier", **update, new_password=replacement).status_code, 302)
        with db_connection() as conn:
            new_hash = conn.execute("SELECT password_hash FROM admin_accounts WHERE id=?", (account_id,)).fetchone()["password_hash"]
        self.assertNotEqual(new_hash, old_hash)

        # First browser attempts a stale mutation before any GET. Second visits
        # the login page directly; neither can retain or recertify its session.
        blocked = first.post("/admin/signalements/statut", data={"csrf_token": old_tokens[0], "id": self.nonce, "status":"resolved"})
        self.assertIn("/admin/login", blocked.location)
        self.assertEqual(second.get("/admin/login").status_code, 200)
        for client in (first, second):
            self.assertIn("/admin/login", client.get("/admin/signalements").location)
            with client.session_transaction() as state:
                self.assertNotIn("playbed_admin", state)
                self.assertNotIn("admin_credential_version", state)
                self.assertNotIn("admin_csrf", state)
        with first.session_transaction() as state:
            self.assertEqual(state["handle"], "@" + player_name)
        self.assertEqual(unrelated.get("/admin/signalements").status_code, 200)
        self.assertEqual(self.super.get("/admin/administrateurs").status_code, 200)

        first.get("/admin/login")
        with first.session_transaction() as state:
            login_token = state["admin_login_token"]
        denied = first.post("/admin/login", data={"username":username, "password":self.password, "login_token":login_token})
        self.assertEqual(denied.status_code, 200)
        self.assertIn("incorrect", denied.text)
        self.login(first, username, replacement)
        self.assertEqual(first.get("/admin/signalements").status_code, 200)
        self.assertEqual(first.post("/admin/signalements/statut", data={"csrf_token":old_tokens[0]}).status_code, 400)
        with first.session_transaction() as state:
            self.assertNotEqual(state["admin_csrf"], old_tokens[0])
        # Permission updates without a password continue taking effect on the
        # next request; disabling still revokes the newly authenticated session.
        self.post(self.super, "/admin/administrateurs/modifier", **{**update, "permissions":"users"})
        self.assertEqual(first.get("/admin/signalements").status_code, 403)
        self.assertEqual(first.get("/admin/utilisateurs").status_code, 200)
        self.post(self.super, "/admin/administrateurs/modifier", **{**update, "active":"0"})
        self.assertIn("/admin/login", first.get("/admin/utilisateurs").location)
        self.assertEqual(unrelated.get("/admin/signalements").status_code, 200)

    def test_legacy_delegated_session_without_version_must_reauthenticate(self):
        self.login(self.super)
        username = "z" + self.nonce[:6]
        self.post(self.super, "/admin/administrateurs/ajouter", username=username,
                  password=self.password, permissions="reports")
        delegated = application.test_client()
        delegated.environ_base["REMOTE_ADDR"] = "192.0.2.124"
        self.login(delegated, username)
        with delegated.session_transaction() as state:
            del state["admin_credential_version"]
        self.assertIn("/admin/login", delegated.get("/admin/signalements").location)
        self.login(delegated, username)
        self.assertEqual(delegated.get("/admin/signalements").status_code, 200)

    def test_guest_cannot_claim_admin_badge_or_self_link(self):
        guest = application.test_client()
        guest.environ_base["REMOTE_ADDR"] = "192.0.2.115"
        self.assertEqual(guest.post("/pseudo", data={"pseudo": "adminrefresh"}).status_code, 302)
        with application.test_request_context("/"):
            # Explicitly test the badge's rendering contract, without relying
            # on whether an arbitrary score places the guest in the top list.
            context = {}
            application.update_template_context(context)
            self.assertIsNone(context["admin_identity"]("adminrefresh"))
        self.login(self.super)
        result = self.post(self.super, "/mon-compte-admin/pseudo",
                           action="link", pseudo="adminrefresh")
        self.assertIn("error=", result.location)
        with db_connection() as conn:
            row = conn.execute("SELECT player_pseudo FROM admin_player_links WHERE admin_key='environment'").fetchone()
            self.assertIsNone(row)
        name = "admin" + self.nonce
        player = application.test_client()
        player.environ_base["REMOTE_ADDR"] = "192.0.2.113"
        self.player_account(player, name)
        self.login(player)
        forged = self.post(player, "/mon-compte-admin/pseudo", action="link", pseudo="@otheruser")
        self.assertEqual(forged.status_code, 403)
        linked = self.post(player, "/mon-compte-admin/pseudo", action="link")
        self.assertIn("message=", linked.location)
        with application.test_request_context("/"):
            context = {}
            application.update_template_context(context)
            self.assertEqual(context["admin_identity"]("@" + name)["role"], "super_admin")
            self.assertIsNone(context["admin_identity"](name))
        # A player account has no administrator access just because its badge is linked.
        other_device = application.test_client()
        other_device.environ_base["REMOTE_ADDR"] = "192.0.2.116"
        other_device.get("/compte")
        with other_device.session_transaction() as state:
            csrf = state["social_token"]
        other_device.post("/compte/acces", data={
            "handle": name, "password": self.password, "mode": "login", "token": csrf,
        })
        self.assertIn("/admin/login", other_device.get("/admin").location)
        # Revoke the local test link only and verify the old admin session cannot modify it.
        self.post(player, "/mon-compte-admin/pseudo", action="unlink")
        with player.session_transaction() as state:
            state["admin_authenticated_at"] = (datetime.now(timezone.utc)-timedelta(hours=9)).isoformat()
        self.assertIn("/admin/login", self.post(player, "/mon-compte-admin/pseudo", action="link").location)

    def test_support_filters_and_decision_does_not_repeat_private_content_in_logs(self):
        self.login(self.super)
        report_id = secrets.token_hex(16)
        response_id = "PrivateResponse-" + self.nonce
        with db_connection() as conn:
            conn.execute(
                """INSERT INTO admin_reports(id,reporter_pseudo,target_type,target_value,reason,status,created_at,owner_key)
                   VALUES (?,?,?,?,?,?,?,?)""",
                (report_id, "PrivacyGuest", "content", "Données personnelles", "Accès à mes données",
                 "open", self.now, "guest:tenant-test-"+self.nonce),
            )
        page = self.super.get("/admin/signalements", query_string={"type": "privacy", "status": "open"})
        self.assertEqual(page.status_code, 200)
        self.assertIn("Accès à mes données", page.text)
        self.assertIn("Session invitée", page.text)
        self.assertNotIn("tenant-test-", page.text)
        page = self.super.get("/admin/signalements", query_string={"type": "bug"})
        self.assertNotIn("Accès à mes données", page.text)
        self.assertEqual(self.super.post("/admin/signalements/statut", data={"id": report_id, "status": "resolved"}).status_code, 400)
        result = self.post(self.super, "/admin/signalements/statut", id=report_id,
                           status="resolved", admin_message=response_id)
        self.assertEqual(result.status_code, 302)
        self.assertIn(response_id, self.super.get("/admin/signalements", query_string={"status": "resolved"}).text)
        self.assertNotIn(response_id, self.super.get("/admin/journal").text)
        self.assertEqual(self.super.get("/admin/signalements").headers["X-Robots-Tag"], "noindex, nofollow, noarchive")

    def test_catalogue_and_editorial_filters(self):
        self.login(self.super)
        page = self.super.get("/admin/jeux", query_string={"q": "Ludo"})
        self.assertEqual(page.status_code, 200)
        self.assertIn("1 jeu", page.text)
        self.assertIn('name="game" value="ludo"', page.text)
        self.assertNotIn('name="game" value="pendu"', page.text)
        questions = self.super.get("/admin/questions", query_string={"q": self.nonce, "game": "quiz"})
        self.assertEqual(questions.status_code, 200)
        self.assertIn("Aucune question d’origine correspondant à tes filtres", questions.text)
        content = self.super.get("/admin/action-verite-contenu", query_string={"q": self.nonce})
        self.assertEqual(content.status_code, 200)
        self.assertIn("Aucune proposition d’origine correspondant à tes filtres", content.text)

    def test_login_csrf_required(self):
        result = self.super.post("/admin/login", data={"username": "adminrefresh", "password": self.password})
        self.assertEqual(result.status_code, 400)
        with self.super.session_transaction() as state:
            self.assertNotIn("playbed_admin", state)

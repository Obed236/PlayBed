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
from legacy_identity_fixture import legacy_game_scenarios

app.app.testing = True


class PlayBedTest(unittest.TestCase):
    def setUp(self):
        fixture = legacy_game_scenarios(app.app)
        fixture.__enter__()
        self.addCleanup(fixture.__exit__, None, None, None)
        self.client = app.app.test_client()

    def player(self, name):
        client = app.app.test_client()
        self.assertEqual(client.post("/pseudo", data={"pseudo": name}).status_code, 302)
        return client

    def test_01_first_request(self):
        with self.assertNoLogs(app.app.logger, level=logging.ERROR):
            self.assertEqual(self.client.get("/").status_code, 200)
            self.assertEqual(self.client.get("/ready").json["status"], "ok")
            self.assertEqual(self.client.get("/health").json["version"], "5.5.70")

    def test_advertising_default_off_and_only_public_pages(self):
        publisher = b"ca-pub-8115913863262508"
        marker = b'data-playbed-adsense="true"'
        with patch.dict(app.app.config, PLAYBED_ADSENSE_ENABLED=False,
                        PLAYBED_ADSENSE_HOME_SLOT="1234567890",
                        PLAYBED_ADSENSE_CATALOG_SLOT="1234567891"):
            for path in ("/", "/jeux", "/ludo", "/salles"):
                result = self.client.get(path)
                self.assertNotIn(marker, result.data)
                self.assertNotIn(b"data-ad-placement ", result.data)
            self.assertIn(publisher, self.client.get("/").data)
            with self.client.get("/ads.txt") as result:
                self.assertIn(b"google.com, pub-8115913863262508, DIRECT", result.data)

        with patch.dict(app.app.config, PLAYBED_ADSENSE_ENABLED=True,
                        PLAYBED_ADSENSE_HOME_SLOT="1234567890",
                        PLAYBED_ADSENSE_CATALOG_SLOT="1234567891"):
            for path, slot in (("/", b"1234567890"), ("/jeux", b"1234567891")):
                result = self.client.get(path)
                self.assertEqual(result.status_code, 200)
                self.assertEqual(result.data.count(marker), 1)
                self.assertEqual(result.data.count(b"data-ad-placement "), 1)
                self.assertIn(b'data-ad-slot="' + slot + b'"', result.data)
                self.assertLess(result.data.index(b"gtag('consent','default'"), result.data.index(marker))
                self.assertIn("Gérer les cookies publicitaires".encode(), result.data)
            guest = self.player("AdScopeGuest")
            for path in ("/?need_pseudo=1", "/jeux?mode=solo", "/jeux?collection=mini-defis",
                         "/salles", "/ludo", "/profil", "/classement", "/affronter",
                         "/politique-confidentialite", "/admin/login", "/introuvable",
                         "/jeux/action-verite", "/contact"):
                result = guest.get(path, follow_redirects=False)
                self.assertNotIn(marker, result.data, path)
                self.assertNotIn(b"data-ad-placement ", result.data, path)
            for slug in app.GAMES:
                result = guest.get("/start/" + slug, follow_redirects=True)
                self.assertNotIn(marker, result.data, slug)
                self.assertNotIn(b"data-ad-placement ", result.data, slug)
        with patch.dict(app.app.config, PLAYBED_ADSENSE_ENABLED=True,
                        PLAYBED_ADSENSE_HOME_SLOT="invalid", PLAYBED_ADSENSE_CATALOG_SLOT=""):
            self.assertNotIn(marker, self.client.get("/").data)
            self.assertNotIn(marker, self.client.get("/jeux").data)

    def test_privacy_disclosures_and_no_analytics_without_consent(self):
        for path in ("/", "/jeux", "/ludo", "/contact", "/compte",
                     "/mentions-legales", "/conditions-utilisation", "/politique-confidentialite"):
            result=self.client.get(path)
            self.assertEqual(result.status_code,200)
            self.assertNotIn(b"googletagmanager.com/gtm.js",result.data)
            self.assertNotIn(b"googletagmanager.com/ns.html",result.data)
        privacy=self.client.get("/politique-confidentialite").text
        for item in ("Responsable du traitement","Destinataires et transferts","Durées de conservation",
                     "CNIL","portabilité","suppression de compte","publicités AdSense sont actuellement désactivées"):
            self.assertIn(item,privacy)
        contact=self.client.get("/contact")
        self.assertIn('<option value="privacy">Données et compte</option>',contact.text)
        self.assertIn("private",contact.headers["Cache-Control"])
        with self.client.get("/favicon.ico") as icon:
            self.assertEqual(icon.status_code,200)
            self.assertEqual(icon.mimetype,"image/x-icon")
            self.assertEqual(icon.data[:4],b"\x00\x00\x01\x00") # ICO signature
            self.assertNotIn("Set-Cookie",icon.headers)
        self.assertIn('href="/favicon.ico"',self.client.get("/").text)

    def test_support_requests_never_exposed_by_matching_pseudo(self):
        def send(client, msg, category="privacy"):
            client.get("/contact")
            with client.session_transaction() as state:
                token=state["support_csrf"]
            return client.post("/contact-administrateur",data=dict(csrf_token=token,category=category,
                               game="",message=msg))
        owner=self.player("ConfidentielTest")
        outsider=self.player("ConfidentielTest")
        self.assertEqual(send(owner,"Message privé de test propriétaire").status_code,302)
        self.assertIn("Message privé de test propriétaire",owner.get("/contact").text)
        self.assertNotIn("Message privé de test propriétaire",outsider.get("/contact").text)
        with db_connection() as conn:
            conn.execute("INSERT INTO admin_reports(id,reporter_pseudo,target_type,target_value,reason,status,created_at) VALUES (?,?,?,?,?,?,?)",
                         ("legacy-privacy-test","ConfidentielTest","content","Ancien","Ancienne demande privée","open",datetime.now(timezone.utc).isoformat()))
        self.assertNotIn("Ancienne demande privée",owner.get("/contact").text)
        self.assertNotIn("Ancienne demande privée",outsider.get("/contact").text)
        # A guest can follow a request without taking a public nickname.
        anonymous=app.app.test_client()
        self.assertEqual(send(anonymous,"Demande anonyme privée").status_code,302)
        self.assertIn("Demande anonyme privée",anonymous.get("/contact").text)
        self.assertNotIn("Demande anonyme privée",outsider.get("/contact").text)
        # An authenticated account can access its own reports from another browser.
        def access(client,mode):
            client.get("/compte", follow_redirects=True)
            with client.session_transaction() as state:token=state["social_token"]
            return client.post("/compte/acces",data=dict(token=token,mode=mode,handle="droits_priv_test",password="Test123456"),
                               environ_overrides={"REMOTE_ADDR":"192.0.2.210"})
        account=app.app.test_client()
        self.assertEqual(access(account,"register").status_code,200)
        self.assertEqual(send(account,"Demande liée au compte").status_code,302)
        account_other=app.app.test_client()
        self.assertEqual(access(account_other,"login").status_code,302)
        self.assertIn("Demande liée au compte",account_other.get("/contact").text)
        self.assertNotIn("Demande liée au compte",outsider.get("/contact").text)

    def test_readiness(self):
        with patch.object(core, "check_schema", side_effect=RuntimeError), self.assertLogs(app.app.logger, level="ERROR"):
            self.assertEqual(self.client.get("/ready").status_code, 503)
            self.assertEqual(self.client.get("/health").status_code, 200)

    def test_games(self):
        self.assertEqual(len(app.GAMES), 80 + len(app.ORIGINALS))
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

    def test_new_strategy_rooms_and_legacy_scoring_isolation(self):
        host, guest, outsider = [self.player(name) for name in ("StratHost", "StratGuest", "StratOther")]
        for game in ("puissance4", "reversi"):
            path = "/api/strategy/" + game
            for client in (host, guest, outsider):
                self.assertEqual(client.get("/start/" + game, follow_redirects=True).status_code, 200)
            def post(client, **data):
                with client.session_transaction() as state:
                    token = state["strategy_token"]
                return client.post(path, json=data, headers={"X-Strategy-Token": token})
            created = post(host, action="create", mode="online")
            self.assertEqual(created.status_code, 200)
            code = created.json["code"]
            self.assertRegex(code, r"^[0-9]{5}$")
            self.assertEqual(post(guest, action="join", code=code).status_code, 200)
            self.assertEqual(post(outsider, action="join", code=code).status_code, 404)
            current = host.get(path, query_string={"code": code}).json
            moved = post(host, action="move", code=code, move=current["legal"][0], revision=current["revision"])
            self.assertEqual(moved.status_code, 200)
            guest_state = guest.get(path, query_string={"code": code}).json
            self.assertEqual(guest_state["board"], moved.json["board"])
            self.assertEqual(post(guest, action="move", code=code, move=guest_state["legal"][0], revision=guest_state["revision"]).status_code, 200)
            self.assertEqual(outsider.get(path, query_string={"code": code}).status_code, 404)
        for slug in ("puissance4", "reversi", "2048", "demineur", "snake", "casse-briques"):
            self.assertNotIn(slug, app.versus_games)
            self.assertIn(slug, app.NON_SCORED_GAMES)
            self.assertEqual(host.get("/jeux/"+slug).status_code, 200)
        with db_connection() as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) AS count FROM scores WHERE game IN ('puissance4', 'reversi', '2048', 'demineur', 'snake', 'casse-briques')").fetchone()["count"], 0)

    def test_ranks_and_migrations(self):
        with db_connection() as conn:
            for name in ("@alice", "@zoe", "@bob"):
                conn.execute("INSERT INTO player_accounts(handle,password_hash,avatar) VALUES (?,?,0) ON CONFLICT DO NOTHING",
                             (name, "test-fixture-no-login"))
            for name, points in [("@alice", 50), ("@alice", 50), ("@zoe", 100), ("@bob", 100)]:
                conn.execute("INSERT INTO scores(pseudo, game, points, created_at) VALUES (?,?,?,?)",
                             (name, "pendu", points, datetime.now(timezone.utc).isoformat()))
        init_db()
        for period in ("general", "jour", "semaine", "mois"):
            rows, records = leaderboard_for(db_connection, app.GAMES, period)
            names = [r["pseudo"] for r in rows if r["pseudo"] in ("@bob", "@zoe", "@alice")]
            self.assertEqual(names, ["@bob", "@zoe", "@alice"])
            for index, row in enumerate(rows, 1):
                self.assertEqual(rank_for(db_connection, row["pseudo"], period), index)
            self.assertEqual(records["pendu"][0]["pseudo"], "@bob")
            self.assertLessEqual(len(records["pendu"]), 5)
        self.assertEqual(self.client.get("/joueur/@alice").status_code, 200)

    def test_security_and_assets(self):
        config = app.app.config
        self.assertEqual(config["MAX_FORM_PARTS"], 200)
        self.assertEqual(config["MAX_FORM_MEMORY_SIZE"], 131072)
        self.assertEqual(config["MAX_CONTENT_LENGTH"], 1048576)
        worker = self.client.get("/service-worker.js").text
        files = json.loads(worker.split("self.playbedAssets=")[1].split(";")[0])
        self.assertIn("/static/offline.html", files)
        shell = json.loads(worker.split("self.playbedShell=")[1].split(";")[0])
        self.assertIn("/static/offline.html", shell)
        self.assertTrue(set(shell) < set(files))
        self.assertFalse(any("/js/abstract-games.js" in path for path in shell))
        self.assertTrue(any("mobile-drawer.js?v=" in path for path in files))
        for path in files:
            with self.client.get(path) as asset:
                self.assertEqual(asset.status_code, 200, path)
                self.assertNotIn("Set-Cookie", asset.headers)

    def test_pwa_icons_are_valid_versioned_and_installable(self):
        import hashlib
        import struct
        import zlib
        from urllib.parse import parse_qs, urlsplit

        manifest = self.client.get("/manifest.webmanifest")
        self.assertEqual(manifest.status_code, 200)
        self.assertEqual(manifest.mimetype, "application/manifest+json")
        self.assertIn("no-cache", manifest.headers["Cache-Control"])
        spec = manifest.json
        self.assertEqual((spec["id"], spec["scope"], spec["start_url"], spec["display"]),
                         ("/", "/", "/", "standalone"))
        self.assertEqual(spec["background_color"], "#101013")
        self.assertIn(("192x192", "any"), [(i["sizes"], i["purpose"]) for i in spec["icons"]])
        self.assertIn(("512x512", "any"), [(i["sizes"], i["purpose"]) for i in spec["icons"]])
        self.assertIn(("512x512", "maskable"), [(i["sizes"], i["purpose"]) for i in spec["icons"]])
        import re
        home = self.client.get("/").text
        apple = re.search(r'<link rel="apple-touch-icon" sizes="180x180" href="([^"]+)"', home)
        self.assertIsNotNone(apple)
        shell = json.loads(self.client.get("/service-worker.js").text.split("self.playbedShell=")[1].split(";")[0])
        icons = spec["icons"] + [{"src": apple.group(1), "sizes": "180x180"}]
        for icon in icons:
            url = icon["src"]
            with self.subTest(icon=url):
                self.assertIn(url, shell)
                with self.client.get(url) as result:
                    self.assertEqual(result.status_code, 200)
                    self.assertEqual(result.mimetype, "image/png")
                    data = result.data
                version = parse_qs(urlsplit(url).query)["v"][0]
                self.assertEqual(version, hashlib.sha256(data).hexdigest()[:12])
                self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")
                pos, image_data, finished = 8, [], False
                while pos < len(data):
                    length = struct.unpack_from(">I", data, pos)[0]
                    chunk = data[pos+4:pos+8]
                    body = data[pos+8:pos+8+length]
                    crc = struct.unpack_from(">I", data, pos+8+length)[0]
                    self.assertEqual(zlib.crc32(chunk+body) & 0xFFFFFFFF, crc)
                    if chunk == b"IHDR":
                        n = int(icon["sizes"].split("x")[0])
                        self.assertEqual(struct.unpack_from(">II", body), (n, n))
                    elif chunk == b"IDAT":
                        image_data.append(body)
                    elif chunk == b"IEND":
                        finished = True
                    pos += length + 12
                self.assertTrue(finished)
                self.assertTrue(zlib.decompress(b"".join(image_data)))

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
            client.get("/compte", follow_redirects=True)
            with client.session_transaction() as state:
                fields["token"] = state["social_token"]
            return client.post("/compte/" + endpoint, data=fields)

        a, b = self.client, app.app.test_client()
        password = "test-playbed-only"
        for client, handle in ((a, "Maya"), (b, "Ivan")):
            response = form(client, "acces", mode="register", handle=handle, password=password)
            self.assertEqual(response.status_code, 200)
            self.assertIn("@" + handle.lower(), client.get("/compte", follow_redirects=True).text)
        self.assertEqual(a.post("/compte/avatar", data={"avatar": "5"}).status_code, 403)
        self.assertEqual(form(a, "avatar", avatar=5).status_code, 302)
        self.assertIn("#ff9bce", b.get("/joueur/@maya").text)
        self.assertNotIn("googletagmanager.com", a.get("/compte", follow_redirects=True).text)
        self.assertEqual(form(a, "amis", action="add", handle="MAYA").status_code, 400)
        self.assertEqual(form(a, "amis", action="add", handle="@ivan").status_code, 302)
        self.assertEqual(form(a, "amis", action="accept", handle="ivan").status_code, 403)
        self.assertIn("Accepter", b.get("/compte", follow_redirects=True).text)
        self.assertEqual(form(b, "amis", action="accept", handle="maya").status_code, 302)
        self.assertIn("Retirer", a.get("/compte", follow_redirects=True).text)
        a.get("/party")
        with a.session_transaction() as state:
            csrf=state["party_csrf"]
        created=a.post("/party/create",data={"party_token":csrf})
        self.assertEqual(created.status_code,302)
        path=created.location
        code = path.split("/")[-1]
        self.assertEqual(form(b, "amis", action="invite", handle="maya", code=code).status_code, 403)
        self.assertEqual(form(a, "amis", action="invite", handle="ivan", code=code).location, path)
        self.assertIn(path, b.get("/compte", follow_redirects=True).text)
        b.get("/party")
        with b.session_transaction() as state:
            csrf=state["party_csrf"]
        self.assertEqual(b.post("/party/join", data=dict(code=code, name="Maya",party_token=csrf)).status_code,302)
        self.assertEqual(a.get(path + "/state").json["players"][0]["name"], "@ivan")
        form(b, "amis", action="remove", handle="maya")
        self.assertNotIn(path, b.get("/compte", follow_redirects=True).text)
        self.assertNotIn("@ivan", a.get("/compte", follow_redirects=True).text)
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
            client.get("/compte", follow_redirects=True)
            with client.session_transaction() as state:
                fields["token"] = state["social_token"]
            return client.post("/compte/" + endpoint, data=fields)

        owner, reset = self.client, app.app.test_client()
        original = "Mot-de-passe-initial"
        password = "Mot-de-passe-remplace"
        response = form(owner, "acces", mode="register", handle="aicha", password=original)
        code = response.text.split('id="recovery-code">')[1].split("<")[0]
        self.assertNotIn(code, owner.get("/compte", follow_redirects=True).text)
        fields = dict(handle="@aicha", password=password, confirm=password)
        self.assertEqual(form(reset, "recuperer", code="incorrect", **fields).status_code, 400)
        self.assertEqual(form(reset, "recuperer", code=code, **fields).status_code, 200)
        self.assertEqual(form(reset, "recuperer", code=code, **fields).status_code, 400)
        self.assertNotIn("@aicha", owner.get("/compte", follow_redirects=True).text)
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

    def ludo_form(self, client, endpoint, **fields):
        client.get("/ludo")
        with client.session_transaction() as state:
            fields["token"] = state["ludo_token"]
        return client.post("/ludo/" + endpoint, data=fields)

    def ludo_action(self, client, path, action, revision=None, **fields):
        current = client.get(path).json
        with client.session_transaction() as state:
            token = state["ludo_token"]
        payload=dict(action=action, revision=current["revision"] if revision is None else revision, **fields)
        if action in ("start","rematch"):
            with patch("ludo_routes.START_DELAY",0):
                return client.post(path, headers={"X-Ludo-Token": token}, json=payload)
        return client.post(path, headers={"X-Ludo-Token": token}, json=payload)

    def test_ludo_engine(self):
        from ludo_engine import Ludo, FINISH
        for seats in (2, 3, 4):
            game = Ludo(seats)
            self.assertEqual(len(game.pieces), seats)
            with patch("ludo_engine.randbelow", return_value=5) as random:
                self.assertEqual(game.roll(), 6)
                random.assert_called_once_with(6)
            self.assertEqual(game.legal(), [0,1,2,3])
            self.assertIn(game.bot_choice(), game.legal())
            game.move(0)
            self.assertEqual(game.pieces[0][0], 0)
            self.assertEqual(game.turn, 0)
            game.die = 2
            with self.assertRaises(ValueError):
                game.move(1)
        game = Ludo(4)
        game.pieces[0][0] = 14
        game.pieces[1][0] = 2
        game.die = 1
        game.move(0)
        self.assertEqual(game.pieces[1][0], -1)
        self.assertEqual(game.turn, 0)
        game.pieces[0][0] = 20
        game.pieces[1][0] = 8
        game.die = 1
        game.move(0)
        self.assertEqual(game.pieces[1][0], 8)
        game.turn = 0
        game.pieces[0] = [FINISH, FINISH, FINISH, FINISH-1]
        game.die = 2
        self.assertEqual(game.legal(), [])
        game.die = 1
        game.move(3)
        self.assertIsNone(game.winner)
        self.assertEqual(game.ranking, [0])
        self.assertEqual(game.turn, 1)
        self.assertEqual(game.legal(), [])

    def test_ludo_bots_complete_games(self):
        from ludo_engine import Ludo
        for seats in (2, 3, 4):
            game = Ludo(seats)
            for _ in range(6000):
                if game.winner is not None:
                    break
                game.roll()
                if game.die:
                    choice = game.bot_choice()
                    self.assertIn(choice, game.legal())
                    game.move(choice)
            self.assertIsNotNone(game.winner)
            self.assertEqual(game.pieces[game.winner], [game.finish] * 4)
            self.assertEqual(sorted(game.ranking), list(range(seats)))

    def test_ludo_online_security_and_replay(self):
        host = self.client
        response = self.ludo_form(host, "create", mode="online", capacity=4, name="Alice")
        self.assertEqual(response.status_code, 302)
        page = response.location
        path = page + "/state"
        code = page.rsplit("/", 1)[-1]
        self.assertRegex(code, r"^[0-9]{5}$")
        guest = app.app.test_client()
        self.assertEqual(guest.get(path).status_code, 403)
        self.assertEqual(guest.post("/ludo/join", data=dict(code=code, name="Bob")).status_code, 403)
        clients = [host]
        for i in range(1, 5):
            person = app.app.test_client()
            response = self.ludo_form(person, "join", code=code, name=f"Joueur{i}")
            self.assertEqual(response.status_code, 302 if i<4 else 409)
            if i<4:
                clients.append(person)
        self.assertEqual(len(host.get(path).json["players"]), 4)
        self.assertNotIn("id", host.get(path).json["players"][0])
        self.assertEqual(self.ludo_action(clients[1], path, "start").status_code, 403)
        self.assertEqual(self.ludo_action(host, path, "start").status_code, 200)
        self.assertEqual(self.ludo_action(clients[1], path, "roll").status_code, 403)
        with patch("ludo_engine.randbelow", return_value=5):
            rolled = self.ludo_action(host, path, "roll")
        self.assertEqual(rolled.json["die"], 6)
        self.assertEqual(self.ludo_action(host, path, "roll", revision=rolled.json["revision"]-1).status_code, 409)
        self.assertEqual(self.ludo_action(host, path, "move", piece=99).status_code, 409)
        self.assertEqual(self.ludo_action(host, path, "move", piece=0).json["pieces"][0][0], 0)
        self.assertEqual(clients[1].get(path).json["pieces"][0][0], 0)
        self.assertEqual(self.ludo_action(host, path, "rematch").status_code, 403)
        self.assertEqual(host.get(page).headers["Cache-Control"], "private, no-store")
        self.assertEqual(host.get(page).headers["Referrer-Policy"], "no-referrer")

    def test_ludo_solo_and_local(self):
        for mode in ("solo","local"):
            client = app.app.test_client()
            path = self.ludo_form(client, "create", mode=mode, capacity=4, name="Solo").location + "/state"
            current = client.get(path).json
            self.assertTrue(current["started"])
            self.assertEqual(len(current["pieces"]), 4)
            self.assertEqual(sum(player["bot"] for player in current["players"]), 3 if mode=="solo" else 0)
            self.assertEqual(app.app.test_client().get(path).status_code, 403)
            with patch("ludo_engine.randbelow", return_value=0):
                current = self.ludo_action(client, path, "roll").json
            self.assertEqual(current["turn"], 1)
            self.assertEqual(current["can_bot"], mode=="solo")
            self.assertEqual(current["can_play"], mode=="local")
            with patch("ludo_engine.randbelow", return_value=5):
                response = self.ludo_action(client, path, "bot" if mode=="solo" else "roll")
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json["die"], 6)
            moves = self.ludo_action(client, path, "bot" if mode=="solo" else "move", piece=0)
            self.assertEqual(moves.json["pieces"][1].count(0), 1)

    def test_password_eight_character_minimum(self):
        def form(client, endpoint, **fields):
            response = client.get("/compte", follow_redirects=True)
            if endpoint == "acces":
                self.assertIn('minlength="8"', response.text)
            with client.session_transaction() as state:
                fields["token"] = state["social_token"]
            return client.post("/compte/" + endpoint, data=fields, environ_overrides={"REMOTE_ADDR": "192.0.2.8"})
        owner = self.client
        self.assertEqual(form(owner, "acces", mode="register", handle="huitcar",
                              password="Abcd123").status_code, 400)
        response = form(owner, "acces", mode="register", handle="huitcar", password="Abcd1234")
        self.assertEqual(response.status_code, 200)
        code = response.text.split('id="recovery-code">')[1].split("<")[0]
        login = app.app.test_client()
        self.assertEqual(form(login, "acces", handle="huitcar", password="Abcd1234").status_code, 302)
        recovery = app.app.test_client()
        self.assertEqual(form(recovery, "recuperer", handle="huitcar", code=code,
                              password="Efgh567", confirm="Efgh567").status_code, 400)
        result = form(recovery, "recuperer", handle="huitcar", code=code, password="Efgh5678", confirm="Efgh5678")
        self.assertEqual(result.status_code, 200)
        self.assertNotEqual(result.text.split('id="recovery-code">')[1].split("<")[0], code)
        self.assertEqual(form(recovery, "recuperer", handle="huitcar", code=code,
                              password="Ijkl9012", confirm="Ijkl9012").status_code, 400)
        self.assertNotIn("@huitcar", login.get("/compte", follow_redirects=True).text)
        self.assertNotIn("@huitcar", owner.get("/compte", follow_redirects=True).text)
        self.assertEqual(form(recovery, "acces", handle="huitcar", password="Abcd1234").status_code, 400)
        self.assertEqual(form(recovery, "acces", handle="huitcar", password="Efgh5678").status_code, 302)

    def test_ludo_capture_only_on_destination_and_private_lane(self):
        from ludo_engine import Ludo, SAFE
        for seats in (2, 3, 4):
            for mover in range(seats):
                for rival in range(seats):
                    if rival == mover:
                        continue
                    for target in range(1, 51):
                        for other in range(51):
                            game = Ludo(seats)
                            game.turn = mover
                            game.pieces[mover][0] = target - 1
                            game.pieces[rival][0] = other
                            game.die = 1
                            square = game.square(mover, target)
                            expected = square == game.square(rival, other) and square not in SAFE
                            event = game.move(0)
                            self.assertEqual(len(event["captured"]), int(expected))
                            self.assertEqual(game.pieces[rival][0], -1 if expected else other)
        game = Ludo(4)
        game.pieces[0][0] = 4
        game.pieces[1][0] = (game.slot(0)*13 + 6 - game.slot(1)*13) % 52
        game.die = 4
        other = game.pieces[1][0]
        self.assertEqual(game.move(0)["captured"], [])
        self.assertEqual(game.pieces[1][0], other)
        self.assertIsNone(game.square(0,51))
        self.assertEqual(game.slot(0),3)
        self.assertEqual(Ludo(2).slot(1),1)
        self.assertEqual(Ludo(2, rules_version=1).finish,57)

    def test_ludo_automatic_single_pawn_move(self):
        for pieces, die, expected, pending in [
            ([8,-1,-1,-1],4,[12,-1,-1,-1],0),
            ([8,9,-1,-1],4,[8,9,-1,-1],4),
            ([8,-1,-1,-1],6,[8,-1,-1,-1],6),
            ([55,-1,-1,-1],2,[55,-1,-1,-1],0),
            ([56,56,56,55],1,[56,56,56,56],0),
            ([56,56,56,50],6,[56,56,56,56],0),
            ([56,56,56,-1],6,[56,56,56,0],0),
            ([56,56,56,55],6,[56,56,56,55],0),
        ]:
            client = app.app.test_client()
            path = self.ludo_form(client, "create", mode="local", capacity=2, name="Auto").location
            code = path.rsplit("/", 1)[-1]
            with db_connection() as conn:
                row = conn.execute("SELECT state FROM ludo_rooms WHERE code=?", (code,)).fetchone()
                room = json.loads(row["state"])
                room["game"].update(pieces=[pieces,[-1]*4], turn=0, die=0, winner=None)
                conn.execute("UPDATE ludo_rooms SET state=? WHERE code=?", (json.dumps(room),code))
            from ludo_engine import Ludo
            reference=Ludo(2);reference.pieces[0]=pieces.copy()
            with patch("ludo_engine.randbelow", return_value=reference.dice_faces().index(die)):
                result = self.ludo_action(client, path+"/state", "roll")
            self.assertEqual(result.status_code, 200)
            state = result.json
            self.assertEqual(state["pieces"][0], expected)
            self.assertEqual(state["die"], pending)
            if pieces != expected:
                self.assertEqual([e["kind"] for e in state["events"]], ["roll","move"])
                self.assertEqual(state["events"][0]["revision"], state["events"][1]["revision"])
            else:
                self.assertEqual([e["kind"] for e in state["events"]], ["roll"])

    def test_ludo_colors_change_but_positions_remain_on_rematch(self):
        host = self.client
        page = self.ludo_form(host, "create", mode="online", capacity=2, name="CouleurA").location
        code = page.rsplit("/", 1)[-1]
        guest = app.app.test_client()
        self.ludo_form(guest, "join", code=code, name="CouleurB")
        path = page+"/state"
        first = self.ludo_action(host, path, "start").json
        self.assertEqual(sorted(first["palette"]), [0,1,2,3])
        self.assertEqual(first["slots"], [3,1])
        self.assertEqual(guest.get(path).json["palette"], first["palette"])
        with db_connection() as conn:
            row = conn.execute("SELECT state FROM ludo_rooms WHERE code=?", (code,)).fetchone()
            room = json.loads(row["state"])
            room["game"].update(pieces=[[56]*4,[-1]*4], winner=0)
            conn.execute("UPDATE ludo_rooms SET state=? WHERE code=?", (json.dumps(room),code))
        second = self.ludo_action(host, path, "rematch").json
        self.assertEqual(second["slots"], first["slots"])
        self.assertEqual(sorted(second["palette"]), [0,1,2,3])
        self.assertTrue(all(a != b for a,b in zip(first["palette"],second["palette"])))
        self.assertEqual(second["palette"], guest.get(path).json["palette"])

    def test_ludo_four_player_rank_order_and_spectators(self):
        from ludo_engine import Ludo
        game=Ludo(4)
        game.pieces=[[56,56,56,55] for _ in range(4)]
        game.turn=2;game.die=1;game.move(3)
        self.assertEqual(game.ranking,[2]);self.assertIsNone(game.winner)
        self.assertEqual(game.turn,3)
        game.die=1;game.move(3)
        self.assertEqual(game.ranking,[2,3]);self.assertEqual(game.turn,0)
        game.die=1;game.move(3)
        self.assertEqual(game.ranking,[2,3,0,1]);self.assertEqual(game.winner,2)
        with self.assertRaises(ValueError):
            game.roll()

    def test_ludo_online_first_place_becomes_spectator(self):
        host=self.client
        page=self.ludo_form(host,"create",mode="online",capacity=3,name="Premier").location
        code=page.rsplit("/",1)[-1];players=[host]
        for name in ("Deuxieme","Troisieme"):
            client=app.app.test_client();self.ludo_form(client,"join",code=code,name=name);players.append(client)
        path=page+"/state"
        self.ludo_action(host,path,"start")
        with db_connection() as conn:
            row=conn.execute("SELECT state FROM ludo_rooms WHERE code=?",(code,)).fetchone()
            room=json.loads(row["state"])
            room["game"].update(pieces=[[56,56,56,55],[56,56,56,55],[-1]*4],turn=0,die=1,winner=None)
            conn.execute("UPDATE ludo_rooms SET state=? WHERE code=?",(json.dumps(room),code))
        one=self.ludo_action(host,path,"move",piece=3).json
        self.assertEqual(one["ranking"],[0]);self.assertIsNone(one["winner"])
        self.assertFalse(one["can_play"]);self.assertEqual(one["turn"],1)
        self.assertEqual(self.ludo_action(host,path,"roll").status_code,403)
        with patch("ludo_engine.randbelow",return_value=0):
            end=self.ludo_action(players[1],path,"roll").json
        self.assertEqual(end["ranking"],[0,1,2]);self.assertEqual(end["winner"],0)
        self.assertEqual(end["wins"],[1,0,0])
        self.assertEqual(host.get(path).json["ranking"],[0,1,2])

    def test_ludo_blockade_stops_landing_and_crossing(self):
        from ludo_engine import Ludo
        game=Ludo(4,rules_version=3)
        game.pieces[0][0]=3
        # Seat 0 starts on global 39; seat 1 on global 0.
        game.pieces[1][:2]=[44,44]
        game.die=4
        self.assertEqual(game.legal(),[])
        with self.assertRaises(ValueError):
            game.move(0)
        game.die=2
        self.assertEqual(game.legal(),[])
        self.assertEqual(game.captures(0,5),[])
        game.die=1
        self.assertEqual(game.legal(),[0])
        game.move(0)
        self.assertEqual(game.pieces[0][0],4)
        # Owner may move one member of the blockade.
        game.turn=1;game.die=1
        self.assertIn(0,game.legal())
        game.move(0)
        self.assertEqual(game.pieces[1][:2],[45,44])
        game.turn=0;game.die=1
        self.assertIn(0,game.legal())
        self.assertEqual(len(game.move(0)["captured"]),1)
        self.assertEqual(game.pieces[1][1],-1)

    def test_ludo_blockade_at_safe_exit_and_private_lane(self):
        from ludo_engine import Ludo
        game=Ludo(4,rules_version=3)
        game.pieces[1][:2]=[39,39]
        game.die=6
        self.assertEqual(game.legal(),[0,1,2,3])
        self.assertIn(game.bot_choice(),game.legal())
        event=game.move(0)
        self.assertEqual(event["captured"],[])
        self.assertEqual(game.pieces[0][0],0)
        self.assertEqual(game.pieces[1][:2],[39,39])
        self.assertEqual(game.turn,0)
        game.die=1
        self.assertEqual(game.legal(),[0])
        game.move(0)  # may leave the shared start
        # A regular move through a rival blockade on a start remains illegal.
        game.turn=2;game.die=2
        game.pieces[2][0]=(game.square(0,0)-game.slot(2)*13-1)%52
        self.assertNotIn(0,game.legal())
        legacy=Ludo(4,rules_version=2)
        legacy.pieces[1][:2]=[39,39]
        legacy.die=6
        self.assertEqual(legacy.legal(),[])
        game.pieces[0]=[51,51,-1,-1]
        game.turn=1
        game.pieces[1][0]=37;game.die=2
        self.assertIn(0,game.legal()) # private lane does not block the common track

    def test_ludo_center_grants_extra_roll(self):
        from ludo_engine import Ludo
        for seats in (2,3,4):
            for die in range(1,7):
                game=Ludo(seats)
                game.pieces[0][0]=game.finish-die
                game.die=die
                self.assertEqual(game.move(0)["target"],game.finish)
                self.assertEqual(game.turn,0)
                self.assertEqual(game.die,0)
                self.assertIsNone(game.winner)
            game=Ludo(seats)
            game.pieces[0][0]=game.track_steps-1
            game.die=1
            game.move(0)
            self.assertEqual(game.turn,1)  # entering the lane is not finishing
        old=Ludo(4,rules_version=2)
        old.pieces[0][0]=old.finish-1
        old.die=1
        old.move(0)
        self.assertEqual(old.turn,1)

    def test_ludo_new_rules_in_solo_local_and_four_player_room(self):
        for mode in ("solo","local","online"):
            host=app.app.test_client()
            page=self.ludo_form(host,"create",mode=mode,capacity=4,name="ReglesA").location
            code=page.rsplit("/",1)[-1]
            path=page+"/state"
            players=[host]
            if mode=="online":
                for i in range(1,4):
                    client=app.app.test_client()
                    client.environ_base["REMOTE_ADDR"]=f"192.0.2.{100+i}"
                    self.assertEqual(self.ludo_form(client,"join",code=code,name=f"Regles{i}").status_code,302)
                    players.append(client)
                self.ludo_action(host,path,"start")
            with db_connection() as conn:
                row=conn.execute("SELECT state FROM ludo_rooms WHERE code=?",(code,)).fetchone()
                room=json.loads(row["state"])
                self.assertEqual(room["rules_version"],4)
                room["game"].update(pieces=[[-1]*4,[39,39,-1,-1],[-1]*4,[-1]*4],turn=0,die=6,winner=None)
                conn.execute("UPDATE ludo_rooms SET state=? WHERE code=?",(json.dumps(room),code))
            state=self.ludo_action(host,path,"move",piece=0).json
            self.assertEqual(state["pieces"][0][0],0)
            self.assertEqual(state["pieces"][1][:2],[39,39])
            self.assertEqual(state["turn"],0)
            self.assertEqual(state["rules_version"],4)
            # A legal move crosses a stack on a protected star without capturing.
            with db_connection() as conn:
                room=json.loads(conn.execute("SELECT state FROM ludo_rooms WHERE code=?",(code,)).fetchone()["state"])
                room["game"].update(pieces=[[4,5,-1,-1],[47,47,-1,-1],[-1]*4,[-1]*4],turn=0,die=5,winner=None)
                conn.execute("UPDATE ludo_rooms SET state=? WHERE code=?",(json.dumps(room),code))
            state=self.ludo_action(host,path,"move",piece=0).json
            self.assertEqual(state["pieces"][0][0],9)
            self.assertEqual(state["pieces"][1][:2],[47,47])
            with db_connection() as conn:
                room=json.loads(conn.execute("SELECT state FROM ludo_rooms WHERE code=?",(code,)).fetchone()["state"])
                room["game"].update(pieces=[[53,55,56,56],[-1]*4,[-1]*4,[-1]*4],turn=0,die=0,winner=None)
                conn.execute("UPDATE ludo_rooms SET state=? WHERE code=?",(json.dumps(room),code))
            with patch("ludo_engine.randbelow",return_value=1) as rng:
                state=self.ludo_action(host,path,"roll").json
                rng.assert_called_once_with(5)
            self.assertEqual(state["last_die"],3)  # two would only land on an ally
            self.assertEqual(state["legal"],[0])
            # All three allied distances (2, 3, 5) are excluded, despite
            # alternative moves being available for more advanced pawns.
            with db_connection() as conn:
                room=json.loads(conn.execute("SELECT state FROM ludo_rooms WHERE code=?",(code,)).fetchone()["state"])
                room["game"].update(pieces=[[1,4,6,-1],[-1]*4,[-1]*4,[-1]*4],turn=0,die=0,winner=None)
                conn.execute("UPDATE ludo_rooms SET state=? WHERE code=?",(json.dumps(room),code))
            with patch("ludo_engine.randbelow",return_value=1) as rng:
                state=self.ludo_action(host,path,"roll").json
                rng.assert_called_once_with(3)
            self.assertEqual(state["last_die"],4)
            self.assertEqual(state["legal"],[0,1,2])
            with db_connection() as conn:
                room=json.loads(conn.execute("SELECT state FROM ludo_rooms WHERE code=?",(code,)).fetchone()["state"])
                room["game"].update(pieces=[[55,-1,-1,-1],[-1]*4,[-1]*4,[-1]*4],turn=0,die=0,winner=None)
                conn.execute("UPDATE ludo_rooms SET state=? WHERE code=?",(json.dumps(room),code))
            with patch("ludo_engine.randbelow",return_value=0):
                result=self.ludo_action(host,path,"roll")
            self.assertEqual(result.status_code,200)
            state=result.json
            self.assertEqual(state["pieces"][0][0],56)
            self.assertEqual(state["turn"],0)
            self.assertEqual(state["die"],0)
            self.assertTrue(state["can_play"])
            for other in players[1:]:
                view=other.get(path).json
                self.assertEqual(view["pieces"],state["pieces"])
                self.assertEqual(view["turn"],0)
                self.assertFalse(view["can_play"])

    def test_ludo_short_room_codes_and_join_throttling(self):
        from ludo_routes import valid_code
        self.assertTrue(valid_code("00012"))
        self.assertTrue(valid_code("ABCD2345"))
        self.assertFalse(valid_code("12ABC"))
        host=self.client
        page=self.ludo_form(host,"create",mode="online",capacity=2,name="CodeCourt").location
        code=page.rsplit("/",1)[-1]
        self.assertRegex(code,r"^[0-9]{5}$")
        guest=app.app.test_client()
        unknown=next(f"{n:05d}" for n in range(100000) if f"{n:05d}"!=code)
        # Existing and guessed invitation pages both render a generic join form.
        for value in (code,unknown):
            response=guest.get("/ludo/"+value)
            self.assertEqual(response.status_code,200)
            self.assertIn("Rejoindre",response.text)
            self.assertNotIn("CODE PRIVÉ",response.text)
            self.assertEqual(guest.get("/ludo/"+value+"/state").status_code,403)
            self.assertEqual(guest.get("/ludo/"+value+"/chat").status_code,403)
        guest.get("/ludo")
        with guest.session_transaction() as state:
            csrf=state["ludo_token"]
        for _ in range(20):
            result=guest.post("/ludo/join",data=dict(code="12ABC",name="Tentative",token=csrf),
                              environ_overrides={"REMOTE_ADDR":"192.0.2.52"})
            self.assertEqual(result.status_code,404)
        self.assertEqual(guest.post("/ludo/join",data=dict(code=code,name="Tentative",token=csrf),
                                   environ_overrides={"REMOTE_ADDR":"192.0.2.52"}).status_code,429)
        # The independent legitimate client must not inherit the exhausted
        # attacker's quota or unrelated tests' default loopback quota.
        guest.environ_base["REMOTE_ADDR"] = "192.0.2.53"
        self.assertEqual(self.ludo_form(guest,"join",code=code,name="InviteCourt").status_code,429)
        same_ip=app.app.test_client();same_ip.environ_base["REMOTE_ADDR"]="192.0.2.52"
        self.assertEqual(self.ludo_form(same_ip,"join",code=code,name="Autre").status_code,429)
        independent=app.app.test_client();independent.environ_base["REMOTE_ADDR"]="192.0.2.54"
        self.assertEqual(self.ludo_form(independent,"join",code=code,name="InviteCourt").status_code,302)

    def test_ludo_online_countdown_and_closed_lobby(self):
        host=self.client
        page=self.ludo_form(host,"create",mode="online",capacity=4,name="Hote").location
        code=page.rsplit("/",1)[-1];path=page+"/state"
        guest=app.app.test_client()
        self.assertEqual(self.ludo_form(guest,"join",code=code,name="Invite").status_code,302)
        prior=host.get(path).json
        self.assertFalse(prior["started"])
        with host.session_transaction() as state:
            token=state["ludo_token"]
        result=host.post(path,headers={"X-Ludo-Token":token},json={"action":"start","revision":prior["revision"]})
        self.assertEqual(result.status_code,200)
        started=result.json
        self.assertTrue(started["starting"]);self.assertGreater(started["start_remaining_ms"],0)
        self.assertFalse(started["can_play"])
        self.assertTrue(guest.get(path).json["starting"])
        self.assertEqual(self.ludo_action(host,path,"roll").status_code,403)
        other=app.app.test_client()
        self.assertEqual(self.ludo_form(other,"join",code=code,name="Nouveau").status_code,409)
        self.assertEqual(self.ludo_form(guest,"join",code=code,name="Invite").status_code,302)
        self.assertIn("Reprendre le Ludo",guest.get("/").text)
        self.assertEqual(guest.get("/ludo/reprendre").location,page)
        self.assertEqual(other.get("/ludo/reprendre").location,"/ludo")
        now=time.time()
        with patch("ludo_routes.time.time",return_value=now+5):
            ready=host.get(path).json
            self.assertFalse(ready["starting"]);self.assertTrue(ready["can_play"])
            self.assertEqual(ready["revision"],started["revision"])
            self.assertFalse(guest.get(path).json["starting"])

    def test_ludo_resume_only_unfinished_current_match(self):
        host, guest = self.client, app.app.test_client()
        page = self.ludo_form(host, 'create', mode='online', capacity=2, name='HoteReprise').location
        code=page.rsplit('/',1)[-1]
        self.assertEqual(self.ludo_form(guest,'join',code=code,name='InviteReprise').status_code,302)
        for client in (host,guest):
            self.assertNotIn('Reprendre le Ludo', client.get('/').text)
            self.assertNotIn('Reprendre ma partie en cours', client.get('/ludo').text)
        self.assertEqual(self.ludo_action(host,page+'/state','start').status_code,200)
        for client in (host,guest):
            self.assertIn('Reprendre le Ludo', client.get('/').text)
            self.assertIn('Reprendre ma partie en cours', client.get('/ludo').text)
        # Finish a genuine game through a legal final move, without reaching
        # the menu first: the platform homepage must validate the room itself.
        with db_connection() as conn:
            room=json.loads(conn.execute('SELECT state FROM ludo_rooms WHERE code=?',(code,)).fetchone()['state'])
            room['game'].update(pieces=[[56,56,56,55],[-1]*4],turn=0,die=1,winner=None,ranking=[])
            conn.execute('UPDATE ludo_rooms SET state=? WHERE code=?',(json.dumps(room),code))
        result=self.ludo_action(host,page+'/state','move',piece=3)
        self.assertEqual(result.status_code,200)
        self.assertEqual(result.json['winner'],0)
        for client in (host,guest):
            self.assertNotIn('Reprendre le Ludo',client.get('/').text)
            self.assertNotIn('Reprendre ma partie en cours',client.get('/ludo').text)
            self.assertEqual(client.get('/ludo/reprendre').location,'/ludo')
            client.get(page)
            self.assertNotIn('Reprendre le Ludo',client.get('/').text)
        self.assertEqual(self.ludo_action(host,page+'/state','rematch').status_code,200)
        for client in (host,guest):
            self.assertIn('Reprendre le Ludo',client.get('/').text)
        # A new solo game must not retain an abandoned online-room shortcut.
        new_page=self.ludo_form(host,'create',mode='online',capacity=2,name='NouvelleReprise').location
        new_code=new_page.rsplit('/',1)[-1]
        self.assertEqual(self.ludo_form(guest,'join',code=new_code,name='InviteReprise').status_code,302)
        self.assertEqual(self.ludo_action(host,new_page+'/state','start').status_code,200)
        self.assertIn('Reprendre le Ludo',host.get('/').text)
        self.assertEqual(self.ludo_form(host,'create',mode='solo',capacity=2,name='HoteReprise').status_code,302)
        self.assertNotIn('Reprendre le Ludo',host.get('/').text)
        self.assertIn('Reprendre le Ludo',guest.get('/').text)

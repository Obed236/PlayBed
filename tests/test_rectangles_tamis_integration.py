"""Release integration for pinned Originals, guest and account access."""
from hashlib import sha256
import re
import secrets
import unittest
from unittest.mock import patch
from werkzeug.security import generate_password_hash
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET

import test_playbed
from guest_discovery_fixture import enter_chosen_guest
from catalog_routes import PAGE_SIZE, ARCHIVED_DRILLS, party_library
from growth import NON_SCORED_GAMES
from studio.originals import APPROVED, MANIFESTS, STUDIO_CREDIT

NEW = ("rectangles-a-chiffres", "atelier-des-tamis")
COVERS = dict(zip(NEW, ("rect-chiffres-cover", "tam-bg")))
application = test_playbed.app.app
games = test_playbed.app.GAMES
db_connection = test_playbed.db_connection


class RectanglesTamisIntegration(unittest.TestCase):
    def test_public_catalogue_canonical_and_modes(self):
        client = application.test_client()
        total = 100 + len(APPROVED)
        self.assertGreaterEqual(total, 165)
        with application.test_request_context("/jeux"):
            self.assertEqual(len([s for s in games if s not in ARCHIVED_DRILLS]) + len(party_library()), total)
        with application.test_request_context("/jeux"):
            public = {**{s:m for s,m in games.items() if s not in ARCHIVED_DRILLS}, **party_library()}
            eligible = {s for s,m in public.items() if {"solo","local"}.intersection(m.get("modes",()))}
            self.assertEqual(len(eligible), total - 27)
            from party import GUEST_GAMES
            invitation = {'party-'+slug for slug in GUEST_GAMES}
            self.assertEqual(len(invitation), 26)
            self.assertFalse(eligible & invitation)
            self.assertEqual(set(public)-eligible-invitation, {'imposteur'})
            self.assertEqual(len(ARCHIVED_DRILLS), 6)
        cards = []
        for n in range(1, (total + PAGE_SIZE - 1) // PAGE_SIZE + 1):
            resp = client.get(f"/jeux?page={n}")
            self.assertEqual(resp.status_code, 200)
            cards.extend(re.findall(r'data-game-slug="([^"]+)"', resp.text))
        self.assertEqual(len(cards), total)
        self.assertEqual(len(set(cards)), total)
        self.assertTrue(set(NEW).issubset(cards))
        self.assertIn("solitaire", cards)
        self.assertEqual(games["rectangles-a-chiffres"]["name"], "Rectangles à chiffres")
        self.assertEqual(games["atelier-des-tamis"]["name"], "Atelier des tamis")
        # Studio is private; adding games must not recreate its public portal.
        for path in ("/studio", "/studio/createur", "/createur", "/studio?tab=catalogue"):
            response = client.get(path)
            self.assertEqual(response.status_code, 404)
            self.assertIn("no-store", response.headers["Cache-Control"])
            self.assertIn("noindex", response.headers["X-Robots-Tag"])
            self.assertNotIn("Location", response.headers)
            self.assertNotIn("/admin/studio", response.text)
        self.assertEqual(client.get("/admin/studio").status_code, 302)
        with client.session_transaction() as state:
            self.assertNotIn("guest_token", state)
            self.assertNotIn("handle", state)

        # A real, fictitious super-admin sees only the registered metadata.
        admin_name = "rectamstudio" + secrets.token_hex(4)
        password = "fictitious-rectam-studio-admin-password"
        with patch.dict("os.environ", PLAYBED_ADMIN_USERNAME=admin_name,
                        PLAYBED_ADMIN_PASSWORD_HASH=generate_password_hash(password),
                        PLAYBED_ADMIN_PASSWORD=""):
            admin = application.test_client()
            admin.environ_base["REMOTE_ADDR"] = "198.51.100.219"
            admin.get("/admin/login")
            with admin.session_transaction() as state:
                token = state["admin_login_token"]
            self.assertEqual(admin.post("/admin/login", data={
                "username": admin_name, "password": password, "login_token": token,
            }).status_code, 302)
            with admin.session_transaction() as state:
                sid, csrf = state.sid, state["admin_csrf"]
            studio = admin.get("/admin/studio")
            catalogue = admin.get("/admin/studio?tab=catalogue")
            for page in (studio, catalogue):
                self.assertEqual(page.status_code, 200)
                self.assertIn("no-store", page.headers["Cache-Control"])
                self.assertIn("noindex", page.headers["X-Robots-Tag"])
            for slug in NEW:
                self.assertIn(f'/jeux/{slug}', studio.text)
                self.assertIn(APPROVED[slug], studio.text)
                self.assertRegex(catalogue.text, rf'data-studio-catalogue="{slug}"[^>]+data-access="direct"')
            self.assertEqual(len(re.findall(r'data-studio-catalogue="([^"]+)"', catalogue.text)), total + len(ARCHIVED_DRILLS))
            with admin.session_transaction() as state:
                self.assertEqual((state.sid, state["admin_csrf"]), (sid, csrf))
        urls = [e.text for e in ET.fromstring(client.get("/sitemap.xml").data).findall(".//{*}loc")]
        self.assertEqual(len(urls), len(set(urls)))
        self.assertTrue(set("https://playbed.fr/jeux/" + slug for slug in NEW).issubset(urls))
        self.assertFalse(any("/arcade/originals/" in u or "/studio" in u or "/createur" in u or "/admin" in u for u in urls))
        for slug in NEW:
            with self.subTest(slug=slug):
                response = client.get("/jeux/" + slug)
                self.assertEqual(response.status_code, 200)
                self.assertIn(games[slug]["name"], response.text)
                self.assertIn(f'href="https://playbed.fr/jeux/{slug}"', response.text)
                self.assertIn(STUDIO_CREDIT, response.text)
                self.assertIn("Adaptation du jeu classique de partition rectangulaire" if slug == NEW[0] else "Des filtres croisés et deux commandes à remplir.", response.text)
                self.assertNotIn(APPROVED[slug], response.text)
                self.assertNotRegex(response.text, r'href=["\x27](?:https://playbed.fr)?/(?:studio(?:/|[?"\x27])|createur(?:/|[?"\x27])|admin(?:/|[?"\x27]))')
                cover = client.get("/jeux", query_string={"q":slug.replace("-", " ")})
                self.assertEqual(cover.status_code, 200)
                self.assertIn(f'data-game-slug="{slug}"', cover.text)
                self.assertIn(COVERS[slug], cover.text)
                self.assertIn(STUDIO_CREDIT, cover.text)
                self.assertEqual(games[slug]["modes"], ["solo"])
                self.assertFalse(games[slug]["score_enabled"])
                self.assertIn(slug, NON_SCORED_GAMES)
                base = f"/arcade/originals/{slug}/"
                # Asset GETs alone must not create guest proofs or disclose the
                # reviewed package to a client that never entered a game.
                for name in ("game.js", "rules.js", "style.css"):
                    r = client.get(base + name)
                    self.assertEqual(r.status_code, 302)
                    self.assertTrue(r.location.startswith("/compte"))
                with client.session_transaction() as state:
                    self.assertNotIn("guest_token", state)
                    self.assertNotIn("handle", state)
                guest = application.test_client()
                guest.environ_base["REMOTE_ADDR"] = "198.51.100." + str(249+NEW.index(slug))
                with guest:
                    page = enter_chosen_guest(self, guest, base, "rectamguestqa")
                    self.assertEqual(page.status_code, 200)
                    self.assertIn(games[slug]["name"], page.text)
                    self.assertEqual(page.text.count(STUDIO_CREDIT), 1)
                    self.assertEqual(page.text.count('data-launch-mode="entry"'), 1)
                    self.assertIn("js/game-launch.js", page.text)
                    self.assertIn("no-store", page.headers["Cache-Control"])
                    self.assertIn("nonce-", page.headers["Content-Security-Policy"])
                    from guest_identity import current_guest
                    proof = current_guest()
                    self.assertIsNotNone(proof)
                    self.assertEqual(proof["pseudo"], "rectamguestqa")
                    self.assertNotIn(proof["id"], page.text)
                with guest.session_transaction() as state:
                    self.assertIn("guest_token", state)
                    self.assertNotIn("handle", state)
                    raw = state["guest_token"]
                self.assertNotIn(raw, page.text)
                for name in ("game.js", "rules.js", "style.css"):
                    r = guest.get(base + name)
                    self.assertEqual(r.status_code, 200)
                    self.assertEqual(sha256(r.data).hexdigest(), MANIFESTS[slug]["files"][name])
                for name in ("manifest.json", "index.html", "unknown.js"):
                    self.assertEqual(guest.get(base + name).status_code, 404)
                denied = guest.get("/defi/creer/" + slug)
                self.assertEqual(denied.status_code, 302)
                self.assertTrue(denied.location.startswith("/compte"))
                with db_connection() as conn:
                    self.assertEqual(conn.execute("SELECT COUNT(*) AS n FROM guest_scores WHERE guest_id=?", (proof["id"],)).fetchone()["n"], 0)

    def test_real_authenticated_entrypoints_and_pinned_assets(self):
        client = application.test_client()
        client.environ_base["REMOTE_ADDR"] = "198.51.100.157"
        self.assertEqual(client.get("/compte").status_code, 200)
        with client.session_transaction() as state:
            token = state["social_token"]
        auth = client.post("/compte/acces", data={
            "handle": "rectamqa", "password": "test-only-rectam-strong-password",
            "mode": "register", "token": token,
        })
        self.assertEqual(auth.status_code, 200)
        for slug in NEW:
            with self.subTest(slug=slug):
                base = "/arcade/originals/" + slug + "/"
                response = client.get("/start/" + slug, follow_redirects=True)
                self.assertEqual(response.status_code, 200)
                self.assertEqual(urlsplit(response.request.path).path, base)
                self.assertIn(games[slug]["name"], response.text)
                self.assertEqual(response.text.count(STUDIO_CREDIT), 1)
                self.assertEqual(response.text.count('data-launch-mode="entry"'), 1)
                self.assertIn("js/game-launch.js", response.text)
                self.assertIn("game-motion.js", response.text)
                self.assertIn(f'data-recent-game="{slug}"', response.text)
                self.assertIn("recent-games.js", response.text)
                self.assertIn("no-store", response.headers["Cache-Control"])
                self.assertIn("nonce-", response.headers["Content-Security-Policy"])
                for name in ("game.js", "rules.js", "style.css"):
                    r = client.get(base + name)
                    self.assertEqual(r.status_code, 200)
                    self.assertEqual(sha256(r.data).hexdigest(), MANIFESTS[slug]["files"][name])
                for name in ("manifest.json", "index.html", "unknown.js"):
                    self.assertEqual(client.get(base + name).status_code, 404)
                self.assertEqual(client.get("/defi/creer/" + slug).status_code, 404)
        with db_connection() as conn:
            self.assertEqual(conn.execute(
                "SELECT COUNT(*) AS n FROM scores WHERE game IN (?,?)", NEW,
            ).fetchone()["n"], 0)
            self.assertEqual(conn.execute(
                "SELECT COUNT(*) AS n FROM scores WHERE pseudo IN (?,?)",
                ("@rectamqa", "rectamqa"),
            ).fetchone()["n"], 0)

"""Release integration for pinned Originals, guest and account access."""
from hashlib import sha256
import re
import unittest
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET

import test_playbed
from guest_discovery_fixture import enter_chosen_guest
from catalog_routes import PAGE_SIZE, ARCHIVED_DRILLS, party_library
from growth import NON_SCORED_GAMES
from studio.originals import APPROVED, MANIFESTS

NEW = ("imprimerie-des-mots", "ricochets-du-quai")
application = test_playbed.app.app
games = test_playbed.app.GAMES
db_connection = test_playbed.db_connection


class ImprimerieRicochetsIntegration(unittest.TestCase):
    def test_public_catalogue_canonical_and_modes(self):
        client = application.test_client()
        total = 100 + len(APPROVED)
        self.assertGreaterEqual(total, 150)
        with application.test_request_context("/jeux"):
            self.assertEqual(len([s for s in games if s not in ARCHIVED_DRILLS]) + len(party_library()), total)
        with application.test_request_context("/jeux"):
            public = {**{s:m for s,m in games.items() if s not in ARCHIVED_DRILLS}, **party_library()}
            eligible = {s for s,m in public.items() if {"solo","local"}.intersection(m.get("modes",()))}
            self.assertEqual(len(eligible), total - 27)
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
        urls = [e.text for e in ET.fromstring(client.get("/sitemap.xml").data).findall(".//{*}loc")]
        self.assertEqual(len(urls), len(set(urls)))
        self.assertTrue(set("https://playbed.fr/jeux/" + slug for slug in NEW).issubset(urls))
        self.assertFalse(any("/arcade/originals/" in u for u in urls))
        for slug in NEW:
            with self.subTest(slug=slug):
                response = client.get("/jeux/" + slug)
                self.assertEqual(response.status_code, 200)
                self.assertIn(games[slug]["name"], response.text)
                self.assertIn(f'href="https://playbed.fr/jeux/{slug}"', response.text)
                cover = client.get("/jeux", query_string={"q":slug.replace("-", " ")})
                self.assertEqual(cover.status_code, 200)
                self.assertIn(f'data-game-slug="{slug}"', cover.text)
                self.assertIn("impr-background" if slug==NEW[0] else "rq-bg", cover.text)
                self.assertEqual(games[slug]["modes"], ["solo"] if slug == NEW[0] else ["solo", "local", "groupe"])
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
                guest.environ_base["REMOTE_ADDR"] = "198.51.100.231"
                with guest:
                    page = enter_chosen_guest(self, guest, base, "origguestqa")
                    self.assertEqual(page.status_code, 200)
                    self.assertIn(games[slug]["name"], page.text)
                    self.assertIn("no-store", page.headers["Cache-Control"])
                    self.assertIn("nonce-", page.headers["Content-Security-Policy"])
                    from guest_identity import current_guest
                    proof = current_guest()
                    self.assertIsNotNone(proof)
                    self.assertEqual(proof["pseudo"], "origguestqa")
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
        client.environ_base["REMOTE_ADDR"] = "198.51.100.152"
        self.assertEqual(client.get("/compte").status_code, 200)
        with client.session_transaction() as state:
            token = state["social_token"]
        auth = client.post("/compte/acces", data={
            "handle": "impricoqa", "password": "test-only-imprico-strong-password",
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
                ("@impricoqa", "impricoqa"),
            ).fetchone()["n"], 0)

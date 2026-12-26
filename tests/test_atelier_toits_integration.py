"""Release integration for two reviewed, account-gated Originals and recent markers."""
from hashlib import sha256
import re
import unittest
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET

import test_playbed
from catalog_routes import PAGE_SIZE, ARCHIVED_DRILLS, party_library
from growth import NON_SCORED_GAMES
from studio.originals import APPROVED, MANIFESTS

NEW = ("atelier-des-plis", "toits-du-soleil")
application = test_playbed.app.app
games = test_playbed.app.GAMES
db_connection = test_playbed.db_connection


class AtelierToitsIntegration(unittest.TestCase):
    def test_public_catalogue_canonical_and_modes(self):
        client = application.test_client()
        total = 100 + len(APPROVED)
        self.assertGreaterEqual(total, 144)
        with application.test_request_context("/jeux"):
            self.assertEqual(len([s for s in games if s not in ARCHIVED_DRILLS]) + len(party_library()), total)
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
                self.assertEqual(games[slug]["modes"], ["solo", "local", "groupe"] if slug == "toits-du-soleil" else ["solo"])
                self.assertFalse(games[slug]["score_enabled"])
                self.assertIn(slug, NON_SCORED_GAMES)
                for tail in ("", "game.js", "rules.js", "style.css"):
                    r = client.get(f"/arcade/originals/{slug}/" + tail)
                    self.assertEqual(r.status_code, 302)
                    self.assertTrue(r.location.startswith("/compte"))

    def test_real_authenticated_entrypoints_and_pinned_assets(self):
        client = application.test_client()
        client.environ_base["REMOTE_ADDR"] = "198.51.100.149"
        self.assertEqual(client.get("/compte").status_code, 200)
        with client.session_transaction() as state:
            token = state["social_token"]
        auth = client.post("/compte/acces", data={
            "handle": "plistoitsrouteqa", "password": "test-only-ateliertoits-strong-password",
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
                ("@plistoitsrouteqa", "plistoitsrouteqa"),
            ).fetchone()["n"], 0)

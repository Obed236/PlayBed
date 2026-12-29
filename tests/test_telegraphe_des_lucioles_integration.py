"""Actual public registry, guest launch and sealed asset checks for Télégraphe."""
from hashlib import sha256
from pathlib import Path
import re
import unittest
from xml.etree import ElementTree as ET

import test_playbed
from catalog_routes import PAGE_SIZE
from guest_discovery_fixture import enter_chosen_guest
from growth import NON_SCORED_GAMES
from studio.originals import APPROVED, MANIFESTS

APP = test_playbed.app.app
GAMES = test_playbed.app.GAMES
SLUG = "telegraphe-des-lucioles"
BASE = f"/arcade/originals/{SLUG}/"
ROOT = Path(__file__).resolve().parents[1]


class TelegrapheIntegration(unittest.TestCase):
    def test_exact_public_catalogue(self):
        client = APP.test_client()
        self.assertEqual(len(APPROVED), 100)
        total = 100 + len(APPROVED)
        self.assertEqual(total, 200)
        self.assertEqual(sha256((ROOT/"studio/games"/SLUG/"manifest.json").read_bytes()).hexdigest(), APPROVED[SLUG])
        cards = []
        for page in range(1, (total + PAGE_SIZE - 1) // PAGE_SIZE + 1):
            response = client.get("/jeux", query_string={"page":page})
            self.assertEqual(response.status_code, 200)
            cards.extend(re.findall(r'data-game-slug="([^"]+)"', response.text))
        self.assertEqual(len(cards), total)
        self.assertEqual(len(set(cards)), total)
        self.assertEqual(cards.count(SLUG), 1)
        sitemap = [e.text for e in ET.fromstring(client.get("/sitemap.xml").data).findall(".//{*}loc")]
        self.assertEqual(len(sitemap), total + 1)
        self.assertEqual(sitemap.count("https://playbed.fr/jeux/"+SLUG), 1)
        detail = client.get("/jeux/"+SLUG)
        self.assertEqual(detail.status_code, 200)
        self.assertIn("Télégraphe des lucioles", detail.text)
        self.assertIn("telegraphe-des-lucioles-cover", client.get("/jeux",query_string={"q":"Télégraphe des lucioles","mode":"solo"}).text)
        self.assertEqual(set(GAMES[SLUG]["modes"]), {"solo"})
        self.assertFalse(GAMES[SLUG]["score_enabled"])
        self.assertIn(SLUG, NON_SCORED_GAMES)

    def test_guest_launch_and_pinned_assets(self):
        client = APP.test_client()
        client.environ_base["REMOTE_ADDR"] = "198.51.100.250"
        for name in ("game.js", "rules.js", "style.css"):
            self.assertEqual(client.get(BASE+name).status_code, 302)
        page = enter_chosen_guest(self, client, BASE, "telegraphepublicqa")
        self.assertEqual(page.status_code, 200)
        self.assertIn("Télégraphe des lucioles", page.text)
        self.assertIn("js/studio-theme.js", page.text)
        self.assertEqual(page.text.count('aria-label="Navigation PlayBed"'), 1)
        self.assertIn("no-store", page.headers["Cache-Control"])
        self.assertIn("nonce-", page.headers["Content-Security-Policy"])
        for name in ("game.js", "rules.js", "style.css"):
            asset = client.get(BASE+name)
            self.assertEqual(asset.status_code, 200)
            self.assertEqual(sha256(asset.data).hexdigest(), MANIFESTS[SLUG]["files"][name])
        for name in ("index.html", "manifest.json", "unknown.js"):
            self.assertEqual(client.get(BASE+name).status_code, 404)

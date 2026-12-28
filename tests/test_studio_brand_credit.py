"""Public attribution is limited to the approved first-party implementation."""
import re
import unittest

import test_playbed
from studio.originals import APPROVED, STUDIO_CREDIT, STUDIO_AUTHORS
from catalog_routes import PAGE_SIZE, party_library, ARCHIVED_DRILLS


class StudioBrandCreditTests(unittest.TestCase):
    def test_exact_first_party_labels(self):
        self.assertEqual(STUDIO_AUTHORS, {"PlayBed Originals", "PlayBed Studio"})
        for author in ("", "playbed studio", "PlayBed Studio ", "Auteur indépendant", "PlayBed Studio tiers"):
            self.assertNotIn(author, STUDIO_AUTHORS)

    def test_exact_credit_scope_in_public_catalogue(self):
        app = test_playbed.app.app
        client = app.test_client()
        with app.test_request_context():
            catalog = {**test_playbed.app.GAMES, **party_library()}
        public = set(catalog) - set(ARCHIVED_DRILLS)
        self.assertEqual({slug for slug in public if catalog[slug].get("studio_credit") == STUDIO_CREDIT},
                         set(APPROVED))
        seen = set()
        credited = set()
        for page in range(1, (len(public) + PAGE_SIZE - 1) // PAGE_SIZE + 1):
            response = client.get("/jeux", query_string={"page": page})
            self.assertEqual(response.status_code, 200)
            for slug, tile in re.findall(r'data-game-slug="([^"]+)"[^>]*>(.*?)</article>', response.text, re.S):
                seen.add(slug)
                self.assertEqual(tile.count(STUDIO_CREDIT), int(slug in APPROVED), slug)
                if STUDIO_CREDIT in tile:
                    credited.add(slug)
            self.assertNotIn('href="/studio', response.text)
        self.assertEqual(seen, public)
        self.assertEqual(credited, set(APPROVED))
        for slug in set(test_playbed.app.GAMES) - set(APPROVED):
            with self.subTest(slug=slug):
                response = client.get("/jeux/" + slug)
                self.assertNotIn(STUDIO_CREDIT, response.text)
        for path in ("/studio", "/studio/createur", "/createur"):
            self.assertEqual(client.get(path).status_code, 404)
        self.assertNotIn(STUDIO_CREDIT, client.get("/ludo").text)

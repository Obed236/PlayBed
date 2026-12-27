"""Public canonical discovery follows real page registrations, not candidates."""
import re
import unittest
from unittest.mock import patch
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET

import test_playbed
from guest_discovery_fixture import enter_chosen_guest
from catalog_routes import ARCHIVED_DRILLS, party_library
from platform_routes import GAME_CONTENT, GUIDES
from sitemap_routes import ORIGIN, NAMESPACE, PUBLIC_PAGES
from identity_policy import PUBLIC_ENDPOINTS

project = test_playbed.app
app = project.app


class PublicSitemapTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def urls(self, **kwargs):
        response = self.client.get("/sitemap.xml", **kwargs)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.mimetype, "application/xml")
        tree = ET.fromstring(response.data)
        self.assertEqual(tree.tag, f"{{{NAMESPACE}}}urlset")
        urls = [e.text for e in tree.findall(f"{{{NAMESPACE}}}url/{{{NAMESPACE}}}loc")]
        self.assertEqual(len(urls), len(set(urls)))
        self.assertTrue(all(u.startswith(ORIGIN + "/") for u in urls))
        self.assertEqual(tree.findall(f".//{{{NAMESPACE}}}lastmod"), [])
        return urls

    def test_complete_real_catalog_with_legacy_and_noindex_policy(self):
        urls = self.urls()
        # The 26 Party activities live in an authenticated shared salon, not
        # individual public detail routes. The six old drills remain public.
        # This invariant works as approved games are introduced in Studio.
        with app.test_request_context():
            self.assertGreaterEqual(sum(m.get("curated", False) for m in project.GAMES.values())
                                    + len(party_library()), 100)
            public_games = {slug for slug in project.GAMES if slug in GAME_CONTENT
                            and not slug.startswith("action-verite")}
            self.assertTrue(ARCHIVED_DRILLS <= public_games)
            expected = {ORIGIN + "/jeux/" + slug for slug in public_games}
        self.assertEqual({url for url in urls if url.startswith(ORIGIN + "/jeux/")}, expected)
        for excluded in ("/jeux/action-verite", "/compte", "/profil", "/salles",
                         "/defi-du-jour", "/arcade/originals/courrier-des-iles/", "/start/ludo"):
            self.assertNotIn(ORIGIN+excluded, urls)
        self.assertEqual(self.client.get("/jeux/action-verite").headers["X-Robots-Tag"],
                         "noindex, nofollow, noarchive")
        self.assertTrue(all("/jeux/party-" not in url for url in urls))

    def test_every_indexed_page_is_public_canonical_and_indexable(self):
        # Follow the same public routes available to an unauthenticated crawler.
        for url in self.urls():
            path = urlsplit(url).path
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 200)
                self.assertNotIn("noindex", response.headers.get("X-Robots-Tag", "").lower())
                self.assertIn(f'<link rel="canonical" href="{url}">', response.text)
                self.assertIsNone(re.search(r'<meta name="robots" content="[^"]*noindex', response.text, re.I))
        self.assertTrue(set(PUBLIC_PAGES) <= PUBLIC_ENDPOINTS)
        self.assertTrue(all(ORIGIN + "/guides/" + slug in self.urls() for slug in GUIDES))

    def test_canonical_is_not_request_host_or_query_and_copy_is_true(self):
        with patch.dict(app.config, TRUSTED_HOSTS=["localhost", "attacker.example", "other.example"]):
            result = self.urls(base_url="https://attacker.example", headers={"X-Forwarded-Host":"other.example"})
        self.assertEqual(result, self.urls())
        detail = self.client.get("/jeux/ludo?ref=test")
        self.assertIn('href="https://playbed.fr/jeux/ludo"', detail.text)
        self.assertIn("Tu peux jouer en invité dans les modes solo et même écran proposés", detail.text)
        self.assertIn("Le mode en ligne nécessite un compte gratuit", detail.text)
        self.assertNotIn("un compte PlayBed est nécessaire pour jouer", detail.text)
        online_detail = self.client.get("/jeux/imposteur")
        self.assertEqual(online_detail.status_code,200)
        self.assertIn("Ce jeu en ligne nécessite un compte PlayBed gratuit", online_detail.text)
        self.assertNotIn("Tu peux jouer en invité", online_detail.text)
        with app.test_request_context("/"):
            entries={**{s:m for s,m in project.GAMES.items() if s not in ARCHIVED_DRILLS},**party_library()}
            playable={s for s,m in entries.items() if {"solo","local"}.intersection(m.get("modes",()))}
            self.assertEqual(len(playable),len(entries)-27)
            self.assertEqual(set(entries)-playable,{"imposteur"}|set(party_library()))
        blocked=self.client.get("/start/imposteur")
        self.assertEqual(blocked.status_code,302)
        self.assertTrue(blocked.location.startswith("/compte"))
        with self.client.session_transaction() as state:self.assertNotIn("guest_token",state)
        game=enter_chosen_guest(self,self.client,"/start/ludo","sitemapguestqa")
        self.assertEqual(game.status_code,200)
        self.assertEqual(game.request.path,"/ludo")
        self.assertIn('no-store',game.headers['Cache-Control'])
        self.assertIn('name="mode" value="solo"',game.text)
        self.assertIn('name="mode" value="local"',game.text)
        self.assertNotIn('name="mode" value="online"',game.text)
        with self.client.session_transaction() as state:
            self.assertIn("guest_token",state);self.assertNotIn("handle",state)

    def test_only_complete_approved_registration_is_automatically_discoverable(self):
        # Test fixture only. This does not register a playable game, write a
        # candidate file, change production, or add artificial catalogue count.
        slug = "test-registre-seo-provisoire"
        meta = {**project.platform_games["ludo"], "name":"Titre de test SEO"}
        content = {**GAME_CONTENT["ludo"]}
        with patch.dict(project.platform_games, {slug: meta}):
            self.assertNotIn(ORIGIN + "/jeux/" + slug, self.urls())
            self.assertEqual(self.client.get("/jeux/"+slug).status_code, 404)
            with patch.dict(GAME_CONTENT, {slug: content}):
                self.assertIn(ORIGIN + "/jeux/" + slug, self.urls())
                detail = self.client.get("/jeux/" + slug)
                self.assertEqual(detail.status_code, 200)
                self.assertIn(f'<link rel="canonical" href="{ORIGIN}/jeux/{slug}">', detail.text)
                self.assertIn(f'href="/jeux/{slug}"', self.client.get("/plan-du-site").text)
        self.assertNotIn(ORIGIN + "/jeux/" + slug, self.urls())
        self.assertEqual(self.client.get("/jeux/" + slug).status_code, 404)


if __name__ == "__main__":
    unittest.main()

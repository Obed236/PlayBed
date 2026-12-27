"""Navigation presentation for every released Studio game, without package edits."""
from hashlib import sha256
import re
import unittest

import test_playbed
from guest_discovery_fixture import enter_chosen_guest
from studio.originals import APPROVED, MANIFESTS, ROOT


class StudioGameNavigationTests(unittest.TestCase):
    def test_all_released_games_have_one_navigation_outside_the_main(self):
        app = test_playbed.app.app
        client = app.test_client()
        client.environ_base["REMOTE_ADDR"] = "198.51.100.191"
        slugs = tuple(APPROVED)
        self.assertGreaterEqual(len(slugs), 67)
        enter_chosen_guest(self, client, f"/arcade/originals/{slugs[0]}/", "studionavqa")
        for slug in slugs:
            with self.subTest(slug=slug):
                response = client.get(f"/arcade/originals/{slug}/")
                self.assertEqual(response.status_code, 200)
                source = response.text
                navs = re.findall(r'<nav class="pb-studio-game-nav"[^>]*>.*?</nav>', source, re.S)
                self.assertEqual(len(navs), 1)
                nav = navs[0]
                self.assertIn('aria-label="Navigation PlayBed"', nav)
                self.assertIn('<span>PlayBed</span>', nav)
                self.assertIn('aria-hidden="true" focusable="false"', nav)
                self.assertIn('href="/jeux">Retour aux jeux</a>', nav)
                self.assertEqual(source.count('Retour aux jeux'), 1)
                self.assertLess(source.index(nav), source.index("<main>"))
                self.assertGreater(source.index(nav), source.index("<body"))
                self.assertIn("game-launch.css", source)
                raw = (ROOT / slug / "manifest.json").read_bytes()
                self.assertEqual(sha256(raw).hexdigest(), APPROVED[slug])
                for name, pin in MANIFESTS[slug]["files"].items():
                    self.assertEqual(sha256((ROOT / slug / name).read_bytes()).hexdigest(), pin)

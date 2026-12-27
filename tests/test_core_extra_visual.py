"""Presentation of the ten historical game entries via the real local UI."""
import re
import unittest

import test_playbed
from guest_discovery_fixture import enter_chosen_guest

GAMES = ("pom", "pendu", "vof", "quiz", "memory", "calcul", "melange", "suite", "pair", "chrono")


class CoreExtraVisualTests(unittest.TestCase):
    def test_compact_game_entries_and_secondary_options(self):
        app = test_playbed.app.app
        client = app.test_client()
        client.environ_base["REMOTE_ADDR"] = "198.51.100.194"
        enter_chosen_guest(self, client, "/start/pom", "compactcoreqa")
        for game in GAMES:
            with self.subTest(game=game):
                page = client.get("/start/" + game, follow_redirects=True)
                self.assertEqual(page.status_code, 200)
                source = page.text
                self.assertIn("core-games-compact.css", source)
                self.assertIn(f'data-current-game="{game}"', source)
                self.assertIn('<a class="back-link" href="/jeux">', source)
                title = re.search(r'<div class="play-title">(.*?)</div>', source, re.S).group(1)
                self.assertEqual(title.count("<h1>"), 1)
                self.assertIn("<strong>compactcoreqa (invité)</strong>", title)
                self.assertNotIn("game-icon", title)
                self.assertIn('<details class="play-secondary-actions">', source)
                self.assertIn('data-source="restart"', source)
                self.assertIn('Créer un défi (compte requis)', source)
                self.assertIn('href="/classement">Classement</a>', source)
                if game == "memory":
                    self.assertIn('id="memoryGame"', source)
                    self.assertIn('data-flip-url="/api/memory-flip"', source)
                    self.assertIn('id="memoryResult"', source)
        # One real finished game has its result and postgame options intact.
        client.get("/start/pom", follow_redirects=True)
        with client.session_transaction() as state:
            answer = state["current_game"]["secret"]
        page = client.post("/play/pom", data={"guess": answer})
        self.assertEqual(page.status_code, 200)
        self.assertIn('data-outcome="win"', page.text)
        self.assertIn('class="points-earned"', page.text)
        self.assertIn('Rattacher mes scores', page.text)
        self.assertIn('<details class="play-secondary-actions" open>', page.text)
        self.assertIn('data-source="restart"', page.text)

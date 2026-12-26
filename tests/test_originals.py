"""Originals integration, including identity and release boundaries."""
import unittest
from unittest.mock import patch

import test_playbed
from legacy_identity_fixture import legacy_game_scenarios
from studio.originals import SLUG, reviewed_files


class OriginalTests(unittest.TestCase):
    def test_pinned_release(self):
        with patch("studio.originals.MANIFEST_HASH", "0" * 64):
            with self.assertRaises(ValueError):
                reviewed_files()

    def test_public_details_and_protected_game(self):
        app = test_playbed.app.app
        client = app.test_client()
        self.assertIn("Courrier des îles", client.get("/jeux/" + SLUG).text)
        base = "/arcade/originals/" + SLUG + "/"
        for path in (base, base + "game.js"):
            self.assertTrue(client.get(path).location.startswith("/compte"))
        with legacy_game_scenarios(app):
            response = client.get("/start/" + SLUG, follow_redirects=True)
            self.assertEqual(response.request.path, base)
            self.assertEqual(response.status_code, 200)
            self.assertIn('nonce="', response.text)
            self.assertIn('id="moves"', response.text)
            for name in ("game.js", "rules.js", "style.css"):
                self.assertEqual(client.get(base + name).status_code, 200)
            for path in (base + "manifest.json", "/arcade/originals/inconnu/"):
                self.assertEqual(client.get(path).status_code, 404)
        self.assertFalse(test_playbed.app.GAMES[SLUG]["score_enabled"])

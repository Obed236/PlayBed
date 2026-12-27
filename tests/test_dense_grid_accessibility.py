"""Guest and authenticated entry-point contracts for dense-grid accessibility controls."""
import unittest

import test_playbed
from guest_discovery_fixture import enter_chosen_guest

application = test_playbed.app.app


class DenseGridAccessibilityTests(unittest.TestCase):
    def test_authenticated_templates_and_assets(self):
        client = application.test_client()
        client.environ_base["REMOTE_ADDR"] = "192.0.2.231"
        paths = {
            "/arcade/classic-puzzle/sudoku": (
                ('id="classic-cell-coordinate"', 'id="classic-cell-notes"', 'id="classic-keypad"', 'aria-describedby="classic-sudoku-help"', 'id="classic-block-toggle"', 'id="classic-block-grid"', 'id="classic-block-panel"'),
                "/static/js/classic-puzzles.js", "classic-cell-notes",
            ),
            "/arcade/brain/nonogramme": (
                ('id="brain-board"', 'id="brain-mark"', 'aria-describedby="brain-nonogram-help"', "touche X", 'id="brain-sector-toggle"', 'id="brain-sector-board"', 'id="brain-sector-panel"'),
                "/static/js/brain-games.js", "aria-describedby",
            ),
            "/arcade/puzzle-plus/tuyaux": (
                ('id="plus-board"', 'aria-describedby="plus-pipes-help"', "flèches du clavier"),
                "/static/js/puzzle-plus.js", "moveFocus",
            ),
        }
        for index, (path, (markers, asset, script_marker)) in enumerate(paths.items()):
            response = enter_chosen_guest(self, client, path, "denseguestqa") if index == 0 else client.get(path)
            self.assertEqual(response.status_code, 200)
            self.assertIn("no-store", response.headers["Cache-Control"])
            self.assertIn("strict-dynamic", response.headers["Content-Security-Policy"])
            for marker in markers:
                self.assertIn(marker,response.text)
            with client.get(asset) as static:
                self.assertEqual(static.status_code,200)
                self.assertIn(script_marker,static.text)
            with client.session_transaction() as state:
                self.assertIn("guest_token",state);self.assertNotIn("handle",state)
        self.assertEqual(client.get("/compte").status_code, 200)
        with client.session_transaction() as state:
            token = state["social_token"]
        self.assertEqual(client.post("/compte/acces", data={
            "handle": "densegridtest",
            "password": "dense-grid-local-only",
            "mode": "register",
            "token": token,
        }).status_code, 200)
        for path, (markers, asset, script_marker) in paths.items():
            with self.subTest(path=path):
                response = client.get(path)
                self.assertEqual(response.status_code, 200)
                self.assertIn("strict-dynamic", response.headers["Content-Security-Policy"])
                self.assertIn("object-src 'none'", response.headers["Content-Security-Policy"])
                for marker in markers:
                    self.assertIn(marker, response.text)
                with client.get(asset) as static:
                    self.assertEqual(static.status_code, 200)
                    self.assertIn(script_marker, static.text)
        solitaire = client.get("/arcade/classic-puzzle/solitaire").text
        self.assertNotIn('id="classic-cell-notes"', solitaire)
        self.assertNotIn('id="classic-block-panel"', solitaire)

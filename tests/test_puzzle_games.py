"""Regression coverage for puzzle registration and metadata."""
import unittest
import shutil
import subprocess
from pathlib import Path
from flask import Flask, url_for
from puzzle_games import PUZZLE_GAMES, PUZZLE_CONTENT, register_puzzle_games


class PuzzleRegistrationTests(unittest.TestCase):
    def test_metadata(self):
        self.assertEqual(set(PUZZLE_GAMES), {"2048", "demineur"})
        self.assertEqual(set(PUZZLE_CONTENT), set(PUZZLE_GAMES))
        for game in PUZZLE_GAMES:
            self.assertTrue(PUZZLE_CONTENT[game]["rules"])

    def test_routes(self):
        app = Flask(__name__)
        register_puzzle_games(app)
        with app.test_request_context():
            self.assertEqual(url_for("puzzle_play", game="2048"), "/arcade/2048")
            self.assertEqual(url_for("puzzle_play", game="demineur"), "/arcade/demineur")
            self.assertEqual(app.url_map.bind("localhost").match("/arcade/2048")[1], {"game": "2048"})

    @unittest.skipUnless(shutil.which("node"), "Node.js is required for JavaScript rules tests")
    def test_puzzle_logic(self):
        subprocess.run(["node", str(Path(__file__).with_name("puzzle_logic.cjs"))], check=True)

"""Regression coverage for puzzle-plus routes and metadata."""
import unittest
from flask import Flask, url_for
from puzzle_plus import PUZZLE_PLUS_GAMES, PUZZLE_PLUS_CONTENT, register_puzzle_plus

class PuzzlePlusTests(unittest.TestCase):
    def test_metadata(self):
        self.assertEqual(set(PUZZLE_PLUS_GAMES), {"tangram", "tuyaux", "puzzle", "futoshiki", "kakuro", "ponts"})
        self.assertEqual(set(PUZZLE_PLUS_CONTENT), set(PUZZLE_PLUS_GAMES))
    def test_routes(self):
        app = Flask(__name__)
        register_puzzle_plus(app)
        with app.test_request_context():
            for game in PUZZLE_PLUS_GAMES:
                self.assertEqual(url_for("puzzle_plus_game", game=game), f"/arcade/puzzle-plus/{game}")

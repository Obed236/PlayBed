"""Regression coverage for classic game metadata and routes."""
import unittest
from flask import Flask, url_for
from classic_puzzles import CLASSIC_PUZZLES, CLASSIC_PUZZLE_CONTENT, register_classic_puzzles


class ClassicPuzzleTests(unittest.TestCase):
    def test_metadata(self):
        self.assertEqual(set(CLASSIC_PUZZLES), {"sudoku", "solitaire"})
        self.assertEqual(set(CLASSIC_PUZZLE_CONTENT), set(CLASSIC_PUZZLES))
        self.assertTrue(all(v["rules"] for v in CLASSIC_PUZZLE_CONTENT.values()))

    def test_mount(self):
        app = Flask(__name__)
        register_classic_puzzles(app)
        with app.test_request_context():
            self.assertEqual(url_for("classic_puzzle_game", game="sudoku"), "/arcade/classic-puzzle/sudoku")
            self.assertEqual(url_for("classic_puzzle_game", game="solitaire"), "/arcade/classic-puzzle/solitaire")

    def test_sudoku_help_mentions_hint_excludes_record(self):
        self.assertIn("Un indice exclut la partie du record", CLASSIC_PUZZLE_CONTENT["sudoku"]["scoring"])

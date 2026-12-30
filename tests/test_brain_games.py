"""Regression coverage for new logic game registration."""
import unittest
from flask import Flask, url_for
from brain_games import BRAIN_GAMES, BRAIN_GAME_CONTENT, register_brain_games


class BrainGamesTests(unittest.TestCase):
    def test_metadata(self):
        self.assertEqual(set(BRAIN_GAMES), {"sokoban", "nonogramme", "mahjong"})
        self.assertEqual(set(BRAIN_GAME_CONTENT), set(BRAIN_GAMES))

    def test_routes(self):
        app = Flask(__name__)
        register_brain_games(app)
        with app.test_request_context():
            for game in BRAIN_GAMES:
                self.assertEqual(url_for("brain_game", game=game), f"/arcade/brain/{game}")

    def test_help_texts_match_record_behaviour(self):
        self.assertIn("sans reprise de la progression", BRAIN_GAME_CONTENT["nonogramme"]["scoring"])
        self.assertIn("sans indice ni mélange", BRAIN_GAME_CONTENT["mahjong"]["scoring"])
        self.assertIn("ne modifie pas le record", BRAIN_GAME_CONTENT["mahjong"]["scoring"])

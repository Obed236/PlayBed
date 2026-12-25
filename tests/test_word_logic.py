import shutil, subprocess, unittest
from pathlib import Path
from flask import Flask, url_for
from word_logic_games import WORD_LOGIC_GAMES, WORD_LOGIC_CONTENT, register_word_logic_games

class WordLogicRules(unittest.TestCase):
    def test_metadata_routes(self):
        app=Flask(__name__);register_word_logic_games(app)
        self.assertEqual(set(WORD_LOGIC_GAMES),set(WORD_LOGIC_CONTENT))
        with app.test_request_context():
            for slug in WORD_LOGIC_GAMES:
                self.assertEqual(url_for('word_logic_game',game=slug),'/arcade/word-logic/'+slug)
    @unittest.skipUnless(shutil.which('node'),'Node needed for rules tests')
    def test_rules(self):
        subprocess.run(['node',str(Path(__file__).with_name('word_logic.cjs'))],check=True)

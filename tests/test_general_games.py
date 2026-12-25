import shutil, subprocess, unittest
from pathlib import Path
from flask import Flask, url_for
from general_games import GENERAL_GAMES, GENERAL_CONTENT, register_general_games
class GeneralGameRules(unittest.TestCase):
    def test_metadata_routes(self):
        app=Flask(__name__);register_general_games(app)
        self.assertEqual(len(GENERAL_GAMES),6);self.assertEqual(set(GENERAL_GAMES),set(GENERAL_CONTENT))
        with app.test_request_context():
            for slug in GENERAL_GAMES:self.assertEqual(url_for('general_game',game=slug),'/arcade/general/'+slug)
    @unittest.skipUnless(shutil.which('node'),'Node needed for rules tests')
    def test_rules(self):subprocess.run(['node',str(Path(__file__).with_name('general_games.cjs'))],check=True)

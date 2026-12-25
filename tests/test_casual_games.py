import shutil
import subprocess
import unittest
from pathlib import Path
from flask import Flask, url_for
from casual_games import CASUAL_GAMES, CASUAL_CONTENT, register_casual_games

class CasualTests(unittest.TestCase):
    def test_metadata_and_routes(self):
        app=Flask(__name__)
        register_casual_games(app)
        self.assertEqual(set(CASUAL_GAMES),set(CASUAL_CONTENT))
        with app.test_request_context():
            for slug in CASUAL_GAMES:
                self.assertEqual(url_for('casual_game',game=slug),'/arcade/casual/'+slug)
    @unittest.skipUnless(shutil.which('node'),'Node needed')
    def test_rules(self):
        subprocess.run(['node',str(Path(__file__).with_name('casual_logic.cjs'))],check=True)

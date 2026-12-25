import unittest, shutil, subprocess
from pathlib import Path
from flask import Flask,url_for
from tabletop_games import TABLETOP_GAMES, TABLETOP_CONTENT, register_tabletop_games

class TabletopTests(unittest.TestCase):
    def test_routes(self):
        app=Flask(__name__);register_tabletop_games(app)
        self.assertEqual(set(TABLETOP_GAMES),set(TABLETOP_CONTENT))
        with app.test_request_context():
            for game in TABLETOP_GAMES:
                self.assertEqual(url_for('tabletop_game',game=game),'/arcade/tabletop/'+game)
    @unittest.skipUnless(shutil.which('node'),'Node needed')
    def test_rules(self):
        subprocess.run(['node',str(Path(__file__).with_name('tabletop_logic.cjs'))],check=True)

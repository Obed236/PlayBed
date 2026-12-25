import unittest, shutil, subprocess
from pathlib import Path
from flask import Flask,url_for
from card_classics import CARD_CLASSICS_GAMES,CARD_CLASSICS_CONTENT,register_card_classics
class CardClassicsTests(unittest.TestCase):
 def test_routes(self):
  app=Flask(__name__);register_card_classics(app)
  self.assertEqual(set(CARD_CLASSICS_GAMES),set(CARD_CLASSICS_CONTENT))
  with app.test_request_context():
   for game in CARD_CLASSICS_GAMES:self.assertEqual(url_for('card_classic_game',game=game),'/arcade/card-classic/'+game)
 @unittest.skipUnless(shutil.which('node'),'Node needed')
 def test_rules(self):subprocess.run(['node',str(Path(__file__).with_name('card_classics_logic.cjs'))],check=True)

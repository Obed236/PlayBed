"""All six families keep their real guest entry, gameplay control and shared chrome."""
from html import unescape
import re
import secrets
import unittest

import test_playbed
from core import GAMES
from guest_discovery_fixture import enter_chosen_guest

app=test_playbed.app.app


class BoardPuzzleChromeTests(unittest.TestCase):
    def test_guest_enters_each_of_the_23_games_with_scoped_chrome(self):
        families={
            'classic_puzzle_game':('classic-header','id="classic-board"','id="classic-new"'),
            'puzzle_plus_game':('plus-header','id="plus-board"','id="plus-reset"'),
            'brain_game':('brain-header','id="brain-board"','id="brain-reset"'),
            'board_plus_game':('bp-head','class="bp-board"','data-mode="local"'),
            'abstract_game':('ag-head','class="ag-board"','data-mode="local"'),
            'puzzle_play':('puzzle-header','id="puzzle-grid"','id="puzzle-new"'),
        }
        games={slug:meta for slug,meta in GAMES.items() if meta.get('arcade_endpoint') in families}
        self.assertEqual(len(games),23)
        user=app.test_client()
        user.environ_base['REMOTE_ADDR']='192.0.2.176'
        setup=enter_chosen_guest(self,user,'/start/2048','chrome'+secrets.token_hex(4))
        self.assertEqual(setup.status_code,200)
        with user.session_transaction() as state:proof=state['guest_token']
        for slug,meta in games.items():
            with self.subTest(slug=slug):
                response=user.get('/start/'+slug,follow_redirects=True)
                self.assertEqual(response.status_code,200)
                self.assertIn('no-store',response.headers['Cache-Control'])
                header,board,control=families[meta['arcade_endpoint']]
                content=response.text
                self.assertIn('/static/css/board-puzzle-chrome.css',content)
                self.assertEqual(content.count('class="'+header+'"'),1)
                self.assertIn('aria-label="Retour au catalogue"',content)
                self.assertIn(board,content)
                self.assertIn(control,content)
                # The title remains explicit and unique; no duplicate game
                # name in the decorative banner, no hidden gameplay name.
                section=re.search(r'<header class="'+header+r'">(.*?)</header>',content,re.S)
                self.assertIsNotNone(section)
                self.assertIn('<h1>'+meta['name']+'</h1>',unescape(section.group(1)))
                if header in ('bp-head','ag-head'):
                    self.assertIn('Règles du jeu',content)
                    self.assertNotIn('<b>'+meta['name']+'</b>',content)
                with user.session_transaction() as state:
                    self.assertEqual(state['guest_token'],proof)
                    self.assertNotIn('handle',state)
        sheet=user.get('/static/css/board-puzzle-chrome.css')
        self.assertEqual(sheet.status_code,200)
        self.assertIn('text/css',sheet.content_type)
        sheet.close()
        for path in ('/ludo','/arcade/strategy/puissance4','/salles','/jeux'):
            self.assertNotIn('/static/css/board-puzzle-chrome.css',user.get(path,follow_redirects=True).text)

"""Public homepage catalogue mosaic with real fictitious guest access."""
import re
import secrets
import unittest

import test_playbed
from studio.originals import ORIGINALS

app = test_playbed.app.app
GAMES = test_playbed.app.GAMES
FEATURED = (
    ('ludo','/ludo','Groupe'),
    ('go','/start/go','Stratégie'),
    ('casse-briques','/start/casse-briques','Arcade'),
    ('prismes-de-minuit','/start/prismes-de-minuit','Logique'),
)


class HomeGeneralistTests(unittest.TestCase):
    def test_featured_links_and_no_duplicate(self):
        c = app.test_client()
        home = c.get('/')
        self.assertEqual(home.status_code, 200)
        part = re.search(r'<section class="library-hero home-generalist".*?</section>', home.text, re.S).group()
        cards = re.findall(r'<a class="home-game" href="([^"]+)" data-game-start="([^"]+)".*?</a>',part,re.S)
        self.assertEqual(cards, [(href,slug) for slug,href,_ in FEATURED])
        self.assertEqual(part.count('class="game-cover-art"'),4)
        self.assertEqual(len({GAMES[slug]['tag'] for slug,_,_ in FEATURED}),4)
        for slug,href,tag in FEATURED:
            self.assertEqual(GAMES[slug]['tag'],tag)
            self.assertEqual(c.get('/jeux/'+slug).status_code,200)
            gate=c.get(href,follow_redirects=True)
            self.assertEqual(gate.request.path,'/compte/invite')
            self.assertEqual(gate.request.args['next'],href)
            self.assertIn('name="pseudo"',gate.text)
        self.assertIn(f'Explorer les {100+len(ORIGINALS)} jeux',part)
        self.assertIn('href="/jeux"',part)
        self.assertIn('href="/salles"',part)
        section_cards=re.findall(r'data-game-meta data-game-slug="([^"]+)"',home.text)
        self.assertEqual(len(section_cards),20)
        self.assertTrue(set(section_cards).isdisjoint(slug for slug,_,_ in FEATURED))
        self.assertIn('id="recentSection" hidden',home.text)
        self.assertIn('id="favoriteSection" hidden',home.text)
        self.assertIn('Joue sans compte.',home.text)

    def test_invite_from_every_featured_game(self):
        for index,(slug,href,_) in enumerate(FEATURED):
            with self.subTest(slug=slug):
                c=app.test_client()
                c.environ_base['REMOTE_ADDR']=f'192.0.2.{241+index}'
                gateway=c.get(href,follow_redirects=True)
                self.assertEqual(gateway.request.path,'/compte/invite')
                alias='homeqa'+secrets.token_hex(4)
                with c.session_transaction() as state:
                    token=state['social_token']
                response=c.post('/compte/invite',data={'pseudo':alias,'token':token,'next':href},follow_redirects=True)
                self.assertEqual(response.status_code,200)
                self.assertNotEqual(response.request.path,'/compte/invite')
                self.assertIn(GAMES[slug]['name'],response.text)
                self.assertIn(alias,c.get('/profil').text)
                home=c.get('/')
                self.assertIn('Tu joues en invité.',home.text)
                self.assertIn('Mon profil invité',home.text)
                self.assertIn('Rattacher mes scores',home.text)
                self.assertNotIn('Joue sans compte.',home.text)

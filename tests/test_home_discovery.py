"""The homepage discovery strip links to eight real, varied catalogue games."""
import re
import unittest
from flask import url_for
import test_playbed
from studio.originals import ORIGINALS
from catalog_routes import PAGE_SIZE

DISCOVERY = (
    ('duel-des-passages', {'solo','local','groupe'}),
    ('expressions-en-scene', {'solo'}),
    ('tours-de-la-ville', {'solo'}),
    ('safari-des-cimes', {'solo'}),
    ('echecs', {'solo','local','online','groupe'}),
    ('huit-americain', {'solo','local','online','groupe'}),
    ('pong', {'solo','local','groupe'}),
    ('sudoku', {'solo'}),
)
app = test_playbed.app.app
games = test_playbed.app.GAMES
TOTAL = 100+len(ORIGINALS)


class HomeDiscoveryTests(unittest.TestCase):
    def test_exact_discovery_cards_and_catalogue(self):
        c=app.test_client()
        home=c.get('/')
        self.assertEqual(home.status_code,200)
        section=re.search(r'<section class="library-section" id="discoverSection"[^>]*>(.*?)</section>',home.text,re.S).group(1)
        self.assertIn('aria-labelledby="discoverTitle"',home.text)
        self.assertIn('<h2 id="discoverTitle">À découvrir</h2>',section)
        cards=re.findall(r'<article\b.*?</article>',section,re.S)
        self.assertEqual(len(cards),len(DISCOVERY))
        self.assertEqual([re.search(r'data-game-slug="([^"]+)"',card).group(1) for card in cards],[slug for slug,_ in DISCOVERY])
        for (slug,modes),card in zip(DISCOVERY,cards):
            with self.subTest(slug=slug):
                self.assertEqual(set(games[slug]['modes']),modes)
                self.assertEqual(set(re.search(r'data-game-modes="([^"]+)"',card).group(1).split()),modes)
                self.assertIn(f'href="/start/{slug}"',card)
                self.assertIn(f'href="/jeux/{slug}"',card)
                self.assertIn(f'data-favorite-game="{slug}"',card)
                self.assertIn('game-cover-art',card)
                self.assertIn(games[slug]['mode_label'],card)
                self.assertEqual(c.get('/jeux/'+slug).status_code,200)
                self.assertEqual(c.get('/start/'+slug).status_code,302)
        all_cards=re.findall(r'data-game-meta data-game-slug="([^"]+)"',home.text)
        self.assertEqual(len(all_cards),len(set(all_cards)))
        self.assertEqual(len(all_cards),20)  # remaining static sections unchanged
        for marker in ('library-hero','Jouer à Ludo, Entre amis','PlayBed Party','id="favoriteSection"','id="recentSection"',f'Explorer les {TOTAL} jeux'):
            self.assertIn(marker,home.text)
        catalogue=[]
        for n in range(1,(TOTAL+PAGE_SIZE-1)//PAGE_SIZE+1):
            page=c.get('/jeux',query_string={'page':n})
            self.assertEqual(page.status_code,200)
            catalogue.extend(re.findall(r'data-game-card data-game-slug="([^"]+)"',page.text))
        self.assertEqual(len(catalogue),len(set(catalogue)))
        self.assertEqual(len(catalogue),TOTAL)
        self.assertTrue(set(slug for slug,_ in DISCOVERY)<=set(catalogue))

    def test_authenticated_play_links(self):
        c=app.test_client()
        c.environ_base['REMOTE_ADDR']='192.0.2.233'
        self.assertEqual(c.get('/compte').status_code,200)
        with c.session_transaction() as state:token=state['social_token']
        self.assertEqual(c.post('/compte/acces',data=dict(token=token,mode='register',handle='homediscoveryqa',password='Local-fictitious-discovery-only')).status_code,200)
        for slug,_ in DISCOVERY:
            with self.subTest(slug=slug):
                response=c.get('/start/'+slug,follow_redirects=True)
                self.assertEqual(response.status_code,200)
                with app.test_request_context():
                    expected=url_for(games[slug]['arcade_endpoint'],game=slug)
                self.assertEqual(response.request.path,expected)
                self.assertIn(games[slug]['name'],response.text)
                self.assertIn('strict-dynamic',response.headers['Content-Security-Policy'])

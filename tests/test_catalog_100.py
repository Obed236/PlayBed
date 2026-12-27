"""Keep the historical 100 games plus each reviewed Original distinct and selectable."""
import unittest
import re
import test_playbed
from legacy_identity_fixture import legacy_game_scenarios
from catalog_routes import ARCHIVED_DRILLS, party_library
from party_games import PARTY_GAMES, ALL_GAMES
from studio.originals import ORIGINALS
from catalog_routes import PAGE_SIZE
EXPECTED=100+len(ORIGINALS)
from flask import url_for

app = test_playbed.app.app
GAMES = test_playbed.app.GAMES

class Catalogue100Tests(unittest.TestCase):
    def setUp(self):
        fixture = legacy_game_scenarios(app)
        fixture.__enter__()
        self.addCleanup(fixture.__exit__, None, None, None)
    def test_exact_catalog_and_no_placeholder(self):
        active = {slug: meta for slug, meta in GAMES.items() if meta['curated']}
        self.assertEqual(len(active),74+len(ORIGINALS))
        self.assertEqual(len(PARTY_GAMES),26)
        self.assertEqual(len(active)+len(PARTY_GAMES),EXPECTED)
        names=[m['name'].casefold() for m in active.values()]+[g[0].casefold() for g in PARTY_GAMES.values()]
        self.assertEqual(len(set(names)),EXPECTED)
        self.assertEqual(set(GAMES)-set(active),ARCHIVED_DRILLS)
        self.assertTrue(set(PARTY_GAMES)<=set(ALL_GAMES))
        with app.test_request_context():
            entries=party_library()
            self.assertEqual(len(entries),26)
            for slug,m in entries.items():
                self.assertIn('party_game=',m['play_url'])
                self.assertEqual(m['play_url'],url_for('rooms_catalog',jeu='party',party_game=slug.removeprefix('party-')))
            for slug,m in active.items():
                if 'arcade_endpoint' in m:
                    self.assertIn(m['arcade_endpoint'],app.view_functions)
    def test_catalogue_and_archive(self):
        c=app.test_client()
        full=c.get('/jeux')
        self.assertEqual(full.status_code,200)
        self.assertEqual(full.text.count('data-game-card'),36)
        pages=[full]+[c.get('/jeux?page='+str(i)) for i in range(2,(EXPECTED+PAGE_SIZE-1)//PAGE_SIZE+1)]
        cards=[slug for page in pages for slug in re.findall(r'data-game-card data-game-slug="([^"]+)"',page.text)]
        with app.test_request_context():
            expected=set(GAMES)-ARCHIVED_DRILLS | set(party_library())
        self.assertEqual(len(cards),EXPECTED)
        self.assertEqual(set(cards),expected)
        mini=c.get('/jeux?collection=mini-defis')
        self.assertEqual(mini.status_code,200)
        self.assertEqual(mini.text.count('data-game-card'),6)
        self.assertIn('data-game-slug="calcul"',mini.text)
        self.assertNotIn('data-game-slug="calcul"',full.text)
        hub=c.get('/salles?jeu=party&party_game=village')
        self.assertEqual(hub.status_code,200)
        self.assertIn('Village nocturne',hub.text)
        self.assertRegex(hub.text, r'<option\b(?=[^>]*\bvalue="village")(?=[^>]*\bselected(?:\s|>))[^>]*>')
        self.assertNotIn('googletagmanager.com',hub.text)
        for slug in GAMES:
            if slug!='action-verite': self.assertEqual(c.get('/jeux/'+slug).status_code,200,slug)

    def test_multiplayer_filter_includes_every_local_or_online_game(self):
        c=app.test_client()
        local_originals={"curling-des-glaces", "mosaiques-rivales", "grand-plongeon", "duel-des-greniers", "duel-des-passages"}
        with app.test_request_context():
            entries={slug:meta for slug,meta in GAMES.items() if meta['curated']}
            entries.update(party_library())
        for slug in local_originals:
            self.assertEqual(set(entries[slug]['modes']),{'solo','local','groupe'},slug)
        for slug,meta in entries.items():
            modes=set(meta['modes'])
            self.assertEqual('groupe' in modes,bool(modes & {'local','online'}),slug)
        def catalogue_set(mode):
            expected={slug for slug,meta in entries.items() if mode in meta['modes']}
            cards=[]
            for i in range(1,(len(expected)+PAGE_SIZE-1)//PAGE_SIZE+1):
                resp=c.get('/jeux',query_string={'mode':mode,'page':i})
                self.assertEqual(resp.status_code,200)
                cards.extend(re.findall(r'data-game-card data-game-slug="([^"]+)"',resp.text))
            self.assertEqual(len(cards),len(set(cards)))
            self.assertEqual(set(cards),expected)
            return set(cards)
        local,online,group=(catalogue_set(mode) for mode in ('local','online','groupe'))
        self.assertEqual(group,local | online)
        self.assertTrue(local_originals <= local & group)
        self.assertFalse(local_originals & online)
        for slug in local_originals:
            for mode in ('solo','local','groupe','online'):
                resp=c.get('/jeux',query_string={'mode':mode,'q':slug.replace('-', ' ')})
                self.assertEqual(resp.status_code,200)
                self.assertEqual(f'data-game-slug="{slug}"' in resp.text,mode!='online',(slug,mode))
        self.assertNotIn('solitaire-de-billes',group)
        self.assertIn('party-bingo',online & group)

    def test_registered_identity_and_idempotent_join(self):
        c=app.test_client(); c.environ_base['REMOTE_ADDR']='192.0.2.41'
        c.get('/compte')
        with c.session_transaction() as state:
            csrf=state['social_token']
        registered=c.post('/compte/acces',data={'mode':'register','handle':'test_pseudo','password':'test-only-identity','token':csrf})
        self.assertEqual(registered.status_code,200)
        for slug,path,token_key,header in (
            ('puissance4','/api/strategy/','strategy_token','X-Strategy-Token'),
            ('echecs','/api/classics/','classics_token','X-Classics-Token'),
            ('bataille-navale','/api/naval-cards/','naval_token','X-Naval-Token'),
        ):
            self.assertEqual(c.get('/start/'+slug,follow_redirects=True).status_code,200)
            with c.session_transaction() as state: token=state[token_key]
            r=c.post(path+slug,json={'action':'create','mode':'online','name':'Imposteur'},headers={header:token})
            self.assertEqual(r.status_code,200)
            self.assertEqual(r.json['players'][0],'@test_pseudo')
            if slug=='bataille-navale':
                again=c.post(path+slug,json={'action':'join','code':r.json['code']},headers={header:token})
                self.assertEqual(again.status_code,200)
                self.assertEqual(again.json['revision'],r.json['revision'])
                invalid=c.post(path+slug,json={'action':'join','code':r.json['code']},headers={header:'éè'})
                self.assertEqual(invalid.status_code,403)

    def test_invalid_api_requests_do_not_allocate_identity(self):
        c=app.test_client()
        for path in ('/api/strategy/puissance4','/api/naval-cards/bataille-navale'):
            self.assertEqual(c.get(path,query_string={'code':'00000'}).status_code,404)
            self.assertEqual(c.post(path,json={'action':'create','mode':'online'}).status_code,403)
        with c.session_transaction() as state:
            self.assertNotIn('strategy_identity',state)

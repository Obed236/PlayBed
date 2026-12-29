"""Keep the historical 100 games plus each reviewed Original distinct and selectable."""
import unittest
import re
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit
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
MAX_PUBLIC_TITLES = 200

class PublicCataloguePage(HTMLParser):
    """Read the actual cards and next-page links, not the advertised total."""
    def __init__(self):
        super().__init__()
        self.slugs = []
        self.next_links = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if 'data-game-card' in attrs:
            self.slugs.append(attrs.get('data-game-slug'))
        if tag == 'a' and attrs.get('rel') == 'next':
            self.next_links.append(attrs.get('href'))

def assert_public_title_cap(cards):
    """Duplicates fail independently of the unique-title ceiling."""
    if not cards or any(not slug for slug in cards):
        raise AssertionError("Catalogue public vide ou carte sans slug")
    duplicates = sorted(slug for slug,count in Counter(cards).items() if count > 1)
    if duplicates:
        raise AssertionError("Slugs publics dupliqués : " + ", ".join(duplicates))
    if len(set(cards)) > MAX_PUBLIC_TITLES:
        raise AssertionError(f"Plafond public {MAX_PUBLIC_TITLES} dépassé : {len(set(cards))}")

def cap_fixture(count):
    """Synthetic request-only test data; never registered as actual games."""
    return {f'qa-cap-fixture-{i}': dict(
        name=f'Épreuve plafond fictive {i}', tag='Synthétique', emoji='T',
        description='Test uniquement', short='Test uniquement', modes=['solo'],
        mode_label='Solo', curated=True, play_url='/start/ludo',
        rules_url='/jeux/ludo') for i in range(count)}


class Catalogue100Tests(unittest.TestCase):
    def setUp(self):
        fixture = legacy_game_scenarios(app)
        fixture.__enter__()
        self.addCleanup(fixture.__exit__, None, None, None)
    def public_catalogue_pages(self, client):
        """Traverse every genuine next link, including the sixth page at the cap."""
        pages = []
        path = '/jeux'
        for page_number in range(1, (MAX_PUBLIC_TITLES + PAGE_SIZE - 1)//PAGE_SIZE + 2):
            response = client.get(path, follow_redirects=False)
            self.assertEqual(response.status_code, 200, path)
            parsed = PublicCataloguePage()
            parsed.feed(response.text)
            self.assertTrue(parsed.slugs, path)
            self.assertTrue(all(parsed.slugs), path)
            self.assertLessEqual(len(parsed.slugs), PAGE_SIZE, path)
            self.assertLessEqual(len(parsed.next_links), 1, path)
            pages.append(parsed.slugs)
            if not parsed.next_links:
                # The out-of-range request redirects; do not recount the final page.
                overflow = client.get('/jeux', query_string={'page':page_number+1},
                                      follow_redirects=False)
                self.assertEqual(overflow.status_code, 302)
                destination = urlsplit(overflow.headers['Location'])
                self.assertEqual(destination.path, '/jeux')
                self.assertEqual(parse_qs(destination.query),
                                 {'page':[str(page_number)]} if page_number > 1 else {})
                return pages
            self.assertEqual(len(parsed.slugs), PAGE_SIZE, path)
            path = parsed.next_links[0]
            nxt = urlsplit(path)
            self.assertEqual((nxt.scheme,nxt.netloc,nxt.path,nxt.fragment),('','','/jeux',''))
            self.assertEqual(parse_qs(nxt.query), {'page':[str(page_number+1)]})
        self.fail("Catalogue public : pagination excessive ou boucle")

    def test_public_title_ceiling_and_exact_inventory(self):
        client = app.test_client()
        pages = self.public_catalogue_pages(client)
        cards = [slug for page in pages for slug in page]
        assert_public_title_cap(cards)
        with app.test_request_context():
            registered = set(GAMES) - ARCHIVED_DRILLS
            party = set(party_library())
        self.assertEqual(len(party), 26)
        self.assertTrue(registered.isdisjoint(party))
        self.assertEqual(set(cards), registered | party)
        self.assertEqual(len(cards), 74 + len(ORIGINALS) + 26)
        self.assertEqual({slug for slug in cards if slug.startswith('party-')},party)
        self.assertNotIn('party', cards)  # The Party lobby is not a second title.
        self.assertTrue(set(cards).isdisjoint(ARCHIVED_DRILLS))
        root = Path(__file__).resolve().parents[1]
        quarantine = {p.name for p in (root/'studio'/'games').iterdir() if p.is_dir()}
        prototypes = {p.parent.name for p in (root/'builds').glob('*/manifest.json')}
        self.assertTrue(set(cards).isdisjoint((quarantine | prototypes) - set(ORIGINALS)))

    def test_public_title_ceiling_boundary_and_duplicate_cards(self):
        client = app.test_client()
        with app.test_request_context():
            actual = len((set(GAMES)-ARCHIVED_DRILLS) | set(party_library()))
        self.assertLessEqual(actual, MAX_PUBLIC_TITLES)
        # Recompute increments as new titles ship; current catalogue contains 200.
        fixture = cap_fixture(MAX_PUBLIC_TITLES - actual)
        self.assertTrue(set(fixture).isdisjoint(GAMES))
        with patch.dict(GAMES,fixture):
            pages = self.public_catalogue_pages(client)
            self.assertEqual([len(page) for page in pages], [36]*5+[20])
            cards = [slug for page in pages for slug in page]
            assert_public_title_cap(cards)
            self.assertEqual(len(set(cards)),200)
        fixture = cap_fixture(MAX_PUBLIC_TITLES + 1 - actual)
        self.assertTrue(set(fixture).isdisjoint(GAMES))
        with patch.dict(GAMES,fixture):
            pages = self.public_catalogue_pages(client)
            self.assertEqual([len(page) for page in pages], [36]*5+[21])
            cards = [slug for page in pages for slug in page]
            self.assertEqual(len(set(cards)),201)
            with self.assertRaisesRegex(AssertionError, r'Plafond public 200 dépassé : 201'):
                assert_public_title_cap(cards)
        # Cross-source collision: duplicate rendered slug is detected even if the
        # unique count stays within the ceiling. Test the actual route, not a list mock.
        self.assertNotIn('party-bingo', GAMES)
        with patch.dict(GAMES,{'party-bingo':cap_fixture(1)['qa-cap-fixture-0']}):
            pages = self.public_catalogue_pages(client)
            cards = [slug for page in pages for slug in page]
            self.assertEqual(cards.count('party-bingo'),2)
            self.assertEqual(len(set(cards)),actual)
            with self.assertRaisesRegex(AssertionError, r'Slugs publics dupliqués : party-bingo'):
                assert_public_title_cap(cards)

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

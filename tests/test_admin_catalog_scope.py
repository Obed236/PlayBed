"""Catalogue administration distinguishes public titles, controls and archive."""
from html.parser import HTMLParser
import re
import unittest
from unittest.mock import patch

from werkzeug.security import generate_password_hash

import test_playbed
from catalog_routes import ARCHIVED_DRILLS, PAGE_SIZE
from party_games import ALL_GAMES, PARTY_GAMES
from studio.originals import APPROVED

app = test_playbed.app.app
games = test_playbed.app.GAMES
db_connection = test_playbed.db_connection


class AdminCatalogue(HTMLParser):
    def __init__(self):
        super().__init__()
        self.section = None
        self.card = None
        self.cards = {}
        self.sections = {}
        self.forms = {}

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'section' and 'data-game-section' in attrs:
            self.section = attrs['data-game-section']
            self.sections[self.section] = set()
        if tag == 'article' and 'data-admin-game' in attrs:
            self.card = attrs['data-admin-game']
            self.cards[self.card] = self.section
            self.sections[self.section].add(self.card)
            self.forms[self.card] = []
        if tag == 'form' and self.card:
            self.forms[self.card].append((attrs.get('method'), attrs.get('action')))

    def handle_endtag(self, tag):
        if tag == 'article':
            self.card = None
        if tag == 'section':
            self.section = None


class AdminCatalogueScopeTests(unittest.TestCase):
    def setUp(self):
        self.password = 'admin-catalogue-fixture-only'
        self.environment = patch.dict('os.environ', {
            'PLAYBED_ADMIN_USERNAME':'admincatalogscope',
            'PLAYBED_ADMIN_PASSWORD_HASH':generate_password_hash(self.password),
            'PLAYBED_ADMIN_PASSWORD':'',
        })
        self.environment.start()
        self.addCleanup(self.environment.stop)
        self.admin = app.test_client()
        self.admin.environ_base['REMOTE_ADDR'] = '192.0.2.226'
        self.assertEqual(self.admin.get('/admin/login').status_code,200)
        with self.admin.session_transaction() as state:
            token=state['admin_login_token']
        response=self.admin.post('/admin/login', data={'username':'admincatalogscope','password':self.password,'login_token':token})
        self.assertEqual(response.status_code,302)
        with self.admin.session_transaction() as state:
            self.csrf=state['admin_csrf']

    def page(self, **filters):
        response=self.admin.get('/admin/jeux',query_string=filters)
        self.assertEqual(response.status_code,200)
        parsed=AdminCatalogue();parsed.feed(response.text)
        return response.text,parsed

    def counter(self, text, key):
        return int(re.search(fr'id="{key}">(\d+)<',text).group(1))

    def test_exact_public_archive_and_administrable_counts(self):
        public=app.test_client()
        catalogue=set();duplicates=[]
        total=100+len(APPROVED)
        for n in range(1,(total+PAGE_SIZE-1)//PAGE_SIZE+1):
            response=public.get('/jeux',query_string={'page':n})
            self.assertEqual(response.status_code,200)
            slugs=re.findall(r'data-game-card data-game-slug="([^"]+)"',response.text)
            duplicates.extend(slug for slug in slugs if slug in catalogue)
            catalogue.update(slugs)
        archive=set(re.findall(r'data-game-card data-game-slug="([^"]+)"',public.get('/jeux?collection=mini-defis').text))
        party={'party-'+slug for slug in PARTY_GAMES}
        self.assertEqual(archive,set(ARCHIVED_DRILLS));self.assertFalse(duplicates)
        self.assertEqual(len(catalogue),total)
        self.assertEqual(catalogue,(set(games)-archive)|party)
        self.assertFalse(catalogue&archive)
        text,parsed=self.page()
        self.assertEqual(parsed.sections,{'autonomous':set(games)-archive,'mini':archive,'party':party})
        self.assertEqual(self.counter(text,'public-game-total'),total)
        self.assertEqual(self.counter(text,'mini-game-total'),len(archive))
        self.assertEqual(self.counter(text,'managed-game-total'),len(games))
        self.assertEqual(self.counter(text,'enabled-game-total')+self.counter(text,'disabled-game-total'),len(games))
        self.assertEqual(set(parsed.cards),catalogue|archive)
        self.assertTrue(all(not parsed.forms[slug] for slug in party))
        self.assertFalse(set(parsed.cards)&{'party-'+slug for slug in set(ALL_GAMES)-set(PARTY_GAMES)})
        self.assertTrue(all(set(parsed.forms[slug])=={('post','/admin/jeux/modifier'),('post','/admin/jeux/reinitialiser'),('post','/admin/jeux/statut')} for slug in games))
        self.assertIn('Le résumé du catalogue'.lower(),text.lower())
        self.assertIn('Pas de score global actuel',text)
        self.assertEqual(public.get('/admin/jeux').status_code,302)

    def test_scoped_search_accent_and_read_only_party(self):
        text,parsed=self.page(scope='party',q='Bingo',category='Soirée')
        self.assertEqual(parsed.cards,{'party-bingo':'party'})
        self.assertEqual(parsed.forms['party-bingo'],[])
        self.assertIn('lecture seule',text)
        for status in ('enabled','disabled'):
            text,parsed=self.page(scope='party',status=status)
            self.assertEqual(parsed.cards,{})
            self.assertIn('sélectionne « Tous »',text)
        _,parsed=self.page(scope='autonomous',q='depeches codees')
        self.assertEqual(parsed.cards,{'depeches-codees':'autonomous'})
        _,parsed=self.page(scope='autonomous',q='Ludo')
        self.assertEqual(parsed.cards,{'ludo':'autonomous'})
        _,parsed=self.page(scope='mini',q='Plus ou moins')
        self.assertEqual(parsed.cards,{'pom':'mini'})
        _,parsed=self.page(scope='invalid',q='Bingo')
        self.assertEqual(parsed.cards,{'party-bingo':'party'})
        with db_connection() as conn:
            before=conn.execute("SELECT COUNT(*) AS n FROM admin_settings WHERE key LIKE ?",('game_enabled:party-%',)).fetchone()['n']
        for slug in ('party-bingo','bingo'):
            for path in ('/admin/jeux/statut','/admin/jeux/modifier','/admin/jeux/reinitialiser'):
                self.assertEqual(self.admin.post(path,data={'csrf_token':self.csrf,'game':slug,'enabled':'0','name':'Fictif'}).status_code,400)
        with db_connection() as conn:
            after=conn.execute("SELECT COUNT(*) AS n FROM admin_settings WHERE key LIKE ?",('game_enabled:party-%',)).fetchone()['n']
        self.assertEqual(after,before)

    def test_existing_archive_availability_filter_and_restore(self):
        with db_connection() as conn:
            before=conn.execute('SELECT value,updated_at FROM admin_settings WHERE key=?',('game_enabled:pom',)).fetchone()
        try:
            response=self.admin.post('/admin/jeux/statut',data={'csrf_token':self.csrf,'game':'pom','enabled':'0'})
            self.assertEqual(response.status_code,302)
            text,parsed=self.page(scope='mini',status='disabled',q='pom')
            self.assertEqual(parsed.cards,{'pom':'mini'})
            self.assertIn('value="1"',text)
            self.assertGreaterEqual(self.counter(text,'disabled-game-total'),1)
            self.assertEqual(self.counter(text,'enabled-game-total')+self.counter(text,'disabled-game-total'),len(games))
            self.assertEqual(self.page(scope='mini',status='enabled',q='pom')[1].cards,{})
            self.assertEqual(self.counter(text,'public-game-total'),100+len(APPROVED))
        finally:
            with db_connection() as conn:
                if before:
                    conn.execute('UPDATE admin_settings SET value=?,updated_at=? WHERE key=?',(before['value'],before['updated_at'],'game_enabled:pom'))
                else:
                    conn.execute('DELETE FROM admin_settings WHERE key=?',('game_enabled:pom',))

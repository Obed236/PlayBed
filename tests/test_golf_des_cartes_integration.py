"""Released classical adaptation, guest/account entry and exact sealed assets."""
from hashlib import sha256
from pathlib import Path
import re
import secrets
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET
from flask import render_template
from werkzeug.security import generate_password_hash

import test_playbed
from catalog_routes import ARCHIVED_DRILLS, PAGE_SIZE, party_library
from guest_discovery_fixture import enter_chosen_guest
from growth import NON_SCORED_GAMES
from studio.originals import APPROVED, MANIFESTS, STUDIO_CREDIT

APP = test_playbed.app.app
GAMES = test_playbed.app.GAMES
DB = test_playbed.db_connection
SLUG = 'golf-des-cartes'
BASE = '/arcade/originals/' + SLUG + '/'
ROOT = Path(__file__).resolve().parents[1]


def xml_signature(node):
    return (node.tag, dict(node.attrib), (node.text or '').strip(), tuple(xml_signature(child) for child in node))


class GolfDesCartesIntegration(unittest.TestCase):
    def test_public_catalogue_credit_cover_and_private_studio(self):
        c=APP.test_client(); total=100+len(APPROVED)
        self.assertGreaterEqual(total,168)
        self.assertEqual(len(ARCHIVED_DRILLS),6)
        with APP.test_request_context('/jeux'):
            entries={**{slug:meta for slug,meta in GAMES.items() if slug not in ARCHIVED_DRILLS}, **party_library()}
            self.assertEqual(len(entries),total)
            self.assertEqual(len([s for s,m in entries.items() if {'solo','local'}.intersection(m.get('modes',()))]),total-27)
            # Rendered cover is precisely the approved art, with a unique ID
            # namespace and the original SVG default fill preserved.
            cover=ET.fromstring(render_template('game_cover.html',slug=SLUG))
            approved=ET.fromstring((ROOT/'docs/originals-art/golf-des-cartes.svg').read_text())
            wrapper=list(cover)[0]
            self.assertEqual(wrapper.attrib,{'data-cover-design':'golf-cartes-cover','fill':'black'})
            self.assertEqual(tuple(xml_signature(e) for e in wrapper),tuple(xml_signature(e) for e in list(approved)[0]))
            original=ET.fromstring((ROOT/'docs/golf-des-cartes-couverture.svg').read_text())
            nested=list(wrapper)[1]
            self.assertEqual(tuple(xml_signature(e) for e in nested),tuple(xml_signature(e) for e in list(original)[1:]))
        cards=[]
        for page in range(1,(total+PAGE_SIZE-1)//PAGE_SIZE+1):
            r=c.get('/jeux',query_string={'page':page});self.assertEqual(r.status_code,200)
            cards.extend(re.findall(r'data-game-slug="([^"]+)"',r.text))
        self.assertEqual(len(cards),total);self.assertEqual(len(set(cards)),total);self.assertEqual(cards.count(SLUG),1)
        detail=c.get('/jeux/'+SLUG);self.assertEqual(detail.status_code,200)
        self.assertIn('Adaptation du jeu classique de golf de cartes',detail.text);self.assertIn(STUDIO_CREDIT,detail.text)
        self.assertIn(f'href="https://playbed.fr/jeux/{SLUG}"',detail.text);self.assertNotIn(APPROVED[SLUG],detail.text)
        search=c.get('/jeux',query_string={'q':'Golf des cartes','mode':'solo'});self.assertIn(f'data-game-slug="{SLUG}"',search.text)
        self.assertIn('golf-cartes-cover',search.text);self.assertIn(STUDIO_CREDIT,search.text)
        self.assertEqual(set(GAMES[SLUG]['modes']),{'solo','local','groupe'});self.assertFalse(GAMES[SLUG]['score_enabled']);self.assertIn(SLUG,NON_SCORED_GAMES)
        self.assertNotIn(f'data-game-slug="{SLUG}"',c.get('/jeux',query_string={'q':'Golf des cartes','mode':'online'}).text)
        self.assertIn(f'data-game-slug="{SLUG}"',c.get('/jeux',query_string={'q':'Golf des cartes','mode':'local'}).text)
        urls=[e.text for e in ET.fromstring(c.get('/sitemap.xml').data).findall('.//{*}loc')]
        self.assertEqual(urls.count('https://playbed.fr/jeux/'+SLUG),1)
        self.assertFalse(any('/studio' in u or '/createur' in u or '/admin' in u or '/arcade/originals/' in u for u in urls))
        for path in ('/studio','/studio/createur','/createur'):
            hidden=c.get(path);self.assertEqual(hidden.status_code,404);self.assertIn('no-store',hidden.headers['Cache-Control'])
        self.assertEqual(c.get('/admin/studio').status_code,302)
        admin=APP.test_client();admin.environ_base['REMOTE_ADDR']='198.51.100.246'
        handle='golfadmin'+secrets.token_hex(4);password='fictitious-golf-studio-password'
        with patch.dict('os.environ',PLAYBED_ADMIN_USERNAME=handle,PLAYBED_ADMIN_PASSWORD_HASH=generate_password_hash(password),PLAYBED_ADMIN_PASSWORD=''):
            admin.get('/admin/login')
            with admin.session_transaction() as state:token=state['admin_login_token']
            self.assertEqual(admin.post('/admin/login',data={'username':handle,'password':password,'login_token':token}).status_code,302)
            inventory=admin.get('/admin/studio');catalogue=admin.get('/admin/studio?tab=catalogue')
            self.assertEqual(inventory.status_code,200);self.assertIn(APPROVED[SLUG],inventory.text)
            self.assertEqual(catalogue.status_code,200);self.assertRegex(catalogue.text,rf'data-studio-catalogue="{SLUG}"[^>]+data-access="direct"')
            self.assertEqual(len(re.findall(r'data-studio-catalogue="([^"]+)"',catalogue.text)),total+len(ARCHIVED_DRILLS))
            for response in (inventory,catalogue):self.assertIn('no-store',response.headers['Cache-Control'])

    def assert_play(self,player,response):
        self.assertEqual(response.status_code,200);self.assertEqual(response.request.path,BASE)
        self.assertIn(GAMES[SLUG]['name'],response.text);self.assertEqual(response.text.count(STUDIO_CREDIT),1)
        self.assertEqual(response.text.count('data-launch-mode="entry"'),1);self.assertIn('js/game-launch.js',response.text)
        self.assertIn(f'data-recent-game="{SLUG}"',response.text);self.assertIn('no-store',response.headers['Cache-Control'])
        self.assertIn('nonce-',response.headers['Content-Security-Policy'])
        for name in ('game.js','rules.js','style.css'):
            asset=player.get(BASE+name);self.assertEqual(asset.status_code,200)
            self.assertEqual(sha256(asset.data).hexdigest(),MANIFESTS[SLUG]['files'][name])
        for name in ('manifest.json','index.html','unknown.js'):self.assertEqual(player.get(BASE+name).status_code,404)

    def test_real_guest_and_account_entries(self):
        guest=APP.test_client();guest.environ_base['REMOTE_ADDR']='198.51.100.247'
        for name in ('rules.js','game.js','style.css'):
            asset=guest.get(BASE+name);self.assertEqual(asset.status_code,302);self.assertTrue(asset.location.startswith('/compte'))
        with guest.session_transaction() as state:self.assertNotIn('guest_token',state)
        with guest:
            response=enter_chosen_guest(self,guest,BASE,'golfguestqa');self.assert_play(guest,response)
            from guest_identity import current_guest
            proof=current_guest();self.assertEqual(proof['pseudo'],'golfguestqa');self.assertNotIn(proof['id'],response.text)
        with guest.session_transaction() as state:self.assertNotIn('handle',state);self.assertNotIn(state['guest_token'],response.text)
        self.assertEqual(guest.get('/defi/creer/'+SLUG).status_code,302)
        account=APP.test_client();account.environ_base['REMOTE_ADDR']='198.51.100.248';account.get('/compte')
        handle='golfqa'+secrets.token_hex(3)
        with account.session_transaction() as state:token=state['social_token']
        self.assertEqual(account.post('/compte/acces',data={'mode':'register','handle':handle,'password':'fictitious-golf-account-password','token':token}).status_code,200)
        self.assert_play(account,account.get('/start/'+SLUG,follow_redirects=True));self.assertEqual(account.get('/defi/creer/'+SLUG).status_code,404)
        with DB() as conn:
            self.assertEqual(conn.execute('SELECT COUNT(*) AS n FROM scores WHERE game=?',(SLUG,)).fetchone()['n'],0)
            self.assertEqual(conn.execute('SELECT COUNT(*) AS n FROM guest_scores WHERE guest_id=?',(proof['id'],)).fetchone()['n'],0)

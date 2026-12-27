"""Studio read-only portal: real Flask requests, local metadata fixtures only."""
from contextlib import contextmanager
import json
import re
from pathlib import Path
import secrets
import tempfile
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET

from flask import template_rendered
from werkzeug.security import generate_password_hash

import test_playbed
from studio import portal
from studio.originals import APPROVED, MANIFESTS
from database import db_connection
from catalog_routes import ARCHIVED_DRILLS, party_library

app = test_playbed.app.app
games = test_playbed.app.GAMES


@contextmanager
def rendered():
    captured = []
    def record(sender, template, context, **extra):
        captured.append((template.name, context))
    template_rendered.connect(record, app)
    try:
        yield captured
    finally:
        template_rendered.disconnect(record, app)


class StudioPortalTests(unittest.TestCase):
    serial = 0

    def client(self):
        c=app.test_client();type(self).serial+=1
        c.environ_base['REMOTE_ADDR']='198.19.16.'+str(type(self).serial)
        return c

    def admin(self):
        name='studioqa'+secrets.token_hex(4)
        password='fictitious-studio-admin-password'
        env=patch.dict('os.environ',PLAYBED_ADMIN_USERNAME=name,PLAYBED_ADMIN_PASSWORD_HASH=generate_password_hash(password),PLAYBED_ADMIN_PASSWORD='')
        env.start();self.addCleanup(env.stop)
        c=self.client();c.get('/admin/login')
        with c.session_transaction() as state:token=state['admin_login_token']
        self.assertEqual(c.post('/admin/login',data={'username':name,'password':password,'login_token':token}).status_code,302)
        return c

    def public_page(self,c,**query):
        with rendered() as pages:r=c.get('/studio',query_string=query)
        self.assertEqual(r.status_code,200);self.assertEqual(pages[-1][0],'studio_public.html')
        return r,pages[-1][1]

    def private_page(self,c,**query):
        with rendered() as pages:r=c.get('/admin/studio',query_string=query)
        self.assertEqual(r.status_code,200);self.assertEqual(pages[-1][0],'admin/studio.html')
        self.assertIn('no-store',r.headers['Cache-Control']);self.assertIn('noindex',r.headers['X-Robots-Tag'])
        return r,pages[-1][1]

    def test_public_registry_only_and_no_guest_bootstrap(self):
        c=self.client()
        with patch.object(portal,'read_inventory',side_effect=AssertionError('Public route must never read quarantine')):
            r,ctx=self.public_page(c)
        rows=ctx['originals'];slugs={row['slug'] for row in rows}
        self.assertEqual(slugs,set(APPROVED));self.assertEqual(len(rows),len(slugs))
        with app.test_request_context('/'):
            public=len((set(games)-set(ARCHIVED_DRILLS))|set(party_library()))
        self.assertEqual(ctx['summary']['published'],len(APPROVED));self.assertEqual(ctx['summary']['total_public'],public)
        self.assertEqual(ctx['summary']['solo'],sum('solo' in games[s]['modes'] for s in slugs))
        self.assertEqual(ctx['summary']['local'],sum('local' in games[s]['modes'] for s in slugs))
        for row in rows:
            self.assertEqual(row['title'],MANIFESTS[row['slug']]['title'])
            self.assertEqual(row['play_url'],'/start/'+row['slug']);self.assertEqual(row['detail_url'],'/jeux/'+row['slug'])
            self.assertIn(row['play_url'],r.text);self.assertIn(row['detail_url'],r.text)
        self.assertTrue(all(d['command'] is None for d in ctx['docs']))
        self.assertNotIn('package_sha256',r.text);self.assertNotIn('studio/games/',r.text)
        self.assertIn('href="https://playbed.fr/studio"',r.text)
        self.assertNotIn('noindex',r.headers.get('X-Robots-Tag',''))
        with c.session_transaction() as state:self.assertNotIn('guest_token',state);self.assertNotIn('handle',state)
        self.assertEqual(c.get('/studio/games/courrier-des-iles/index.html').status_code,404)
        for path in ('/','/jeux','/studio','/studio/createur','/plan-du-site'):
            public=c.get(path)
            self.assertEqual(public.status_code,200)
            self.assertIsNone(re.search(r'href=["\x27]/admin(?:/|["\x27])',public.text),path)

    def test_public_filters_accent_mode_category_and_empty(self):
        c=self.client();r,ctx=self.public_page(c,q='depeches codees')
        self.assertEqual([x['slug'] for x in ctx['originals']],['depeches-codees']);self.assertTrue(ctx['filtered'])
        self.assertIn('href="https://playbed.fr/studio"',r.text)
        self.assertIn('noindex,follow',r.text)
        _,ctx=self.public_page(c,mode='local')
        self.assertEqual({x['slug'] for x in ctx['originals']},{slug for slug in APPROVED if 'local' in games[slug]['modes']})
        _,ctx=self.public_page(c,category='Lettres')
        self.assertTrue(ctx['originals']);self.assertTrue(all(x['category']=='Lettres' for x in ctx['originals']))
        _,ctx=self.public_page(c,q='zzzz-inexistant-qa');self.assertEqual(ctx['matches'],0)
        _,ctx=self.public_page(c,mode='invalide',category='invalide');self.assertEqual(ctx['matches'],len(APPROVED))

    def test_creator_moved_and_sitemap_single_canonical(self):
        c=self.client();old=c.get('/createur');self.assertEqual(old.status_code,301);self.assertEqual(old.location,'/studio/createur')
        page=c.get(old.location);self.assertEqual(page.status_code,200)
        self.assertIn('href="https://playbed.fr/studio/createur"',page.text)
        self.assertIn('https://playbed.fr/studio/createur#person',page.text)
        self.assertNotIn('https://playbed.fr/createur#person',page.text)
        root=ET.fromstring(c.get('/sitemap.xml').data);urls=[e.text for e in root.findall('.//{*}loc')]
        self.assertEqual(len(urls),len(set(urls)));self.assertIn('https://playbed.fr/studio',urls)
        self.assertIn('https://playbed.fr/studio/createur',urls);self.assertNotIn('https://playbed.fr/createur',urls)
        self.assertNotIn('https://playbed.fr/admin/studio',urls)

    def test_admin_requires_existing_super_admin_even_games_permission(self):
        unauth=self.client()
        with patch.object(portal,'read_inventory',side_effect=AssertionError('Read before admin authorization')):
            r=unauth.get('/admin/studio');self.assertEqual(r.status_code,302);self.assertTrue(r.location.startswith('/admin/login'))
        name='writer'+secrets.token_hex(4);aid=secrets.token_hex(16);password='fictitious-studio-delegated-password'
        with db_connection() as conn:
            conn.execute('''INSERT INTO admin_accounts(id,username,email,password_hash,role,permissions_json,active,created_by,created_at,updated_at)
                VALUES(?,?,?,?,?,?,?,?,?,?)''',(aid,name,name+'@example.invalid',generate_password_hash(password),'admin','["games"]',1,'fixture','2026-01-01','2026-01-01'))
        try:
            delegated=self.client();delegated.get('/admin/login')
            with delegated.session_transaction() as state:token=state['admin_login_token']
            self.assertEqual(delegated.post('/admin/login',data={'username':name,'password':password,'login_token':token}).status_code,302)
            self.assertEqual(delegated.get('/admin/jeux').status_code,200)
            with patch.object(portal,'read_inventory',side_effect=AssertionError('Delegated admin must not read snapshot')):
                self.assertEqual(delegated.get('/admin/studio').status_code,403)
            self.assertNotIn('href="/admin/studio"',delegated.get('/admin/jeux').text)
        finally:
            with db_connection() as conn:conn.execute('DELETE FROM admin_accounts WHERE id=?',(aid,))

    def test_admin_snapshot_scope_filters_and_no_writes(self):
        c=self.admin()
        with c.session_transaction() as state:sid=state.sid; csrf=state['admin_csrf']
        for path in ('/admin','/admin/jeux'):
            existing=c.get(path);self.assertEqual(existing.status_code,200)
            self.assertIn('href="/admin/studio"',existing.text)
        r,ctx=self.private_page(c)
        with c.session_transaction() as state:
            self.assertEqual(state.sid,sid);self.assertEqual(state['admin_csrf'],csrf)
        for path in ('/studio','/studio/createur'):
            self.assertNotIn('href="/admin/studio"',c.get(path).text)
        snapshot,baseline=portal.read_inventory();self.assertIsNotNone(snapshot)
        self.assertEqual(ctx['summary']['inventory_count'],len(snapshot));self.assertEqual(ctx['summary']['baseline_documented'],baseline)
        self.assertEqual(ctx['summary']['published'],len(APPROVED));self.assertEqual(ctx['summary']['registered_in_inventory'],len(set(snapshot)&set(APPROVED)))
        self.assertEqual(ctx['summary']['quarantine'],len(set(snapshot)-set(APPROVED)))
        self.assertEqual(ctx['summary']['inventory_disagreements'],0)
        self.assertEqual({x['slug'] for x in ctx['inventory']},set(APPROVED)|set(snapshot))
        self.assertIn('href="/admin/studio"',r.text)
        self.assertTrue(all(x['manifest_sha256']==APPROVED[x['slug']] for x in ctx['inventory'] if x['slug'] in APPROVED))
        self.assertEqual(c.post('/admin/studio',data={'action':'publish'}).status_code,405)
        _,ctx=self.private_page(c,q='depeches codees',status='registered');self.assertEqual([x['slug'] for x in ctx['inventory']],['depeches-codees'])
        _,ctx=self.private_page(c,status='quarantine');self.assertEqual(ctx['matches'],len(set(snapshot)-set(APPROVED)))

    def test_synthetic_quarantine_divergence_and_unavailable_fail_closed(self):
        c=self.admin();data=json.loads(portal.INVENTORY_FILE.read_text());data['candidates'].append(dict(slug='fixture-quarantine',title='Candidat de test privé',category='logique',design_id='fixture-distinct',origin='original',bytes=13,package_sha256='1'*64,status='preflight-only',publication_allowed=False));data['candidate_count']+=1
        data['candidates'][0]['package_sha256']='0'*64
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'inventory.json';path.write_text(json.dumps(data))
            with patch.object(portal,'INVENTORY_FILE',path):
                _,ctx=self.private_page(c,status='quarantine')
                q=next(x for x in ctx['inventory'] if x['slug']=='fixture-quarantine')
                self.assertIsNone(q['detail_url']);self.assertIsNone(q['manifest_sha256']);self.assertEqual(q['release'],'quarantine')
                _,registered=self.private_page(c,status='registered');self.assertEqual(registered['summary']['inventory_disagreements'],1)
                self.assertTrue(any(x['preflight_status']=='Rapport divergent du manifeste épinglé' for x in registered['inventory']))
                public,_=self.public_page(self.client());self.assertNotIn('Candidat de test privé',public.text);self.assertNotIn('fixture-quarantine',public.text)
                path.write_text('{broken')
                _,unavailable=self.private_page(c)
                self.assertFalse(unavailable['inventory_ok']);self.assertIsNone(unavailable['summary']['inventory_count']);self.assertIsNone(unavailable['summary']['quarantine'])
                self.assertEqual(unavailable['matches'],len(APPROVED));self.assertTrue(all(x['release']=='registry-only' for x in unavailable['inventory']))
            with patch.object(portal,'INVENTORY_FILE',Path(folder)/'missing.json'):
                self.assertEqual(portal.read_inventory(),(None,None))

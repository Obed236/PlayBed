"""Studio read-only portal: real Flask requests, local metadata fixtures only."""
from contextlib import contextmanager
from html import unescape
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

    def private_page(self,c,**query):
        with rendered() as pages:r=c.get('/admin/studio',query_string=query)
        self.assertEqual(r.status_code,200);self.assertEqual(pages[-1][0],'admin/studio.html')
        self.assertIn('no-store',r.headers['Cache-Control']);self.assertIn('noindex',r.headers['X-Robots-Tag'])
        return r,pages[-1][1]

    def assert_hidden(self,c):
        for path in ('/studio','/studio/createur','/createur','/studio?tab=catalogue'):
            with patch.object(portal,'read_inventory',side_effect=AssertionError('Public route must never read quarantine')):
                r=c.get(path)
            self.assertEqual(r.status_code,404,path)
            self.assertIn('no-store',r.headers['Cache-Control']);self.assertIn('noindex',r.headers['X-Robots-Tag'])
            self.assertNotIn('/admin',r.text);self.assertNotIn('Location',r.headers)
        for path in ('/','/jeux','/a-propos','/plan-du-site','/jeux/courrier-des-iles'):
            r=c.get(path)
            self.assertEqual(r.status_code,200,path)
            self.assertIsNone(re.search(r'href=["\x27](?:https://playbed.fr)?/(?:admin(?:/|["\x27])|studio(?:/|[?"\x27])|createur(?:/|[?"\x27]))',r.text),path)
            self.assertNotIn('/studio/createur#person',r.text)
            self.assertNotIn('data-studio-catalogue',r.text)
            self.assertNotIn('--compare-existing',r.text);self.assertNotIn('--require-candidate',r.text)

    def test_public_hidden_and_no_guest_bootstrap(self):
        c=self.client();self.assert_hidden(c)
        with c.session_transaction() as state:self.assertNotIn('guest_token',state);self.assertNotIn('handle',state)
        self.assertEqual(c.get('/studio/games/courrier-des-iles/index.html').status_code,404)
        for path in ('/admin/studio','/admin/studio?tab=catalogue','/admin/studio/createur'):
            r=c.get(path);self.assertEqual(r.status_code,302);self.assertTrue(r.location.startswith('/admin/login'));self.assertIn('no-store',r.headers['Cache-Control'])
        # A regular player account must not act as an administrator.
        name='ordinary'+secrets.token_hex(4)
        c.get('/compte')
        with c.session_transaction() as state:token=state['social_token']
        response=c.post('/compte/acces',data={'mode':'register','handle':name,'password':'fictitious-player-password','token':token})
        self.assertEqual(response.status_code,200)
        with c.session_transaction() as state:self.assertEqual(state.get('handle'),'@'+name)
        self.assert_hidden(c)
        for path in ('/admin/studio','/admin/studio/createur'):
            self.assertEqual(c.get(path).status_code,302)

    def test_private_registry_metadata_and_filters(self):
        c=self.admin();r,ctx=self.private_page(c)
        with app.test_request_context('/'):
            rows=portal.public_originals(games)
            total=len((set(games)-set(ARCHIVED_DRILLS))|set(party_library()))
        slugs={row['slug'] for row in rows};self.assertEqual(slugs,set(APPROVED));self.assertEqual(len(rows),len(slugs))
        self.assertEqual(ctx['summary']['published'],len(APPROVED));self.assertEqual(ctx['summary']['total_public'],total)
        for row in rows:
            self.assertEqual(row['title'],MANIFESTS[row['slug']]['title'])
            self.assertEqual(row['play_url'],'/start/'+row['slug']);self.assertEqual(row['detail_url'],'/jeux/'+row['slug'])
            self.assertIn(row['detail_url'],r.text)
        self.assertTrue(any(doc['command'] for doc in ctx['docs']))
        _,ctx=self.private_page(c,q='depeches codees');self.assertEqual([x['slug'] for x in ctx['inventory']],['depeches-codees'])
        _,ctx=self.private_page(c,category='Lettres');self.assertTrue(ctx['inventory']);self.assertTrue(all(x['category']=='Lettres' for x in ctx['inventory']))
        _,ctx=self.private_page(c,q='zzzz-inexistant-qa');self.assertEqual(ctx['matches'],0)
        _,ctx=self.private_page(c,status='invalide',category='invalide');self.assertEqual(ctx['matches'],len(APPROVED))

    def test_sdk_help_is_current_read_only_documentation(self):
        c=self.admin()
        with patch('studio.pipeline.inventory',side_effect=AssertionError('Help must not execute preflight')), \
             patch('sdk.scaffold.create_scaffold',side_effect=AssertionError('Help must not execute scaffold')):
            r,ctx=self.private_page(c)
        docs={doc['label']:doc for doc in ctx['docs']}
        create=docs['Créer un prototype']
        self.assertIn('mkdir -p builds',create['command']);self.assertIn('--author "Prénom Nom"',create['command'])
        self.assertIn('nom réel',create['description']);self.assertIn('champ auteur reste vide',create['description'])
        manifest=docs['Renseigner le manifeste'];self.assertIsNone(manifest['command'])
        for field in ('objective','rules','controls','origin.author','origin.rights_note','commence vide','ne prouve pas les droits'):
            self.assertIn(field,manifest['description'])
        self.assertLess(list(docs).index('Renseigner le manifeste'),list(docs).index('Sceller les fichiers'))
        preflight=docs['Prévalider un nouveau paquet']
        self.assertEqual(preflight['command'],'python -m studio.pipeline --games builds --compare-existing --require-candidate')
        for detail in ('facultatives','studio/games','sélection vide','sans modifier l’inventaire','ni autoriser une publication'):
            self.assertIn(detail,preflight['description'])
        revision=docs['Réviser un titre existant (alternative)']
        self.assertEqual(revision['command'],'python -m studio.pipeline')
        self.assertIn('sans --compare-existing',revision['description']);self.assertIn('Ne pas remplacer',revision['description'])
        sdk=unescape(r.text.split('id="studio-sdk"',1)[1])
        for doc in (create,manifest,preflight,revision):
            self.assertIn(doc['description'],sdk)
            if doc['command']:self.assertIn(doc['command'],sdk)
        self.assertNotIn('<form',sdk);self.assertNotIn('<button',sdk)
        self.assertEqual(c.post('/admin/studio',data={'command':preflight['command']}).status_code,405)
        unauthorized=self.client().get('/admin/studio')
        self.assertEqual(unauthorized.status_code,302);self.assertNotIn('--compare-existing',unauthorized.text)

    def test_creator_private_and_sitemap_excluded(self):
        c=self.admin();self.assert_hidden(c)
        with c.session_transaction() as state:sid=state.sid; csrf=state['admin_csrf']
        page=c.get('/admin/studio/createur');self.assertEqual(page.status_code,200)
        self.assertIn('Fondateur de PlayBed',page.text)
        self.assertIn('Responsabilités du fondateur',page.text)
        self.assertIn('<title>Fondateur | PlayBed Studio · PlayBed</title>',page.text)
        self.assertIn('aria-current="page">Fondateur</a>',page.text)
        self.assertIn('sa biographie publique approuvée apparaît également.',page.text)
        for path in ('/admin/studio','/admin/studio?tab=catalogue'):
            nav=c.get(path)
            self.assertEqual(nav.status_code,200)
            self.assertIn('href="/admin/studio/createur">Fondateur</a>',nav.text)
            self.assertNotIn('href="/admin/studio/createur">Créateur</a>',nav.text)
        self.assertIn('Présentation privée',page.text)
        self.assertIn('href="/admin/studio?tab=catalogue"',page.text)
        # No profile picture, personal details, external profile links or JSON-LD.
        self.assertNotIn('application/ld+json',page.text)
        self.assertNotIn('href="/studio',page.text)
        content=page.text.split('<main class="main">',1)[1].split('</main>',1)[0]
        self.assertNotIn('<img',content)
        self.assertNotRegex(content,r'href=["\x27]https?://')
        self.assertNotIn('/portrait',content)
        self.assertIn('no-store',page.headers['Cache-Control']);self.assertIn('noindex',page.headers['X-Robots-Tag'])
        self.assertFalse(any(rule.endpoint=='admin_creator_portrait' for rule in app.url_map.iter_rules()))
        self.assertEqual(c.get('/admin/studio/createur/portrait').status_code,404)
        self.assertFalse(any(Path(app.root_path,'data').glob('*.jpg')))
        with c.session_transaction() as state:self.assertEqual(state.sid,sid);self.assertEqual(state['admin_csrf'],csrf)
        self.assertEqual(c.post('/admin/studio/createur').status_code,400)
        root=ET.fromstring(c.get('/sitemap.xml').data);urls=[e.text for e in root.findall('.//{*}loc')]
        self.assertEqual(len(urls),len(set(urls)))
        self.assertFalse(any('/studio' in url or '/createur' in url or '/admin' in url for url in urls))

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
                self.assertEqual(delegated.get('/admin/studio?tab=catalogue').status_code,403)
                self.assertEqual(delegated.get('/admin/studio/createur').status_code,403)
                self.assertEqual(delegated.post('/admin/studio/createur',data={'display_label':'Fixture','bio':'Fixture'}).status_code,403)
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
                public=self.client().get('/studio');self.assertEqual(public.status_code,404);self.assertNotIn('Candidat de test privé',public.text);self.assertNotIn('fixture-quarantine',public.text)
                path.write_text('{broken')
                _,unavailable=self.private_page(c)
                self.assertFalse(unavailable['inventory_ok']);self.assertIsNone(unavailable['summary']['inventory_count']);self.assertIsNone(unavailable['summary']['quarantine'])
                self.assertEqual(unavailable['matches'],len(APPROVED));self.assertTrue(all(x['release']=='registry-only' for x in unavailable['inventory']))
            with patch.object(portal,'INVENTORY_FILE',Path(folder)/'missing.json'):
                self.assertEqual(portal.read_inventory(),(None,None))

    def test_complete_catalogue_metadata_permissions_and_filters(self):
        from identity_policy import guest_game_allowed
        from party import GUEST_GAMES
        from studio import catalogue
        visitor=self.client()
        with patch.object(catalogue,'catalogue_rows',side_effect=AssertionError('Forbidden inventory read')):
            self.assertEqual(visitor.get('/admin/studio?tab=catalogue').status_code,302)
        c=self.admin()
        with c.session_transaction() as state:sid=state.sid; csrf=state['admin_csrf']
        def page(**query):
            with rendered() as pages:
                r=c.get('/admin/studio',query_string={'tab':'catalogue',**query})
            self.assertEqual(r.status_code,200)
            self.assertEqual(pages[-1][0],'admin/studio_catalogue.html')
            self.assertIn('no-store',r.headers['Cache-Control']);self.assertIn('noindex',r.headers['X-Robots-Tag'])
            return r,pages[-1][1]
        # Catalogue is independent of private preflight snapshots; never loads them.
        with patch.object(portal,'read_inventory',side_effect=AssertionError('Unnecessary snapshot read')):
            r,ctx=page()
        with app.test_request_context('/'):
            party=party_library()
            expected_direct={slug for slug in games if guest_game_allowed('start_game',slug)}
        public,archive=ctx['sections'][0][2],ctx['sections'][1][2]
        self.assertEqual({row['slug'] for row in public},(set(games)-set(ARCHIVED_DRILLS))|set(party))
        self.assertEqual({row['slug'] for row in archive},set(ARCHIVED_DRILLS))
        allrows=public+archive
        self.assertEqual(len(allrows),len(set(row['slug'] for row in allrows)))
        self.assertEqual({row['slug'] for row in public if row['collection']=='original'},set(APPROVED))
        self.assertEqual({row['slug'] for row in public if row['access']=='invitation'},set())
        self.assertEqual({row['slug'] for row in public if row['access']=='account'},set())
        self.assertEqual({row['slug'] for row in public if row['access']=='direct'}, {row['slug'] for row in public})
        self.assertEqual(ctx['summary']['direct'],100+len(APPROVED))
        self.assertEqual(ctx['summary']['archive_direct'],6)
        self.assertEqual(ctx['summary']['invitation'],0)
        self.assertEqual(ctx['summary']['account'],0)
        self.assertIn('Mode en ligne accessible sans compte.',r.text)
        self.assertNotIn('Mode en ligne réservé aux comptes.',r.text)
        self.assertEqual({row['slug'] for row in allrows if row['access']=='direct'},expected_direct|{'party-'+slug for slug in GUEST_GAMES})
        self.assertEqual(ctx['summary']['public'],len(public));self.assertEqual(ctx['summary']['archive'],len(archive))
        self.assertEqual(ctx['summary']['direct']+ctx['summary']['invitation']+ctx['summary']['account'],len(public))
        for row in allrows:
            meta=games.get(row['slug']) or party[row['slug']]
            self.assertEqual((row['title'],row['category'],row['modes']),(meta['name'],meta['tag'],tuple(meta['modes'])))
            if row['slug'] in party:self.assertEqual(row['state'],'unmanaged')
        self.assertEqual(set(re.findall(r'data-studio-catalogue="([^"]+)"',r.text)),{row['slug'] for row in allrows})
        for query,predicate in [({'collection':'archive'},lambda row:row['collection']=='archive'),
                                ({'access':'invitation'},lambda row:row['access']=='invitation'),
                                ({'mode':'local'},lambda row:'local' in row['modes']),
                                ({'collection':'party','mode':'online','access':'account','state':'unmanaged'},lambda row:row['collection']=='party' and 'online' in row['modes'] and row['access']=='account'),
                                ({'q':'depeches codees'},lambda row:row['slug']=='depeches-codees'),
                                ({'q':'absent-fictif-qa'},lambda row:False),
                                ({'category':'not-a-category','mode':'invalid','collection':'invalid','state':'invalid','access':'invalid'},lambda row:True)]:
            _,filtered=page(**query)
            self.assertEqual({row['slug'] for _,_,rows in filtered['sections'] for row in rows},{row['slug'] for row in allrows if predicate(row)})
            self.assertEqual(filtered['summary'],ctx['summary'])
        with c.session_transaction() as state:self.assertEqual(state.sid,sid);self.assertEqual(state['admin_csrf'],csrf)
        self.assertEqual(c.post('/admin/studio?tab=catalogue',data={'action':'publish'}).status_code,405)
        self.assertNotIn('data-studio-catalogue',visitor.get('/studio?tab=catalogue').text)

    def test_complete_catalogue_observes_admin_setting_without_mutation(self):
        c=self.admin()
        key='game_enabled:memory'
        with db_connection() as conn:
            before=conn.execute('SELECT value,updated_at FROM admin_settings WHERE key=?',(key,)).fetchone()
            conn.execute('DELETE FROM admin_settings WHERE key=?',(key,))
            conn.execute('INSERT INTO admin_settings(key,value,updated_at) VALUES (?,?,?)',(key,'0','2026-01-01'))
        try:
            with rendered() as pages:r=c.get('/admin/studio?tab=catalogue&state=disabled')
            self.assertEqual(r.status_code,200)
            rows=[row for _,_,section in pages[-1][1]['sections'] for row in section]
            row=next(row for row in rows if row['slug']=='memory')
            self.assertEqual(row['state'],'disabled');self.assertEqual(row['access'],'direct')
            self.assertTrue(all(row['state']=='disabled' for row in rows))
            with db_connection() as conn:self.assertEqual(conn.execute('SELECT value FROM admin_settings WHERE key=?',(key,)).fetchone()['value'],'0')
        finally:
            with db_connection() as conn:
                conn.execute('DELETE FROM admin_settings WHERE key=?',(key,))
                if before:conn.execute('INSERT INTO admin_settings(key,value,updated_at) VALUES (?,?,?)',(key,before['value'],before['updated_at']))

    def test_complete_catalogue_reads_exact_setting_prefix(self):
        from studio import catalogue
        from types import SimpleNamespace
        # The old LIKE pattern matched these near-prefix sentinels in SQLite.
        # Inspect actual query results, not just projected rows or HTML.
        expected = "game_enabled:memory"
        rejected = ("gameXenabled:memory", "GAME_ENABLED:memory", "game_enabledXmemory")
        keys = (expected, *rejected)
        previous = {}
        with db_connection() as conn:
            for key in keys:
                previous[key] = conn.execute(
                    "SELECT value,updated_at FROM admin_settings WHERE key=?", (key,)
                ).fetchone()
                conn.execute("DELETE FROM admin_settings WHERE key=?", (key,))
                conn.execute("INSERT INTO admin_settings(key,value,updated_at) VALUES (?,?,?)",
                             (key, "0", "2026-01-01"))

        queries, returned_keys = [], []

        @contextmanager
        def observed_connection():
            with db_connection() as conn:
                def execute(sql, params):
                    queries.append((sql, params))
                    records = conn.execute(sql, params).fetchall()
                    returned_keys.extend(record["key"] for record in records)
                    return SimpleNamespace(fetchall=lambda: records)
                yield SimpleNamespace(execute=execute)

        try:
            self.assertEqual(len("game_enabled:"), 13)
            with app.test_request_context("/admin/studio?tab=catalogue"):
                with patch.object(catalogue, "db_connection", observed_connection):
                    rows = catalogue.catalogue_rows(games)
            self.assertEqual(queries, [
                ("SELECT key,value FROM admin_settings WHERE substr(key,1,13)=?", ("game_enabled:",))
            ])
            self.assertIn(expected, returned_keys)
            self.assertTrue(all(key.startswith("game_enabled:") for key in returned_keys))
            self.assertTrue(set(rejected).isdisjoint(returned_keys))
            self.assertEqual(next(row for row in rows if row["slug"] == "memory")["state"], "disabled")
        finally:
            with db_connection() as conn:
                for key in keys:
                    conn.execute("DELETE FROM admin_settings WHERE key=?", (key,))
                    if previous[key]:
                        conn.execute("INSERT INTO admin_settings(key,value,updated_at) VALUES (?,?,?)",
                                     (key, previous[key]["value"], previous[key]["updated_at"]))

    def test_optional_private_creator_text_and_authorization(self):
        from studio import creator_profile
        from werkzeug.datastructures import MultiDict
        with db_connection() as conn:
            self.assertIsNone(conn.execute('SELECT id FROM studio_creator_profile WHERE id=1').fetchone())
        c=self.admin(); visitor=self.client()
        label='Atelier fictif QA'; bio='Texte de test <script>fixture()</script> & accents é.'
        try:
            empty=c.get('/admin/studio/createur');self.assertEqual(empty.status_code,200)
            self.assertIn('name="display_label" maxlength="64" value=""',empty.text)
            with c.session_transaction() as state:token=state['admin_csrf'];sid=state.sid;username=state['playbed_admin']
            data={'csrf_token':token,'display_label':label,'bio':bio}
            # Unauthorized writes never reach the table. Origin and CSRF stay enforced.
            self.assertEqual(visitor.post('/admin/studio/createur',data=data).status_code,302)
            self.assertEqual(c.post('/admin/studio/createur',data={**data,'csrf_token':'bad-token'}).status_code,400)
            self.assertEqual(c.post('/admin/studio/createur',data=data,headers={'Origin':'https://example.invalid'}).status_code,403)
            self.assertEqual(creator_profile.read_profile(),{'display_label':'','bio':''})
            good=c.post('/admin/studio/createur',data=data)
            self.assertEqual(good.status_code,303);self.assertEqual(good.location,'/admin/studio/createur')
            self.assertIn('no-store',good.headers['Cache-Control'])
            saved=c.get(good.location);self.assertEqual(saved.status_code,200)
            self.assertIn(label,saved.text);self.assertIn('&lt;script&gt;fixture()&lt;/script&gt;',saved.text);self.assertNotIn('<script>fixture()</script>',saved.text)
            self.assertIn('Présentation enregistrée.',saved.text)
            self.assertIn('no-store',saved.headers['Cache-Control']);self.assertIn('noindex',saved.headers['X-Robots-Tag'])
            self.assertNotIn('Présentation enregistrée.',c.get(good.location).text)
            self.assertNotIn('Présentation enregistrée.',c.get(good.location+'?saved=1').text)
            self.assertEqual(creator_profile.read_profile(),{'display_label':label,'bio':bio})
            # Reopen through another authorized admin browser, not a player identity.
            other=self.client();other.get('/admin/login')
            with other.session_transaction() as state:login_token=state['admin_login_token']
            self.assertEqual(other.post('/admin/login',data={'username':username,'password':'fictitious-studio-admin-password','login_token':login_token}).status_code,302)
            self.assertIn(label,other.get(good.location).text)
            for path in ('/','/jeux','/a-propos','/studio','/studio/createur','/createur','/admin/studio','/admin/studio?tab=catalogue','/admin/parametres','/admin/journal'):
                for client in (visitor,other):
                    if path.startswith('/admin') and client is visitor:continue
                    result=client.get(path);self.assertNotIn(label,result.text);self.assertNotIn('fixture()',result.text)
            # Rejected payloads never corrupt stored values, no extra fields, duplicate inputs or active links.
            for bad in ({**data,'bio':'x'*501},{**data,'display_label':'x'*65},{**data,'display_label':'bad\nline'},
                        {**data,'bio':'https://example.invalid'},{**data,'bio':'a\u0000b'}, {**data,'profile_url':'fixture'},
                        {'csrf_token':token,'bio':'fixture'},
                        MultiDict(list(data.items())+[('bio','duplicate')])):
                r=c.post('/admin/studio/createur',data=bad);self.assertEqual(r.status_code,400)
                self.assertEqual(creator_profile.read_profile(),{'display_label':label,'bio':bio})
            with c.session_transaction() as state:self.assertEqual(state.sid,sid);self.assertEqual(state['admin_csrf'],token)
            # An intentional empty submission removes the active row, including repeated deletes.
            for _ in range(2):
                result=c.post('/admin/studio/createur',data={'csrf_token':token,'display_label':'','bio':''})
                self.assertEqual(result.status_code,303)
            with db_connection() as conn:self.assertIsNone(conn.execute('SELECT id FROM studio_creator_profile WHERE id=1').fetchone())
            self.assertNotIn(label,other.get(good.location).text)
        finally:
            with db_connection() as conn:conn.execute('DELETE FROM studio_creator_profile WHERE id=1')

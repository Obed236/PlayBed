"""Explicit founder credit, isolated from the private creator profile."""
import secrets
import unittest
from unittest.mock import patch
from werkzeug.datastructures import MultiDict
from werkzeug.security import generate_password_hash
import test_studio_portal as portal_tests
from database import db_connection
from studio import founder_credit


class FounderCreditTests(unittest.TestCase):
    serial = 80
    client = portal_tests.StudioPortalTests.client
    admin = portal_tests.StudioPortalTests.admin
    path = '/admin/studio/createur/credit'
    creator = '/admin/studio/createur'

    def setUp(self):
        def clean():
            with db_connection() as conn:
                conn.execute('DELETE FROM studio_founder_credit WHERE id=1')
                conn.execute('DELETE FROM studio_creator_profile WHERE id=1')
        clean(); self.addCleanup(clean)
        env = patch.dict('os.environ', PLAYBED_FOUNDER_DISPLAY_NAME='')
        env.start(); self.addCleanup(env.stop)

    def form(self, client, name='', visibility='private'):
        with client.session_transaction() as state:
            token = state['admin_csrf']
        return {'csrf_token': token, 'credit_display_name': name, 'credit_visibility': visibility}

    def assert_public(self, client, name=None):
        page=client.get('/a-propos')
        self.assertEqual(page.status_code,200)
        self.assertIn('no-store',page.headers['Cache-Control'])
        if name is None:
            self.assertNotIn('id="founder-credit"',page.text)
        else:
            self.assertIn(f'<strong>{name}</strong>, fondateur de PlayBed et de PlayBed Studio.',page.text)
            self.assertEqual(page.text.count('id="founder-credit"'),1)
        self.assertNotIn('data-studio-catalogue',page.text)
        self.assertNotIn('href="/studio',page.text)
        self.assertNotIn('href="/createur',page.text)
        self.assertNotIn('href="/admin',page.text)
        for path in ('/studio','/studio/createur','/createur'):
            self.assertEqual(client.get(path).status_code,404)
        return page

    def ordinary_account(self):
        c=self.client();c.get('/compte')
        with c.session_transaction() as state:token=state['social_token']
        self.assertEqual(c.post('/compte/acces',data={'mode':'register','handle':'founderqa'+secrets.token_hex(3),'password':'fictitious-password','token':token}).status_code,200)
        return c

    def test_explicit_publish_withdraw_and_private_profile_separation(self):
        visitor=self.client(); admin=self.admin(); ordinary=self.ordinary_account()
        for c in (visitor,ordinary,admin):self.assert_public(c)
        self.assertEqual(admin.get(self.path).status_code,405)
        name='Fondateur Fictif Étoile';private='Document confidentiel fictif QA'
        self.assertEqual(admin.post(self.creator,data={'csrf_token':self.form(admin)['csrf_token'],'display_label':'Nom privé fictif','bio':private}).status_code,303)
        hidden=self.form(admin,name,'private')
        self.assertEqual(admin.post(self.path,data=hidden).status_code,303)
        self.assertEqual(founder_credit.read_credit(),{'display_name':name,'published':False})
        for c in (visitor,ordinary):self.assert_public(c)
        published=admin.post(self.path,data=self.form(admin,name,'public'))
        self.assertEqual(published.status_code,303);self.assertEqual(published.location,self.creator)
        self.assertIn('no-store',published.headers['Cache-Control'])
        self.assertIn('Crédit fondateur enregistré.',admin.get(self.creator).text)
        for c in (visitor,ordinary,admin):
            page=self.assert_public(c,name)
            self.assertNotIn(private,page.text);self.assertNotIn('Nom privé fictif',page.text)
            for path in ('/','/jeux','/sitemap.xml','/manifest.webmanifest','/service-worker.js','/studio','/studio/createur','/createur'):
                self.assertNotIn(name,c.get(path).text,path)
        self.assertEqual(admin.post(self.path,data=hidden).status_code,303)
        for c in (visitor,ordinary,admin):self.assert_public(c)
        self.assertIn(name,admin.get(self.creator).text)
        self.assertEqual(admin.post(self.path,data=self.form(admin)).status_code,303)
        with db_connection() as conn:
            row=conn.execute('SELECT display_name,published FROM studio_founder_credit WHERE id=1').fetchone()
            self.assertEqual((row['display_name'],row['published']),('',0))
            self.assertEqual(conn.execute('SELECT bio FROM studio_creator_profile WHERE id=1').fetchone()['bio'],private)
        self.assertNotIn(name,admin.get(self.creator).text)

    def test_env_first_activation_and_never_republishes_after_admin_choice(self):
        admin=self.admin(); visitor=self.client()
        with patch.dict('os.environ', PLAYBED_FOUNDER_DISPLAY_NAME='Étoile Fictive Initiale'):
            self.assert_public(visitor,'Étoile Fictive Initiale')
            self.assertEqual(founder_credit.read_credit(),{'display_name':'Étoile Fictive Initiale','published':True})
            with db_connection() as conn:self.assertIsNone(conn.execute('SELECT id FROM studio_founder_credit WHERE id=1').fetchone())
            self.assertEqual(admin.post(self.path,data=self.form(admin)).status_code,303)
            self.assert_public(visitor)
        with patch.dict('os.environ',PLAYBED_FOUNDER_DISPLAY_NAME='Autre Étoile Fictive'):
            self.assert_public(self.client())
            self.assertEqual(admin.post(self.path,data=self.form(admin,'Choix Fictif','public')).status_code,303)
            self.assert_public(self.client(),'Choix Fictif')
            self.assertEqual(admin.post(self.path,data=self.form(admin,'Choix Fictif','private')).status_code,303)
            self.assert_public(self.client())
        with db_connection() as conn:conn.execute('DELETE FROM studio_founder_credit WHERE id=1')
        with patch.dict('os.environ',PLAYBED_FOUNDER_DISPLAY_NAME='<script>never()</script>'):
            self.assert_public(self.client());self.assertNotIn('never()',admin.get(self.creator).text)
        with patch('studio.founder_credit.db_connection',side_effect=RuntimeError('synthetic unavailable')):
            self.assert_public(self.client())

    def test_authorization_and_invalid_inputs_preserve_previous_choice(self):
        admin=self.admin(); visitor=self.client(); ordinary=self.ordinary_account()
        valid=self.form(admin,'Nom de Test','public')
        self.assertEqual(admin.post(self.path,data=valid).status_code,303)
        for c in (visitor,ordinary):self.assertEqual(c.post(self.path,data=valid).status_code,302)
        name='credqa'+secrets.token_hex(3);aid=secrets.token_hex(16);password='fictitious-delegated-password'
        with db_connection() as conn:
            conn.execute('INSERT INTO admin_accounts(id,username,email,password_hash,role,permissions_json,active,created_by,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?)',
                         (aid,name,name+'@example.invalid',generate_password_hash(password),'admin','["games","settings"]',1,'fixture','2026-01-01','2026-01-01'))
        try:
            delegated=self.client();delegated.get('/admin/login')
            with delegated.session_transaction() as state:token=state['admin_login_token']
            self.assertEqual(delegated.post('/admin/login',data={'username':name,'password':password,'login_token':token}).status_code,302)
            self.assertEqual(delegated.get(self.creator).status_code,403)
            self.assertEqual(delegated.post(self.path,data=self.form(delegated,'Autre Test','public')).status_code,403)
        finally:
            with db_connection() as conn:conn.execute('DELETE FROM admin_accounts WHERE id=?',(aid,))
        invalid=[{**valid,'csrf_token':'bad'}, {**valid,'credit_display_name':'<img onerror=alert(1)>'},
                 {**valid,'credit_display_name':'contact@example.invalid'}, {**valid,'credit_display_name':'www.example.invalid'},
                 {**valid,'credit_display_name':'https://example.invalid'}, {**valid,'credit_display_name':'A\nB'},
                 {**valid,'credit_display_name':'A\u202eB'}, {**valid,'credit_display_name':'x'*65},
                 {**valid,'credit_display_name':''}, {**valid,'credit_visibility':'unexpected'}, {**valid,'bio':'test'},
                 MultiDict(list(valid.items())+[('credit_visibility','private')])]
        for payload in invalid:
            r=admin.post(self.path,data=payload);self.assertEqual(r.status_code,400)
            self.assertNotIn('<img onerror=alert(1)>',r.text)
            self.assertEqual(founder_credit.read_credit(),{'display_name':'Nom de Test','published':True})
        self.assertEqual(admin.post(self.path,data=valid,headers={'Origin':'https://example.invalid'}).status_code,403)
        self.assert_public(visitor,'Nom de Test')
        # A normal apostrophe is accepted but escaped in the rendered public HTML.
        self.assertEqual(admin.post(self.path,data=self.form(admin,"Étoile d'Atelier",'public')).status_code,303)
        self.assert_public(visitor,'Étoile d&#39;Atelier')

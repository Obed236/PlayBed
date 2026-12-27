"""Route-specific navigation semantics and the actual swipe script."""
from html.parser import HTMLParser
from pathlib import Path
import subprocess
import unittest
import test_playbed

app = test_playbed.app.app


class Tabs(HTMLParser):
    def __init__(self):
        super().__init__()
        self.desktop = []
        self.mobile = []

    def handle_starttag(self, tag, attrs):
        if tag != 'a':
            return
        attrs = dict(attrs)
        classes = attrs.get('class', '').split()
        if 'pb-mobile-link' in classes:
            self.mobile.append(attrs)
        elif 'pb-nav-link' in classes or 'pb-profile-link' in classes:
            self.desktop.append(attrs)


class MobileNavigationTests(unittest.TestCase):
    def check_tabs(self, response, href=None, current=None, count=5):
        self.assertEqual(response.status_code, 200, response.request.path)
        tabs = Tabs()
        tabs.feed(response.text)
        for group in (tabs.desktop, tabs.mobile):
            self.assertEqual(len(group), count)
            active = [a for a in group if 'is-active' in a['class'].split()]
            semantics = [a for a in group if 'aria-current' in a]
            self.assertEqual(active, semantics)
            if href is None:
                self.assertEqual(active, [])
            else:
                self.assertEqual([(a['href'], a['aria-current']) for a in active], [(href, current)])

    def test_public_and_authenticated_route_tabs(self):
        client = app.test_client()
        client.environ_base['REMOTE_ADDR'] = '192.0.2.178'
        for path, href, current in (
            ('/', '/', 'page'), ('/jeux', '/jeux', 'page'),
            ('/jeux/action-verite', '/jeux', 'location'), ('/jeux/imposteur', '/jeux', 'location'),
            ('/jeux/ludo', '/jeux', 'location'), ('/classement', '/classement', 'page'),
            ('/classement/periode/jour', '/classement', 'location'),
            ('/compte', '/profil', 'location'), ('/contact', None, None),
        ):
            with self.subTest(path=path):
                self.check_tabs(client.get(path), href, current)
        with client.session_transaction() as state:
            token = state['social_token']
        auth = client.post('/compte/acces', data=dict(token=token, mode='register', handle='mobnavqa', password='Local-fictional-nav-only'))
        self.assertEqual(auth.status_code, 200)
        for path, href, current in (
            ('/salles', '/salles', 'page'), ('/profil', '/profil', 'page'),
            ('/party', '/salles', 'location'), ('/imposteur', '/salles', 'location'),
            ('/action-verite', '/salles', 'location'), ('/action-verite/local', '/salles', 'location'),
            ('/affronter', '/salles', 'location'), ('/start/pom', '/jeux', 'location'),
        ):
            with self.subTest(path=path):
                self.check_tabs(client.get(path, follow_redirects=True), href, current)
        for create, data in (
            ('/party/create', {'game':'bingo'}),
            ('/action-verite/classe/creer', {'name':'Nav QA','age':24}),
            ('/imposteur/creer', {'visibility':'private','max_players':3,'impostor_count':1}),
        ):
            with self.subTest(create=create):
                with client.session_transaction() as state:
                    csrf=state["party_csrf"]
                created=client.post(create,data={**data,"party_token":csrf})
                self.assertEqual(created.status_code,302)
                self.assertTrue(created.location.startswith(create.rsplit('/',1)[0]+'/'))
                self.check_tabs(client.get(created.location), '/salles', 'location')
        # Ludo's immersive screen must still have no global navigation.
        self.check_tabs(client.get('/ludo'), count=0)

    def test_swipe_handler(self):
        subprocess.run(['node',str(Path(__file__).with_name('navigation_swipe_dom.cjs'))],check=True,timeout=15)

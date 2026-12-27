"""Public layout vs actual game and room surfaces; all data is fictitious."""
import secrets
import unittest
import test_playbed
from guest_discovery_fixture import enter_chosen_guest

app=test_playbed.app.app


class SessionLayoutTests(unittest.TestCase):
    def assert_room_shell(self, page):
        self.assertEqual(page.status_code,200)
        self.assertIn('pb-session-page',page.text)
        self.assertIn('class="pb-header-shell"',page.text)
        self.assertIn('class="pb-mobile-nav"',page.text)
        self.assertNotIn('<footer class="pb-site-footer">',page.text)

    def test_compact_room_shell_and_public_navigation(self):
        client=app.test_client()
        client.environ_base['REMOTE_ADDR']='192.0.2.218'
        alias='layout'+secrets.token_hex(4)
        for path in ('/','/jeux','/compte','/guides/jouer-a-playbed-party'):
            page=client.get(path)
            self.assertEqual(page.status_code,200)
            self.assertIn('<footer class="pb-site-footer">',page.text)
            self.assertNotIn('pb-session-page',page.text)
        self.assertEqual(enter_chosen_guest(self,client,'/salles',alias).status_code,200)
        with client.session_transaction() as state:
            csrf=state['party_csrf']
        for route,data in (
            ('/action-verite/classe/creer',{'age':'22','content_mode':'classic'}),
            ('/party/create',{'game':'bingo'}),
            ('/imposteur/creer',{'visibility':'private','max_players':'6','impostor_count':'1'}),
        ):
            result=client.post(route,data={**data,'party_token':csrf})
            self.assertEqual(result.status_code,302,route)
            self.assert_room_shell(client.get(result.location))
        for route in ('/start/pom','/arcade/strategy/puissance4','/arcade/naval-cards/huit-americain'):
            page=client.get(route,follow_redirects=True)
            self.assertEqual(page.status_code,200)
            self.assertIn('pb-immersive-page',page.text)
            self.assertNotIn('<footer class="pb-site-footer">',page.text)
        page=client.get('/ludo')
        self.assertEqual(page.status_code,200)
        self.assertNotIn('<footer class="pb-site-footer">',page.text)
        self.assertNotIn('class="pb-mobile-nav"',page.text)

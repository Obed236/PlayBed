"""Pure game mechanics are tested in the same JavaScript used by the browser."""
import shutil
import subprocess
from pathlib import Path
import unittest


class ArcadeMechanicsTest(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "Node.js is required for JavaScript rules tests")
    def test_action_arcade_engines(self):
        subprocess.run(["node", str(Path(__file__).with_name("action_arcade_logic.cjs"))], check=True)

    def test_all_four_arcade_families_open_with_unchanged_canvas_contract(self):
        import test_playbed
        from guest_discovery_fixture import enter_chosen_guest
        client = test_playbed.app.app.test_client()
        client.environ_base['REMOTE_ADDR'] = '192.0.2.147'
        groups = {
            'action': ('aa', 'action-arcade.css', {'snake':(400,400),'casse-briques':(400,500)}),
            'more': ('ma','more-arcade.css', {'pong':(400,500),'blocs':(240,480)}),
            'sports': ('sa','sports-arcade.css', {'basket':(400,500),'air-hockey':(400,500),'runner':(600,320),'mini-golf':(400,500)}),
            'sport-classic': ('sc','sport-classics.css', {slug:(400,400 if slug in ('flechettes','penalty') else 500) for slug in ('bowling','flechettes','penalty','billard','course-auto','slalom')}),
        }
        enter_chosen_guest(self, client, '/start/snake', 'arcadepaletteqa')
        for group,(prefix,css,games) in groups.items():
            for slug,(width,height) in games.items():
                with self.subTest(slug=slug):
                    response=client.get('/start/'+slug,follow_redirects=True)
                    self.assertEqual(response.status_code,200)
                    self.assertEqual(response.request.path,f'/arcade/{group}/{slug}')
                    self.assertIn(f'/static/css/{css}',response.text)
                    self.assertIn(f'id="{prefix}Canvas" width="{width}" height="{height}"',response.text)
                    for action in ('Start','Reset','Pause','Status'):
                        self.assertIn(f'id="{prefix}{action}"',response.text)

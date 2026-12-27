"""Regression checks for classic game focus and interrupted pointer capture."""
from pathlib import Path
import subprocess
import unittest


class ClassicInputDomTests(unittest.TestCase):
    def test_controls(self):
        subprocess.run(['node',str(Path(__file__).with_name('classic_input_dom.cjs'))],check=True,timeout=30)

    def test_authenticated_2048_focusable_grid(self):
        import test_playbed
        from guest_discovery_fixture import enter_chosen_guest
        client=test_playbed.app.app.test_client()
        client.environ_base['REMOTE_ADDR']='192.0.2.239'
        guest=enter_chosen_guest(self, client, '/arcade/2048', 'classicguestqa')
        self.assertEqual(guest.status_code,200)
        self.assertIn('no-store',guest.headers['Cache-Control'])
        self.assertIn('role="grid" tabindex="0" aria-label="Grille de 2048" aria-describedby="puzzle-2048-help"',guest.text)
        self.assertIn('sélectionne la grille avec Tab',guest.text)
        with client.session_transaction() as state:
            self.assertIn('guest_token',state);self.assertNotIn('handle',state)
        self.assertEqual(client.get('/compte').status_code,200)
        with client.session_transaction() as state:token=state['social_token']
        self.assertEqual(client.post('/compte/acces',data=dict(token=token,mode='register',handle='classicinputqa',password='Local-fictitious-classic-only')).status_code,200)
        response=client.get('/arcade/2048')
        self.assertEqual(response.status_code,200)
        self.assertIn('role="grid" tabindex="0" aria-label="Grille de 2048" aria-describedby="puzzle-2048-help"',response.text)
        self.assertIn('sélectionne la grille avec Tab',response.text)
        self.assertNotIn('puzzle-2048-help',client.get('/arcade/demineur').text)

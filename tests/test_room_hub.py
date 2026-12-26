"""Hub integration with actual game endpoints and native membership controls."""
import unittest
import test_playbed
from legacy_identity_fixture import legacy_game_scenarios

app = test_playbed.app.app


class RoomHubTests(unittest.TestCase):
    def setUp(self):
        fixture = legacy_game_scenarios(app)
        fixture.__enter__()
        self.addCleanup(fixture.__exit__, None, None, None)
    def test_room_hub_native_create_join(self):
        host, guest = app.test_client(), app.test_client()
        host.environ_base['REMOTE_ADDR'] = '192.0.2.17'
        guest.environ_base['REMOTE_ADDR'] = '192.0.2.18'
        for client in (host, guest):
            page = client.get('/salles')
            self.assertEqual(page.status_code, 200)
            self.assertIn('Générer le code', page.text)
            self.assertIn('Rejoindre le salon', page.text)
            self.assertIn('no-store', page.headers['Cache-Control'])
        with host.session_transaction() as state:
            token = state['ludo_token']
        res = host.post('/ludo/create', data=dict(mode='online', capacity=2, name='HubHost', token=token))
        self.assertEqual(res.status_code, 302)
        code = res.location.rsplit('/',1)[1]
        with guest.session_transaction() as state:
            guest_token = state['ludo_token']
        res = guest.post('/ludo/join', data=dict(code=code, name='HubGuest', token=guest_token))
        self.assertEqual(res.status_code, 302)
        with host.session_transaction() as state:
            strategy_token = state['strategy_token']
        res = host.post('/api/strategy/puissance4', json=dict(action='create',mode='online',name='HubHost'), headers={'X-Strategy-Token':strategy_token})
        self.assertEqual(res.status_code,200)
        code = res.json['code']
        with guest.session_transaction() as state:
            guest_strategy = state['strategy_token']
        res = guest.post('/api/strategy/puissance4', json=dict(action='join',code=code,name='HubGuest'), headers={'X-Strategy-Token':guest_strategy})
        self.assertEqual(res.status_code,200)
        self.assertTrue(res.json['ready'])
        self.assertIn('data-resume', guest.get('/arcade/strategy/puissance4?hub=1').text)

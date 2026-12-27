"""Hub integration with actual game endpoints and native membership controls."""
import unittest
import test_playbed
from guest_discovery_fixture import enter_chosen_guest

app = test_playbed.app.app


class RoomHubTests(unittest.TestCase):
    def test_room_hub_native_create_join(self):
        host, guest = app.test_client(), app.test_client()
        host.environ_base['REMOTE_ADDR'] = '192.0.2.17'
        guest.environ_base['REMOTE_ADDR'] = '192.0.2.18'
        for client, alias in ((host,'hubhostqa'),(guest,'hubguestqa')):
            page = enter_chosen_guest(self,client,'/salles',alias)
            self.assertEqual(page.status_code, 200)
            self.assertIn('Créer la salle', page.text)
            self.assertIn('Rejoindre la salle', page.text)
            self.assertIn('no-store', page.headers['Cache-Control'])
            self.assertIn(alias,page.text)
            with client.session_transaction() as state:self.assertNotIn('handle',state)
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

    def test_guest_ludo_shared_link_legacy_code_and_reload(self):
        import json
        import secrets
        from database import db_connection
        host, guest, old_guest = (app.test_client() for _ in range(3))
        for index,client in enumerate((host,guest,old_guest)):
            client.environ_base['REMOTE_ADDR']='192.0.2.'+str(160+index)
        self.assertEqual(enter_chosen_guest(self,host,'/salles','linkhostqa').status_code,200)
        with host.session_transaction() as state:token=state['ludo_token']
        created=host.post('/ludo/create',data={'mode':'online','capacity':'2','token':token})
        self.assertEqual(created.status_code,302)
        link=created.location
        code=link.rsplit('/',1)[1]
        self.assertRegex(code,r'^[0-9]{5}$')
        choice=enter_chosen_guest(self,guest,link+'?src=invite','linkplayerqa')
        self.assertEqual(choice.request.path,link)
        self.assertIn('Pseudo invité : linkplayerqa',choice.text)
        self.assertNotIn('CODE PRIVÉ',choice.text)
        with guest.session_transaction() as state:token=state['ludo_token'];proof=state['guest_token']
        self.assertEqual(guest.post('/ludo/join',data={'code':code,'token':token}).location,link)
        state=guest.get(link+'/state').json
        self.assertEqual(state['you'],1);self.assertEqual(len(state['players']),2)
        for _ in range(2):
            self.assertEqual(guest.get(link).status_code,200)
            self.assertEqual(guest.post('/ludo/join',data={'code':code,'token':token}).location,link)
            self.assertEqual(guest.get(link+'/state').json,state)
        with guest.session_transaction() as session:
            self.assertEqual(session['guest_token'],proof);self.assertNotIn('handle',session)
        # Reconstruct a legacy online room only in the isolated database.
        # Existing 8-character codes need a keyboard that can enter letters.
        with db_connection() as conn:
            old=conn.execute('SELECT state,expires_at FROM ludo_rooms WHERE code=?',(code,)).fetchone()
            room=json.loads(old['state']);room['players']=room['players'][:1]
            legacy=''.join(secrets.choice('ABCDEFGHJKLMNPQRSTUVWXYZ23456789') for _ in range(8))
            conn.execute('INSERT INTO ludo_rooms(code,state,expires_at) VALUES (?,?,?)',
                         (legacy,json.dumps(room),old['expires_at']))
        plain=enter_chosen_guest(self,old_guest,'/ludo','legacyguestqa')
        self.assertIn('inputmode="text" pattern="[0-9]{5}|[A-HJ-NP-Z2-9a-hj-np-z]{8}"',plain.text)
        self.assertIn('ancien code de 8 caractères',plain.text)
        with old_guest.session_transaction() as session:old_token=session['ludo_token']
        result=old_guest.post('/ludo/join',data={'code':legacy.lower(),'token':old_token})
        self.assertEqual(result.status_code,302);self.assertEqual(result.location,'/ludo/'+legacy)
        self.assertEqual(old_guest.get(result.location+'/state').json['you'],1)

    def test_guest_party_shared_link_without_account_and_rejoin(self):
        import re
        host, guest=app.test_client(), app.test_client()
        host.environ_base['REMOTE_ADDR']='192.0.2.163'
        guest.environ_base['REMOTE_ADDR']='192.0.2.164'
        self.assertEqual(enter_chosen_guest(self,host,'/salles','partylinkhost').status_code,200)
        with host.session_transaction() as state:token=state['party_csrf']
        made=host.post('/party/create',data={'game':'bingo','party_token':token})
        self.assertEqual(made.status_code,302)
        code=made.location.rsplit('/',1)[1]
        page=host.get(made.location)
        url=re.search(r'href="(/party/invite/[^"]+)"',page.text).group(1)
        self.assertEqual(url,'/party/invite/'+code)
        first=guest.get(url)
        self.assertEqual(first.status_code,200)
        self.assertIn('Continuer sans compte',first.text)
        with guest.session_transaction() as state:
            self.assertNotIn('guest_token',state);token=state['social_token']
        selected=guest.post('/compte/invite',data={'token':token,'next':url,'pseudo':'partylinkguest'})
        self.assertEqual(selected.status_code,302);self.assertEqual(selected.location,url)
        self.assertIn('Rejoindre en invité',guest.get(url).text)
        with guest.session_transaction() as state:
            token=state['party_csrf'];proof=state['guest_token'];self.assertNotIn('handle',state)
        for _ in range(2):
            response=guest.post('/party/invite/join',data={'code':code,'party_token':token})
            self.assertEqual(response.status_code,302);self.assertEqual(response.location,made.location)
            self.assertIn('data-role="player"',guest.get(made.location).text)
            self.assertEqual(len(host.get(made.location+'/state').json['players']),1)
        with guest.session_transaction() as state:
            self.assertEqual(state['guest_token'],proof);self.assertNotIn('handle',state)

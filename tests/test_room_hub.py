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

    def test_numeric_capacity_controls_and_actual_room_sizes(self):
        import json
        import secrets
        from html.parser import HTMLParser
        from database import db_connection

        class Inputs(HTMLParser):
            def __init__(self, html):
                super().__init__()
                self.fields = []
                self.feed(html)
            def handle_starttag(self, tag, attrs):
                if tag == 'input':
                    self.fields.append(dict(attrs))

        host=app.test_client()
        host.environ_base['REMOTE_ADDR']='192.0.2.175'
        alias='cap'+secrets.token_hex(4)
        hub=enter_chosen_guest(self,host,'/salles',alias)
        self.assertEqual(hub.status_code,200)
        fields=Inputs(hub.text).fields
        for name,minimum,maximum,count in (('capacity','2','4',2),('max_players','3','12',1)):
            chosen=[f for f in fields if f.get('name')==name]
            self.assertEqual(len(chosen),count)
            for f in chosen:
                self.assertEqual((f['type'],f['inputmode'],f['min'],f['max'],f['step']),('number','numeric',minimum,maximum,'1'))
                self.assertIn('required',f)
                self.assertIn('aria-describedby',f)
        self.assertEqual(hub.text.count('Duel : 2 joueurs exactement, toi compris.'),5)
        self.assertIn('Jusqu’à 25 participants, hors hôte.',hub.text)
        self.assertIn('De 2 à 25 joueurs, toi compris.',hub.text)
        with host.session_transaction() as state:
            ludo_token=state['ludo_token'];naval_token=state['naval_token'];party_token=state['party_csrf'];proof=state['guest_token']
        for value in ('','1','5','2.5'):
            self.assertEqual(host.post('/ludo/create',data={'mode':'online','capacity':value,'token':ludo_token}).status_code,400)
        for capacity in (2,3,4):
            res=host.post('/ludo/create',data={'mode':'online','capacity':str(capacity),'token':ludo_token})
            self.assertEqual(res.status_code,302)
            self.assertRegex(res.location,r'^/ludo/[0-9]{5}$')
            state=host.get(res.location+'/state').json
            self.assertEqual(state['capacity'],capacity)
            self.assertEqual(len(state['players']),1)
        # Local and solo preserve the prior total-seat contract.
        direct=[f for f in Inputs(host.get('/ludo').text).fields if f.get('name')=='capacity']
        self.assertEqual(len(direct),3)
        self.assertEqual(sorted(f['value'] for f in direct),['2','2','4'])
        for mode,capacity in (('local',4),('solo',3)):
            res=host.post('/ludo/create',data={'mode':mode,'capacity':str(capacity),'token':ludo_token})
            self.assertEqual(res.status_code,302)
            with db_connection() as conn:
                row=conn.execute('SELECT state FROM ludo_rooms WHERE code=?',(res.location.rsplit('/',1)[1],)).fetchone()
            room=json.loads(row['state'])
            self.assertEqual(room['capacity'],capacity)
            self.assertEqual(len(room['players']),capacity)
            if mode=='solo':
                self.assertEqual(sum(p['id'].startswith('bot:') for p in room['players']),capacity-1)
        endpoint='/api/naval-cards/huit-americain'
        headers={'X-Naval-Token':naval_token}
        for value in ('',1,5,2.5):
            self.assertEqual(host.post(endpoint,json={'action':'create','mode':'online','capacity':value},headers=headers).status_code,400)
        for capacity in (2,3,4):
            res=host.post(endpoint,json={'action':'create','mode':'online','capacity':capacity},headers=headers)
            self.assertEqual(res.status_code,200)
            self.assertRegex(res.json['code'],r'^[0-9]{5}$')
            self.assertEqual(host.get(endpoint+'?code='+res.json['code']).json['capacity'],capacity)
        endpoint='/imposteur/creer'
        for value in ('','2','13','3.5'):
            res=host.post(endpoint,data={'visibility':'private','max_players':value,'impostor_count':'1','party_token':party_token})
            self.assertEqual(res.status_code,200)
            self.assertIn('Choisis entre 3 et 12 joueurs.',res.text)
        for capacity in (3,12):
            res=host.post(endpoint,data={'visibility':'private','max_players':str(capacity),'impostor_count':'1','party_token':party_token})
            self.assertEqual(res.status_code,302)
            self.assertRegex(res.location,r'^/imposteur/[A-Z2-9]{6}$')
            self.assertIn(f'1/{capacity} joueurs',host.get(res.location).text)
        with host.session_transaction() as state:
            self.assertEqual(state['guest_token'],proof)
            self.assertNotIn('handle',state)

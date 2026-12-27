"""Actual Action ou Vérité HTML entry/lobby/turn forms and game boundaries."""
from html.parser import HTMLParser
import secrets
import unittest
from urllib.parse import urlsplit, parse_qs

import test_playbed
from guest_discovery_fixture import enter_chosen_guest

app=test_playbed.app.app


class Markup(HTMLParser):
    def __init__(self,body):
        super().__init__()
        self.tags=[]
        self.feed(body)
    def handle_starttag(self,tag,attrs):
        self.tags.append((tag,dict(attrs)))
    def find(self,tag,**attrs):
        return [a for t,a in self.tags if t==tag and all(a.get(k)==v for k,v in attrs.items())]


class AVVisual(unittest.TestCase):
    def browser(self,index,path):
        client=app.test_client()
        client.environ_base['REMOTE_ADDR']=f'198.51.100.{100+index}'
        alias='avshape'+secrets.token_hex(4)
        page=enter_chosen_guest(self,client,path,alias)
        self.assertEqual(page.status_code,200)
        return client,alias,page
    def token(self,client):
        with client.session_transaction() as state:
            self.assertNotIn('handle',state)
            return state['party_csrf']
    def write(self,client,path,**data):
        return client.post(path,data={'party_token':self.token(client),**data})
    def assert_form_security(self,page,turn=False):
        dom=Markup(page.text)
        self.assertTrue(dom.find('input',name='party_token'))
        if turn:
            self.assertEqual(len(dom.find('input',name='av_turn')),1)
        return dom

    def test_waiting_room_compact_and_mixed_age_live_controls(self):
        host,alias,create=self.browser(1,'/action-verite/classe/creer')
        form=self.assert_form_security(create)
        self.assertEqual(form.find('input',id='creatorAge')[0]['inputmode'],'numeric')
        self.assertEqual(len(form.find('input',name='content_mode')),3)
        self.assertIn('Tu peux toujours passer',create.text)
        self.assertIn('Ton âge exact n’est pas enregistré',create.text)
        made=self.write(host,'/action-verite/classe/creer',age=22,content_mode='very_daring')
        self.assertEqual(made.status_code,302)
        path=made.location;code=path.rsplit('/',1)[1]
        one=host.get(path)
        doc=self.assert_form_security(one)
        self.assertIn('1/25 joueurs',one.text)
        self.assertEqual(doc.find('button',**{'data-copy-code':code})[0]['aria-label'],'Copier le code '+code)
        self.assertEqual(doc.find('button',name='content_mode',value='very_daring')[0]['aria-pressed'],'true')
        self.assertEqual(sum(f.get('aria-pressed')=='true' for f in doc.find('button',name='content_mode')),1)
        self.assertIn('disabled',doc.find('button',type='submit')[3])
        self.assertNotIn('class="class-choice"',one.text)
        self.assertFalse(doc.find('select',name='game'))
        self.assertEqual(len(doc.find('form',action=path+'/demarrer')),1)
        self.assertNotIn('Autres jeux de classe',one.text)
        self.assertIn('class="av-close-room"',one.text)
        self.assertIn('no-store',one.headers['Cache-Control'])
        other,_,join=self.browser(2,'/action-verite/classe/rejoindre?code='+code)
        self.assertIn('value="'+code+'"',join.text)
        self.assert_form_security(join)
        self.assertEqual(self.write(other,'/action-verite/classe/rejoindre',code=code,age=16,content_mode='very_daring').location,path)
        both=host.get(path)
        self.assertIn('2/25 joueurs',both.text)
        self.assertIn('Classique · mineur présent',both.text)
        self.assertEqual(len(Markup(both.text).find('form',action=path+'/demarrer')),1)
        self.assertNotIn('Ouvrir le jeu',both.text)
        self.assertIn('bloqués pour toute la classe',both.text)
        guest_page=other.get(path)
        self.assertFalse(Markup(guest_page.text).find('button',name='content_mode'))
        self.assertNotIn('class="av-close-room"',guest_page.text)
        self.assertIn('Le créateur lancera la partie.',guest_page.text)
        self.assertFalse(Markup(guest_page.text).find('form',action=path+'/demarrer'))
        self.assertNotIn('jeux de classe disponibles',guest_page.text)
        self.assertEqual(self.write(host,path+'/demarrer').location,path)
        turn=host.get(path)
        doc=self.assert_form_security(turn,True)
        self.assertFalse(doc.find('button',**{'data-copy-code':code}))
        mark=doc.find('input',name='av_turn')[0]['value']
        self.assertEqual(self.write(host,path+'/choisir',kind='verite',av_turn=mark).location,path)
        question=host.get(path);doc=self.assert_form_security(question,True)
        self.assertIn('Niveau Classique',question.text)
        self.assertIn('visible uniquement dans cette classe',question.text)
        self.assertIn('formnovalidate',doc.find('button',name='mode',value='pass')[0])
        mark=doc.find('input',name='av_turn')[0]['value']
        self.assertEqual(self.write(host,path+'/repondre',mode='pass',av_turn=mark).location,path)
        result=host.get(path);doc=self.assert_form_security(result,True)
        self.assertIn('a choisi de passer',result.text)
        self.assertIn('Tour suivant',result.text)
        mark=doc.find('input',name='av_turn')[0]['value']
        self.assertEqual(self.write(host,path+'/suivant',av_turn=mark).location,path)
        self.assertIn('Ton tour',other.get(path).text)
        self.assertEqual(other.get(path+'/etat').status_code,200)
        self.assertEqual(self.write(host,path+'/fermer').status_code,302)
        self.assertEqual(other.get(path+'/etat').status_code,404)

    def test_local_setup_and_twenty_five_player_room_keeps_roles(self):
        host,alias,setup=self.browser(3,'/action-verite/local')
        doc=self.assert_form_security(setup)
        self.assertEqual(len(doc.find('input',name='player_name')),5)
        self.assertEqual(len(doc.find('input',name='player_age')),5)
        self.assertEqual(sum('hidden' in a for a in doc.find('div',**{'class':'av-player-row'})),3)
        self.assertEqual(len(doc.find('select',name='player_mode')),5)
        local=self.write(host,'/action-verite/local',action='setup',player_count='2',player_name=['Alex','Sam'],player_age=['22','16'],player_mode=['daring','very_daring'])
        self.assertEqual(local.status_code,302)
        self.assertIn('Classique · mineur présent',host.get('/action-verite/local').text)
        self.assertEqual(self.write(host,'/action-verite/local',action='choose',kind='action').status_code,302)
        self.assertIn('Passer / joueur suivant',host.get('/action-verite/local').text)
        self.assertEqual(self.write(host,'/action-verite/local',action='next').status_code,302)
        self.assertEqual(self.write(host,'/action-verite/local',action='reset').status_code,302)
        made=self.write(host,'/action-verite/classe/creer',age=21,content_mode='classic')
        self.assertEqual(made.status_code,302);path=made.location;code=path.rsplit('/',1)[1]
        for j in range(24):
            player,_,_=self.browser(10+j,'/action-verite/classe/rejoindre')
            self.assertEqual(self.write(player,'/action-verite/classe/rejoindre',code=code,age=20,content_mode='classic').location,path)
        full=host.get(path);doc=self.assert_form_security(full)
        self.assertIn('25/25 joueurs',full.text)
        self.assertEqual(len(doc.find('div',**{'class':'av-player-chip '})),25)
        self.assertEqual(doc.find('div',**{'class':'av-player-list'})[0]['tabindex'],'0')
        overflow,_,_=self.browser(40,'/action-verite/classe/rejoindre')
        refused=self.write(overflow,'/action-verite/classe/rejoindre',code=code,age=20,content_mode='classic')
        self.assertEqual(refused.status_code,200)
        self.assertIn('Cette classe contient déjà 25 joueurs.',refused.text)
        self.assertEqual(Markup(host.get(path).text).find('div',**{'class':'av-player-list'})[0]['tabindex'],'0')
        self.assertIn('25/25 joueurs',host.get(path).text)
        self.assertEqual(self.write(host,path+'/fermer').status_code,302)

    def test_explicit_party_class_hub_share_legacy_join_and_return(self):
        from action_verite import class_party_choices
        choices=class_party_choices()
        self.assertEqual(len(choices),12)
        host,_,hub=self.browser(45,'/salles?jeu=party&party_game=flash&mode=classe')
        self.assertIn('Classe privée',hub.text)
        self.assertIn('data-class-action="/action-verite/classe/creer"',hub.text)
        # The hub posts the unchanged creation form; view+game only select
        # presentation, never start a game or establish a room membership.
        made=self.write(host,'/action-verite/classe/creer',age=21,content_mode='classic',vue='party-classe',game='flash')
        self.assertEqual(made.status_code,302)
        split=urlsplit(made.location);path=split.path;code=path.rsplit('/',1)[1]
        self.assertEqual(parse_qs(split.query),{'vue':['party-classe'],'jeu':['flash']})
        self.assertEqual(host.get(path+'/etat').json['status'],'waiting')
        page=host.get(made.location);doc=self.assert_form_security(page)
        self.assertIn('Classe Party',page.text)
        self.assertEqual({x['value'] for x in doc.find('option') if x.get('value') in choices},set(choices))
        self.assertIn('disabled',doc.find('option',value='flash')[0])
        self.assertNotIn('Autres jeux de classe',page.text)
        plain=host.get(path).text
        self.assertIn('Démarrer Action ou Vérité',plain);self.assertNotIn('id="party-class-game"',plain)
        self.assertNotIn('id="party-class-game"',host.get(path+'?vue=external').text)
        share=urlsplit(doc.find('input',id='party-class-share')[0]['value'])
        self.assertEqual(share.path,'/action-verite/classe/rejoindre')
        self.assertEqual(parse_qs(share.query),{'code':[code],'vue':['party-classe']})
        target=share.path+'?'+share.query
        player,_,invitation=self.browser(46,target)
        self.assertIn('name="vue" value="party-classe"',invitation.text)
        joined=self.write(player,share.path,code=code,age=16,content_mode='classic',vue='party-classe')
        self.assertEqual(urlsplit(joined.location).path,path)
        self.assertEqual(parse_qs(urlsplit(joined.location).query),{'vue':['party-classe']})
        self.assertNotIn('id="party-class-game"',player.get(joined.location).text)
        old,_,_=self.browser(47,share.path+'?code='+code)
        self.assertEqual(self.write(old,share.path,code=code,age=20,content_mode='classic').location,path)
        self.assertEqual(host.get(path+'/etat').json['players'],3)
        self.assertEqual(host.get(path+'/etat').json['status'],'waiting')
        rejected=self.write(player,path+'/demarrer',game='flash',vue='party-classe')
        # The existing recovery wrapper redirects forbidden form submissions;
        # the room and game remain untouched, including the presentation.
        self.assertEqual(rejected.status_code,302)
        self.assertEqual(urlsplit(rejected.location).path,path)
        self.assertEqual(parse_qs(urlsplit(rejected.location).query)['vue'],['party-classe'])
        self.assertEqual(host.get(path+'/etat').json['status'],'waiting')
        self.assertIn(host.get('/party/C'+code+'/state').status_code,(403,404))
        replay=host.get(made.location);self.assertIn('selected',Markup(replay.text).find('option',value='flash')[0])
        launch=self.write(host,path+'/demarrer',game='flash',vue='party-classe');self.assertEqual(launch.status_code,302)
        state='/party/C'+code+'/state'
        self.assertIn('data-role="captain"',host.get(launch.location).text)
        self.assertIn('data-role="player"',old.get(path).text)
        self.assertEqual(old.get(state).status_code,200)
        snapshot=host.get(state).json
        self.assertEqual(snapshot['game'],'flash')
        self.assertEqual(len(snapshot['players']),3)
        # An authorized captain can return without losing memberships.
        returned=self.write(host,path+'/retour',vue='party-classe')
        self.assertEqual(parse_qs(urlsplit(returned.location).query),{'vue':['party-classe']})
        self.assertEqual(host.get(path+'/etat').json['status'],'waiting')
        self.assertIn('id="party-class-game"',host.get(returned.location).text)
        self.assertNotIn('id="party-class-game"',host.get(path).text)
        self.assertEqual(self.write(host,path+'/fermer',vue='party-classe').location,'/salles?jeu=party&mode=classe')

"""Normal HTTP paths for all-new guest-hosted group rooms; no legacy fixture."""
import secrets
import re
from html import unescape
import unittest
from urllib.parse import urlsplit, parse_qs

import test_playbed
from database import db_connection

app=test_playbed.app.app

class GuestGroupModes(unittest.TestCase):
    serial=0
    def fresh(self,path):
        c=app.test_client();type(self).serial+=1
        c.environ_base['REMOTE_ADDR']=f'198.18.92.{self.serial}'
        first=c.get(path)
        self.assertEqual(first.status_code,302)
        self.assertEqual(urlsplit(first.location).path,'/compte/invite')
        self.assertEqual(parse_qs(urlsplit(first.location).query)['next'],[path])
        page=c.get(first.location);self.assertEqual(page.status_code,200)
        with c.session_transaction() as state:
            self.assertNotIn('guest_token',state);token=state['social_token']
        alias='grp'+secrets.token_hex(5)
        picked=c.post('/compte/invite',data={'token':token,'pseudo':alias,'next':path})
        self.assertEqual(picked.status_code,302);self.assertEqual(picked.location,path)
        self.assertEqual(c.get(path).status_code,200)
        return c,alias
    def token(self,c):
        with c.session_transaction() as s:return s['party_csrf']
    def im_marker(self,c,path):
        page=c.get(path.rsplit('/',1)[0])
        form=re.search(r'<form[^>]*action="'+re.escape(path)+r'"[^>]*>(.*?)</form>',page.text,re.S)
        marker=re.search(r'name="im_turn" value="([^"]+)"',form.group(1)) if form else None
        return unescape(marker.group(1)) if marker else None
    def write(self,c,path,**data):
        if path.startswith('/imposteur/') and path.rsplit('/',1)[-1] in ('demarrer','indice','vote','rejouer') and 'im_turn' not in data:
            marker=self.im_marker(c,path)
            if marker:data['im_turn']=marker
        return c.post(path,data={'party_token':self.token(c),**data})
    def test_guest_class_owner_and_player_age_and_party_mode(self):
        h,alias=self.fresh('/action-verite/classe/creer')
        self.assertIn('readonly',h.get('/action-verite/classe/creer').text)
        self.assertEqual(h.post('/action-verite/classe/creer',data={'age':'20'}).status_code,403)
        invalid=self.write(h,'/action-verite/classe/creer',age='12')
        self.assertEqual(invalid.status_code,200);self.assertIn('13',invalid.text)
        made=self.write(h,'/action-verite/classe/creer',age='20',name='Fake',content_mode='very_daring')
        self.assertEqual(made.status_code,302);path=made.location;code=path.rsplit('/',1)[1]
        guest,other=self.fresh('/action-verite/classe/rejoindre?code='+code)
        joined=self.write(guest,'/action-verite/classe/rejoindre',code=code,age='15',name='Fake',content_mode='very_daring')
        self.assertEqual(joined.status_code,302);self.assertEqual(joined.location,path)
        view=h.get(path);self.assertIn(alias+' (invité)',view.text);self.assertIn(other+' (invité)',view.text);self.assertNotIn('Fake',view.text)
        outsider,_=self.fresh('/action-verite/classe/rejoindre?code='+code)
        self.assertEqual(outsider.get(path+'/etat').status_code,404)
        self.assertEqual(self.write(guest,path+'/demarrer',game='solo').status_code,302)
        self.assertEqual(h.get(path+'/etat').json['status'],'waiting')
        with db_connection() as conn:
            rows=conn.execute('SELECT name,is_adult FROM av_players WHERE room_code=? ORDER BY player_order',(code,)).fetchall()
            self.assertEqual([(r['name'],r['is_adult']) for r in rows],[(alias+' (invité)',1),(other+' (invité)',0)])
        self.assertEqual(self.write(h,path+'/demarrer',game='solo').status_code,302)
        state='/party/C'+code+'/state'
        self.assertEqual(h.get(path).status_code,200)
        self.assertEqual(h.get(state).status_code,200);self.assertEqual(guest.get(state).status_code,200)
        self.assertEqual(outsider.get(state).status_code,404)
        current=h.get(state).json
        self.assertEqual(h.post(state,json={'action':'next','match':current['match'],'turn':current['turn']},headers={'X-Party-Token':self.token(h)}).status_code,200)
        current=guest.get(state).json
        self.assertEqual(guest.post(state,json={'action':'vote','number':1,'match':current['match'],'turn':current['turn']},headers={'X-Party-Token':self.token(guest)}).status_code,200)
        current=h.get(state).json
        self.assertEqual(h.post(state,json={'action':'vote','number':2,'match':current['match'],'turn':current['turn']},headers={'X-Party-Token':self.token(h)}).status_code,200)
        self.assertEqual(self.write(guest,path+'/retour').status_code,403)
        self.assertEqual(self.write(h,path+'/retour').status_code,302)
        self.assertEqual(h.get(path+'/etat').json['status'],'waiting')
    def test_guest_imposteur_private_and_public_hub_membership(self):
        for visibility in ('private','public'):
            with self.subTest(visibility=visibility):
                h,alias=self.fresh('/imposteur/creer')
                self.assertEqual(h.post('/imposteur/creer',data={'visibility':visibility,'max_players':3,'impostor_count':1}).status_code,403)
                made=self.write(h,'/imposteur/creer',visibility=visibility,max_players=3,impostor_count=1,name='Fake')
                self.assertEqual(made.status_code,302);path=made.location;code=path.rsplit('/',1)[1]
                guests=[]
                for _ in range(2):
                    c,name=self.fresh('/imposteur')
                    endpoint='/imposteur/rejoindre' if visibility=='private' else '/imposteur/public/'+code+'/rejoindre'
                    joined=self.write(c,endpoint,code=code,name='Fake')
                    self.assertEqual(joined.status_code,302);self.assertEqual(joined.location,path)
                    self.assertIn(name+' (invité)',c.get(path).text);guests.append(c)
                outsider,_=self.fresh('/imposteur')
                self.assertEqual(outsider.get(path+'/etat').status_code,404)
                self.assertEqual(self.write(guests[0],path+'/demarrer').status_code,403)
                self.assertEqual(self.write(h,path+'/demarrer').status_code,302)
                self.assertEqual(h.get(path+'/etat').json['status'],'playing')
                self.assertEqual(guests[0].get(path+'/etat').status_code,200)
                before=h.get(path+'/etat').json
                self.assertEqual(self.write(outsider,path+'/indice',clue='Tentative extérieure fictive').status_code,403)
                self.assertEqual(h.get(path+'/etat').json,before)
                with db_connection() as conn:
                    members=conn.execute('SELECT name,role,player_token FROM im_players WHERE room_code=? ORDER BY player_order',(code,)).fetchall()
                    self.assertIn(alias+' (invité)',[r['name'] for r in members]);self.assertEqual(sum(r['role']=='impostor' for r in members),1)
                    impostor=next(r['player_token'] for r in members if r['role']=='impostor')
                    citizen=next(r['player_token'] for r in members if r['role']=='citizen')
                    secret=conn.execute('SELECT secret_word FROM im_rooms WHERE code=?',(code,)).fetchone()['secret_word']
                clients={}
                for c in [h,*guests]:
                    with c.session_transaction() as state:clients[state['im_memberships'][code]]=c
                for index,row in enumerate(members):
                    c=clients[row['player_token']]
                    clue='Indice fictif '+str(index)
                    self.assertNotEqual(clue.casefold(),secret.casefold())
                    self.assertEqual(self.write(c,path+'/indice',clue=clue).status_code,302)
                self.assertEqual(h.get(path+'/etat').json['status'],'voting')
                for c in [h,*guests]:
                    with c.session_transaction() as state:seat=state['im_memberships'][code]
                    self.assertEqual(self.write(c,path+'/vote',target=citizen if seat==impostor else impostor).status_code,302)
                self.assertEqual(h.get(path+'/etat').json['status'],'finished')
                self.assertEqual(self.write(h,path+'/rejouer').status_code,302)
                self.assertEqual(h.get(path+'/etat').json['status'],'waiting')
                for c in [h,*guests]:
                    with c.session_transaction() as s:
                        self.assertIn('guest_token',s);self.assertNotIn('handle',s);self.assertNotIn('versus_player_token',s)

    def test_renamed_guest_cannot_reenter_a_blocked_previous_room_alias(self):
        for family,path,create,fields in (
            ('av','/action-verite/classe/creer','/action-verite/classe/creer',{'age':'20'}),
            ('im','/imposteur/creer','/imposteur/creer',{'visibility':'private','max_players':3,'impostor_count':1}),
        ):
            with self.subTest(family=family):
                c,alias=self.fresh(path)
                made=self.write(c,create,**fields);self.assertEqual(made.status_code,302)
                c.get('/profil')
                with c.session_transaction() as s:token=s['social_token']
                self.assertEqual(c.post('/compte/invite',data={'token':token,'pseudo':'ren'+secrets.token_hex(5),'next':'/profil'}).status_code,302)
                with db_connection() as conn:conn.execute('INSERT INTO admin_blocked_pseudos(pseudo,created_at) VALUES (?,?)',(alias,'2026-01-01T00:00:00+00:00'))
                try:
                    self.assertEqual(c.get(made.location+'/etat').status_code,403)
                    self.assertEqual(self.write(c,made.location+'/demarrer').status_code,403)
                finally:
                    with db_connection() as conn:conn.execute('DELETE FROM admin_blocked_pseudos WHERE pseudo=?',(alias,))

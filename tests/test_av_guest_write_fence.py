"""Class responses and prompt history mutate only in authorized transactions."""
from concurrent.futures import ThreadPoolExecutor
from threading import Event
from unittest.mock import patch
import secrets
import unittest

import test_playbed
from database import db_connection
import action_verite_transactions as tx

app=test_playbed.app.app

class AVGuestFence(unittest.TestCase):
    serial=0
    def guest(self,path):
        c=app.test_client();type(self).serial+=1
        c.environ_base['REMOTE_ADDR']=f'198.18.97.{self.serial}'
        alias='avqa'+secrets.token_hex(4);c.get('/compte/invite')
        self.assertEqual(c.post('/compte/invite',data={'token':self.token(c,'social_token'),'pseudo':alias}).status_code,302)
        self.assertEqual(c.get(path).status_code,200)
        return c,alias
    def token(self,c,k='party_csrf'):
        with c.session_transaction() as state:return state[k]
    def post(self,c,path,**data):
        return c.post(path,data={'party_token':self.token(c),**data})
    def setup_class(self,start=True,other_age=20,host_mode="classic"):
        host,alias=self.guest('/action-verite/classe/creer');other,_=self.guest('/action-verite/classe/rejoindre')
        made=self.post(host,'/action-verite/classe/creer',age=20,content_mode=host_mode);self.assertEqual(made.status_code,302)
        path=made.location;code=path.rsplit('/',1)[1]
        self.assertEqual(self.post(other,'/action-verite/classe/rejoindre',code=code,age=other_age,content_mode='classic').location,path)
        if start:self.assertEqual(self.post(host,path+'/demarrer',game='av').location,path)
        return host,alias,other,path,code
    def snapshot(self,code):
        with db_connection() as conn:
            return {table:[dict(r) for r in conn.execute(f'SELECT * FROM {table} WHERE '+('code' if table=='av_rooms' else 'room_code')+'=?',(code,)).fetchall()]
                    for table in ('av_rooms','av_answers','av_used_prompts','av_players','av_preferences')}
    def marker(self,code):
        return self.snapshot(code)['av_rooms'][0]['updated_at']
    def choice(self,host,path,code):
        marker=self.marker(code)
        self.assertIn('name="av_turn" value="'+marker+'"',host.get(path).text)
        self.assertEqual(self.post(host,path+'/choisir',kind='verite',av_turn=marker).status_code,302)
        return self.marker(code)
    def answer(self,host,path,code):
        marker=self.marker(code)
        self.assertEqual(self.post(host,path+'/repondre',mode='answer',answer_text='Réponse fictive conservée',av_turn=marker).status_code,302)
        return marker

    def test_outsider_and_replays_cannot_remove_answer_or_prompt_history(self):
        host,_,member,path,code=self.setup_class();outsider,_=self.guest('/action-verite/classe/rejoindre')
        choose_marker=self.marker(code);answer_marker=self.choice(host,path,code)
        before=self.snapshot(code)
        self.assertEqual(self.post(host,path+'/suivant',av_turn=answer_marker).status_code,302)
        self.assertEqual(self.snapshot(code),before)
        self.answer(host,path,code)
        snapshot=self.snapshot(code);self.assertEqual(snapshot['av_answers'][0]['response_text'],'Réponse fictive conservée')
        self.assertEqual(len(snapshot['av_used_prompts']),1)
        for endpoint,payload in (
            ('choisir',{'kind':'action','av_turn':self.marker(code)}),
            ('suivant',{'av_turn':self.marker(code)}),
            ('fermer',{}),
            ('repondre',{'mode':'pass','av_turn':self.marker(code)}),
            ('preference',{'content_mode':'very_daring'}),
        ):
            with self.subTest(endpoint=endpoint):
                self.post(outsider,path+'/'+endpoint,**payload)
                self.assertEqual(self.snapshot(code),snapshot)
        # Another legitimate player cannot act on the current player's prompt.
        self.post(member,path+'/choisir',kind='action',av_turn=self.marker(code))
        self.assertEqual(self.snapshot(code),snapshot)
        # Replayed submissions cannot replace the existing response.
        self.post(host,path+'/choisir',kind='action',av_turn=choose_marker)
        self.post(host,path+'/repondre',mode='pass',av_turn=answer_marker)
        self.assertEqual(self.snapshot(code),snapshot)
        next_marker=self.marker(code)
        self.assertEqual(self.post(host,path+'/suivant',av_turn=next_marker).status_code,302)
        advanced=self.snapshot(code);self.assertEqual(advanced['av_rooms'][0]['turn_index'],1)
        self.assertEqual(advanced['av_answers'],[]);self.assertEqual(advanced['av_used_prompts'],snapshot['av_used_prompts'])
        self.post(host,path+'/suivant',av_turn=next_marker)
        self.assertEqual(self.snapshot(code),advanced)
        self.choice(member,path,code)
        self.assertEqual(len(self.snapshot(code)['av_used_prompts']),2)
        self.assertEqual(self.post(host,path+'/fermer').status_code,302)
        closed=self.snapshot(code);self.assertEqual(closed['av_rooms'],[]);self.assertEqual(closed['av_used_prompts'],[]);self.assertEqual(closed['av_answers'],[])

    def test_remote_level_and_no_repeat_are_preserved(self):
        import action_verite_preferences as preferences
        for age in (15,20):
            with self.subTest(other_age=age):
                host,_,member,path,code=self.setup_class(other_age=age,host_mode="very_daring")
                self.choice(host,path,code);state=self.snapshot(code);prompt=state['av_rooms'][0]['current_prompt']
                pool=preferences.NORMAL_TRUTHS if age<18 else preferences.VERY_DARING_TRUTHS
                self.assertTrue(prompt in pool)
                self.answer(host,path,code)
                self.post(host,path+'/suivant',av_turn=self.marker(code))
                self.choice(member,path,code);self.answer(member,path,code)
                self.post(host,path+'/suivant',av_turn=self.marker(code))
                self.choice(host,path,code)
                self.assertNotEqual(self.snapshot(code)['av_rooms'][0]['current_prompt'],prompt)
                self.assertEqual(len(self.snapshot(code)['av_used_prompts']),3)

    def test_concurrent_claim_fences_every_remote_transition(self):
        for endpoint in ('choisir','repondre','suivant','fermer','preference','demarrer','retour'):
            with self.subTest(endpoint=endpoint):
                host,alias,member,path,code=self.setup_class(start=endpoint not in ('preference','demarrer','retour'))
                if endpoint=='retour':self.assertEqual(self.post(host,path+'/demarrer',game='solo').status_code,302)
                if endpoint in ('repondre','suivant','fermer'):self.choice(host,path,code)
                if endpoint in ('suivant','fermer'):self.answer(host,path,code)
                before=self.snapshot(code);host.get('/compte');csrf=self.token(host,'social_token');other=app.test_client()
                type(self).serial+=1;other.environ_base['REMOTE_ADDR']=f'198.18.97.{self.serial}'
                other.set_cookie(app.config['SESSION_COOKIE_NAME'],host.get_cookie(app.config['SESSION_COOKIE_NAME']).value)
                ready=Event();release=Event();original=tx.begin
                def delayed(conn):
                    ready.set()
                    if not release.wait(10):raise AssertionError('No concurrent claim')
                    return original(conn)
                payload={'av_turn':self.marker(code),'kind':'verite','mode':'answer','answer_text':'Fictitious stale write','content_mode':'daring','game':'av'}
                # Avoid session_transaction in worker: get form token before racing.
                payload['party_token']=self.token(host)
                with patch.object(tx,'begin',delayed),ThreadPoolExecutor(max_workers=1) as pool:
                    pending=pool.submit(host.post,path+'/'+endpoint,data=payload)
                    self.assertTrue(ready.wait(10))
                    try:self.assertEqual(other.post('/compte/acces',data={'token':csrf,'mode':'register','handle':alias,'password':'fictitious-av-fence'}).status_code,200)
                    finally:release.set()
                    self.assertIn(pending.result(timeout=15).status_code,(302,403)) # recovery redirect is allowed; mutation is not
                self.assertEqual(self.snapshot(code),before)

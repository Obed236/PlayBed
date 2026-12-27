"""A claim or SID revocation wins before a pending native-room write."""
from concurrent.futures import ThreadPoolExecutor
from threading import Event
from unittest.mock import patch
import json
import secrets
import unittest

import test_playbed
from database import db_connection
import native_room_identity as native

app=test_playbed.app.app

class NativeGuestWriteFence(unittest.TestCase):
    serial=0
    def guest(self,page):
        c=app.test_client();type(self).serial+=1
        c.environ_base['REMOTE_ADDR']=f'198.18.96.{self.serial}'
        alias='fence'+secrets.token_hex(4)
        c.get('/compte/invite')
        self.assertEqual(c.post('/compte/invite',data={'token':self.token(c,'social_token'),'pseudo':alias}).status_code,302)
        self.assertEqual(c.get(page).status_code,200)
        return c,alias
    def token(self,c,key):
        with c.session_transaction() as state:return state[key]
    def duplicate(self,c):
        other=app.test_client();type(self).serial+=1;other.environ_base['REMOTE_ADDR']=f'198.18.96.{self.serial}'
        other.set_cookie(app.config['SESSION_COOKIE_NAME'],c.get_cookie(app.config['SESSION_COOKIE_NAME']).value)
        return other
    def race(self,c,alias,mutate,revoke='signup'):
        # Pause after identity and before the guest/SID/room transaction.
        c.get('/compte');csrf=self.token(c,'social_token');other=self.duplicate(c)
        ready=Event();release=Event();original=native.fence_write
        def delayed(conn,key):
            ready.set()
            if not release.wait(10):raise AssertionError('No concurrent revocation')
            return original(conn,key)
        with patch.object(native,'fence_write',delayed),ThreadPoolExecutor(max_workers=1) as pool:
            future=pool.submit(mutate)
            self.assertTrue(ready.wait(10))
            try:
                if revoke=='signup':
                    result=other.post('/compte/acces',data={'mode':'register','token':csrf,'handle':alias,'password':'fictitious-fence-only'})
                    self.assertEqual(result.status_code,200)
                else:
                    self.assertEqual(other.post('/compte/sortir',data={'token':csrf}).status_code,302)
            finally:release.set()
            denied=future.result(timeout=15)
        self.assertEqual(denied.status_code,403)
    def row(self,table,code):
        with db_connection() as conn:
            row=conn.execute(f'SELECT state FROM {table} WHERE code=?',(code,)).fetchone()
            return json.loads(row['state']) if row else None

    def test_strategy_classics_and_naval_guest_claim_fences_join(self):
        for family,slug,key,header,table in (
            ('strategy','puissance4','strategy_token','X-Strategy-Token','strategy_rooms'),
            ('classics','echecs','classics_token','X-Classics-Token','classics_rooms'),
            ('naval-cards','bataille-navale','naval_token','X-Naval-Token','strategy_rooms'),
            ('naval-cards','huit-americain','naval_token','X-Naval-Token','strategy_rooms')):
            with self.subTest(slug=slug):
                page=f'/arcade/{family}/{slug}';api=f'/api/{family}/{slug}'
                host,_=self.guest(page);c,alias=self.guest(page)
                created=host.post(api,headers={header:self.token(host,key)},json={'action':'create','mode':'online','capacity':2})
                self.assertEqual(created.status_code,200);code=created.json['code'];before=self.row(table,code)
                headers={header:self.token(c,key)}
                self.race(c,alias,lambda:c.post(api,headers=headers,json={'action':'join','code':code}))
                self.assertEqual(self.row(table,code),before)
                self.assertEqual(host.get(api,query_string={'code':code}).status_code,200)
                self.assertEqual(c.get(api,query_string={'code':code}).status_code,401)
    def test_native_create_rejects_stale_cached_alias_after_rename(self):
        page='/arcade/strategy/puissance4';api='/api/strategy/puissance4'
        host,_=self.guest(page);host.get('/profil');csrf=self.token(host,'social_token')
        other=self.duplicate(host);headers={'X-Strategy-Token':self.token(host,'strategy_token')}
        ready=Event();release=Event();original=native.fence_write
        def delayed(conn,key):
            ready.set()
            if not release.wait(10):raise AssertionError('No concurrent rename')
            return original(conn,key)
        with db_connection() as conn:before=conn.execute('SELECT COUNT(*) AS n FROM strategy_rooms').fetchone()['n']
        with patch.object(native,'fence_write',delayed),ThreadPoolExecutor(max_workers=1) as pool:
            future=pool.submit(host.post,api,headers=headers,json={'action':'create','mode':'online'})
            self.assertTrue(ready.wait(10))
            renamed='fresh'+secrets.token_hex(4)
            try:self.assertEqual(other.post('/compte/invite',data={'token':csrf,'pseudo':renamed,'next':'/profil'}).status_code,302)
            finally:release.set()
            self.assertEqual(future.result(timeout=15).status_code,403)
        with db_connection() as conn:self.assertEqual(conn.execute('SELECT COUNT(*) AS n FROM strategy_rooms').fetchone()['n'],before)
        made=other.post(api,headers=headers,json={'action':'create','mode':'online'})
        self.assertEqual(made.status_code,200);self.assertEqual(made.json['players'],[renamed+' (invité)'])

    def test_strategy_claim_fences_inflight_legal_move(self):
        page='/arcade/strategy/puissance4';api='/api/strategy/puissance4'
        host,alias=self.guest(page);other,_=self.guest(page)
        h={'X-Strategy-Token':self.token(host,'strategy_token')}
        made=host.post(api,headers=h,json={'action':'create','mode':'online'}).json;code=made['code']
        self.assertEqual(other.post(api,headers={'X-Strategy-Token':self.token(other,'strategy_token')},json={'action':'join','code':code}).status_code,200)
        view=host.get(api,query_string={'code':code}).json
        self.assertTrue(view['legal']);before=self.row('strategy_rooms',code)
        self.race(host,alias,lambda:host.post(api,headers=h,json={'action':'move','code':code,'revision':view['revision'],'move':view['legal'][0]}))
        self.assertEqual(self.row('strategy_rooms',code),before)

    def test_ludo_claim_fences_start_and_logout_fences_chat(self):
        for action,revoke in [('start','signup'),('message','logout')]:
            with self.subTest(action=action,revoke=revoke):
                host,alias=self.guest('/ludo');other,_=self.guest('/ludo')
                token=self.token(host,'ludo_token')
                created=host.post('/ludo/create',data={'token':token,'mode':'online','capacity':2})
                self.assertEqual(created.status_code,302);room=created.location;code=room.rsplit('/',1)[1]
                self.assertEqual(other.post('/ludo/join',data={'token':self.token(other,'ludo_token'),'code':code}).status_code,302)
                before=self.row('ludo_rooms',code);view=host.get(room+'/state').json
                if action=='start':
                    mutate=lambda:host.post(room+'/state',headers={'X-Ludo-Token':token},json={'action':'start','revision':view['revision']})
                else:
                    mutate=lambda:host.post(room+'/chat',headers={'X-Ludo-Token':token},json={'action':'message','text':'Fictitious stale write'})
                self.race(host,alias,mutate,revoke)
                self.assertEqual(self.row('ludo_rooms',code),before)
                self.assertEqual(other.get(room+'/chat').json['messages'],[])

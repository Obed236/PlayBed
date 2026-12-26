import hashlib
import secrets
import unittest
import test_playbed

app = test_playbed.app.app
db = test_playbed.db_connection


class MobilePairingTests(unittest.TestCase):
    counter=0
    def client(self):
        type(self).counter += 1
        client=app.test_client()
        client.environ_base['REMOTE_ADDR']='198.51.100.'+str(100+self.counter)
        return client

    def login(self, c):
        handle='mobile'+secrets.token_hex(5)
        self.assertEqual(c.get('/compte').status_code,200)
        with c.session_transaction() as state:
            token=state['social_token']
        self.assertEqual(c.post('/compte/acces',data=dict(handle=handle,password='test-password-123',mode='register',token=token)).status_code,200)
        return '@'+handle

    def pairing(self,c):
        verifier=secrets.token_hex(32)
        challenge=hashlib.sha256(verifier.encode()).hexdigest()
        self.assertEqual(c.post('/api/mobile/pair/start',json={'challenge':challenge}).status_code,201)
        return verifier,challenge

    def confirm(self,web,challenge):
        self.assertEqual(web.get('/mobile/liaison?c='+challenge).status_code,200)
        with web.session_transaction() as state:
            token=state['mobile_pair_csrf']
        self.assertEqual(web.post('/mobile/liaison',data={'challenge':challenge,'token':'wrong'}).status_code,403)
        self.assertEqual(web.post('/mobile/liaison',data={'challenge':challenge,'token':token}).status_code,200)

    def test_mobile_proof_is_one_use_and_not_a_web_login(self):
        native,web=self.client(),self.client()
        v,c=self.pairing(native)
        r=native.get('/mobile/liaison?c='+c)
        self.assertEqual(r.status_code,302)
        self.assertIn('/compte',r.location)
        self.assertEqual(native.post('/api/mobile/pair/redeem',json={'verifier':v}).status_code,202)
        self.assertEqual(native.post('/api/mobile/pair/redeem',json={'verifier':c}).status_code,410)
        handle=self.login(web)
        self.confirm(web,c)
        result=native.post('/api/mobile/pair/redeem',json={'verifier':v})
        self.assertEqual(result.status_code,200)
        self.assertEqual(result.json,dict(handle=handle,expires_in=604800,local_only=True))
        self.assertEqual(result.headers['Cache-Control'],'private, no-store')
        self.assertEqual(native.get('/profil').status_code,302)
        self.assertEqual(native.post('/api/mobile/pair/redeem',json={'verifier':v}).status_code,410)

    def test_invalid_expired_and_password_change(self):
        native,web=self.client(),self.client()
        self.assertEqual(native.post('/api/mobile/pair/start',json={'challenge':'x'}).status_code,400)
        handle=self.login(web)
        v,c=self.pairing(native)
        self.confirm(web,c)
        with db() as conn:
            conn.execute('UPDATE player_accounts SET auth_version=auth_version+1 WHERE handle=?',(handle,))
        self.assertEqual(native.post('/api/mobile/pair/redeem',json={'verifier':v}).status_code,410)
        v,c=self.pairing(native)
        # Expire only this pairing, not the globally shared time module
        # (which would corrupt PostgreSQL's rate-limit integer timestamp).
        with db() as conn:
            conn.execute('UPDATE mobile_pairings SET expires_at=? WHERE challenge=?',(1,c))
        self.assertEqual(native.post('/api/mobile/pair/redeem',json={'verifier':v}).status_code,410)

    def test_deletion_request_is_reauthenticated_and_deduplicated(self):
        web=self.client();handle=self.login(web)
        self.assertEqual(web.get('/compte/supprimer').status_code,200)
        with web.session_transaction() as state:
            token=state['social_token']
        data=dict(token=token,confirm_delete='yes',password='wrong-pass')
        self.assertEqual(web.post('/compte/supprimer',data=data).status_code,400)
        data['password']='test-password-123';data['confirm_delete']=''
        self.assertEqual(web.post('/compte/supprimer',data=data).status_code,400)
        data['confirm_delete']='yes'
        for _ in range(2):
            self.assertEqual(web.post('/compte/supprimer',data=data).status_code,303)
        self.assertIn('Ton compte n’est pas encore supprimé',web.get('/compte/supprimer').text)
        with db() as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) AS n FROM admin_reports WHERE owner_key=? AND target_type='account-deletion'",('account:'+handle,)).fetchone()['n'],1)
            self.assertIsNotNone(conn.execute('SELECT 1 FROM player_accounts WHERE handle=?',(handle,)).fetchone())
        other=self.client();self.login(other)
        self.assertNotIn('Ton compte n’est pas encore supprimé',other.get('/compte/supprimer').text)

    def test_chat_block_and_report_are_account_bound(self):
        host,other=self.client(),self.client()
        first=self.login(host);second=self.login(other)
        def token(client):
            client.get('/ludo')
            with client.session_transaction() as state:
                return state['ludo_token']
        path=host.post('/ludo/create',data=dict(token=token(host),mode='online',capacity=2)).location
        code=path.rsplit('/',1)[1]
        self.assertEqual(other.post('/ludo/join',data=dict(token=token(other),code=code)).status_code,302)
        api=path+'/chat'
        def post(client,**data):
            return client.post(api,json=data,headers={'X-Ludo-Token':token(client)})
        msg=post(other,action='message',text='Message test').json['messages'][0]
        self.assertEqual(post(host,action='report',target=1,message_id=msg['id']).status_code,200)
        self.assertEqual(post(host,action='report',target=1,message_id=msg['id']).status_code,200)
        with db() as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) AS n FROM admin_reports WHERE reporter_pseudo=? AND target_value=?",(first,second)).fetchone()['n'],1)
        a='a'*24;b='b'*24
        self.assertEqual(post(host,action='join',voice=a).status_code,200)
        self.assertEqual(post(other,action='join',voice=b).status_code,200)
        self.assertEqual(len(post(host,action='poll',voice=a,after=0).json['voices']),2)
        blocked=post(host,action='block',target=1,voice=a).json
        self.assertEqual(blocked['messages'],[])
        self.assertEqual([x['seat'] for x in blocked['voices']],[0])
        self.assertEqual([x['seat'] for x in post(other,action='poll',voice=b,after=0).json['voices']],[1])
        self.assertEqual(post(other,action='signal',voice=b,target=0,target_id=a,kind='offer',payload={'sdp':'v=0\r\nm=audio 9 UDP/TLS/RTP/SAVPF 111\r\n'}).status_code,409)
        post(host,action='message',text='Hidden')
        self.assertEqual([m['text'] for m in other.get(api).json['messages']],['Message test'])
        self.assertEqual(post(host,action='unblock',target=1,voice=a).status_code,200)
        self.assertEqual(len(post(other,action='poll',voice=b,after=0).json['voices']),2)

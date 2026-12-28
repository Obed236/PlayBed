"""Real server-side guest proof, no historical identity fixture."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import json
import secrets
import unittest
from unittest.mock import patch

import test_playbed
import guest_identity as gi
import party
from database import db_connection

app = test_playbed.app.app

class GuestPartyInviteTests(unittest.TestCase):
    serial=0
    def client(self):
        c=app.test_client();type(self).serial+=1
        c.environ_base['REMOTE_ADDR']='198.19.4.'+str(type(self).serial)
        return c
    def token(self,c,key='party_csrf'):
        with c.session_transaction() as state:return state[key]
    def auth(self,c):
        c.get('/compte');name='h'+secrets.token_hex(5)
        r=c.post('/compte/acces',data={'mode':'register','handle':name,'password':'fictitious-party-password','token':self.token(c,'social_token')})
        self.assertEqual(r.status_code,200);return name
    def host(self,game='solo',opt=True):
        c=self.client();self.auth(c);self.assertEqual(c.get('/salles').status_code,200)
        r=c.post('/party/create',data={'game':game,'guest_invites':'1' if opt else '', 'party_token':self.token(c)})
        self.assertEqual(r.status_code,302);return c,r.location.rsplit('/',1)[1]
    def invite(self,c,code):return c.get('/party/invite/'+code)
    def guest(self,code,alias=None):
        c=self.client();r=self.invite(c,code);self.assertEqual(r.status_code,200)
        r=c.post('/compte/invite',data={'token':self.token(c,'social_token'),'pseudo':alias or ('party'+secrets.token_hex(4)), 'next':'/party/invite/'+code})
        self.assertEqual(r.status_code,302);self.assertEqual(r.location,'/party/invite/'+code)
        self.assertEqual(c.get(r.location).status_code,200);return c
    def join(self,c,code,**extra):return c.post('/party/invite/join',data={'code':code,'party_token':self.token(c),**extra})
    def state(self,c,code):return c.get('/party/'+code+'/state')
    def action(self,c,code,action,**fields):
        current=self.state(c,code).json
        return c.post('/party/'+code+'/state',json={'action':action,'match':current['match'],'turn':current['turn'],**fields},headers={'X-Party-Token':self.token(c)})
    def room(self,code):
        with db_connection() as conn:return json.loads(conn.execute('SELECT state FROM party_rooms WHERE code=?',(code,)).fetchone()['state'])
    def set_room(self,code,room):
        with db_connection() as conn:conn.execute('UPDATE party_rooms SET state=? WHERE code=?',(json.dumps(room),code))
    def test_generic_invite_no_bootstrap_or_room_lookup(self):
        h,code=self.host();c=self.client()
        with patch.object(party,'load',side_effect=AssertionError('Invitation must not load room')):
            for k in (code,'ABCDEF'):
                r=self.invite(c,k);self.assertEqual(r.status_code,200);self.assertIn('Continuer sans compte',r.text);self.assertIn('name="pseudo"',r.text)
                self.assertIn('no-store',r.headers['Cache-Control']);self.assertEqual(r.headers['Referrer-Policy'],'no-referrer')
        with c.session_transaction() as state:self.assertNotIn(gi.TOKEN_KEY,state)
        self.assertEqual(self.state(c,code).status_code,401)
        self.assertNotEqual(c.post('/party/invite/join',data={'code':code,'party_token':self.token(c)}).status_code,200)
        self.assertEqual(len(self.room(code)['players']),0)
    def test_host_optin_and_guest_full_round_and_replay(self):
        host,code=self.host();a=self.guest(code);b=self.guest(code);outside=self.guest(code)
        self.assertIn('Lien d’invitation sans compte',host.get('/party/'+code).text)
        self.assertEqual(host.get('/party/'+code+'/qr').status_code,200)
        self.assertEqual(self.state(outside,code).status_code,404)
        self.assertEqual(a.post('/party/invite/join',data={'code':code}).status_code,403)
        self.assertEqual(a.post('/party/invite/join',data={'code':code,'party_token':self.token(a)},headers={'Origin':'https://example.invalid'}).status_code,403)
        for c in (a,b):
            self.assertEqual(self.join(c,code,name='Fake').status_code,302)
            self.assertEqual(self.join(c,code).status_code,302)
            self.assertEqual(c.get('/party/'+code).status_code,200)
            self.assertNotEqual(c.get('/party/'+code+'/qr').status_code,200)
            self.assertNotEqual(c.post('/party/create',data={'game':'solo'}).status_code,200)
            self.assertEqual(self.action(c,code,'next').status_code,403)
        room=self.room(code);self.assertEqual(len(room['players']),2)
        for key,p in room['players'].items():
            self.assertTrue(key.startswith('guest:'));self.assertNotEqual(p['name'],'Fake')
            self.assertNotIn(key,self.state(a,code).text);self.assertNotIn(key,host.get('/party/'+code).text)
        self.assertEqual(self.action(host,code,'next').status_code,200)
        self.assertTrue(self.room(code)['started_once']);self.assertEqual(self.join(outside,code).status_code,409)
        self.assertEqual(self.join(a,code).status_code,302)
        self.assertEqual(a.post('/party/'+code+'/state',json={'action':'vote','turn':1,'match':1,'number':1}).status_code,403)
        for turn in range(1,6):
            self.assertEqual(self.action(a,code,'vote',number=1).status_code,200)
            self.assertEqual(self.action(a,code,'vote',number=1).status_code,409)
            self.assertEqual(self.action(b,code,'vote',number=2).status_code,200)
            self.assertEqual(self.action(host,code,'next').status_code,200)
        self.assertEqual(self.room(code)['turn'],0);self.assertTrue(self.state(a,code).json['admission_closed'])
        self.assertEqual(self.join(outside,code).status_code,409);self.assertEqual(self.join(a,code).status_code,302)
        self.assertEqual(self.action(host,code,'next').status_code,200)
        self.assertEqual(self.state(a,code).json['match'],2)
    def reopen(self, client, code):
        """New tab/client with the same valid, fictional session cookie."""
        resumed = self.client()
        cookie_name = app.config['SESSION_COOKIE_NAME']
        resumed.set_cookie(cookie_name, client.get_cookie(cookie_name).value)
        page = resumed.get('/party/' + code)
        self.assertEqual(page.status_code, 200)
        self.assertIn('data-role="player"', page.text)
        return resumed

    def test_active_round_survives_reopen_and_settles_once(self):
        host, code = self.host('solo')
        a, b = self.guest(code), self.guest(code)
        for player in (a, b):
            self.assertEqual(self.join(player, code).status_code, 302)
        self.assertEqual(self.action(host, code, 'next').status_code, 200)
        self.assertEqual(self.action(a, code, 'vote', number=2).status_code, 200)
        resumed = self.reopen(a, code)
        view = self.state(resumed, code).json
        self.assertEqual((view['game'], view['match'], view['turn'], view['phase'], view['mine']),
                         ('solo', 1, 1, 'vote', 2))
        self.assertEqual([p['ready'] for p in view['players']], [True, False])
        self.assertEqual([p['me'] for p in view['players']], [True, False])
        self.assertIsNone(self.state(b, code).json['mine'])
        self.assertEqual(self.action(b, code, 'vote', number=3).status_code, 200)
        # Reading the revealed scores does not commit them repeatedly.
        for client in (host, a, resumed, b):
            revealed = self.state(client, code).json
            self.assertEqual(revealed['phase'], 'reveal')
            self.assertEqual([p['score'] for p in revealed['players']], [2, 3])
        self.assertEqual([p['score'] for p in self.room(code)['players'].values()], [0, 0])
        self.assertEqual(self.action(host, code, 'next').status_code, 200)
        for client in (host, self.reopen(resumed, code), b):
            following = self.state(client, code).json
            self.assertEqual((following['match'], following['turn'], following['phase']), (1, 2, 'vote'))
            self.assertIsNone(following['mine'])
            self.assertEqual([p['ready'] for p in following['players']], [False, False])
            self.assertEqual([p['score'] for p in following['players']], [2, 3])
        self.assertEqual([p['score'] for p in self.room(code)['players'].values()], [2, 3])

    def test_bingo_keeps_personal_card_on_reopen(self):
        host = self.client()
        self.assertEqual(host.get('/compte/invite?next=/party').status_code, 200)
        alias = 'bingo' + secrets.token_hex(4)
        result = host.post('/compte/invite', data={'token': self.token(host, 'social_token'),
                           'pseudo': alias, 'next': '/party'})
        self.assertEqual((result.status_code, result.location), (302, '/party'))
        self.assertEqual(host.get('/party').status_code, 200)
        result = host.post('/party/create', data={'game': 'bingo', 'party_token': self.token(host)})
        self.assertEqual(result.status_code, 302)
        code = result.location.rsplit('/', 1)[1]
        self.assertIn('data-role="host"', host.get(result.location).text)
        a, b = self.guest(code), self.guest(code)
        for player in (a, b):
            self.assertEqual(self.join(player, code).status_code, 302)
        self.assertEqual(self.action(host, code, 'next').status_code, 200)
        room = self.room(code)
        # Compare normal responses to the card assigned by the engine (not
        # an assumed random card, nor any mutation to the game fixture).
        for client, card in zip((a, b), room['group']['cards'].values()):
            self.assertEqual(len(card), 9)
            before = self.state(client, code).json
            after = self.state(self.reopen(client, code), code).json
            self.assertEqual((after['match'], after['turn'], after['phase']), (1, 1, 'vote'))
            self.assertEqual(before['bingo_card'], card)
            self.assertEqual(after['bingo_card'], card)
            self.assertNotIn('cards', after)
            self.assertNotIn('group', after)
            self.assertEqual(sum(p['me'] for p in after['players']), 1)
        observer = self.state(host, code).json
        self.assertIsNone(observer['bingo_card'])
        self.assertNotIn('cards', observer)
        self.assertNotIn('group', observer)
        self.assertEqual(self.room(code), room)

    def test_subset_legacy_and_identity_revocation(self):
        h,code=self.host();self.assertEqual(h.post('/party/create',data={'game':'telephone','party_token':self.token(h)}).status_code,302)
        self.assertEqual(h.post('/party/create',data={'game':'solo','guest_invites':'1'}).status_code,403)
        old,legacy=self.host(opt=False)
        # Reproduce a still-live old room, not a new account-only creation.
        room=self.room(legacy);room.pop('guest_nonce');room.pop('started_once')
        room['host']=self.token(old,'party_id');self.set_room(legacy,room)
        a=self.guest(code);self.assertEqual(self.join(a,legacy).status_code,409)
        self.assertEqual(self.state(a,legacy).status_code,404)
        self.assertEqual(self.join(a,code).status_code,302)
        raw=self.token(a,'guest_token');gid=hashlib.sha256(raw.encode()).hexdigest()
        room=self.room(code);name=next(iter(room['players'].values()))['name']
        with db_connection() as conn:
            conn.execute('INSERT INTO admin_blocked_pseudos(pseudo,created_at) VALUES (?,?)',(name,datetime.now(timezone.utc).isoformat()))
        try:self.assertEqual(self.state(a,code).status_code,401)
        finally:
            with db_connection() as conn:conn.execute('DELETE FROM admin_blocked_pseudos WHERE pseudo=?',(name,))
        with db_connection() as conn:conn.execute('UPDATE guest_players SET expires_at=? WHERE id=?',(gi._now()-1,gid))
        self.assertEqual(self.state(a,code).status_code,401)
        self.assertEqual(self.room(code),room)
    def test_concurrent_same_guest_and_last_seat(self):
        h,code=self.host();a=self.guest(code);b=self.guest(code);c=self.client()
        c.set_cookie(app.config['SESSION_COOKIE_NAME'],a.get_cookie(app.config['SESSION_COOKIE_NAME']).value)
        with ThreadPoolExecutor(max_workers=2) as pool:
            result=list(pool.map(lambda x:self.join(x,code),(a,c)))
        self.assertEqual([r.status_code for r in result],[302,302]);self.assertEqual(len(self.room(code)['players']),1)
        room=self.room(code)
        for i in range(23):room['players']['account:@fake'+str(i)]={'name':'@fake'+str(i),'score':0}
        self.set_room(code,room)
        d=self.guest(code)
        with ThreadPoolExecutor(max_workers=2) as pool:
            result=list(pool.map(lambda x:self.join(x,code),(b,d)))
        self.assertEqual(sorted(r.status_code for r in result),[302,409]);self.assertEqual(len(self.room(code)['players']),25)
    def test_same_alias_not_ownership_and_signup_does_not_transfer(self):
        h,code=self.host();alias='guest'+secrets.token_hex(4);a=self.guest(code,alias);b=self.guest(code,alias)
        self.assertEqual(self.join(a,code).status_code,302);self.assertEqual(self.join(b,code).status_code,409)
        self.assertEqual(self.state(b,code).status_code,404)
        a.get('/compte');r=a.post('/compte/acces',data={'token':self.token(a,'social_token'),'mode':'register','handle':alias,'password':'fictitious-password'})
        self.assertEqual(r.status_code,200);self.assertEqual(self.state(a,code).status_code,403)
        self.assertEqual(len(self.room(code)['players']),1)

    def test_same_account_alias_guest_party_label_and_same_room_collision(self):
        owner=self.client();name=self.auth(owner)
        host,code=self.host('duel');guest=self.guest(code,name);other=self.guest(code)
        self.assertIn(name+' (invité)',self.invite(guest,code).text)
        self.assertEqual(self.join(guest,code).status_code,302)
        self.invite(owner,code)
        self.assertEqual(owner.post('/party/join',data={'code':code,'party_token':self.token(owner)}).status_code,409)
        self.assertEqual(self.state(owner,code).status_code,403)
        self.assertEqual(self.join(other,code).status_code,302)
        stored=self.room(code);self.assertEqual({p['name'] for p in stored['players'].values()},{name,next(p['name'] for p in stored['players'].values() if p['name']!=name)})
        self.assertIn(name+' (invité)',[p['name'] for p in self.state(host,code).json['players']])
        self.assertEqual(self.action(host,code,'next').status_code,200)
        view=self.state(other,code).json
        self.assertIn(name+' (invité)',view['secret'])
        stale=guest.post('/party/'+code+'/state',json={'action':'vote','match':-1,'turn':-1,'number':1},headers={'X-Party-Token':self.token(guest)})
        self.assertEqual(stale.status_code,409);self.assertIn(name+' (invité)',[p['name'] for p in stale.json['players']])
        after=self.room(code);self.assertTrue(all(' (invité)' not in p['name'] for p in after['players'].values()))
        for key in after['players']:self.assertNotIn(key,self.state(other,code).text)
        # Same base nickname remains disallowed within a single room even
        # when the account holder arrived first. No membership by name.
        host2,code2=self.host();self.invite(owner,code2)
        self.assertEqual(owner.post('/party/join',data={'code':code2,'party_token':self.token(owner)}).status_code,302)
        self.invite(guest,code2);self.assertEqual(self.join(guest,code2).status_code,409)
        self.assertEqual(self.state(guest,code2).status_code,404)
        self.assertEqual([p['name'] for p in self.state(owner,code2).json['players']],['@'+name])

    def test_account_mix_and_every_allowed_game(self):
        for game in sorted(party.GUEST_GAMES):
            with self.subTest(game=game):
                h,code=self.host(game);a=self.guest(code);b=self.client();name=self.auth(b)
                self.assertEqual(self.invite(b,code).status_code,200)
                self.assertEqual(b.post('/party/join',data={'code':code,'party_token':self.token(b)}).status_code,302)
                self.assertEqual(self.join(a,code).status_code,302)
                extras=[self.guest(code) for _ in range(max(0,party.PARTY_GAMES[game][1]-2))]
                for c in extras:self.assertEqual(self.join(c,code).status_code,302)
                self.assertEqual(self.action(h,code,'next').status_code,200)
                for c in (h,a,b):
                    r=self.state(c,code);self.assertEqual(r.status_code,200);self.assertEqual(r.json['game'],game)
                    self.assertTrue(r.json['admission_closed'])
                self.assertIn('@'+name,[p['name'] for p in self.state(a,code).json['players']])
                room=self.room(code)
                for key in room['players']:
                    if key.startswith('guest:'):
                        self.assertNotIn(key,self.state(b,code).text)
                        self.assertIn(room['players'][key]['name']+' (invité)',[p['name'] for p in self.state(b,code).json['players']])
                if game=='bingo':
                    self.assertIsNone(self.state(h,code).json['bingo_card'])
                    self.assertEqual(len(self.state(a,code).json['bingo_card']),9)
                    self.assertEqual(len(self.state(b,code).json['bingo_card']),9)

    def test_guest_host_all_titles_and_code_admission(self):
        host=self.guest("ABCDEF");host.get('/party')
        token=self.token(host);self.assertEqual(host.post('/party/create',data={'game':'solo'}).status_code,403)
        # One host per title avoids sharing the intentional create/attempt quotas.
        for game in sorted(party.PARTY_GAMES):
            with self.subTest(game=game):
                h=self.guest("ABCDEF");h.get('/party')
                made=h.post('/party/create',data={'game':game,'party_token':self.token(h)})
                self.assertEqual(made.status_code,302);code=made.location.rsplit('/',1)[1]
                self.assertEqual(h.get(made.location).status_code,200)
                self.assertEqual(h.get(made.location+'/qr').status_code,200)
                self.assertTrue(self.room(code)['host'].startswith('guest:'))
                self.assertEqual(self.room(code)['players'],{})
                self.assertEqual(self.join(h,code).status_code,302)
                self.assertEqual(self.room(code)['players'],{})
                guests=[self.guest(code) for _ in range(party.PARTY_GAMES[game][1])]
                for c in guests:
                    self.assertEqual(c.post('/party/join',data={'code':code,'party_token':self.token(c),'name':'Fake'}).status_code,302)
                    self.assertEqual(self.state(c,code).status_code,200)
                    self.assertEqual(self.action(c,code,'next').status_code,403)
                self.assertEqual(self.action(h,code,'next').status_code,200)
                self.assertTrue(self.state(h,code).json['admission_closed'])
                self.assertEqual(self.state(h,code).json['game'],game)
                self.assertNotIn(self.room(code)['host'],self.state(h,code).text)

    def test_join_rate_limit_commits_denied_attempts_and_no_room_mutation(self):
        h,code=self.host();a=self.guest(code)
        for _ in range(10):self.assertEqual(self.join(a,'ABCDEF').status_code,409)
        r=self.join(a,code);self.assertEqual(r.status_code,429);self.assertIn('Retry-After',r.headers)
        self.assertEqual(len(self.room(code)['players']),0)

    def test_alias_collision_profile_rename_returns_to_exact_invitation(self):
        host,code=self.host();alias='same'+secrets.token_hex(4);first=self.guest(code,alias);second=self.guest(code,alias)
        self.assertEqual(self.join(first,code).status_code,302)
        refusal=self.join(second,code);self.assertEqual(refusal.status_code,409)
        profile='/profil?party_invite='+code
        self.assertIn('href="'+profile+'#guest-name-title"',refusal.text)
        self.assertIn('Modifier mon pseudo invité',refusal.text)
        self.assertIn('Mon compte',refusal.text)
        page=second.get(profile);self.assertEqual(page.status_code,200)
        invitation='/party/invite/'+code
        self.assertIn('href="'+invitation+'"',page.text)
        self.assertIn('name="next" value="'+invitation+'"',page.text)
        proof=self.token(second,'guest_token')
        renamed='new'+secrets.token_hex(4)
        response=second.post('/compte/invite',data={'pseudo':renamed,'token':self.token(second,'social_token'),'next':invitation})
        self.assertEqual(response.status_code,302);self.assertEqual(response.location,invitation)
        self.assertEqual(self.token(second,'guest_token'),proof)
        self.assertEqual(second.get(invitation).status_code,200)
        self.assertEqual(self.join(second,code).status_code,302)
        self.assertEqual({p['name'] for p in self.room(code)['players'].values()},{alias,renamed})
        invalid=second.get('/profil',query_string={'party_invite':'https://example.invalid/'})
        self.assertEqual(invalid.status_code,200)
        self.assertNotIn('Retour à l’invitation',invalid.text)
        self.assertIn('name="next" value="/profil"',invalid.text)

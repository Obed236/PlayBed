"""Game signature coverage on real authenticated and chosen-guest Flask routes."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import json
import re
import secrets
import subprocess
import unittest
from unittest.mock import patch

import test_playbed
from guest_discovery_fixture import enter_chosen_guest
import test_guest_party_invites as party_fixture
from studio.originals import APPROVED
from catalog_routes import ARCHIVED_DRILLS
from database import db_connection

app=test_playbed.app.app
games=test_playbed.app.GAMES
MARKER='data-launch-mode="'
ASSET='js/game-launch.js'
SELECTORS={'ludo','action-verite','imposteur'}
HYBRIDS={'puissance4','reversi','echecs','dames','bataille-navale','huit-americain'}


class GameLaunchTests(unittest.TestCase):
    def client(self,number):
        c=app.test_client();c.environ_base["REMOTE_ADDR"]=f"198.18.25.{number}";return c

    def account(self,number):
        c=self.client(number);c.get('/compte')
        with c.session_transaction() as state:token=state['social_token']
        self.assertEqual(c.post('/compte/acces',data={'mode':'register','handle':'launchqa'+secrets.token_hex(4),
            'password':'fictitious-launch-only-password','token':token}).status_code,200)
        return c

    def mode(self,r,expected):
        self.assertEqual(r.status_code,200,r.request.path)
        if expected is None:
            self.assertNotIn(MARKER,r.text);self.assertNotIn(ASSET,r.text)
        else:
            self.assertEqual(r.text.count(MARKER),1,r.request.path)
            self.assertIn(MARKER+expected+'"',r.text,r.request.path)
            self.assertIn('css/game-launch.css',r.text)
            self.assertIn(ASSET,r.text)
            self.assertNotIn('pb-game-launch"',r.text) # created only by client, no overlay HTML

    def test_all_actual_entries_and_public_exclusions(self):
        c=self.account(1);guest=self.client(2)
        enter_chosen_guest(self,guest,'/start/pom','launchguestqa')
        self.assertEqual(len(games),100+len(APPROVED)-26+len(ARCHIVED_DRILLS))
        for slug in games:
            with self.subTest(slug=slug):
                r=c.get('/start/'+slug,follow_redirects=True)
                self.mode(r,None if slug in SELECTORS else 'room' if slug in HYBRIDS else 'entry')
                g=guest.get('/start/'+slug,follow_redirects=True)
                self.assertFalse(g.request.path.startswith('/compte'),slug)
                self.mode(g,None if slug in SELECTORS else 'room' if slug in HYBRIDS else 'entry')
                if slug in APPROVED:
                    asset=c.get('/arcade/originals/'+slug+'/game.js')
                    self.assertEqual(asset.status_code,200);self.assertNotIn(ASSET,asset.text)
                self.mode(c.get('/jeux/'+slug),None)
        for path in ('/','/jeux','/compte','/profil','/classement','/salles','/party','/ludo','/action-verite','/imposteur','/admin/login'):
            self.mode(c.get(path,follow_redirects=True),None)
        for path in ('/','/jeux','/compte','/compte/invite','/classement','/admin/login'):
            self.mode(self.client(3).get(path),None)

    def test_legacy_post_no_replay_and_game_time_untouched(self):
        c=self.account(4);self.mode(c.get('/start/pom',follow_redirects=True),'entry')
        with c.session_transaction() as state:secret=state['current_game']['secret']
        result=c.post('/play/pom',data={'guess':secret})
        self.mode(result,None);self.assertIn('Tu as gagné',result.text)
        self.mode(c.get('/restart/pom',follow_redirects=True),'entry')
        self.mode(c.get('/arcade/calcul'),'entry')
        with c.session_transaction() as state:started=state['extra_calcul']['started_at']
        self.mode(c.post('/arcade/calcul',data={'answer':'0'}),None)
        with c.session_transaction() as state:self.assertEqual(state['extra_calcul']['started_at'],started)

    def test_room_signature_marker_and_actual_state_without_early_gate(self):
        h=self.account(5);self.mode(h.get('/ludo'),None)
        with h.session_transaction() as state:token=state['ludo_token']
        for mode in ('local','solo','online'):
            r=h.post('/ludo/create',data={'mode':mode,'capacity':2,'token':token})
            self.assertEqual(r.status_code,302)
            page=h.get(r.location);self.mode(page,'room')
            self.assertEqual('data-ludo-fresh="true"' in page.text,mode!='online')
            self.assertNotIn('data-ludo-fresh="true"',h.get(r.location).text)
            state=h.get(r.location+'/state')
            self.assertEqual(state.status_code,200)
            self.assertEqual(state.json['started'],mode!='online')
            self.assertNotIn(MARKER,state.text)
        fixture=party_fixture.GuestPartyInviteTests()
        host,code=fixture.host('solo')
        a,b=fixture.guest(code),fixture.guest(code)
        self.mode(fixture.invite(a,code),None)
        for player in (a,b):self.assertEqual(fixture.join(player,code).status_code,302)
        for who in (host,a,b):
            self.mode(who.get('/party/'+code),'room')
            self.assertEqual(fixture.state(who,code).json['phase'],'lobby')
        self.assertEqual(fixture.action(host,code,'next').status_code,200)
        self.assertEqual(fixture.state(a,code).json['phase'],'vote')
        self.assertNotIn(MARKER,fixture.state(a,code).text)

    def test_local_creation_marker_consumed_once_without_room_changes(self):
        account=self.account(14);guest=self.client(15)
        enter_chosen_guest(self,guest,'/start/pom','launchlocalqa')
        outsider=self.account(16)
        def record(code):
            with db_connection() as conn:
                row=conn.execute('SELECT state,expires_at FROM ludo_rooms WHERE code=?',(code,)).fetchone()
                return json.loads(row['state']),row['expires_at']
        for player,mode in ((account,'local'),(guest,'solo')):
            self.mode(player.get('/ludo'),None)
            with player.session_transaction() as state:token=state['ludo_token']
            made=player.post('/ludo/create',data={'mode':mode,'capacity':2,'token':token})
            self.assertEqual(made.status_code,302);room=made.location;code=room.rsplit('/',1)[1]
            before,expiry=record(code);self.assertIs(before.pop('launch_pending'),True)
            state=player.get(room+'/state');self.assertEqual(state.status_code,200)
            self.assertNotIn('launch_pending',state.json)
            self.assertEqual(outsider.get(room).status_code,404)
            self.assertIs(record(code)[0]['launch_pending'],True)
            head=player.head(room);self.assertEqual(head.status_code,200);self.assertEqual(head.data,b'')
            self.assertIs(record(code)[0]['launch_pending'],True)
            options=player.options(room);self.assertEqual(options.status_code,200);self.assertIn('GET',options.headers['Allow'])
            self.assertIs(record(code)[0]['launch_pending'],True)
            # Same authorized session, two GETs can race. Only one must show
            # the decorative signature; even a read of game state cannot consume it.
            sibling=self.client(17);cookie=player.get_cookie(app.config['SESSION_COOKIE_NAME'])
            sibling.set_cookie(app.config['SESSION_COOKIE_NAME'],cookie.value)
            with ThreadPoolExecutor(max_workers=2) as pool:
                results=list(pool.map(lambda c:c.get(room),(player,sibling)))
            for response in results:self.mode(response,'room')
            self.assertEqual(sum('data-ludo-fresh="true"' in r.text for r in results),1)
            after,after_expiry=record(code);self.assertEqual(after,before);self.assertEqual(after_expiry,expiry)
            self.assertNotIn('data-ludo-fresh="true"',player.get(room).text)
            self.assertNotIn('data-ludo-fresh="true"',sibling.get(room).text)
            self.assertEqual(player.get(room+'/state').json,state.json)
        # If a client has already played via the real API before ever
        # rendering the page, the stale marker must not announce a new match.
        account.get('/ludo')
        with account.session_transaction() as state:token=state['ludo_token']
        made=account.post('/ludo/create',data={'mode':'local','capacity':2,'token':token})
        room=made.location;code=room.rsplit('/',1)[1]
        api=account.get(room+'/state').json
        advanced=account.post(room+'/state',json={'action':'roll','revision':api['revision']},
                              headers={'X-Ludo-Token':token})
        self.assertEqual(advanced.status_code,200)
        prior,expiry=record(code);self.assertGreater(prior['revision'],0)
        self.assertIs(prior.pop('launch_pending'),True)
        self.assertNotIn('data-ludo-fresh="true"',account.get(room).text)
        self.assertEqual(record(code),(prior,expiry))
        # Online rooms never get the local marker or the special update.
        account.get('/ludo')
        with account.session_transaction() as state:token=state['ludo_token']
        online=account.post('/ludo/create',data={'mode':'online','capacity':2,'token':token})
        room=online.location;code=room.rsplit('/',1)[1];before=record(code)
        self.assertNotIn('launch_pending',before[0])
        self.assertNotIn('data-ludo-fresh="true"',account.get(room).text)
        self.assertEqual(record(code),before)

    def test_standalone_timed_game_signature_before_start(self):
        c=self.account(18)
        r=c.get('/start/sablier-de-brume',follow_redirects=True)
        self.mode(r,'entry')
        self.assertIn('id="stage" data-state="ready"',r.text)
        self.assertIn('id="action"',r.text)
        # The approved package is unchanged; signature never starts its clock.
        self.assertNotIn('PlayBedLaunch',c.get('/arcade/originals/sablier-de-brume/game.js').text)

    def test_av_local_phase_without_launch_on_setup_or_turn_update(self):
        c=self.account(6)
        start=c.get('/action-verite/local');self.mode(start,'server-room')
        self.assertIn('data-launch-phase="waiting"',start.text)
        posted=c.post('/action-verite/local',data={'action':'setup','player_count':'2',
            'player_name':['QA Un','QA Deux'],'player_age':['20','20']},follow_redirects=True)
        self.mode(posted,'server-room');self.assertIn('data-launch-phase="playing"',posted.text)
        turn=c.post('/action-verite/local',data={'action':'next'},follow_redirects=True)
        self.mode(turn,'server-room');self.assertIn('data-launch-phase="playing"',turn.text)

    def test_server_room_member_phases_and_nonmember_exclusions(self):
        owner,a,b=self.account(7),self.account(8),self.account(9)
        made=owner.post('/imposteur/creer',data={'visibility':'private','max_players':'3','impostor_count':'1'})
        self.assertEqual(made.status_code,302);room=made.location;code=room.rsplit('/',1)[1]
        outsider=self.account(10)
        self.mode(outsider.get(room,follow_redirects=True),None)
        for player in (a,b):self.assertEqual(player.post('/imposteur/rejoindre',data={'code':code}).location,room)
        for player in (owner,a,b):
            r=player.get(room);self.mode(r,'server-room');self.assertIn('data-launch-phase="waiting"',r.text)
        from test_guest_group_modes import GuestGroupModes
        marker=GuestGroupModes().im_marker(owner,room+'/demarrer')
        self.assertIsNotNone(marker)
        self.assertEqual(owner.post(room+'/demarrer',data={'im_turn':marker}).location,room)
        for player in (owner,a,b):
            r=player.get(room);self.mode(r,'server-room');self.assertIn('data-launch-phase="playing"',r.text)
        made=owner.post('/action-verite/classe/creer',data={'age':'20'})
        self.assertEqual(made.status_code,302);room=made.location;code=room.rsplit('/',1)[1]
        self.mode(outsider.get(room,follow_redirects=True),None)
        self.assertEqual(a.post('/action-verite/classe/rejoindre',data={'code':code,'age':'20'}).location,room)
        for player in (owner,a):
            r=player.get(room);self.mode(r,'server-room');self.assertIn('data-launch-phase="waiting"',r.text)
        self.assertEqual(owner.post(room+'/demarrer',data={'game':'av'}).location,room)
        for player in (owner,a):
            r=player.get(room);self.mode(r,'server-room');self.assertIn('data-launch-phase="playing"',r.text)

    def test_hybrid_actual_local_and_online_start_states(self):
        guest=self.client(11);enter_chosen_guest(self,guest,'/start/puissance4','launchhybridhttp')
        host,friend=self.account(12),self.account(13)
        families=(('strategy','puissance4','strategy_token','X-Strategy-Token','local'),
                  ('strategy','reversi','strategy_token','X-Strategy-Token','solo'),
                  ('classics','echecs','classics_token','X-Classics-Token','local'),
                  ('classics','dames','classics_token','X-Classics-Token','solo'),
                  ('naval-cards','bataille-navale','naval_token','X-Naval-Token','solo'),
                  ('naval-cards','huit-americain','naval_token','X-Naval-Token','local'))
        for family,slug,session_key,header,mode in families:
            path=f'/api/{family}/{slug}';entry=f'/arcade/{family}/{slug}'
            def headers(client):
                self.mode(client.get(entry),'room')
                with client.session_transaction() as state:return {header:state[session_key]}
            g=guest.post(path,json={'action':'create','mode':mode},headers=headers(guest))
            self.assertEqual(g.status_code,200);self.assertNotIn(MARKER,g.text)
            if family=='naval-cards':
                self.assertEqual(g.json['phase'],'placement' if slug=='bataille-navale' else 'play')
                if slug=='bataille-navale':
                    r=guest.post(path,json={'action':'ready','code':g.json['code'],'revision':g.json['revision']},headers=headers(guest))
                    self.assertEqual(r.json['phase'],'play')
            else:self.assertTrue(g.json['ready'])
            a=host.post(path,json={'action':'create','mode':'online','capacity':2},headers=headers(host))
            self.assertEqual(a.status_code,200);code=a.json['code']
            self.assertEqual(a.json.get('phase','lobby'),'lobby')
            if 'ready' in a.json:self.assertFalse(a.json['ready'])
            b=friend.post(path,json={'action':'join','code':code},headers=headers(friend))
            self.assertEqual(b.status_code,200)
            current=host.get(path,query_string={'code':code}).json
            if family=='naval-cards':
                if slug=='huit-americain':
                    self.assertEqual(current['phase'],'lobby')
                    current=host.post(path,json={'action':'start','code':code,'revision':current['revision']},headers=headers(host)).json
                self.assertEqual(current['phase'],'placement' if slug=='bataille-navale' else 'play')
            else:self.assertTrue(current['ready'])

    def test_javascript_lifecycle_model(self):
        subprocess.run(['node',str(Path(__file__).with_name('game_launch_dom.cjs'))],check=True,timeout=15)

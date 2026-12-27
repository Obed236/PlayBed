"""Profile display uses real score/identity contexts, not invented data."""
from datetime import datetime, timezone
from html.parser import HTMLParser
import secrets
import unittest

from flask import template_rendered
import test_playbed
from database import db_connection
from guest_discovery_fixture import enter_chosen_guest

app=test_playbed.app.app


class ProfileMarkup(HTMLParser):
    def __init__(self,body):
        super().__init__()
        self.tags=[]
        self.feed(body)
    def handle_starttag(self,tag,attrs):
        self.tags.append((tag,dict(attrs)))
    def find(self,tag,**attrs):
        return [v for k,v in self.tags if k==tag and all(v.get(a)==b for a,b in attrs.items())]


class ProfileVisual(unittest.TestCase):
    def browser(self,index):
        c=app.test_client()
        c.environ_base['REMOTE_ADDR']=f'198.18.92.{index}'
        return c
    def account(self,c,alias):
        self.assertEqual(c.get('/compte?vue=inscription').status_code,200)
        with c.session_transaction() as state:token=state['social_token']
        created=c.post('/compte/acces',data={'mode':'register','token':token,'handle':alias,'password':'fictitious-profile-password'})
        self.assertEqual(created.status_code,200)
        self.assertIn('id="recovery-code"',created.text)
    def profile(self,c,path='/profil'):
        contexts=[]
        def record(sender,template,context,**extra):contexts.append((template.name,context))
        with template_rendered.connected_to(record,app):
            page=c.get(path)
        self.assertEqual(page.status_code,200)
        self.assertIn('no-store',page.headers['Cache-Control'])
        self.assertIn('noindex',page.text)
        self.assertIn('profile-playbed.css',page.text)
        self.assertEqual(len(contexts),1)
        return page,contexts[0][1]
    def finish_game(self,c):
        self.assertEqual(c.get('/start/pom',follow_redirects=True).status_code,200)
        with c.session_transaction() as state:secret=state['current_game']['secret']
        result=c.post('/play/pom',data={'guess':secret})
        self.assertEqual(result.status_code,200);self.assertIn('Tu as gagné',result.text)

    def test_account_identity_rank_challenge_progress_and_all_links(self):
        c=self.browser(11);alias='viewqa'+secrets.token_hex(4)
        self.account(c,alias)
        first,ctx=self.profile(c)
        challenge=ctx['challenge']
        stamp=datetime.now(timezone.utc).isoformat()
        with db_connection() as conn:
            conn.execute('INSERT INTO scores(pseudo,game,points,created_at) VALUES (?,?,?,?)',('@'+alias,challenge['game'],challenge['target']+7,stamp))
        self.finish_game(c)
        page,ctx=self.profile(c)
        dom=ProfileMarkup(page.text)
        self.assertIn('<h1>@'+alias+'</h1>',page.text)
        self.assertNotIn('Compte connecté',page.text)
        self.assertIn('class="profile-avatar"',page.text)
        self.assertIn('class="profile-rank" href="/classement"',page.text)
        self.assertIn(f'#{ctx["engagement_ranks"]["general"]}',page.text)
        self.assertEqual(ctx['stats']['games_played'],2)
        self.assertEqual(ctx['growth_progress']['stats'],ctx['stats'])
        self.assertGreater(ctx['growth_progress']['xp'],0)
        self.assertIn(f'Niveau {ctx["growth_progress"]["level"]}',page.text)
        self.assertIn(f'{ctx["growth_progress"]["xp"]} XP',page.text)
        self.assertEqual(dom.find('div',role='progressbar',**{'aria-label':f'Progression vers le niveau {ctx["growth_progress"]["next_level"]}'})[0]['aria-valuenow'],str(ctx['growth_progress']['percent']))
        self.assertIn('Réussi aujourd’hui',page.text)
        self.assertIn('Points cumulés',page.text);self.assertIn('Points de défi (virtuels)',page.text)
        self.assertIn('Distincts des points cumulés.',page.text)
        self.assertIn(str(ctx['versus_wallet']['balance']),page.text)
        self.assertEqual(len(dom.find('a',href='/jeux',**{'class':'primary-button profile-play'})),1)
        daily=dom.find('a',**{'data-source':'daily-challenge'})
        self.assertEqual(len(daily),1);self.assertEqual(daily[0]['href'],'/start/'+challenge['game'])
        self.assertLess(page.text.index('class="profile-identity"'),page.text.index('class="daily-card profile-daily"'))
        self.assertLess(page.text.index('class="daily-card profile-daily"'),page.text.index('aria-label="Mes statistiques"'))
        self.assertIn('data-share-url=',page.text)
        self.assertIn('href="/joueur/@'+alias+'"',page.text)
        self.assertIn('href="#compte"',page.text)
        self.assertEqual(len(dom.find('input',name='avatar')),6)
        for action in ('avatar','amis','nouveau-code','sortir'):
            self.assertTrue(dom.find('form',action='/compte/'+action))
        expected={slug for slug,g in ctx['games'].items() if g.get('score_enabled',True)}
        self.assertEqual({a['data-game-start'] for a in dom.find('a',**{'data-source':'profile'})},expected)
        self.assertEqual(len(dom.find('details',**{'class':'profile-panel profile-disclosure rank-period-section'})),1)
        self.assertTrue(ctx['engagement_streak']['played_today'])
        with db_connection() as conn:
            total=conn.execute('SELECT SUM(points) AS total FROM scores WHERE pseudo=?',('@'+alias,)).fetchone()['total']
        self.assertEqual(ctx['stats']['total_points'],total)

    def test_guest_private_results_only_and_invitation_return(self):
        alias='privateqa'+secrets.token_hex(4)
        owner=self.browser(12);self.account(owner,alias);self.finish_game(owner)
        a,b=self.browser(13),self.browser(14)
        for c in (a,b):enter_chosen_guest(self,c,'/start/pom',alias)
        self.finish_game(a)
        ap,ac=self.profile(a);bp,bc=self.profile(b)
        self.assertIn('<h1>'+alias+' (invité)</h1>',ap.text)
        self.assertIn('PROFIL INVITÉ',ap.text)
        self.assertGreater(ac['stats']['total_points'],0)
        self.assertEqual(bc['stats']['total_points'],0)
        self.assertEqual(bc['stats']['games_played'],0)
        for page in (ap,bp):
            self.assertNotIn('data-share-url=',page.text)
            self.assertNotIn('Points de défi (virtuels)',page.text)
            self.assertNotIn('Rang général',page.text)
            self.assertNotIn('class="growth-bar"',page.text)
            self.assertIn('href="/jeux">Jouer',page.text)
            self.assertIn('href="/compte">Rattacher mes scores',page.text)
            self.assertIn('Un pseudo seul ne suffit pas',page.text)
            self.assertIn('au plus 24 h',page.text)
            self.assertIn('Les records locaux',page.text)
        invited,ctx=self.profile(a,'/profil?party_invite=ABC234')
        dom=ProfileMarkup(invited.text)
        self.assertEqual(dom.find('input',name='next')[0]['value'],'/party/invite/ABC234')
        self.assertIn('href="/party/invite/ABC234">Retour à l’invitation',invited.text)
        with a.session_transaction() as state:
            self.assertNotIn('handle',state)
            self.assertTrue(state['guest_token'])

    def test_two_accounts_in_one_client_display_only_their_own_results(self):
        same_browser,other=self.browser(15),self.browser(16)
        suffix=secrets.token_hex(4)
        alias_a='switcha'+suffix
        alias_b='switchb'+suffix
        self.account(same_browser,alias_a)
        self.account(other,alias_b)
        self.finish_game(same_browser)
        before,ctx_a=self.profile(same_browser)
        self.assertIn('<h1>@'+alias_a+'</h1>',before.text)
        self.assertEqual(ctx_a['stats']['games_played'],1)
        self.assertGreater(ctx_a['stats']['total_points'],0)
        self.assertEqual([row['game'] for row in ctx_a['recent']],['pom'])
        self.assertGreater(ctx_a['growth_progress']['xp'],0)
        self.assertTrue(ctx_a['engagement_streak']['played_today'])

        def logout():
            with same_browser.session_transaction() as state:
                token=state['social_token']
            self.assertEqual(same_browser.post('/compte/sortir',data={'token':token}).status_code,302)
            self.assertEqual(same_browser.get('/profil').status_code,302)
        def login(alias):
            self.assertEqual(same_browser.get('/compte?next=/profil').status_code,200)
            with same_browser.session_transaction() as state:
                self.assertNotIn('handle',state)
                token=state['social_token']
            result=same_browser.post('/compte/acces',data={
                'mode':'login','handle':alias,'password':'fictitious-profile-password',
                'token':token,'next':'/profil',
            })
            self.assertEqual(result.status_code,302)
            self.assertEqual(result.location,'/profil')

        logout();login(alias_b)
        empty,ctx_b=self.profile(same_browser)
        self.assertIn('<h1>@'+alias_b+'</h1>',empty.text)
        self.assertEqual(ctx_b['stats'],{'games_played':0,'total_points':0,'best_score':0,'distinct_games':0})
        self.assertEqual(ctx_b['recent'],[])
        self.assertEqual(ctx_b['by_game'],{})
        self.assertEqual(ctx_b['growth_progress']['xp'],0)
        self.assertEqual(ctx_b['growth_progress']['level'],1)
        self.assertEqual(ctx_b['engagement_streak']['current'],0)
        self.assertFalse(ctx_b['engagement_streak']['played_today'])
        self.assertIsNone(ctx_b['engagement_ranks']['general'])
        self.assertIn('Aucune partie enregistrée pour l’instant.',empty.text)
        self.assertNotIn('class="profile-results"',empty.text)
        self.assertNotIn('Reprendre',empty.text)
        self.assertIn('href="/jeux">Jouer',empty.text)
        # Another session of B sees the same empty profile; switching back
        # on the very same client restores A's actual server history.
        _,other_b=self.profile(other)
        self.assertEqual(other_b['stats'],ctx_b['stats'])
        logout();login(alias_a)
        restored,restored_a=self.profile(same_browser)
        self.assertEqual(restored_a['stats'],ctx_a['stats'])
        self.assertEqual(restored_a['recent'],ctx_a['recent'])
        self.assertEqual(restored_a['growth_progress'],ctx_a['growth_progress'])
        self.assertEqual(restored_a['engagement_streak'],ctx_a['engagement_streak'])
        self.assertIn('<h1>@'+alias_a+'</h1>',restored.text)
        self.assertIn('class="profile-results"',restored.text)
        self.assertNotIn('Reprendre',restored.text)

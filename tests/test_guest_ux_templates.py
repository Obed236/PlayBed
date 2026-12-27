"""Read-only guest interface rendering; authorization is tested separately."""
from contextlib import contextmanager, nullcontext
import secrets
from html.parser import HTMLParser
from unittest.mock import patch
import unittest
from flask import render_template, session, url_for

import test_playbed
import identity_policy
import social

app = test_playbed.app.app
games = test_playbed.app.GAMES


class Elements(HTMLParser):
    def __init__(self):
        super().__init__();self.tags=[]
    def handle_starttag(self, tag, attrs):
        self.tags.append((tag,dict(attrs)))
    def find(self, tag, **attrs):
        return [a for name,a in self.tags if name==tag and all(a.get(k)==v for k,v in attrs.items())]


def parsed(text):
    p=Elements();p.feed(text);return p


@contextmanager
def guest_rendering_only():
    """The independent UX patch can test actual route templates before auth merges.

    This is just a renderer fixture, not evidence that guest auth works. The
    integrated account and gate tests cover real server identity and ownership.
    """
    processors=list(app.template_context_processors[None])
    with (patch.object(identity_policy,'player_pseudo',lambda:session.get('handle') or session.get('pseudo')),
          patch.object(identity_policy,'enforce',lambda:None),
          patch.dict(app.template_context_processors,{None:processors+[lambda:{'verified_guest':True}]})):
        yield


class GuestUxTemplateTests(unittest.TestCase):
    def guest_context(self):
        return nullcontext() if 'social.guest_alias' in app.view_functions else guest_rendering_only()

    def guest(self):
        client=app.test_client()
        client.environ_base['REMOTE_ADDR']='192.0.2.227'
        self.alias='inviteux'+secrets.token_hex(4) if 'social.guest_alias' in app.view_functions else 'invite_uxqa'
        if 'social.guest_alias' in app.view_functions:
            prompt=client.get('/start/pom',follow_redirects=True)
            self.assertEqual(prompt.request.path,'/compte/invite')
            self.assertIn('name="pseudo"',prompt.text)
            self.assertNotIn('name="password"',prompt.text)
            with client.session_transaction() as state:token=state['social_token']
            self.assertEqual(client.post('/compte/invite',data={'token':token,'pseudo':self.alias,'next':'/profil'},follow_redirects=True).status_code,200)
        else:
            with client.session_transaction() as state:
                state.update(pseudo=self.alias,social_token='local-render-fixture')
        return client

    def test_public_copy_and_catalogue_modes(self):
        client=app.test_client()
        home=client.get('/');self.assertEqual(home.status_code,200)
        self.assertIn('Joue sans compte.',home.text)
        self.assertNotIn('Connecte-toi pour jouer à',home.text)
        self.assertIn('Tous les jeux et les salles privées sont accessibles avec ton pseudo.',home.text)
        solo=client.get('/jeux?mode=solo&q=Memory');self.assertEqual(solo.status_code,200)
        self.assertNotIn('class="tile-account-note"',solo.text)
        online=client.get('/jeux?q=Bingo');self.assertEqual(online.status_code,200)
        self.assertNotIn('class="tile-account-note">Compte requis',online.text)
        restricted=client.get('/jeux?q=Imposteur')
        self.assertNotIn('class="tile-account-note">Compte requis',restricted.text)
        self.assertIn('simple pseudo',client.get('/jeux/ludo').text)
        self.assertIn('sans compte',client.get('/jeux/imposteur').text)
        for path in ('/faq','/comment-jouer','/conditions-utilisation','/politique-confidentialite'):
            page=client.get(path);self.assertEqual(page.status_code,200)
            self.assertIn('invité',page.text)

    def test_verified_guest_rendering_hybrid_menus_and_optional_cta(self):
        with self.guest_context():
            c=self.guest()
            home=c.get('/');self.assertEqual(home.status_code,200)
            self.assertIn('Tu joues en invité.',home.text)
            self.assertIn('Pseudo invité : '+self.alias,home.text)
            self.assertIn('Mon profil invité',home.text)
            self.assertNotIn('data-recent-game=',home.text)
            for path,form_id,form_class in (('/arcade/strategy/puissance4',None,'strategy-join'),('/arcade/classics/echecs',None,'classics-join'),('/arcade/naval-cards/huit-americain','nc-join',None)):
                with self.subTest(path=path):
                    page=c.get(path);self.assertEqual(page.status_code,200)
                    dom=parsed(page.text)
                    hidden_online=dom.find('button',**{'data-mode':'online'});self.assertEqual(len(hidden_online),1)
                    self.assertNotIn('hidden',hidden_online[0]);self.assertNotIn('disabled',hidden_online[0])
                    form=dom.find('form',**({'id':form_id} if form_id else {'class':form_class}))
                    self.assertEqual(len(form),1);self.assertNotIn('inert',form[0])
                    self.assertNotIn('Un compte est nécessaire pour créer ou rejoindre un salon en ligne.',page.text)
                    self.assertIn('data-recent-game=',page.text)
            ludo=c.get('/ludo');self.assertEqual(ludo.status_code,200)
            dom=parsed(ludo.text)
            self.assertEqual(len(dom.find('input',name='mode')),3)
            self.assertTrue(dom.find('input',name='mode',value='online'))
            self.assertTrue(all('readonly' in field or field.get('type')=='hidden' for field in dom.find('input',name='name')))
            self.assertIn('Pseudo invité : '+self.alias,ludo.text)
            av=c.get('/action-verite');self.assertIn('Lancer une partie locale',av.text)
            self.assertIn('href="/action-verite/classe/creer"',av.text)
            self.assertIn('href="/action-verite/classe/rejoindre"',av.text)
            self.assertNotIn('compte gratuit est nécessaire',av.text)
            page=c.get('/start/pom',follow_redirects=True);self.assertEqual(page.status_code,200)
            self.assertNotIn('aria-label="Conserver mes résultats"',page.text)
            with c.session_transaction() as state:secret=state['current_game']['secret']
            result=c.post('/play/pom',data={'guess':secret});self.assertEqual(result.status_code,200)
            self.assertIn('aria-label="Conserver mes résultats"',result.text)
            self.assertIn('Créer un défi (compte requis)',result.text)
            self.assertIn('/compte?next=/start/pom',result.text)

    def test_guest_registration_and_private_profile_template(self):
        # In this isolated template branch the profile endpoint and guest alias
        # handler are supplied by the other candidate. Stub only that URL.
        original=app.jinja_env.globals['url_for']
        def fixture_url(endpoint,**values):
            if endpoint=='social.guest_alias' and endpoint not in app.view_functions:return '/compte/invite'
            return original(endpoint,**values)
        with app.test_request_context('/profil'), patch.dict(app.jinja_env.globals,{'url_for':fixture_url}):
            session['social_token']='template-token'
            text=render_template('guest_profile.html',verified_guest=True,guest={'pseudo':'invite_uxqa'},pseudo='invite_uxqa',stats={'games_played':1,'total_points':100,'best_score':100,'distinct_games':1},recent=[{'game':'memory','points':100}],games=games)
            self.assertIn('PROFIL INVITÉ',text);self.assertIn('Mes derniers scores privés',text)
            self.assertNotIn('Mon profil public',text);self.assertNotIn('Partager mon profil',text)
            self.assertIn('action="/compte/invite"',text)
            self.assertIn('name="pseudo" value="invite_uxqa"',text)
        c=self.guest()
        with self.guest_context():
            old=social.account_context
            def fixture_context():
                values=old();values.update(guest={'pseudo':self.alias},suggested_handle=self.alias);return values
            with (nullcontext() if 'social.guest_alias' in app.view_functions else patch.object(social,'account_context',fixture_context)):
                response=c.get('/compte?next=/start/memory');self.assertEqual(response.status_code,200)
                self.assertIn('href="/start/memory">Continuer à jouer en invité',response.text)
                hub=c.get('/compte',query_string={'next':'/salles?jeu=party&party_game=bingo'})
                self.assertIn('href="/salles?jeu=party&amp;party_game=bingo">Continuer à jouer en invité',hub.text)
                restricted=c.get('/compte',query_string={'next':'/affronter'})
                self.assertIn('href="/jeux">Continuer à jouer en invité',restricted.text)
                foreign=c.get('/compte',query_string={'next':'https://example.invalid/salles'})
                self.assertIn('href="/jeux">Continuer à jouer en invité',foreign.text)
                self.assertIn('name="guest_login_confirm" value="1" required',response.text)
                self.assertIn('name="guest_login_confirm" value="merge" required',response.text)
                self.assertIn('name="next" value="/start/memory"',response.text)
                self.assertIn(f'name="handle" value="{self.alias}"',response.text)
                self.assertIn('name="mode" value="login"',response.text)
                self.assertNotIn('name="mode" value="register"',response.text)
                reg=c.get('/compte',query_string={'vue':'inscription','next':'/start/memory'})
                self.assertIn('name="mode" value="register"',reg.text)
                self.assertNotIn('name="mode" value="login"',reg.text)
                self.assertIn('name="next" value="/start/memory"',reg.text)
                self.assertIn(f'name="handle" value="{self.alias}"',reg.text)

"""Actual start routes, not fabricated modes; visual layout changes only."""
from html.parser import HTMLParser
import secrets
import unittest

import test_playbed
from guest_discovery_fixture import enter_chosen_guest
from strategy_games import STRATEGY_GAMES
from classics_games import CLASSICS_GAMES
from naval_cards import NAVAL_CARDS_GAMES
from abstract_games import ABSTRACT_GAMES
from board_games_plus import BOARD_PLUS_GAMES
from tabletop_games import TABLETOP_GAMES

app=test_playbed.app.app


class MenuHTML(HTMLParser):
    def __init__(self,body):
        super().__init__()
        self.tags=[]
        self.feed(body)
    def handle_starttag(self,tag,attrs):
        self.tags.append((tag,dict(attrs)))
    def find(self,tag,**attrs):
        return [v for k,v in self.tags if k==tag and all(v.get(a)==b for a,b in attrs.items())]


class LaunchMenusCompact(unittest.TestCase):
    def test_all_nineteen_modal_games_keep_actual_modes_parameters_and_routes(self):
        client=app.test_client()
        client.environ_base['REMOTE_ADDR']='198.19.91.18'
        page=enter_chosen_guest(self,client,'/start/puissance4','launchqa'+secrets.token_hex(4))
        self.assertEqual(page.status_code,200)
        families=(
            (STRATEGY_GAMES,'strategy','strategy-hero',{'solo','local','online'},'strategy-code'),
            (CLASSICS_GAMES,'classics','classics-poster',{'solo','local','online'},'classics-code'),
            (NAVAL_CARDS_GAMES,'naval-cards','nc-cover',None,'nc-code'),
            (ABSTRACT_GAMES,'abstract','ag-banner',{'solo','local'},None),
            (BOARD_PLUS_GAMES,'board-plus','bp-banner',{'solo','local'},None),
            (TABLETOP_GAMES,'tabletop','tt-illustration',None,None),
        )
        seen=set()
        for registry,family,art,mode_set,code in families:
            for slug in registry:
                with self.subTest(slug=slug):
                    self.assertNotIn(slug,seen);seen.add(slug)
                    expected=mode_set if mode_set is not None else (
                        {'solo','online'} if slug=='bataille-navale' else
                        {'solo','local','online'} if slug=='huit-americain' else
                        {'solo'} if slug=='rami' else {'solo','local'})
                    response=client.get('/start/'+slug,follow_redirects=True)
                    self.assertEqual(response.status_code,200)
                    self.assertEqual(response.request.path,f'/arcade/{family}/{slug}')
                    self.assertIn('no-store',response.headers['Cache-Control'])
                    self.assertIn('launch-menus-compact.css',response.text)
                    doc=MenuHTML(response.text)
                    menus=[v for tag,v in doc.tags if tag=='section' and 'pb-launch-menu' in v.get('class','').split()]
                    self.assertEqual(len(menus),1)
                    self.assertEqual({v['data-mode'] for tag,v in doc.tags if tag=='button' and 'data-mode' in v},expected)
                    art_index=next(i for i,(tag,v) in enumerate(doc.tags) if tag=='div' and art in v.get('class','').split())
                    self.assertEqual(doc.tags[art_index][1]['aria-hidden'],'true')
                    for i,(tag,v) in enumerate(doc.tags):
                        if tag=='button' and 'data-mode' in v:self.assertLess(i,art_index)
                    if code:
                        self.assertEqual(doc.find('input',id=code)[0]['pattern'],'[0-9]{5}')
                        self.assertLess(next(i for i,(tag,v) in enumerate(doc.tags) if v.get('id')==code),art_index)
                    if slug in CLASSICS_GAMES:
                        self.assertTrue(doc.find('select',id='classics-level'))
                    if slug=='huit-americain':
                        field=doc.find('input',id='nc-cap')[0]
                        self.assertEqual((field['min'],field['max'],field['step'],field['value']),('2','4','1','3'))
                        self.assertIn('En ligne : places maximum',response.text)
                    if slug in TABLETOP_GAMES and slug!='rami':
                        self.assertTrue(doc.find('select',id='tt-count'))
                    self.assertNotIn('name="password"',response.text)
        self.assertEqual(len(seen),19)
        with client.session_transaction() as state:
            self.assertNotIn('handle',state)
            self.assertNotIn('current_game',state)
        asset=client.get('/static/css/launch-menus-compact.css')
        self.assertEqual(asset.status_code,200)
        self.assertIn('max-height:740px',asset.text)
        asset.close()

    def test_rules_pages_remain_public_full_and_direct_launch(self):
        client=app.test_client()
        for slug in ('puissance4','echecs','huit-americain','go','awale','dominos','grille-binaire','snake'):
            with self.subTest(slug=slug):
                response=client.get('/jeux/'+slug)
                self.assertEqual(response.status_code,200)
                self.assertIn('class="content-shell pb-launch-detail"',response.text)
                self.assertIn('Objectif du jeu',response.text)
                self.assertIn('Comment le score est calculé',response.text)
                self.assertIn('Astuces pour progresser',response.text)
                self.assertIn('href="/start/'+slug+'">Jouer maintenant',response.text)
                self.assertIn('href="/start/'+slug+'">Lancer ',response.text)
                self.assertIn('https://playbed.fr/jeux/'+slug,response.text)
                if slug=='grille-binaire':self.assertIn('Développé par PlayBed Studio',response.text)
        with client.session_transaction() as state:self.assertNotIn('guest_token',state)

    def test_already_compact_direct_and_group_entries_are_not_given_false_modes(self):
        c=app.test_client()
        c.environ_base['REMOTE_ADDR']='198.19.91.19'
        enter_chosen_guest(self,c,'/action-verite','entryqa'+secrets.token_hex(4))
        for path,marker in (
            ('/action-verite','av-mode-grid'),('/imposteur','im-entry-grid'),
            ('/imposteur/creer','name="max_players"'),
            ('/start/snake','id="aaCanvas"'),('/start/pong','id="maCanvas"'),
            ('/start/basket','id="saCanvas"'),('/start/bowling','id="scCanvas"'),
            ('/start/morpion','id="casual-field"'),('/start/freecell','id="cc-board"'),('/start/solitaire','id="classic-board"'),
            ('/start/sudoku','id="classic-board"'),('/start/mahjong','id="brain-board"'),
            ('/start/2048','id="puzzle-grid"'),('/start/mots-mystere','id="wl-word-grid"'),
            ('/start/mots-croises','id="gg-crossword"'),('/start/grille-binaire','id="plateau"'),
        ):
            with self.subTest(path=path):
                page=c.get(path,follow_redirects=True)
                self.assertEqual(page.status_code,200,path)
                self.assertIn(marker,page.text)
                self.assertNotIn('pb-launch-menu',page.text)

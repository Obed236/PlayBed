"""One public editorial guide, complete Party catalogue and unchanged private access."""
from html.parser import HTMLParser
from urllib.parse import urlsplit, parse_qs
from xml.etree import ElementTree as ET
import re
import secrets
import unittest

import test_playbed
from action_verite import PARTY_GAMES as CLASS_GAMES
from catalog_routes import ARCHIVED_DRILLS, PAGE_SIZE, party_library
from guest_discovery_fixture import enter_chosen_guest
from party import CAPACITY, GUEST_GAMES
from party_games import PARTY_GAMES
from party_guide import GUIDE_SLUG, GUIDE_GROUPS, GUIDE_RULES
from platform_routes import GUIDE_META, GUIDES
from studio.originals import APPROVED
from sitemap_routes import PUBLIC_PAGES

APP = test_playbed.app.app
GAMES = test_playbed.app.GAMES
DB = test_playbed.db_connection
PATH = '/guides/' + GUIDE_SLUG


class GuideHTML(HTMLParser):
    def __init__(self, html):
        super().__init__();self.ids=[];self.links=[];self.sections=[];self._article=None
        self.feed(html)
    def handle_starttag(self,tag,raw):
        a=dict(raw)
        if 'id' in a:self.ids.append(a['id'])
        if tag=='article' and 'data-party-guide-game' in a:
            self._article={'attrs':a,'links':[],'text':[]};self.sections.append(self._article)
        if tag=='a' and 'href' in a:
            self.links.append(a['href'])
            if self._article is not None:self._article['links'].append(a['href'])
    def handle_data(self,data):
        if self._article is not None:self._article['text'].append(data)
    def handle_endtag(self,tag):
        if tag=='article':self._article=None


class PartyGuideTests(unittest.TestCase):
    def test_public_guide_complete_indexable_and_links(self):
        c=APP.test_client();r=c.get(PATH);self.assertEqual(r.status_code,200)
        self.assertIn(f'<link rel="canonical" href="https://playbed.fr{PATH}">',r.text)
        self.assertNotIn('noindex',r.headers.get('X-Robots-Tag',''))
        self.assertNotRegex(r.text,r'<meta name="robots" content="[^\"]*noindex')
        self.assertNotIn('data-launch-mode=',r.text);self.assertNotIn('data-recent-game=',r.text)
        self.assertIn('css/party-guide.css',r.text)
        self.assertIn('Les 26 activités sont accessibles avec un pseudo',r.text);self.assertEqual(set(GUEST_GAMES),set(PARTY_GAMES))
        self.assertIn('seules 12 activités',r.text);self.assertIn('sans compter parmi les participants',r.text)
        self.assertIn('six caractères',r.text);self.assertIn('deux heures',r.text)
        expected=[key for _,keys in GUIDE_GROUPS for key in keys]
        self.assertEqual(len(expected),len(set(expected)));self.assertEqual(set(expected),set(PARTY_GAMES));self.assertEqual(set(GUIDE_RULES),set(PARTY_GAMES))
        self.assertEqual(GUIDES[GUIDE_SLUG],GUIDE_META)
        parsed=GuideHTML(r.text);self.assertEqual([a['attrs']['data-party-guide-game'] for a in parsed.sections],expected)
        self.assertEqual(len(parsed.sections),26)
        self.assertEqual(len(parsed.ids),len(set(parsed.ids)))
        for item in parsed.sections:
            a=item['attrs'];slug=a['data-party-guide-game'];title,minimum,seconds,_=PARTY_GAMES[slug]
            self.assertEqual(a['id'],'party-'+slug);self.assertEqual(a['tabindex'],'-1');self.assertIn(a['aria-labelledby'],parsed.ids)
            self.assertEqual(a['data-guest-invite'],'yes' if slug in GUEST_GAMES else 'no')
            self.assertEqual(a['data-classroom'],'yes' if slug in CLASS_GAMES else 'no')
            self.assertEqual(parsed.links.count('#party-'+slug),1)
            self.assertEqual(item['links'],[f'/salles?jeu=party&party_game={slug}','#sommaire-party'])
            own_text=' '.join(item['text'])
            self.assertIn(f'{minimum} à {CAPACITY} participants',own_text)
            self.assertIn(title,own_text)
            self.assertIn('Jouable sans compte',own_text)
            self.assertEqual('Disponible en classe privée' in own_text,slug in CLASS_GAMES)
            limits={'dessin':'55 s pour dessiner, puis 25 s pour deviner après l’envoi',
                    'verites':'60 s pour écrire, puis 40 s pour voter après le dépôt',
                    'village':'35 s la nuit, 65 s le jour', 'telephone':'45 s par étape',
                    'feu':'13 s par manche, signal après 3 à 8 s'}
            self.assertIn(limits.get(slug,f'Jusqu’à {seconds} s par manche'),own_text)
            for paragraph in GUIDE_RULES[slug]:
                self.assertIn(paragraph,own_text);self.assertGreater(len(paragraph),35)
        self.assertEqual(len({rule for rule,_ in GUIDE_RULES.values()}),26)
        self.assertEqual(len({tip for _,tip in GUIDE_RULES.values()}),26)
        self.assertNotIn('—', ''.join(rule+tip for rule,tip in GUIDE_RULES.values()))
        self.assertIn('Aucun point n’est attribué dans cette activité',r.text)
        self.assertIn('la voyante apprend si un joueur est un loup ou non',r.text)
        self.assertNotIn('la voyante vérifie un rôle',r.text)
        self.assertIn('« Oui », « Non » ou « Incertain »',r.text)
        self.assertIn('L’hôte peut terminer les questions et arbitrer la réponse',r.text)
        self.assertIn('Les délais ci-dessous sont indicatifs',r.text)
        self.assertIn('appel vidéo que vous utilisez déjà',r.text)
        self.assertIn('Aucun argent réel n’est engagé',r.text)
        with c.session_transaction() as state:
            self.assertNotIn('guest_token',state);self.assertNotIn('handle',state);self.assertNotIn('party_id',state)
        urls=[e.text for e in ET.fromstring(c.get('/sitemap.xml').data).findall('.//{*}loc')]
        self.assertEqual(urls.count('https://playbed.fr'+PATH),1)
        self.assertEqual(len(urls),len(PUBLIC_PAGES)+len(GUIDES)+len(GAMES)-1)
        self.assertGreaterEqual(len(urls),167);self.assertEqual(len(set(urls)),len(urls))
        self.assertFalse(any('/jeux/party-' in u or '/salles' in u or '/party/' in u or '/action-verite' in u for u in urls))
        self.assertEqual(c.get('/jeux/action-verite').headers['X-Robots-Tag'],'noindex, nofollow, noarchive')
        for page in ('/guides','/plan-du-site','/comment-jouer'):
            self.assertIn(f'href="{PATH}"',c.get(page).text)
        self.assertIn(f'Le catalogue réunit {100+len(APPROVED)} jeux publics',c.get('/comment-jouer').text)

    def test_catalogue_rules_and_private_salons_unchanged(self):
        c=APP.test_client();total=100+len(APPROVED); party_cards={};all_cards=[]
        with APP.test_request_context('/jeux'):
            entries=party_library()
            self.assertEqual(len(entries),26)
            self.assertEqual(len(set(GAMES)-ARCHIVED_DRILLS),total-26)
            for slug,m in entries.items():
                game=slug.removeprefix('party-')
                self.assertEqual(m['rules_url'],f'{PATH}#party-{game}')
                self.assertEqual(m['play_url'],f'/salles?jeu=party&party_game={game}')
                self.assertEqual(m['modes'],['online','groupe']);self.assertEqual(m['rules_label'],'Règles')
        for page in range(1,(total+PAGE_SIZE-1)//PAGE_SIZE+1):
            r=c.get('/jeux',query_string={'page':page});self.assertEqual(r.status_code,200)
            for card in re.findall(r'<article\b.*?</article>', r.text,re.S):
                slug=re.search(r'data-game-slug="([^"]+)"',card)
                if slug:
                    slug=slug.group(1);all_cards.append(slug)
                    if slug.startswith('party-'):party_cards[slug]=GuideHTML(card)
        self.assertEqual(len(all_cards),total);self.assertEqual(len(set(all_cards)),total);self.assertEqual(set(party_cards),set(entries))
        with DB() as conn:before=conn.execute('SELECT COUNT(*) AS n FROM party_rooms').fetchone()['n']
        guest=APP.test_client();guest.environ_base['REMOTE_ADDR']='198.51.100.242';enter_chosen_guest(self,guest,'/start/pom','partyguideqa')
        self.assertEqual(guest.get(PATH).status_code,200)
        account=APP.test_client();account.environ_base['REMOTE_ADDR']='198.51.100.243';account.get('/compte')
        with account.session_transaction() as state:token=state['social_token']
        self.assertEqual(account.post('/compte/acces',data={'mode':'register','handle':'guideqa'+secrets.token_hex(4),'password':'fictitious-guide-account-password','token':token}).status_code,200)
        for slug,m in entries.items():
            with self.subTest(slug=slug):
                self.assertEqual(party_cards[slug].links.count(m['rules_url']),1)
                self.assertEqual(party_cards[slug].links.count(m['play_url']),2)
                self.assertEqual(c.get('/jeux/'+slug).status_code,404)
                resp=c.get(m['play_url']);self.assertEqual(resp.status_code,302)
                self.assertEqual(urlsplit(resp.location).path,'/compte/invite')
                self.assertEqual(parse_qs(urlsplit(resp.location).query)['next'],[m['play_url']])
                for player in (account,guest):
                    hub=player.get(m['play_url']);self.assertEqual(hub.status_code,200)
                    game_id=slug.removeprefix("party-")
                    class_flag='true' if game_id in CLASS_GAMES else 'false'
                    self.assertIn(f'<option value="{game_id}" data-classroom="{class_flag}" selected>',hub.text)
                    self.assertIn('no-store',hub.headers['Cache-Control'])
        with DB() as conn:self.assertEqual(conn.execute('SELECT COUNT(*) AS n FROM party_rooms').fetchone()['n'],before)
        with guest.session_transaction() as state:self.assertIn('guest_token',state);self.assertNotIn('handle',state)
        self.assertEqual(c.get('/studio').status_code,404)

"""Actual public routes, no simulated guide registries or production data."""
import unittest
from html.parser import HTMLParser
import test_playbed
from platform_routes import GUIDES
from guest_discovery_fixture import enter_chosen_guest

class RelatedGuideParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.in_nav = False
        self.links = []
        self.labels = []
        self.index = []
        self.canonical = None
        self.robots = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'nav' and attrs.get('aria-labelledby') == 'related-guides-title':
            self.in_nav = True
        if tag == 'a' and attrs.get('href') == '/guides':
            self.index.append(attrs)
        if tag == 'a' and self.in_nav:
            self.links.append(attrs['href'])
            self.labels.append('')
        if tag == 'link' and attrs.get('rel') == 'canonical':
            self.canonical = attrs['href']
        if tag == 'meta' and attrs.get('name') == 'robots':
            self.robots = attrs['content']

    def handle_endtag(self, tag):
        if tag == 'nav' and self.in_nav:
            self.in_nav = False

    def handle_data(self, data):
        if self.in_nav and self.links:
            self.labels[-1] += data

class QaEditorialGuidesTests(unittest.TestCase):
    def test_related_guides_real_pages_roundtrip_and_no_duplicate(self):
        client = test_playbed.app.app.test_client()
        for game, count in (('pendu', 1), ('pom', 1), ('memory', 2), ('quiz', 2), ('snake', 0)):
            with self.subTest(game=game):
                page = client.get('/jeux/'+game)
                self.assertEqual(page.status_code, 200)
                parser = RelatedGuideParser()
                parser.feed(page.text)
                wanted = [(slug, g['title']) for slug,g in GUIDES.items() if g.get('game') == game]
                self.assertEqual(len(wanted), count)
                self.assertEqual(parser.links, ['/guides/'+slug for slug,_ in wanted])
                self.assertEqual([x.strip() for x in parser.labels], [title for _,title in wanted])
                self.assertTrue(parser.index)
                self.assertEqual(parser.canonical, 'https://playbed.fr/jeux/'+game)
                self.assertEqual('id="related-guides-title"' in page.text, bool(count))
                for slug,_ in wanted:
                    guide = client.get('/guides/'+slug)
                    self.assertEqual(guide.status_code, 200)
                    self.assertIn('href="/jeux/'+game+'"', guide.text)
        index = client.get('/guides')
        self.assertEqual(index.status_code, 200)
        for slug in GUIDES:
            self.assertIn('href="/guides/'+slug+'"', index.text)
        for path,canonical,noindex in (
            ('/jeux?page=2','https://playbed.fr/jeux?page=2',False),
            ('/jeux?page=2&mode=solo','https://playbed.fr/jeux',True),
            ('/jeux?q=memory','https://playbed.fr/jeux',True),
        ):
            response = client.get(path)
            self.assertEqual(response.status_code,200)
            p=RelatedGuideParser();p.feed(response.text)
            self.assertEqual(p.canonical,canonical)
            self.assertEqual('noindex' in (p.robots or ''),noindex)

    def test_editorial_words_actual_routes(self):
        client = test_playbed.app.app.test_client()
        spider = client.get('/jeux/spider')
        self.assertEqual(spider.status_code,200)
        self.assertIn('puis remplis-les avant de distribuer.',spider.text)
        self.assertNotIn('Libère des colonnes avant de distribuer.',spider.text)
        for path in ('/jeux/coeurs','/arcade/card-classic/coeurs'):
            res=(enter_chosen_guest(self,client,path,'editorialqatest')
                 if path.startswith('/arcade/') else client.get(path))
            self.assertEqual(res.status_code,200)
            self.assertIn('évite les cœurs et la dame de pique si tu le peux.',res.text)
            self.assertIn('ou s’il ne te reste que des cœurs.',res.text)
            self.assertNotIn('Pas de cœur en tête avant qu’un cœur ait été joué.',res.text)

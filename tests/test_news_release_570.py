"""Keep the December 29 release history aligned with the actual public catalogue."""
import json
from pathlib import Path
import unittest
from html import unescape

import test_playbed

ROOT = Path(__file__).resolve().parents[1]
APP = test_playbed.app.app


class NewsRelease570(unittest.TestCase):
    def test_release_card_and_public_links(self):
        client = APP.test_client()
        response = client.get('/nouveautes')
        self.assertEqual(response.status_code, 200)
        content = unescape(response.text)
        new_card = content.split('id="release-5-5-70">', 1)[1].split('</article>', 1)[0]
        for fact in ('PlayBed 5.5.70', 'datetime="2026-12-29"', '29 décembre 2026',
                     '200 jeux', '100 jeux PlayBed Studio', '20 nouveautés', 'Air hockey',
                     'sans attribuer de point'):
            self.assertIn(fact, new_card)
        sources = json.loads((ROOT / 'docs/integration-200-sources.json').read_text())
        self.assertEqual(len(sources), 20)
        self.assertEqual(len({entry['slug'] for entry in sources}), 20)
        for entry in sources:
            manifest = json.loads((ROOT / 'studio/games' / entry['slug'] / 'manifest.json').read_text())
            self.assertEqual(new_card.count(manifest['title']), 1, entry['slug'])
        self.assertIn('href="/jeux"', new_card)
        self.assertIn('href="/jeux/air-hockey"', new_card)
        for path in ('/jeux', '/jeux/air-hockey'):
            self.assertEqual(client.get(path).status_code, 200, path)

    def test_existing_timeline_order_is_preserved(self):
        content = APP.test_client().get('/nouveautes').text
        entries = ('id="release-5-5-70"', 'PlayBed 5.1', 'PlayBed 5.0',
                   '15 août 2026', 'Août 2026', 'Première version')
        indices = [content.index(entry) for entry in entries]
        self.assertEqual(indices, sorted(indices))
        self.assertEqual(content.count('class="timeline-item content-card"'), 6)

"""Each public game receives a distinguishable vector cover, not a recycled icon."""
import re
import unittest
from xml.etree import ElementTree as ET
from flask import render_template
import test_playbed
from catalog_routes import ARCHIVED_DRILLS, party_library
from studio.originals import ORIGINALS


class GameCoverTests(unittest.TestCase):
    def test_all_catalogue_and_archive_covers_are_distinct(self):
        app=test_playbed.app.app
        with app.test_request_context('/jeux'):
            entries={**test_playbed.app.GAMES,**party_library()}
            self.assertEqual(len([s for s in entries if s not in ARCHIVED_DRILLS]),100+len(ORIGINALS))
            seen={}
            for slug in entries:
                with self.subTest(slug=slug):
                    svg=render_template('game_cover.html',slug=slug).strip()
                    root=ET.fromstring(svg)
                    self.assertEqual(root.attrib['viewBox'],'0 0 320 180')
                    self.assertEqual(root.attrib['aria-hidden'],'true')
                    self.assertGreater(len(list(root.iter())),3)
                    self.assertNotIn('<image',svg)
                    self.assertNotIn('<script',svg)
                    key=re.sub(r'\s+',' ',svg)
                    self.assertNotIn(key,seen,f'Duplicate art: {slug} and {seen.get(key)}')
                    seen[key]=slug
            self.assertEqual(len(seen),106+len(ORIGINALS))

    def test_catalogue_cards_no_stale_new_badges(self):
        client=test_playbed.app.app.test_client()
        for path in ('/','/jeux','/jeux?collection=mini-defis'):
            page=client.get(path)
            self.assertEqual(page.status_code,200)
            self.assertNotIn('class="tile-new"',page.text)

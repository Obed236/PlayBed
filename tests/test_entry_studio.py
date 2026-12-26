"""The opening is decorative, local, and independent of installed app branding."""
import subprocess
import unittest
from pathlib import Path

import test_playbed


class EntryStudioTests(unittest.TestCase):
    def test_branding_only_on_public_entry_pages(self):
        client = test_playbed.app.app.test_client()
        for path in ('/', '/jeux'):
            with self.subTest(path=path):
                result = client.get(path)
                self.assertEqual(result.status_code, 200)
                text = result.text
                self.assertIn('<div class="pb-entry" aria-hidden="true">', text)
                self.assertEqual(text.count('<div class="pb-entry-wordmark">PLAY<span>BED</span></div>'), 1)
                self.assertEqual(text.count('<div class="pb-entry-tagline">STUDIO</div>'), 1)
                self.assertNotIn('<div class="pb-entry-tagline">Le plaisir de jouer</div>', text)
                self.assertIn('pointer-events: none;', text)
                self.assertIn('@media (prefers-reduced-motion: reduce)', text)
                fragment = text.split('<div class="pb-entry" aria-hidden="true">', 1)[1].split('<a class="skip-link"', 1)[0]
                self.assertNotRegex(fragment, r'(?i)\b(?:src|href)\s*=')
                self.assertNotRegex(fragment, r'(?i)<(?:a|button|input|audio|video)\b|\btabindex=')
        for path in ('/compte', '/contact', '/jeux/ludo'):
            result = client.get(path)
            self.assertEqual(result.status_code, 200)
            self.assertNotIn('class="pb-entry"', result.text)
        manifest = client.get('/manifest.webmanifest').json
        self.assertIn('PlayBed', manifest['name'])
        self.assertNotIn('Studio', manifest['name'])

    def test_initializer_deadlines_skip_and_no_replay(self):
        subprocess.run(['node', str(Path(__file__).with_name('entry_studio_dom.cjs'))],
                       check=True, timeout=20)

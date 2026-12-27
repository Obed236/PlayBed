"""Presentation-only regression for the real Ludo mode-selection entry."""
import re
import unittest

import test_playbed
from guest_discovery_fixture import enter_chosen_guest


class LudoEntryCompactTests(unittest.TestCase):
    def test_guest_entry_has_three_choices_and_original_forms(self):
        app=test_playbed.app.app
        client=app.test_client()
        client.environ_base["REMOTE_ADDR"]="198.51.100.192"
        page=enter_chosen_guest(self,client,"/ludo","entrycompactqa")
        self.assertEqual(page.status_code,200)
        source=page.text
        self.assertIn("ludo-entry-compact.css",source)
        self.assertIn("ludo-entry-shell",source)
        self.assertEqual(source.count('class="ludo-entry-identity"'),1)
        self.assertIn("Pseudo invité : entrycompactqa",source)
        self.assertNotIn('class="ludo-hero"',source)
        self.assertNotIn('data-ludo-resume',source)
        for mode, default in (("solo","2"),("local","2"),("online","4")):
            with self.subTest(mode=mode):
                self.assertIn(f'id="ludo-choice-{mode}"',source)
                form=re.search(f'<form[^>]+data-entry-panel="{mode}"[^>]*>.*?</form>',source,re.S).group()
                self.assertIn('action="/ludo/create"',form)
                self.assertIn(f'name="mode" value="{mode}"',form)
                self.assertIn(f'min="2" max="4" step="1" value="{default}" required',form)
                self.assertIn('name="token"',form)
        self.assertIn('action="/ludo/join"',source)
        self.assertIn('name="code" maxlength="8" minlength="5"',source)
        self.assertIn('pattern="[0-9]{5}|[A-HJ-NP-Z2-9a-hj-np-z]{8}"',source)

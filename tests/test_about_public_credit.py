"""Public About page only, with a stubbed public credit and disposable SQLite."""
import unittest
from unittest.mock import patch

import test_playbed


class AboutPublicCredit(unittest.TestCase):
    full_name = "Obed Gelly Ousmane Tassango"

    def about(self, credit):
        with patch("studio.founder_credit.public_credit", return_value=credit):
            response = test_playbed.app.app.test_client().get("/a-propos")
        self.assertEqual(response.status_code, 200)
        self.assertIn("no-store", response.headers["Cache-Control"])
        head, body = response.text.split("</head>", 1)
        self.assertIn('rel="canonical" href="https://playbed.fr/a-propos"', head)
        self.assertNotIn(self.full_name, head)
        self.assertNotIn("Artois", head)
        self.assertNotIn('href="/createur', body)
        self.assertNotIn('href="/admin', body)
        return head, body

    def test_published_name_and_withdrawal(self):
        for name in ("Obed Tassango", self.full_name):
            with self.subTest(name=name):
                head, body = self.about(name)
                self.assertEqual(body.count('id="founder-credit"'), 1)
                self.assertEqual(body.count(self.full_name), 1)
                self.assertIn("étudiant en deuxième année de licence informatique à l’Université d’Artois", body)
                self.assertIn("fondateur de PlayBed et de PlayBed Studio.", body)
                self.assertIn('property="og:title" content="À propos de PlayBed', head)
                self.assertEqual(head.count("plateforme indépendante de mini-jeux gratuits sur navigateur."), 2)
        _, hidden = self.about("")
        self.assertNotIn("founder-credit", hidden)
        self.assertNotIn(self.full_name, hidden)
        self.assertNotIn("Artois", hidden)

    def test_other_public_name_stays_literal(self):
        _, body = self.about("Étoile QA")
        self.assertIn("<strong>Étoile QA</strong>, fondateur de PlayBed et de PlayBed Studio.", body)
        self.assertNotIn(self.full_name, body)
        self.assertNotIn("Artois", body)

    def test_home_and_guest_variant_do_not_use_about_credit(self):
        with patch("studio.founder_credit.public_credit") as read:
            for path in ("/", "/?need_pseudo=1"):
                response = test_playbed.app.app.test_client().get(path)
                self.assertEqual(response.status_code, 200)
                self.assertIn('rel="canonical" href="https://playbed.fr/"', response.text)
                self.assertNotIn("founder-credit", response.text)
                self.assertNotIn("Artois", response.text)
            read.assert_not_called()

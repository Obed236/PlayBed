"""Public About page only, with a stubbed public credit and disposable SQLite."""
import unittest
from unittest.mock import patch

import test_playbed


class AboutPublicCredit(unittest.TestCase):
    def about(self, credit):
        with patch("studio.founder_credit.public_credit", return_value=credit):
            response = test_playbed.app.app.test_client().get("/a-propos")
        self.assertEqual(response.status_code, 200)
        self.assertIn("no-store", response.headers["Cache-Control"])
        head, body = response.text.split("</head>", 1)
        self.assertIn('rel="canonical" href="https://playbed.fr/a-propos"', head)
        if credit:
            self.assertNotIn(credit, head)
        self.assertNotIn("Artois", head)
        self.assertNotIn('href="/createur', body)
        self.assertNotIn('href="/admin', body)
        return head, body

    def test_published_name_and_withdrawal(self):
        for name in ("Obed Tassango", "Étoile QA"):
            with self.subTest(name=name):
                head, body = self.about(name)
                self.assertEqual(body.count('id="founder-credit"'), 1)
                self.assertIn(f'<strong>{name}</strong>, fondateur de PlayBed et de PlayBed Studio.', body)
                self.assertEqual(body.count(name), 1)
                self.assertNotIn("Artois", body)
                self.assertNotIn("étudiant en deuxième année", body)
                self.assertIn('property="og:title" content="À propos de PlayBed', head)
                self.assertEqual(head.count("plateforme indépendante de mini-jeux gratuits sur navigateur."), 2)
        _, hidden = self.about("")
        self.assertNotIn("founder-credit", hidden)
        self.assertNotIn("Obed Tassango", hidden)
        self.assertNotIn("Artois", hidden)

    def test_credit_is_escaped(self):
        _, body = self.about("QA & <em>test</em>")
        self.assertIn("<strong>QA &amp; &lt;em&gt;test&lt;/em&gt;</strong>", body)

    def test_retired_and_private_routes(self):
        client = test_playbed.app.app.test_client()
        for path in ("/studio", "/studio/createur", "/createur"):
            response = client.get(path)
            self.assertEqual(response.status_code, 404)
            self.assertIn("noindex", response.headers["X-Robots-Tag"])
        response = client.get("/admin/studio/createur")
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.location.startswith("/admin/login?"))
        self.assertEqual(client.get("/admin/studio/createur/credit").status_code, 405)

    def test_home_and_guest_variant_do_not_use_about_credit(self):
        with patch("studio.founder_credit.public_credit") as read:
            for path in ("/", "/?need_pseudo=1"):
                response = test_playbed.app.app.test_client().get(path)
                self.assertEqual(response.status_code, 200)
                self.assertIn('rel="canonical" href="https://playbed.fr/"', response.text)
                self.assertNotIn("founder-credit", response.text)
                self.assertNotIn("Artois", response.text)
            read.assert_not_called()

"""Public identity SEO, without consulting the private creator profile."""
import json
import unittest
from html.parser import HTMLParser
from unittest.mock import patch
from xml.etree import ElementTree as ET

import test_playbed


class JSONLDParser(HTMLParser):
    """Read JSON-LD script elements regardless of HTML attribute order."""
    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.documents = []
        self.pending = None

    def handle_starttag(self, tag, attrs):
        if tag == "script" and dict(attrs).get("type") == "application/ld+json":
            self.pending = []

    def handle_data(self, data):
        if self.pending is not None:
            self.pending.append(data)

    def handle_endtag(self, tag):
        if tag == "script" and self.pending is not None:
            self.documents.append(json.loads("".join(self.pending)))
            self.pending = None

    def close(self):
        super().close()
        if self.pending is not None:
            raise ValueError("Unclosed JSON-LD script")


def parse_jsonld(html):
    parser = JSONLDParser()
    parser.feed(html)
    parser.close()
    return parser.documents


class AboutPublicCreditSEO(unittest.TestCase):
    full_name = "Obed Gelly Ousmane Tassango"
    biography = (
        "Obed Gelly Ousmane Tassango est un auteur et développeur centrafricain résidant en France, fondateur de PlayBed et de PlayBed Studio. Passionné par l’informatique, les nouvelles technologies et l’intelligence artificielle, il nourrit également un intérêt profond pour l’écriture, notamment la poésie.",
        "Pour lui, écrire un poème et développer une application relèvent d’une même démarche créative : imaginer quelque chose qui n’existe pas encore, lui donner une forme, puis le partager avec les autres. Dans un texte, cette imagination prend vie à travers les mots. Dans un projet informatique, elle se concrétise à travers le code, la conception et l’expérimentation.",
        "C’est au cours de ses études en informatique, dans le cadre d’un projet universitaire de développement web, qu’il a commencé à concevoir PlayBed. Initialement composé de quelques jeux en Python, le projet a progressivement évolué pour devenir une plateforme de jeux en ligne à part entière.",
        "À travers PlayBed Studio, il souhaite réunir ses passions pour la création et la technologie, en développant des expériences numériques originales, accessibles et ouvertes à tous.",
    )
    blog_links = (
        ("https://lapoesiemavie.blogspot.com/", "La poésie, ma vie"),
        ("https://obedgelly.blogspot.com/", "Au fin fond de ma vie"),
    )
    generic_history = "PlayBed a été créé dans le cadre d’un projet d’apprentissage en informatique. La mise en ligne publique du site permet aussi de confronter le projet à de vrais usages : déploiement, sécurité, référencement, compatibilité mobile, persistance des données et évolution continue."

    def about(self, credit):
        with patch("studio.founder_credit.public_credit", return_value=credit):
            response = test_playbed.app.app.test_client().get("/a-propos?ref=qa")
        self.assertEqual(response.status_code, 200)
        self.assertIn("no-store", response.headers["Cache-Control"])
        self.assertNotIn("noindex", response.headers.get("X-Robots-Tag", "").lower())
        html = response.text
        head, body = html.split("</head>", 1)
        self.assertIn('rel="canonical" href="https://playbed.fr/a-propos"', head)
        self.assertIn("<title>À propos de PlayBed et de PlayBed Studio</title>", head)
        self.assertIn('property="og:title" content="À propos de PlayBed et de PlayBed Studio"', head)
        self.assertEqual(head.count("le studio indépendant qui la développe."), 2)
        self.assertIn("PlayBed est la plateforme de mini-jeux en ligne développée par PlayBed Studio", body)
        self.assertIn('href="/#games"', body)
        self.assertIn("<h2>Le fondateur</h2>", body)
        self.assertNotIn("<h2>Le créateur</h2>", body)
        self.assertNotIn("Artois", html)
        self.assertNotIn("(L2)", html)
        for link in ('href="/studio', 'href="/createur', 'href="/admin'):
            self.assertNotIn(link, body)
        structured = parse_jsonld(html)
        self.assertEqual([x["@type"] for x in structured].count("WebSite"), 1)
        organizations = [x for x in structured if x["@type"] == "Organization"]
        self.assertEqual(len(organizations), 1)
        studio = organizations[0]
        self.assertEqual(studio["@id"], "https://playbed.fr/#studio")
        self.assertEqual(studio["name"], "PlayBed Studio")
        self.assertEqual(studio["url"], "https://playbed.fr/a-propos")
        self.assertEqual(studio["brand"], {
            "@type": "Brand", "name": "PlayBed", "url": "https://playbed.fr/"})
        for forbidden in ("sameAs", "address", "email", "telephone", "legalName"):
            self.assertNotIn(forbidden, studio)
        return html, body, studio

    def test_jsonld_parser_handles_csp_nonce_and_fails_closed(self):
        html = (
            '<script nonce="qa" type="application/ld+json">{"@type":"WebSite"}</script>'
            '<script type="application/ld+json" nonce="qa">{"@type":"Organization"}</script>'
            '<script nonce="qa" type="text/javascript">ignored()</script>'
        )
        self.assertEqual(parse_jsonld(html), [{"@type": "WebSite"}, {"@type": "Organization"}])
        with self.assertRaises(ValueError):
            parse_jsonld('<script type="application/ld+json">invalid</script>')
        with self.assertRaises(ValueError):
            parse_jsonld('<script type="application/ld+json">{"@type":"WebSite"}')

    def test_exact_published_names_match_visible_founder(self):
        for name in ("Obed Tassango", self.full_name):
            with self.subTest(name=name):
                html, body, studio = self.about(name)
                self.assertEqual(body.count('id="founder-credit"'), 1)
                self.assertIn(f"<strong>{self.full_name}</strong>", body)
                plain = body.replace("<strong>", "").replace("</strong>", "")
                positions = []
                for paragraph in self.biography:
                    self.assertEqual(plain.count(paragraph), 1)
                    positions.append(plain.index(paragraph))
                self.assertEqual(positions, sorted(positions))
                self.assertNotIn(self.generic_history, body)
                self.assertEqual(studio["founder"], {
                    "@type": "Person", "name": self.full_name,
                    "description": "Auteur et développeur centrafricain résidant en France, fondateur de PlayBed et de PlayBed Studio.",
                })
                self.assertEqual(html.count(self.full_name), 2)
                for url, label in self.blog_links:
                    self.assertEqual(html.count(url), 1)
                    self.assertIn(f'href="{url}">{label}</a>', body)

    def test_withdrawn_and_unrecognized_credits(self):
        # No founder data may survive withdrawing the public credit.
        for value in ("", None):
            with self.subTest(value=value):
                html, body, studio = self.about(value)
                self.assertNotIn("founder-credit", body)
                self.assertNotIn(self.full_name, html)
                self.assertNotIn("Obed Tassango", html)
                self.assertNotIn("Artois", html)
                self.assertNotIn("founder", studio)
                self.assertNotIn("centrafricain résidant en France", html)
                self.assertIn(self.generic_history, body)
                for url, label in self.blog_links:
                    self.assertNotIn(url, html)
                    self.assertNotIn(label, html)
                for paragraph in self.biography:
                    self.assertNotIn(paragraph.replace(self.full_name, "").strip(), body)
        for value, rendered in (
            ("Étoile d'Atelier", "Étoile d&#39;Atelier"),
            ("obed tassango", "obed tassango"),
            ("Obed Tassango QA", "Obed Tassango QA"),
        ):
            with self.subTest(value=value):
                html, body, studio = self.about(value)
                self.assertIn(f"<strong>{rendered}</strong>, fondateur de PlayBed et de PlayBed Studio.", body)
                self.assertNotIn(self.full_name, html)
                self.assertNotIn("Artois", html)
                self.assertNotIn("founder", studio)
                self.assertNotIn("centrafricain résidant en France", html)
                self.assertIn(self.generic_history, body)
                for url, label in self.blog_links:
                    self.assertNotIn(url, html)
                    self.assertNotIn(label, html)
                for paragraph in self.biography:
                    self.assertNotIn(paragraph.replace(self.full_name, "").strip(), body)

    def test_credit_failure_is_closed(self):
        with patch("studio.founder_credit.public_credit", side_effect=RuntimeError("QA outage")):
            response = test_playbed.app.app.test_client().get("/a-propos")
        self.assertEqual(response.status_code, 200)
        self.assertIn("no-store", response.headers["Cache-Control"])
        self.assertNotIn(self.full_name, response.text)
        self.assertNotIn("Artois", response.text)
        self.assertNotIn('"founder":', response.text)
        self.assertNotIn("centrafricain résidant en France", response.text)
        self.assertNotIn('id="founder-credit"', response.text)
        self.assertIn(self.generic_history, response.text)
        for url, label in self.blog_links:
            self.assertNotIn(url, response.text)
            self.assertNotIn(label, response.text)
        for paragraph in self.biography:
            self.assertNotIn(paragraph.replace(self.full_name, "").strip(), response.text)

    def test_bing_verification_meta_only_in_home_head(self):
        client = test_playbed.app.app.test_client()
        tag = '<meta name="msvalidate.01" content="5F9CC53E484B3FF359F96E4ED0971A49" />'
        for path in ("/", "/?need_pseudo=1"):
            with self.subTest(path=path):
                response = client.get(path)
                self.assertEqual(response.status_code, 200)
                head, body = response.text.split("</head>", 1)
                self.assertEqual(head.count(tag), 1)
                self.assertEqual(head.count('name="msvalidate.01"'), 1)
                self.assertNotIn('name="msvalidate.01"', body)
                self.assertIn('rel="canonical" href="https://playbed.fr/"', head)
                self.assertIn('id="games"', body)
        response = client.get("/a-propos")
        self.assertEqual(response.status_code, 200)
        self.assertNotIn('name="msvalidate.01"', response.text)

    def test_public_sitemap_and_private_paths_unchanged(self):
        client = test_playbed.app.app.test_client()
        with patch("studio.founder_credit.public_credit", return_value="Obed Tassango") as credit:
            response = client.get("/sitemap.xml")
            self.assertEqual(response.status_code, 200)
            urls = [x.text for x in ET.fromstring(response.data).findall(".//{*}loc")]
            self.assertEqual(urls.count("https://playbed.fr/a-propos"), 1)
            self.assertNotIn(self.full_name, response.text)
            for path in ("/studio", "/studio/createur", "/createur"):
                self.assertNotIn("https://playbed.fr" + path, urls)
                self.assertEqual(client.get(path).status_code, 404)
            credit.assert_not_called()

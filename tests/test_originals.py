"""Originals integration, including identity and release boundaries."""
from hashlib import sha256
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit
import re
import unittest
from unittest.mock import patch

import test_playbed
from guest_discovery_fixture import enter_chosen_guest
from studio.originals import SLUG, reviewed_files


class ThemeScripts(HTMLParser):
    def __init__(self):
        super().__init__()
        self.in_head = False
        self.matches = []

    def handle_starttag(self, tag, attrs):
        if tag == "head":
            self.in_head = True
        attrs = dict(attrs)
        if tag == "script" and urlsplit(attrs.get("src", "")).path == "/static/js/studio-theme.js":
            self.matches.append((attrs, self.in_head))

    def handle_endtag(self, tag):
        if tag == "head":
            self.in_head = False


class OriginalTests(unittest.TestCase):
    def test_pinned_release(self):
        with patch("studio.originals.MANIFEST_HASH", "0" * 64):
            with self.assertRaises(ValueError):
                reviewed_files()

    def assert_guest_page(self, client, base, slug, manifest):
        with client.session_transaction() as state:
            already_guest = bool(state.get("guest_token"))
        with client:
            page = client.get(base) if already_guest else enter_chosen_guest(self, client, base, "originalsqa")
            self.assertEqual(page.status_code, 200)
            self.assertEqual(page.request.path, base)
            self.assertIn("game-motion.js", page.text)
            # The first-party theme bridge appears once in the response head,
            # with the existing CSP nonce, never in the sealed package.
            parser = ThemeScripts()
            parser.feed(page.text)
            self.assertEqual(len(parser.matches), 1)
            attrs, in_head = parser.matches[0]
            self.assertTrue(in_head)
            source = urlsplit(attrs["src"])
            self.assertEqual((source.scheme, source.netloc, source.fragment), ("", "", ""))
            script = Path(__file__).resolve().parents[1] / "static/js/studio-theme.js"
            self.assertEqual(source.query, "v=" + sha256(script.read_bytes()).hexdigest()[:12])
            self.assertNotIn("defer", attrs)
            self.assertNotIn("async", attrs)
            nonce = re.search(r"'nonce-([^']+)'", page.headers["Content-Security-Policy"]).group(1)
            self.assertEqual(attrs.get("nonce"), nonce)
            self.assertIn(f'data-recent-game="{slug}"', page.text)
            self.assertIn("no-store", page.headers["Cache-Control"])
            self.assertIn("nonce-", page.headers["Content-Security-Policy"])
            from guest_identity import current_guest
            proof = current_guest()
            self.assertIsNotNone(proof)
            self.assertEqual(proof["pseudo"], "originalsqa")
            self.assertNotIn(proof["id"], page.text)
        with client.session_transaction() as state:
            self.assertIn("guest_token", state)
            self.assertNotIn("handle", state)
            self.assertNotIn(state["guest_token"], page.text)
        for name in set(manifest["files"])-{"index.html"}:
            asset=client.get(base+name)
            self.assertEqual(asset.status_code,200)
            self.assertEqual(sha256(asset.data).hexdigest(),manifest["files"][name])
        return page

    def test_public_details_and_protected_game(self):
        from studio.originals import MANIFESTS
        app = test_playbed.app.app
        client = app.test_client()
        client.environ_base['REMOTE_ADDR']='198.51.100.222'
        detail = client.get("/jeux/" + SLUG)
        self.assertIn("Courrier des îles", detail.text)
        self.assertNotIn("studio-theme.js", detail.text)
        with client.get("/static/js/studio-theme.js") as script:
            self.assertEqual(script.status_code, 200)
            self.assertIn(b'playbed-theme', script.data)
        base = "/arcade/originals/" + SLUG + "/"
        asset=client.get(base+"game.js")
        self.assertEqual(asset.status_code,302)
        self.assertTrue(asset.location.startswith("/compte"))
        with client.session_transaction() as state:
            self.assertNotIn("guest_token",state)
        self.assert_guest_page(client,base,SLUG,MANIFESTS[SLUG])
        response = client.get("/start/" + SLUG, follow_redirects=True)
        self.assertEqual(response.request.path, base)
        self.assertEqual(response.status_code, 200)
        self.assertIn('nonce="', response.text)
        self.assertIn('id="moves"', response.text)
        for name in ("game.js", "rules.js", "style.css"):
            self.assertEqual(client.get(base + name).status_code, 200)
        self.assertEqual(client.get(base + "manifest.json").status_code,404)
        denied=client.get("/arcade/originals/inconnu/")
        self.assertEqual(denied.status_code,302)
        self.assertTrue(denied.location.startswith("/compte"))
        self.assertFalse(test_playbed.app.GAMES[SLUG]["score_enabled"])

    def test_exact_reviewed_registry_and_lazy_assets(self):
        from studio.originals import APPROVED, MANIFESTS, ORIGINALS, ROOT, approved_manifest, verified_asset
        from studio.pipeline import validate_package
        app = test_playbed.app.app
        public = app.test_client()
        client = app.test_client()
        client.environ_base['REMOTE_ADDR']='198.51.100.223'
        self.assertEqual(set(APPROVED), set(ORIGINALS))
        self.assertEqual(set(APPROVED), set(MANIFESTS))
        for slug, pin in APPROVED.items():
            with self.subTest(slug=slug):
                manifest=approved_manifest(slug,pin)
                self.assertEqual(validate_package(ROOT/slug)["slug"],slug)
                for name in manifest["files"]:
                    self.assertTrue(verified_asset(slug,manifest,name))
                self.assertEqual(public.get("/jeux/"+slug).status_code,200)
                detail = public.get("/jeux/"+slug).text
                self.assertEqual(detail.count("Développé par PlayBed Studio"), 1)
                self.assertEqual(manifest["origin"]["author"],
                                 "PlayBed Studio" if slug == "poursuite-sur-piste" else "PlayBed Originals")
                self.assertIn("/jeux/"+slug,public.get("/sitemap.xml").text)
                base=f"/arcade/originals/{slug}/"
                # No guest or account may be minted by requesting an asset.
                asset=public.get(base+"game.js")
                self.assertEqual(asset.status_code,302)
                self.assertTrue(asset.location.startswith("/compte"))
                with public.session_transaction() as state:
                    self.assertNotIn("guest_token",state)
                page = self.assert_guest_page(client,base,slug,manifest)
                self.assertEqual(page.text.count("Développé par PlayBed Studio"), 1)
                self.assertIn('<p class="studio-game-credit"><small>Développé par PlayBed Studio</small></p></main>', page.text)
                self.assertNotIn('href="/studio', page.text)
                result=client.get("/start/"+slug,follow_redirects=True)
                self.assertEqual(result.status_code,200)
                self.assertEqual(result.request.path,base)
                self.assertIn("game-motion.js",result.text)
                for asset in set(manifest["files"])-{"index.html"}:
                    self.assertEqual(client.get(base+asset).status_code,200)
                for asset in ("manifest.json","../../app.py","index.html","unreviewed.js"):
                    self.assertEqual(client.get(base+asset).status_code,404)
                with patch("studio.originals.verified_asset", side_effect=ValueError("changed file")):
                    self.assertEqual(client.get(base+"game.js").status_code,404)
        for path in ("/arcade/originals/unreviewed-game/","/arcade/originals/unreviewed-game/game.js"):
            r=public.get(path)
            self.assertEqual(r.status_code,302)
            self.assertTrue(r.location.startswith("/compte"))
        with public.session_transaction() as state:
            self.assertNotIn("guest_token",state)
        # The real authenticated route still rejects unreviewed content; a
        # guest's account gate is not a substitute for the native hash guard.
        public.environ_base['REMOTE_ADDR']='198.51.100.224'
        public.get('/compte')
        with public.session_transaction() as state:token=state['social_token']
        self.assertEqual(public.post('/compte/acces',data={'token':token,'handle':'originalguardqa','password':'fictitious-original-guard','mode':'register'}).status_code,200)
        self.assertEqual(public.get("/arcade/originals/unreviewed-game/").status_code,404)
        self.assertEqual(public.get("/arcade/originals/unreviewed-game/game.js").status_code,404)

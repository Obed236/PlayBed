"""Originals integration, including identity and release boundaries."""
import unittest
from unittest.mock import patch

import test_playbed
from legacy_identity_fixture import legacy_game_scenarios
from studio.originals import SLUG, reviewed_files


class OriginalTests(unittest.TestCase):
    def test_pinned_release(self):
        with patch("studio.originals.MANIFEST_HASH", "0" * 64):
            with self.assertRaises(ValueError):
                reviewed_files()

    def test_public_details_and_protected_game(self):
        app = test_playbed.app.app
        client = app.test_client()
        self.assertIn("Courrier des îles", client.get("/jeux/" + SLUG).text)
        base = "/arcade/originals/" + SLUG + "/"
        for path in (base, base + "game.js"):
            self.assertTrue(client.get(path).location.startswith("/compte"))
        with legacy_game_scenarios(app):
            response = client.get("/start/" + SLUG, follow_redirects=True)
            self.assertEqual(response.request.path, base)
            self.assertEqual(response.status_code, 200)
            self.assertIn('nonce="', response.text)
            self.assertIn('id="moves"', response.text)
            for name in ("game.js", "rules.js", "style.css"):
                self.assertEqual(client.get(base + name).status_code, 200)
            for path in (base + "manifest.json", "/arcade/originals/inconnu/"):
                self.assertEqual(client.get(path).status_code, 404)
        self.assertFalse(test_playbed.app.GAMES[SLUG]["score_enabled"])

    def test_exact_reviewed_registry_and_lazy_assets(self):
        from studio.originals import APPROVED, MANIFESTS, ORIGINALS, ROOT, approved_manifest, verified_asset
        from studio.pipeline import validate_package
        app = test_playbed.app.app
        client = app.test_client()
        self.assertEqual(set(APPROVED), set(ORIGINALS))
        self.assertEqual(set(APPROVED), set(MANIFESTS))
        for slug, pin in APPROVED.items():
            with self.subTest(slug=slug):
                manifest=approved_manifest(slug,pin)
                self.assertEqual(validate_package(ROOT/slug)["slug"],slug)
                for name in manifest["files"]:
                    self.assertTrue(verified_asset(slug,manifest,name))
                self.assertEqual(client.get("/jeux/"+slug).status_code,200)
                self.assertIn("/jeux/"+slug,client.get("/sitemap.xml").text)
                base=f"/arcade/originals/{slug}/"
                self.assertTrue(client.get(base).location.startswith("/compte"))
                self.assertTrue(client.get(base+"game.js").location.startswith("/compte"))
                with legacy_game_scenarios(app):
                    # No candidate path, metadata, or unapproved assets ever run.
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
        with legacy_game_scenarios(app):
            self.assertEqual(client.get("/arcade/originals/unreviewed-game/").status_code,404)
            self.assertEqual(client.get("/arcade/originals/unreviewed-game/game.js").status_code,404)

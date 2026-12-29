"""Candidate-only checks: exact public cap and all 20 pinned guest games."""
import hashlib
import json
from pathlib import Path
import re
import unittest
from xml.etree import ElementTree as ET

import test_playbed
from catalog_routes import PAGE_SIZE
from guest_discovery_fixture import enter_chosen_guest
from growth import NON_SCORED_GAMES
from studio.originals import APPROVED, MANIFESTS, ORIGINALS, STUDIO_CREDIT

ROOT = Path(__file__).resolve().parents[1]
APP = test_playbed.app.app
GAMES = test_playbed.app.GAMES
SOURCES = json.loads((ROOT / "docs/integration-200-sources.json").read_text())
SLUGS = {p["slug"] for p in SOURCES}


class Batch200Integration(unittest.TestCase):
    def test_exact_public_cap_and_inventory(self):
        self.assertEqual(len(SOURCES), 20)
        self.assertEqual({p["n"] for p in SOURCES}, set(range(178, 198)))
        self.assertEqual(len(SLUGS), 20)
        self.assertEqual(len(APPROVED), 100)
        self.assertEqual(len(ORIGINALS), 100)
        client = APP.test_client()
        counts = []
        cards = []
        for page in range(1, (200 + PAGE_SIZE - 1) // PAGE_SIZE + 1):
            resp = client.get("/jeux", query_string={"page": page})
            self.assertEqual(resp.status_code, 200)
            page_cards = re.findall(r'data-game-slug="([^"]+)"', resp.text)
            counts.append(len(page_cards))
            cards.extend(page_cards)
        self.assertEqual(counts, [36] * 5 + [20])
        self.assertEqual(len(cards), 200)
        self.assertEqual(len(set(cards)), 200)
        self.assertTrue(SLUGS <= set(cards))
        prior=json.loads((ROOT/"tests/fixtures/batch200_baseline_slugs.json").read_text())
        self.assertEqual(prior["main"],"3e5eb657bd8e4c359871334a07bb092fdb7b260e")
        self.assertEqual(len(set(prior["public_slugs"])),180)
        self.assertEqual(len(set(prior["studio_slugs"])),80)
        self.assertTrue(SLUGS.isdisjoint(prior["public_slugs"]))
        self.assertEqual(set(cards),set(prior["public_slugs"])|SLUGS)
        self.assertEqual(set(ORIGINALS),set(prior["studio_slugs"])|SLUGS)
        self.assertEqual(sum(bool(ORIGINALS.get(s, {}).get("studio_credit") == STUDIO_CREDIT) for s in cards), 100)
        urls = [x.text for x in ET.fromstring(client.get("/sitemap.xml").data).findall(".//{*}loc")]
        self.assertEqual(len(urls), 201)
        self.assertEqual(len(set(urls)), 201)
        self.assertTrue({f"https://playbed.fr/jeux/{s}" for s in SLUGS} <= set(urls))
        for p in SOURCES:
            nonce = hashlib.sha256((ROOT/"studio/games"/p["slug"]/"manifest.json").read_bytes()).hexdigest()
            self.assertEqual(nonce, p["manifest_sha256"], p["slug"])
            self.assertEqual(nonce, APPROVED[p["slug"]], p["slug"])

    def test_exact_source_blobs_and_browser_coverage(self):
        import ast
        seen=set()
        for source in SOURCES:
            self.assertEqual(set(source["blob_sha1"]),set(source["changed_paths"]))
            for path,sha in source["blob_sha1"].items():
                self.assertNotIn(path,seen)
                self.assertTrue(path.startswith("studio/games/"+source["slug"]+"/") or path.startswith("tests/") or path.startswith("docs/"+source["slug"]))
                seen.add(path)
                data=(ROOT/path).read_bytes()
                blob=hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()
                self.assertEqual(blob,sha,path)
        self.assertEqual(len(seen),sum(len(s["changed_paths"]) for s in SOURCES))
        script=ast.parse((ROOT/"tests/batch200_integrated_browser.py").read_text())
        packs=next(ast.literal_eval(n.value) for n in script.body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id=="PACKS")
        self.assertEqual(set(packs),{"strategy","puzzles","tabletop","party"})
        self.assertEqual([len(x) for x in packs.values()],[5]*4)
        slugs=[s for p in packs.values() for s in p]
        self.assertEqual(len(slugs),20)
        self.assertEqual(set(slugs),SLUGS)
        sizes=next(ast.literal_eval(n.value) for n in script.body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id=="SIZES")
        self.assertEqual(sizes,((320,720),(390,844),(430,932),(844,390),(1280,900)))

    def test_exact_existing_air_hockey_correction(self):
        fix=json.loads((ROOT/"docs/integration-200-existing-fix.json").read_text())
        self.assertEqual(fix["pr"],198)
        self.assertEqual(fix["head"],"a43df7dff2f969d5923d67650195f93f4794e4c2")
        self.assertEqual(set(fix["blob_sha1"]),{"static/js/sports-arcade.js","tests/sports_arcade_logic.cjs"})
        self.assertNotIn("air-hockey",SLUGS)
        for path,sha in fix["blob_sha1"].items():
            data=(ROOT/path).read_bytes()
            self.assertEqual(hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest(),sha,path)

    def test_all_new_titles_guest_and_sealed_assets(self):
        client = APP.test_client()
        client.environ_base["REMOTE_ADDR"] = "198.51.100.249"
        first = sorted(SLUGS)[0]
        unauth = f"/arcade/originals/{first}/game.js"
        self.assertEqual(client.get(unauth).status_code, 302)
        page = enter_chosen_guest(self, client, f"/arcade/originals/{first}/", "batchsourceqa")
        self.assertEqual(page.status_code, 200)
        for slug in sorted(SLUGS):
            with self.subTest(slug=slug):
                title = MANIFESTS[slug]["title"]
                rules = client.get("/jeux/" + slug)
                self.assertEqual(rules.status_code, 200)
                # Search by exact title read from manifest; compare slug, not an announcement count.
                search = client.get("/jeux", query_string={"q": title, "mode":"solo"})
                self.assertEqual(search.status_code, 200)
                self.assertIn(f'data-game-slug="{slug}"', search.text)
                self.assertIn(f'data-cover-design="{slug}-cover"', search.text)
                self.assertEqual(set(GAMES[slug]["modes"]), {"solo"})
                self.assertFalse(GAMES[slug]["score_enabled"])
                self.assertIn(slug, NON_SCORED_GAMES)
                start = client.get("/start/"+slug, follow_redirects=True)
                self.assertEqual(start.status_code, 200)
                self.assertIn('aria-label="Navigation PlayBed"', start.text)
                self.assertEqual(start.text.count('aria-label="Navigation PlayBed"'), 1)
                self.assertIn(STUDIO_CREDIT, start.text)
                self.assertIn("no-store", start.headers["Cache-Control"])
                self.assertIn("nonce-", start.headers["Content-Security-Policy"])
                for name, pin in MANIFESTS[slug]["files"].items():
                    if name=="index.html":
                        continue
                    asset=client.get(f"/arcade/originals/{slug}/{name}")
                    self.assertEqual(asset.status_code, 200)
                    self.assertEqual(hashlib.sha256(asset.data).hexdigest(), pin)
                for name in ("index.html","manifest.json","unknown.js"):
                    self.assertEqual(client.get(f"/arcade/originals/{slug}/{name}").status_code,404)

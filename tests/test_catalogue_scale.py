"""Server catalogue checks with synthetic metadata, not published games."""
import re
import unittest
from unittest.mock import patch

import test_playbed
from catalog_routes import PAGE_SIZE, catalogue_page, party_library
from studio.originals import ORIGINALS
TOTAL=100+len(ORIGINALS)
LAST=(TOTAL+PAGE_SIZE-1)//PAGE_SIZE

app = test_playbed.app.app
games = test_playbed.app.GAMES


def fake_entries(count):
    return {f"test-scale-{i}": dict(
        name=f"Épreuve fictive {i}", tag="Synthétique", emoji="T", description="Test uniquement",
        short="Test uniquement", modes=["solo"], mode_label="Solo", curated=True,
        play_url="/start/ludo", rules_url="/jeux/ludo") for i in range(count)}


class CatalogueScaleTest(unittest.TestCase):
    def test_server_filters_pagination_and_canonical(self):
        client = app.test_client()
        first = client.get("/jeux")
        second = client.get("/jeux?page=2")
        third = client.get(f"/jeux?page={LAST}")
        self.assertEqual(first.text.count("data-game-card"), PAGE_SIZE)
        self.assertEqual(second.text.count("data-game-card"), PAGE_SIZE)
        self.assertEqual(third.text.count("data-game-card"), TOTAL-(LAST-1)*PAGE_SIZE)
        self.assertIn('rel="canonical" href="https://playbed.fr/jeux?page=2"', second.text)
        self.assertIn('rel="next"', first.text)
        self.assertIn('rel="prev"', third.text)
        result = client.get("/jeux?q=demineur&mode=solo&category=Logique")
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.text.count("data-game-card"), 1)
        self.assertIn('data-game-slug="demineur"', result.text)
        self.assertIn('content="noindex,follow"', result.text)
        self.assertIn('rel="canonical" href="https://playbed.fr/jeux"', result.text)
        self.assertEqual(client.get("/jeux?q=absent-xyz").text.count("data-game-card"), 0)
        self.assertEqual(client.get("/jeux?page=999999999").headers["Location"], f"/jeux?page={LAST}")
        self.assertEqual(client.get("/jeux?page="+"9"*500).text.count("data-game-card"), PAGE_SIZE)

    def test_scale_bound_and_discovery(self):
        with app.test_request_context():
            entries = party_library()
            for count in (100, 1000, 10000, 33600):
                synthetic = fake_entries(count)
                chunk, matched, total, categories = catalogue_page(synthetic, entries, False)
                self.assertEqual(len(chunk), PAGE_SIZE)
                self.assertEqual(matched, count+len(entries))
                self.assertEqual(total, matched)
                self.assertIn("Synthétique", categories)
                q = f"epreuve fictive {count - 1}"
                chunk, matched, _, _ = catalogue_page(synthetic, {}, False, q, "Synthétique", "solo")
                self.assertEqual(matched, 1)
                self.assertEqual(chunk[0][0], f"test-scale-{count-1}")
                tail, matched, _, _ = catalogue_page(synthetic, {}, False, page=(count+PAGE_SIZE-1)//PAGE_SIZE)
                self.assertEqual(tail[-1][0], f"test-scale-{count-1}")
        # Exercise the actual Flask endpoint, not only the slice helper.
        # Temporary dictionary entries disappear when the test ends.
        client = app.test_client()
        with patch.dict(games, fake_entries(33600)):
            response = client.get("/jeux")
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.text.count("data-game-card"), PAGE_SIZE)
            self.assertLess(len(response.data), 250_000)
            self.assertNotIn('test-scale-33599', response.text)
            tail = client.get("/jeux?q=epreuve+fictive+33599")
            self.assertIn('data-game-slug="test-scale-33599"', tail.text)
            home = client.get("/")
            self.assertLess(len(home.data), 150_000)
            self.assertNotIn('test-scale-33599', home.text)

    def test_bounded_public_lookup(self):
        client = app.test_client()
        response = client.post("/api/catalogue/jeux", json={"slugs":["demineur","party-bingo","unknown-game"]})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(set(response.json), {"demineur","party-bingo"})
        self.assertIn("no-store", response.headers["Cache-Control"])
        for slugs in (["ludo"]*27, ["<script>"], ["x"*96+"y"], ["foo",None], "ludo"):
            self.assertEqual(client.post("/api/catalogue/jeux",json={"slugs":slugs}).status_code,400)

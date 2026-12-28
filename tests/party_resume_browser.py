"""Local-only Chromium test of valid guest sessions reopening Party mid-round."""
import os
from pathlib import Path
import re
import tempfile
from threading import Thread

from playwright.sync_api import expect, sync_playwright
from sandboxed_chromium import launch
from werkzeug.serving import make_server


def check(browser, base):
    errors = []
    requests = []
    contexts = [browser.new_context(viewport={"width": width, "height": height},
                                    has_touch=width < 500, reduced_motion="reduce")
                for width, height in ((1280, 900), (320, 568), (390, 844))]
    host, a, b = [ctx.new_page() for ctx in contexts]
    pages = (host, a, b)
    try:
        for page in pages:
            page.route("**/*", lambda route: route.continue_()
                       if route.request.url.startswith(base + "/") else route.abort())
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.on("request", lambda request: requests.append(request.url))
        # Real guest proof and real form submissions, no legacy identity fixture.
        for page, alias in zip(pages, ("resumehost", "resumealpha", "resumebeta")):
            page.goto(base + "/compte/invite?next=/party")
            page.locator("#guest-pseudo").fill(alias)
            page.locator("#guest-pseudo-form button[type=submit]").click()
            page.wait_for_url(base + "/party")

        def start(game):
            host.goto(base + "/party")
            host.locator(f'input[name=game][value={game}]').check()
            host.get_by_role("button", name="Créer le salon").click()
            host.wait_for_url(re.compile(re.escape(base) + r"/party/[A-HJ-NP-Z2-9]{6}$"))
            expect(host.locator('main.party')).to_have_attribute("data-role", "host")
            room = host.url
            invitation = base + "/party/invite/" + room.rsplit("/", 1)[-1]
            for page in (a, b):
                page.goto(invitation)
                page.get_by_role("button", name="Rejoindre en invité").click()
                page.wait_for_url(room)
                expect(page.locator('main.party')).to_have_attribute("data-role", "player")
            expect(host.locator("#players li")).to_have_count(2)
            host.locator("#next").click()
            for page in pages:
                expect(page.locator("#phase")).to_contain_text("1 / 5")
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            return room

        room = start("solo")
        expect(a.locator("#keys")).to_be_visible()
        a.locator("#keys").get_by_role("button", name="2", exact=True).click()
        expect(a.locator("#prompt")).to_have_text("Choix enregistré : 2")
        a.reload(wait_until="domcontentloaded")
        expect(a.locator("#phase")).to_contain_text("1 / 5")
        expect(a.locator("#prompt")).to_have_text("Choix enregistré : 2")
        expect(a.locator("#keys")).to_be_hidden()
        expect(b.locator("#keys")).to_be_visible()
        b.locator("#keys").get_by_role("button", name="3", exact=True).click()
        expect(host.locator("#next")).to_have_text("Manche suivante")
        for page in pages:
            expect(page.locator("#players li").filter(has_text="resumealpha")).to_contain_text("2 pts")
            expect(page.locator("#players li").filter(has_text="resumebeta")).to_contain_text("3 pts")
        host.locator("#next").click()
        for page in pages:
            expect(page.locator("#phase")).to_contain_text("2 / 5")
        b.reload(wait_until="domcontentloaded")
        expect(b.locator("#phase")).to_contain_text("2 / 5")
        expect(b.locator("#keys")).to_be_visible()
        # Read the same legitimate session's authoritative scores in round 2.
        for page in pages:
            response = page.request.get(room + "/state")
            assert response.ok
            view = response.json()
            assert (view['match'], view['turn'], view['mine']) == (1, 2, None)
            assert [p['score'] for p in view['players']] == [2, 3]

        room = start("bingo")
        for page in (a, b):
            cells = page.locator("#bingo-card span")
            expect(cells).to_have_count(9)
            card = cells.all_text_contents()
            page.reload(wait_until="domcontentloaded")
            expect(page.locator("#phase")).to_contain_text("1 / 5")
            expect(cells).to_have_text(card)
            view = page.request.get(room + "/state").json()
            assert view['bingo_card'] == [int(number) for number in card]
        expect(host.locator("#bingo-card")).to_be_hidden()
        expect(host.locator("#bingo-card span")).to_have_count(0)
        assert host.request.get(room + "/state").json()['bingo_card'] is None
        assert not errors, errors
        assert requests and all(url.startswith(base + "/") for url in requests), requests
    finally:
        for ctx in contexts:
            ctx.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as temp, sync_playwright() as pw:
        os.environ.update(PLAYBED_SQLITE_PATH=str(Path(temp) / "party-resume.db"), DATABASE_URL="",
                          SESSION_COOKIE_SECURE="0", SECRET_KEY="party-resume-test-only")
        from wsgi import app
        server = make_server("127.0.0.1", 0, app, threaded=True)
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        browser = launch(pw)
        try:
            check(browser, f"http://127.0.0.1:{server.server_port}")
        finally:
            browser.close()
            server.shutdown()
            thread.join(timeout=3)
    print("Party : reprise vote et carte Bingo, scores de manche et sessions invitées 320/390 px.")

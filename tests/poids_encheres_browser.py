"""Browser checks for Le poids du doute / Les enchères du phare.

Served only on a local HTTP test socket, launched through the sandboxed
Chromium launcher already present in tests/, external requests blocked.
"""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright
from sandboxed_chromium import launch

GAMES = Path(__file__).resolve().parents[1] / "studio" / "games"


class QuietHandler(SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/favicon.ico":
            self.send_response(204)
            self.end_headers()
            return
        super().do_GET()

    def log_message(self, *_):
        pass


def check(browser, origin, width):
    page = browser.new_page(viewport={"width": width, "height": 780}, has_touch=True)
    page.set_default_timeout(8000)
    errors = []
    requests = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
    page.on("request", lambda req: requests.append(req.url))

    def block_external(route):
        if urlsplit(route.request.url).netloc == urlsplit(origin).netloc:
            route.continue_()
        else:
            route.abort()

    page.route("**/*", block_external)
    page.add_init_script("Math.random = () => 0.94")

    page.goto(origin + "le-poids-du-doute/")
    assert page.is_disabled("#peser")
    assert page.locator("summary").bounding_box()["height"] >= 44
    for group in ([1, 2, 3, 4, 4, 5, 5, 6, 6], [7, 8, 8]):
        for n in group:
            page.tap(f"#pieces button:nth-child({n})")
        page.press("#peser", "Space")
    page.press("#pieces button:last-child", "Enter")
    assert "Bravo" in page.inner_text("#etat")
    assert page.evaluate("document.activeElement.id") == "nouveau"
    # Late clicks after the end must not reopen the game.
    page.evaluate("document.getElementById('choisir').click()")
    page.evaluate("document.getElementById('peser').click()")
    assert "Bravo" in page.inner_text("#etat")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.click("#nouveau")
    assert page.locator("#journal li").count() == 0

    page.goto(origin + "les-encheres-du-phare/")
    assert page.locator("summary").bounding_box()["height"] >= 44
    for duo in (False, True):
        if duo:
            page.click("#duo")
        for t in range(9):
            page.select_option("#mise", "2")
            page.tap("#valider")
            if duo:
                assert page.locator("#mise option").count() == 0
                assert page.is_hidden("#offre")
                # Late validation during the device hand-over must neither
                # commit a bid nor reopen the turn.
                page.evaluate("document.getElementById('valider').click()")
                assert page.is_hidden("#offre")
                assert page.is_visible("#passer")
                assert page.locator("#journal li").count() == t
                page.click("#passer")
                # Late hand-over click during bidding must not reset the turn.
                page.evaluate("document.getElementById('passer').click()")
                assert page.is_visible("#offre")
                page.select_option("#mise", "1")
                page.press("#valider", "Enter")
                if t < 8:
                    page.tap("#passer")
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert page.locator("#journal li").count() == 9
        assert page.is_hidden("#offre")
        assert page.evaluate("document.activeElement.id") == "solo"
        # Late validation / hand-over after the end must not reopen the sale.
        page.evaluate("document.getElementById('valider').click()")
        page.evaluate("document.getElementById('passer').click()")
        assert page.is_hidden("#offre")
        assert page.is_hidden("#passer")
        assert page.locator("#journal li").count() == 9
    assert "Joueur 1 · 33 pts" in page.inner_text("#joueurs")
    assert all(urlsplit(url).netloc == urlsplit(origin).netloc for url in requests), requests
    assert not errors, errors
    print(width, "OK")
    page.close()


def main():
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=GAMES))
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        origin = f"http://127.0.0.1:{server.server_port}/"
        with sync_playwright() as playwright:
            browser = launch(playwright)
            for width in (320, 390, 1280):
                check(browser, origin, width)
            browser.close()
    finally:
        server.shutdown()


if __name__ == "__main__":
    main()

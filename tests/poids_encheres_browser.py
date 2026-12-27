"""Reviewed first-party packages served over loopback, sandbox required."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect
from sandboxed_chromium import launch

root = Path(__file__).resolve().parents[1] / "studio/games"


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def do_GET(self):
        if self.path == "/favicon.ico":
            self.send_response(204)
            self.end_headers()
            return
        super().do_GET()


def check(browser, origin, width):
    page = browser.new_page(viewport={"width": width, "height": 780},
                            is_mobile=width < 700, has_touch=True)
    page.set_default_timeout(8000)
    errors, external = [], []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)

    def guard(route):
        url = urlsplit(route.request.url)
        allowed = urlsplit(origin)
        if (url.scheme, url.netloc) == (allowed.scheme, allowed.netloc):
            route.continue_()
        else:
            external.append(route.request.url)
            route.abort()

    def layout():
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        for loc in page.locator("button:visible,select:visible,summary:visible").all():
            box = loc.bounding_box()
            assert box and min(box["width"], box["height"]) >= 44-.01, (width,loc.inner_text(),box)

    def positions(selector):
        return page.locator(selector).evaluate_all("""els => els.map(el => {
          const r=el.getBoundingClientRect();return [r.x+scrollX,r.y+scrollY,r.width,r.height];
        })""")

    def stable(selector, initial):
        after = positions(selector)
        assert len(after) == len(initial)
        assert all(abs(a-b)<.25 for old,new in zip(initial,after) for a,b in zip(old,new)), (width,selector,initial,after)

    page.route("**/*", guard)
    page.add_init_script("Math.random = () => 0.94")
    page.goto(origin+"/le-poids-du-doute/index.html")
    assert page.is_disabled("#peser")
    expect(page.locator("#restant")).to_have_text("Pesées restantes : 2")
    targets = "#pieces button,#peser-actions,#nouveau"
    initial = positions(targets)
    layout()
    for remaining, group in zip((1,0),([1,2,3,4,4,5,5,6,6],[7,8,8])):
        for n in group:
            page.tap(f"#pieces button:nth-child({n})")
            stable(targets,initial)
        page.press("#peser","Space")
        expect(page.locator("#restant")).to_have_text(f"Pesées restantes : {remaining}")
        stable(targets,initial)
    page.press("#pieces button:last-child","Enter")
    assert "Bravo" in page.inner_text("#etat")
    expect(page.locator("#nouveau")).to_be_focused()
    stable(targets,initial)
    layout()
    page.click("#nouveau")
    expect(page.locator("#pieces button").first).to_be_focused()
    assert page.locator("#journal li").count() == 0
    expect(page.locator("#restant")).to_have_text("Pesées restantes : 2")
    page.goto(origin+"/les-encheres-du-phare/index.html")
    for duo in (False, True):
        if duo:
            page.click("#duo")
        layout()
        # The curtain replaces the offer in a reserved slot rather than moving
        # replay or its hit targets. No synthetic gameplay data is injected.
        targets = "#actions,#rejouer"
        for t in range(9):
            initial = positions(targets)
            page.select_option("#mise","2")
            page.tap("#valider")
            if duo:
                assert page.locator("#mise option").count() == 0
                assert page.is_hidden("#offre")
                expect(page.locator("#passer")).to_be_focused()
                before = page.locator("#journal li").count()
                # Regression: a delayed activation cannot commit a hidden offer.
                page.evaluate("document.querySelector('#valider').click()")
                assert page.locator("#journal li").count() == before
                stable(targets,initial)
                page.click("#passer")
                expect(page.locator("#mise")).to_be_focused()
                stable(targets,initial)
                page.select_option("#mise","1")
                page.press("#valider","Enter")
                if t < 8:
                    page.tap("#passer")
            stable(targets,initial)
            layout()
        assert page.locator("#journal li").count() == 9
        assert page.is_hidden("#offre")
        expect(page.locator("#duo" if duo else "#solo")).to_be_focused()
        terminal = page.inner_text("#etat")
        page.evaluate("document.querySelector('#passer').click();document.querySelector('#valider').click()")
        assert page.is_hidden("#offre") and page.is_hidden("#passer")
        assert page.locator("#journal li").count() == 9
        assert page.inner_text("#etat") == terminal
    assert "Joueur 1 · 33 pts" in page.inner_text("#joueurs")
    assert not errors and not external, (errors,external)
    print(width, "OK")
    page.close()


if __name__ == "__main__":
    with ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=str(root))) as server:
        Thread(target=server.serve_forever,daemon=True).start()
        try:
            origin = f"http://127.0.0.1:{server.server_port}"
            with sync_playwright() as pw:
                browser = launch(pw)
                try:
                    for width in (320,390,430,1280):
                        check(browser,origin,width)
                finally:
                    browser.close()
        finally:
            server.shutdown()

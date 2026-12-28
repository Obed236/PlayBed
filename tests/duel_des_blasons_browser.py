"""Sandboxed local Chromium; actual interaction, focus and visual geometry."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import expect, sync_playwright
from sandboxed_chromium import launch

GAME = Path(__file__).resolve().parents[1] / "studio/games/duel-des-blasons"
WINS = ((0,3,5),(0,3,1),(2,0,1))
LOSSES = ((0,1,2),(0,1,2),(1,2,0))
DRAWS = ((0,1,4),(0,1,5),(0,2,1))


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def do_GET(self):
        if self.path == "/favicon.ico":
            self.send_response(204)
            self.end_headers()
        else:
            super().do_GET()


def layout(page, width):
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert page.evaluate("innerWidth") == width
    for control in page.locator("button:visible,select:visible,summary:visible").all():
        bounds = control.bounding_box()
        assert bounds and min(bounds["width"],bounds["height"]) >= 44, bounds
        assert bounds["x"] >= 0 and bounds["x"]+bounds["width"] <= width+.5, bounds
    assert page.locator("#play").evaluate("e => getComputedStyle(e).backgroundColor") == "rgb(255, 207, 57)"
    assert page.locator(".banner").count() == 3


def assert_theme(page, theme):
    expected = "rgb(244, 244, 241)" if theme == "light" else "rgb(21, 22, 25)"
    assert page.evaluate("getComputedStyle(document.documentElement).backgroundColor") == expected


def duel(page, width, index, route, target):
    page.locator("#level").select_option(str(index))
    start = "1 / 6" if index < 2 else "0 / 6"
    expect(page.locator("#progress")).to_have_text(start)
    expect(page.locator("#play")).to_be_disabled()
    for turn, card_id in enumerate(route):
        card = page.locator(f'[data-card="{card_id}"]')
        expect(card).to_be_enabled()
        before = page.locator("#progress").inner_text()
        if turn == 0:
            page.keyboard.press("Tab")
            card.focus()
            expect(card).to_be_focused()
            assert card.evaluate("e => getComputedStyle(e).outlineStyle") != "none"
            page.keyboard.press("Enter")
        elif width < 700:
            card.tap()
        else:
            card.click()
        expect(card).to_have_attribute("aria-pressed", "true")
        expect(page.locator("#progress")).to_have_text(before)
        expect(page.locator("#selection")).to_contain_text("→")
        expect(page.locator("#play")).to_be_enabled()
        page.locator("#play").click()
        expect(page.locator("#play")).to_be_disabled()
        layout(page, width)
        if turn < 2:
            focus = page.locator("#hand button:enabled").first
            expect(focus).to_be_focused()
    expect(page.locator("#progress")).to_have_text("6 / 6")
    expect(page.locator("#info")).to_have_attribute("data-outcome", target)
    expect(page.locator("#history li")).to_have_count(6)
    expect(page.locator("#next" if target=="won" and index<2 else "#reset")).to_be_focused()
    expect(page.locator("#hand button:enabled")).to_have_count(0)
    if target=="won" and index<2:
        page.locator("#next").click()
        expect(page.locator("#level")).to_have_value(str(index+1))
        expect(page.locator("#level")).to_be_focused()
    page.locator("#reset").click()
    expect(page.locator("#info")).to_have_attribute("data-outcome","playing")
    layout(page,width)


def case(browser, base, width, height, theme):
    page = browser.new_page(viewport={"width":width,"height":height},
                            color_scheme=theme, has_touch=width<700,
                            is_mobile=width<700, reduced_motion="reduce")
    errors, requests = [], []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: errors.append(m.text) if m.type=="error" else None)
    page.on("request", lambda r: requests.append(r.url))
    page.route("**/*", lambda route: route.continue_()
               if route.request.url.startswith(base+"/") else route.abort())
    try:
        page.goto(base+"/")
        expect(page.get_by_role("heading",name="Duel des blasons")).to_be_visible()
        assert_theme(page,theme)
        # When the shared page provides an explicit theme, the candidate CSS
        # honors it over the OS. Does not assert production injects that flag.
        other="dark" if theme=="light" else "light"
        page.evaluate("(t) => document.documentElement.dataset.theme=t",other)
        assert_theme(page,other);layout(page,width)
        page.evaluate("delete document.documentElement.dataset.theme")
        assert_theme(page,theme);layout(page,width)
        for index,route in enumerate(WINS):
            duel(page,width,index,route,"won")
        if width==320 and theme=="dark":
            duel(page,width,0,LOSSES[0],"lost")
            duel(page,width,1,DRAWS[1],"draw")
        page.get_by_text("Règles et commandes",exact=True).click()
        expect(page.get_by_text("Chaque camp a trois tours",exact=False)).to_be_visible()
        layout(page,width)
        assert not errors,errors
        assert requests and all(url.startswith(base+"/") for url in requests)
        print(width,height,theme,"OK")
    finally:
        page.context.close()


if __name__=="__main__":
    server=ThreadingHTTPServer(("127.0.0.1",0),partial(Handler,directory=GAME))
    worker=Thread(target=server.serve_forever,daemon=True);worker.start()
    try:
        with sync_playwright() as pw:
            browser=launch(pw)
            try:
                base=f"http://127.0.0.1:{server.server_port}"
                for width,height in ((320,700),(390,844),(430,932),(844,390),(1280,900)):
                    for theme in ("light","dark"):
                        case(browser,base,width,height,theme)
            finally:
                browser.close()
    finally:
        server.shutdown();worker.join();server.server_close()

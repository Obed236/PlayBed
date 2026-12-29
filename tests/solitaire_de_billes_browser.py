"""Real first-party candidate; loopback HTTP and Chromium sandbox required."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect
from sandboxed_chromium import launch

GAME = Path(__file__).resolve().parents[1] / "studio/games/solitaire-de-billes"
PATHS = [
    [(22,12),(11,13),(18,8),(1,3),(3,13),(14,12)],
    [(1,11),(7,17),(10,12),(9,7),(12,2),(22,12),(21,11),(11,13),(19,17),(14,12),(17,7),(2,12)],
    [(10,24),(15,17),(2,16),(24,10),(22,24),(3,17),(37,23),(28,30),(24,22),(21,23),
     (39,37),(17,15),(19,17),(4,18),(14,16),(23,9),(18,16),(9,23),(25,39),(34,32),
     (31,29),(44,30),(23,37),(20,34),(46,44),(44,30),(29,31),(31,33),(34,32),(39,25),(26,24)]
]

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass
    def do_GET(self):
        if self.path == "/favicon.ico":
            self.send_response(204)
            self.end_headers()
            return
        super().do_GET()

def exercise(browser, origin, width, height, level):
    touch = width < 700
    page = browser.new_page(viewport={"width":width,"height":height}, is_mobile=touch,
                            has_touch=touch, reduced_motion="reduce" if width == 320 else "no-preference")
    errors, external = [], []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    def guard(route):
        if urlsplit(route.request.url).netloc == urlsplit(origin).netloc:
            route.continue_()
        else:
            external.append(route.request.url)
            route.abort()
    page.route("**/*", guard)
    page.goto(origin)
    expect(page.get_by_role("heading", name="Solitaire de billes")).to_be_visible()
    cell = lambda i: page.locator(f'button[data-index="{i}"]')
    def press(locator):
        if touch:
            locator.tap()
        else:
            locator.focus()
            page.keyboard.press("Enter")
    def check_layout():
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        for locator in page.locator("button:visible,select:visible,summary:visible").all():
            box = locator.bounding_box()
            assert box and min(box["width"], box["height"]) >= 44, (width, locator.inner_text(), box)
    def jump(a,b):
        press(cell(a))
        expect(cell(a)).to_have_attribute("aria-pressed", "true")
        expect(cell(b)).to_have_attribute("data-target", "yes")
        press(cell(b))
        expect(cell(b)).to_have_attribute("data-filled", "yes")
        expect(cell(a)).to_have_attribute("data-filled", "no")
        state = page.locator("#result").get_attribute("data-state")
        if state == "won":
            focus = page.locator("#next") if page.locator("#next").is_visible() else page.locator("#reset")
            expect(focus).to_be_focused()
        elif state == "lost":
            expect(page.locator("#undo")).to_be_focused()
        else:
            assert page.evaluate("document.activeElement.dataset.index") == str(b)
        assert page.locator("button.hole[tabindex='0']").count() == 1
    # True keyboard continuity: navigate and play without forcing focus between steps.
    if not touch:
        cell(1).focus()
        page.keyboard.press("Enter")
        expect(cell(1)).to_have_attribute("aria-pressed", "true")
        page.keyboard.press("ArrowRight")
        page.keyboard.press("ArrowRight")
        page.keyboard.press("Enter")
        expect(cell(3)).to_have_attribute("data-filled","yes")
        assert page.evaluate("document.activeElement.dataset.index") == "3"
        page.keyboard.press("Control+Shift+z")
        expect(page.locator("#moves")).to_have_text("1")
        page.keyboard.press("Control+Alt+z")
        expect(page.locator("#moves")).to_have_text("1")
        page.keyboard.press("Control+ArrowLeft")
        assert page.evaluate("document.activeElement.dataset.index") == "3"
        page.locator("summary").focus()
        page.keyboard.press("Control+z")
        expect(page.locator("#moves")).to_have_text("1")
        cell(3).focus()
        page.keyboard.press("Control+z")
        expect(cell(1)).to_have_attribute("data-filled","yes")
        assert page.evaluate("document.activeElement.dataset.index") == "1"
    if width == 320:
        # A real dead end and recovery, valid controls on the largest board.
        for a,b in [(1,3),(17,19),(19,9)]:
            jump(a,b)
        expect(page.locator("#result")).to_have_attribute("data-state","lost")
        expect(page.locator("#remaining")).to_have_text("4")
        check_layout()
        press(page.locator("#undo"))
        expect(page.locator("#result")).to_have_attribute("data-state","playing")
        page.locator("#scenario").select_option("2")
        check_layout()
        jump(10,24)
        check_layout()
    page.locator("#scenario").select_option(str(level))
    press(page.locator("#reset"))
    check_layout()
    for a,b in PATHS[level]:
        jump(a,b)
    expect(page.locator("#result")).to_have_attribute("data-state","won")
    expect(page.locator("#remaining")).to_have_text("1")
    expect(page.locator("#moves")).to_have_text(str(len(PATHS[level])))
    check_layout()
    if level < 2:
        expect(page.locator("#next")).to_be_visible()
    # Undo by native shortcut from the currently focused victory CTA,
    # including the disappearing Suite button in the first two scenarios.
    page.keyboard.press("Control+z")
    expect(page.locator("#result")).to_have_attribute("data-state","playing")
    expect(page.locator("#remaining")).to_have_text("2")
    expect(cell(PATHS[level][-1][0])).to_be_focused()
    expect(page.locator("#next")).to_be_hidden()
    check_layout()
    press(page.locator("#reset"))
    expect(page.locator("#moves")).to_have_text("0")
    expect(page.locator("#remaining")).to_have_text(str([7,13,32][level]))
    assert not errors, errors
    assert not external, external
    page.close()
    print(f"Solitaire de billes {width}px : parcours réel, retour arrière, cibles et vue vérifiés")

def main():
    server = ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=str(GAME)))
    thread=Thread(target=server.serve_forever,daemon=True)
    thread.start()
    try:
        origin=f"http://127.0.0.1:{server.server_port}/"
        with sync_playwright() as pw:
            browser=launch(pw)
            try:
                for width,height,level in [(320,720,0),(390,844,2),(430,932,1),(1280,900,0)]:
                    exercise(browser,origin,width,height,level)
            finally: browser.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join()

if __name__=="__main__":
    main()

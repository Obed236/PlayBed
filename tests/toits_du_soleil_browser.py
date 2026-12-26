"""First-party sealed candidate on loopback; a real sandboxed browser is mandatory."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect
from sandboxed_chromium import launch

ROOT = Path(__file__).resolve().parents[1]
GAME = ROOT / "studio/games/toits-du-soleil"
FIXTURES = json.loads((ROOT / "tests/toits_du_soleil_fixtures.json").read_text())

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass
    def do_GET(self):
        if self.path == "/favicon.ico":
            self.send_response(204)
            self.end_headers()
            return
        super().do_GET()

def check(browser, origin, width, height):
    touch = width < 700
    page = browser.new_page(viewport={"width": width, "height": height}, is_mobile=touch,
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
    cell = lambda i: page.locator(f'button[data-index="{i}"]')
    def press(locator):
        expect(locator).to_be_enabled()
        if touch:
            locator.tap()
        else:
            locator.focus()
            page.keyboard.press("Enter")
    def layout():
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), width
        for locator in page.locator("button:visible,select:visible,summary:visible").all():
            box = locator.bounding_box()
            assert box and min(box["width"], box["height"]) >= 44-.01, (width, locator.inner_text(), box)
        assert page.locator('.cell[tabindex="0"]').count() == 1
    def setup(mode, starter=0):
        page.goto(origin)
        expect(page.get_by_role("heading", name="Les Toits du soleil")).to_be_visible()
        page.locator("#mode").select_option(mode)
        if starter:
            press(page.locator("#reset"))
        layout()
    def act(token, solo=False):
        if solo:
            expect(page.locator("#turn")).to_contain_text("À toi (A)", timeout=10000)
        if token.startswith("M"):
            source, target = map(int, token[1:].split(":"))
            press(page.locator("#move"))
            press(cell(source))
            expect(cell(source)).to_have_attribute("data-selected", "yes")
        else:
            target = int(token[1:])
            press(page.locator("#low" if token.startswith("L") else "#high"))
        expect(cell(target)).to_have_attribute("data-legal", "yes")
        press(cell(target))
        layout()
    def terminal(fixture):
        expect(page.locator("#result")).to_have_attribute("data-state", fixture["status"], timeout=10000)
        expect(page.locator("#round")).to_have_text("8 / 8")
        for p, score in enumerate(fixture["scores"]):
            expect(page.locator(f"#score{p}")).to_have_text(str(score))
        expect(page.locator("#reset")).to_be_focused()
        expect(page.locator("#move")).to_be_disabled()
        expect(page.locator("#low")).to_be_disabled()
        expect(page.locator("#high")).to_be_disabled()
        before = page.locator("#record").inner_text()
        cell(0).focus()
        page.keyboard.press("Enter")
        expect(page.locator("#record")).to_have_text(before)
        layout()
        press(page.locator("#reset"))
        expect(page.locator("#round")).to_have_text("1 / 8")
        expect(page.locator("#result")).to_have_attribute("data-state", "playing")
        expect(page.locator("#record")).to_have_text(before)
    setup("local")
    # Native keyboard continuity on the real entry point. A high panel north
    # of a low panel blocks the latter on the first harvest.
    press(page.locator("#high"))
    cell(0).focus()
    page.keyboard.press("Enter")
    expect(cell(0)).to_have_attribute("data-kind", "high")
    # Last-move styling must never erase the keyboard focus indicator. The
    # board has just moved focus to the next legal empty roof (index 1).
    expect(cell(0)).to_have_attribute("data-last", "yes")
    expect(cell(1)).to_be_focused()
    before = cell(0).bounding_box()
    page.keyboard.press("ArrowLeft")
    expect(cell(0)).to_be_focused()
    assert cell(0).evaluate("el=>{const s=getComputedStyle(el);return el.matches(':focus-visible') && s.outlineWidth==='3px' && s.outlineStyle==='solid' && s.outlineColor==='rgb(255, 255, 255)' && s.boxShadow.includes('rgb(241, 206, 133)');}")
    after = cell(0).bounding_box()
    assert all(abs(before[k]-after[k])<.01 for k in ('x','y','width','height'))
    page.keyboard.press("ArrowRight")
    expect(cell(1)).to_be_focused()
    assert cell(0).evaluate("el=>el.dataset.last==='yes' && getComputedStyle(el).outlineWidth==='1px'")
    press(page.locator("#low"))
    cell(0).focus()
    page.keyboard.press("Enter")
    expect(page.locator("#info")).to_contain_text("toit libre")
    page.keyboard.press("ArrowDown")
    expect(cell(4)).to_be_focused()
    page.keyboard.press("Enter")
    expect(page.locator("#score0")).to_have_text("2")
    expect(page.locator("#score1")).to_have_text("0")
    expect(page.locator("#harvest")).to_contain_text("A +2 / B +0")
    expect(page.locator("#sun")).to_contain_text("Est")
    expect(page.locator("#turn")).to_contain_text("joueur B")
    press(page.locator("#move"))
    press(cell(4))
    expect(cell(4)).to_have_attribute("data-selected", "yes")
    page.keyboard.press("Escape")
    expect(cell(4)).to_have_attribute("data-selected", "no")
    layout()
    local = FIXTURES["local"][{320: 2, 390: 1, 430: 0, 1280: 2}[width]]
    setup("local")
    for token in local["path"]:
        act(token)
    terminal(local)
    expect(page.locator("#turn")).to_contain_text("joueur B")
    # Real bot, no state injection: these reachable paths win and lose against
    # exactly the deterministic fixed difficulty shipped in the package.
    if width in (320, 390, 1280):
        solo = FIXTURES["solo"][{320: 0, 390: 1, 1280: 2}[width]]
        setup("solo", solo["starter"])
        for token in solo["path"]:
            act(token, solo=True)
        terminal(solo)
    assert not errors, errors
    assert not external, external
    assert page.evaluate("localStorage.length === 0 && sessionStorage.length === 0")
    assert not page.context.cookies()
    page.close()
    print(f"Toits du soleil {width}px : parcours, lumière, clavier/tactile, cibles et revanche vérifiés")

def main():
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=str(GAME)))
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        origin = f"http://127.0.0.1:{server.server_port}/"
        with sync_playwright() as pw:
            browser = launch(pw)
            try:
                for width, height in ((320, 720), (390, 844), (430, 932), (1280, 900)):
                    check(browser, origin, width, height)
            finally:
                browser.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join()

if __name__ == "__main__":
    main()

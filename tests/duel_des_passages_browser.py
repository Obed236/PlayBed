"""Actual first-party quarantine UI in sandboxed Chromium, local HTTP only."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import re
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect
from sandboxed_chromium import launch

GAME = Path(__file__).resolve().parents[1] / "studio/games/duel-des-passages"
EDGES = []
for r in range(6):
    for c in range(6):
        i = r * 6 + c
        if c < 5:
            EDGES.append((i, "E"))
        if r < 5:
            EDGES.append((i, "S"))

LOCAL_DRAW = [26, 9, 20, 15, 14, 21, 8, 27, 2, 33]
LOCAL_WIN = [26, 2, 20, 8, 14, 14, 8, 20, 2, 26]
LOCAL_LOSS = [33, 9, 27, 15, 21, 21, 15, 27, 9, 33]
SOLO_DRAW = [26, 20, 14, 8, 2]
SOLO_LOSS = [26, 20, 14, 15, 14, 15, 14, 13, 19, 13]
SOLO_WIN = [26, 20, 21, 27, 28, 29, "w26", "w7", "w9", 28, 29, 35, 34, 33,
            32, 26, 25, 19, 13, 12, 6, "w12", "w13", 0]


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
                            has_touch=touch,
                            reduced_motion="reduce" if width == 320 else "no-preference")
    errors, blocked = [], []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)

    def guard(route):
        if urlsplit(route.request.url).netloc == urlsplit(origin).netloc:
            route.continue_()
        else:
            blocked.append(route.request.url)
            route.abort()

    page.route("**/*", guard)
    page.add_init_script("window.qaSeed=20;Math.random=()=>window.qaSeed/4294967296")
    page.goto(origin)
    expect(page.get_by_role("heading", name="Duel des passages")).to_be_visible()

    def press(selector):
        b = page.locator(selector)
        expect(b).to_be_enabled()
        if touch:
            b.tap()
        else:
            b.focus()
            page.keyboard.press("Enter")

    def layout():
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), width
        for b in page.locator("button:visible,select:visible").all():
            box = b.bounding_box()
            assert box["height"] >= 44 and box["width"] >= 44, (width, b.inner_text(), box)

    def setup(mode, scenario, seed=20, starter=0):
        page.reload()
        page.evaluate("(seed)=>{window.qaSeed=seed}", seed)
        page.locator("#scenario").select_option(str(scenario))
        page.locator("#mode").select_option(mode)
        if starter:
            press("#reset")
        layout()

    def move(to, solo=False):
        if solo:
            expect(page.locator("#turn")).to_have_text(re.compile(r"(Tour : Toi|Dernier tour : Toi)"), timeout=10000)
        b = page.locator(f'.cell[data-index="{to}"]')
        expect(b).to_have_attribute("data-legal", "yes")
        press(f'.cell[data-index="{to}"]')

    def wall(cell, side, confirm=True, solo=False):
        if solo:
            expect(page.locator("#turn")).to_have_text(re.compile(r"(Tour : Toi|Dernier tour : Toi)"), timeout=10000)
        press("#barrier")
        press(f'.cell[data-index="{cell}"]')
        press(f'[data-dir="{side}"]')
        if confirm:
            expect(page.locator("#preview")).to_contain_text("Passage valide")
            expect(page.locator("#confirm")).to_be_enabled()
            press("#confirm")
        layout()

    # Real unsealed crossing prevention: almost enclose A with two barriers,
    # then try the only remaining edge. Confirmation must stay disabled.
    setup("local", 0)
    wall(32, "N")
    wall(32, "O")
    progress = page.locator("#round").inner_text()
    stocks = [page.locator("#stock0").inner_text(), page.locator("#stock1").inner_text()]
    wall(32, "E", False)
    expect(page.locator("#preview")).to_contain_text("garder un chemin")
    expect(page.locator("#confirm")).to_be_disabled()
    assert progress == page.locator("#round").inner_text()
    assert stocks == [page.locator("#stock0").inner_text(), page.locator("#stock1").inner_text()]
    # Keyboard roving focus and real successive turns, no detached controls.
    press("#move")
    page.locator('.cell[data-index="32"]').focus()
    page.keyboard.press("ArrowRight")
    assert page.evaluate("document.activeElement.dataset.index") == "33"
    page.keyboard.press("Enter")
    expect(page.locator("#turn")).to_contain_text("Coureur B")
    assert page.evaluate("document.activeElement.dataset.index") == "3"
    page.keyboard.press("ArrowDown")
    page.keyboard.press("Enter")
    expect(page.locator("#turn")).to_contain_text("Coureur A")

    # Actual local winner A, winner B, and equal-turn draw on each viewport.
    for path, status in ((LOCAL_DRAW, "draw"), (LOCAL_WIN, "won"), (LOCAL_LOSS, "lost")):
        setup("local", 0)
        for i, to in enumerate(path):
            move(to)
            if i == 8 and path != LOCAL_LOSS:
                expect(page.locator("#turn")).to_contain_text("Dernier tour")
        expect(page.locator("#result")).to_have_attribute("data-state", status)
        expect(page.locator("#round")).to_have_text("5 / 50")
        expect(page.locator("#guidance")).to_have_text("La manche est terminée. Rejoue pour une revanche.")
        expect(page.locator("#barrier")).to_be_disabled()
        expect(page.locator("#move")).to_be_disabled()
        before = page.locator("#round").inner_text()
        # Even a direct click through the real board cannot change a finished match.
        page.locator('.cell[data-index="0"]').focus()
        page.keyboard.press("Enter")
        assert page.locator("#round").inner_text() == before
        expected_record = {"draw": "Nuls 1", "won": "A 1", "lost": "B 1"}[status]
        expect(page.locator("#record")).to_contain_text(expected_record)
        layout()
        press("#reset")
        expect(page.locator("#result")).to_have_attribute("data-state", "playing")
        expect(page.locator("#round")).to_have_text("1 / 50")
        expect(page.locator("#turn")).to_contain_text("Coureur B")
        expect(page.locator("#stock0")).to_have_text("5 barrières")
        expect(page.locator("#stock1")).to_have_text("5 barrières")
        expect(page.locator("#record")).to_contain_text(expected_record)

    # Real AI permutations with deterministic RNG only; no state injection.
    fixtures = [(0, 20, 0, SOLO_DRAW, "draw")]
    if width in (390, 1280):
        fixtures += [(1, 21, 1, SOLO_LOSS, "lost"), (2, 22, 0, SOLO_WIN, "won")]
    for scenario, seed, starter, path, status in fixtures:
        setup("solo", scenario, seed, starter)
        for a in path:
            if isinstance(a, int):
                move(a, solo=True)
            else:
                cell, side = EDGES[int(a[1:])]
                wall(cell, side, solo=True)
        expect(page.locator("#result")).to_have_attribute("data-state", status, timeout=10000)
        layout()

    # A reset while the robot is queued starts a new independent game.
    setup("solo", 0, 20)
    move(26, solo=True)
    press("#reset")
    expect(page.locator("#turn")).to_contain_text("Toi", timeout=10000)
    assert page.locator(".cell[data-occupied='1']").count() == 2
    layout()
    assert not errors, errors
    assert not blocked, blocked
    assert page.evaluate("localStorage.length===0 && sessionStorage.length===0")
    assert not page.context.cookies()
    page.close()
    print(f"Duel des passages {width}px: local 3 résultats, solo {len(fixtures)} résultats, clavier et cibles OK")


def main():
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=str(GAME)))
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        origin = f"http://127.0.0.1:{server.server_port}/"
        with sync_playwright() as pw:
            browser = launch(pw)
            try:
                for width, height in ((320, 740), (390, 844), (430, 932), (1280, 900)):
                    check(browser, origin, width, height)
            finally:
                browser.close()
    finally:
        server.shutdown()
        thread.join(timeout=3)
        server.server_close()


if __name__ == "__main__":
    main()

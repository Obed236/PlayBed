"""Run with python tests/poursuite_sur_piste_browser.py from the repo."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import expect, sync_playwright
from sandboxed_chromium import launch

GAME = Path(__file__).resolve().parents[1] / "studio/games/poursuite-sur-piste"
ROUTES = ("21 11 10 10 10 10 11 00", "21 10 10 10 11 11 10 01", "21 10 10 10 01 11 10 10")


def geometry(page):
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    boxes = page.locator("button, select, summary").evaluate_all(
        "els=>els.map(e=>{const r=e.getBoundingClientRect();return [r.x,r.width,r.height]})")
    assert len(boxes) == 7
    for x, w, h in boxes:
        assert x >= 0 and x+w <= page.viewport_size["width"] + .1 and min(w,h) >= 44, boxes
    return boxes


def check(browser, base, width):
    context = browser.new_context(viewport={"width":width, "height":844},
                                  is_mobile=width<700, has_touch=True)
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.route("**/*", lambda r: r.continue_() if r.request.url.startswith(base) else r.abort())
    page.goto(base)
    assert not errors, errors
    level, relay = page.locator("#level"), page.locator("#relay")
    clock, reset = page.locator("#clock"), page.locator("#reset")
    expect(level).to_have_value("0")
    expect(clock).to_have_text("0 s / 132 s")
    assert not page.locator("details").evaluate("e=>e.open")
    boxes = geometry(page)
    page.locator("summary").tap()
    expect(page.locator("details p").first).to_be_visible()
    geometry(page)
    page.locator("summary").tap()
    for i, route in enumerate(ROUTES):
        if i:
            level.press("ArrowDown")
        expect(level).to_have_value(str(i))
        expect(clock).to_have_text(f"0 s / {132-2*i} s")
        relay.press("Enter")
        expect(page.locator("#team span").first).to_contain_text("Bao")
        relay.tap()
        expect(page.locator("#team span").first).to_contain_text("Alix")
        for j, pair in enumerate(route.split()):
            if pair[1] == "1":
                relay.tap()
            button = page.locator("#paces button").nth(int(pair[0]))
            if j % 2:
                button.press("Space")
            else:
                button.tap()
            geometry(page)
        expect(clock).to_have_text(f"128 s / {132-2*i} s")
        expect(page.locator("#status")).to_contain_text("Victoire" if i==2 else "Qualifié")
        expect(reset).to_be_focused()
        expect(relay).to_be_disabled()
        reset.tap()
        expect(page.locator("#team span")).to_have_count(4)
        expect(clock).to_have_text(f"0 s / {132-2*i} s")
        expect(relay).to_be_enabled()
    assert not errors, errors
    print(width, "OK", boxes)
    context.close()


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = launch(pw)
        with ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=str(GAME))) as server:
            Thread(target=server.serve_forever, daemon=True).start()
            try:
                for size in (320, 390, 430, 1280):
                    check(browser, f"http://127.0.0.1:{server.server_port}/", size)
            finally:
                server.shutdown()
                browser.close()

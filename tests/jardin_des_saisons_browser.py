"""Reviewed standalone candidate, real sandboxed Chromium at four widths."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import expect, sync_playwright
from sandboxed_chromium import launch


def geometry(page):
    return page.locator("#level, .seed, .cell, .controls button").evaluate_all(
        """elements => elements.map(el => {
            const r = el.getBoundingClientRect();
            return [r.x + scrollX, r.y + scrollY, r.width, r.height];
        })""")


def stable(page, before):
    after = geometry(page)
    assert len(before) == len(after), (before, after)
    for a, b in zip(before, after):
        assert max(abs(x-y) for x, y in zip(a, b)) <= .5, (before, after)
    assert page.locator("button:enabled, select, summary").evaluate_all(
        "els => els.every(e => {const r=e.getBoundingClientRect();return r.width >= 44 && r.height >= 44})")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert page.locator(".cell").evaluate_all("els=>els.every(e=>e.scrollWidth<=e.clientWidth && e.scrollHeight<=e.clientHeight)")


def verify(browser, url, width):
    mobile = width < 700
    page = browser.new_page(viewport={"width": width, "height": 844}, has_touch=mobile, is_mobile=mobile)
    page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(url) else route.abort())
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    try:
        page.goto(url)
        level = page.locator("#level")
        result, info = page.locator("#result"), page.locator("#info")
        check, hint, undo, reset, next_level = [page.locator("#"+key) for key in ("check", "hint", "undo", "reset", "next")]
        # Shortest board and densest board, including final win and focus path.
        for number in (0, 5):
            level.select_option(str(number))
            before = geometry(page)
            stable(page, before)
            hint.click()
            expect(page.locator(".cell.hinted")).to_have_count(1)
            stable(page, before)
            cell = page.locator(".cell.hinted")
            cell.scroll_into_view_if_needed()
            box = cell.bounding_box()
            page.mouse.move(box["x"]+box["width"]/2, box["y"]+box["height"]/2)
            page.mouse.down()
            stable(page, before)
            page.mouse.up()
            expect(info).to_have_text("Plantation enregistrée.")
            stable(page, before)
            for left in (2, 1, 0):
                check.click()
                expect(page.locator("#left")).to_have_text(str(left))
                stable(page, before)
            expect(result).to_have_attribute("data-state", "lost")
            expect(info).to_contain_text("Une seule récupération")
            expect(undo).to_be_focused()
            expect(check).to_be_disabled()
            expect(next_level).to_be_disabled()
            undo.press("Enter")
            expect(result).to_have_attribute("data-state", "playing")
            expect(page.locator("#left")).to_have_text("1")
            expect(info).to_contain_text("Récupération unique utilisée")
            stable(page, before)
            check.click()
            expect(result).to_have_attribute("data-state", "lost")
            expect(info).to_contain_text("défaite définitive")
            expect(reset).to_be_focused()
            expect(undo).to_be_disabled()
            stable(page, before)
            reset.press("Enter")
            expect(page.locator("#left")).to_have_text("3")
            stable(page, before)
            # Genuine win through the playable hint and cell controls, no direct state injection.
            for _ in range(20):
                hint.click()
                stable(page, before)
                if "toutes les demandes sont satisfaites" in info.inner_text():
                    break
                target = page.locator(".cell.hinted")
                expect(target).to_have_count(1)
                if mobile:
                    target.tap()
                else:
                    target.press("Enter")
                stable(page, before)
            else:
                raise AssertionError("Le jeu n'a pas atteint une solution via ses commandes")
            check.click()
            expect(result).to_have_attribute("data-state", "won")
            expect(info).to_contain_text("Bravo !")
            expect(next_level if number == 0 else reset).to_be_focused()
            stable(page, before)
            page.keyboard.press("Control+z")
            expect(result).to_have_attribute("data-state", "won")
            expect(info).to_contain_text("Bravo !")
            stable(page, before)
            reset.press("Enter")
            expect(result).to_have_attribute("data-state", "playing")
            stable(page, before)
        assert not errors, errors
    finally:
        page.context.close()


if __name__ == "__main__":
    folder = Path(__file__).resolve().parents[1] / "studio/games/jardin-des-saisons"
    handler = partial(SimpleHTTPRequestHandler, directory=str(folder))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with sync_playwright() as pw:
                browser = launch(pw)
                try:
                    for width in (320, 390, 430, 1280):
                        verify(browser, f"http://127.0.0.1:{server.server_port}/", width)
                finally:
                    browser.close()
        finally:
            server.shutdown()
            thread.join()

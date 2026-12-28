"""Actual Forge des marées pages, no dependencies or connections off localhost."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright, expect
from sandboxed_chromium import launch

GAME = Path(__file__).resolve().parents[1] / "studio/games/forge-des-marees"
SOLUTIONS = ["ABBBAA", "ABBAABAB", "ABAAABBBAB", "ABABBAABABBA", "ABBBBAAAABAABB"]


class QuietHandler(SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/favicon.ico":
            self.send_response(204)
            self.end_headers()
        else:
            super().do_GET()

    def log_message(self, *_):
        pass


def check_page(browser, origin, width, height, reduced):
    page = browser.new_page(viewport={"width":width,"height":height}, is_mobile=width<700,
                            has_touch=width<700, reduced_motion="reduce" if reduced else "no-preference")
    errors, requests = [], []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
    page.on("request", lambda req: requests.append(req.url))
    page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(origin) else route.abort())
    page.goto(origin)
    expect(page.get_by_role("heading", name="Forge des marées")).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert page.evaluate("innerWidth") == width
    expect(page.locator("#progress")).to_have_text("0 / 6")
    expect(page.locator("#belt li[aria-current=step]")).to_have_count(1)
    assert page.locator("#lane0 button").bounding_box()["height"] >= 44
    assert page.locator("#lane1 button").bounding_box()["height"] >= 44
    expect(page.get_by_role("button", name="Forge A +5")).to_be_enabled()
    expect(page.get_by_role("button", name="Forge B +4")).to_be_enabled()
    assert page.locator("#belt small").first.evaluate("e=>parseFloat(getComputedStyle(e).fontSize)")>=12
    summary=page.locator("summary");summary.focus();page.keyboard.press("Enter");page.keyboard.press("a")
    expect(page.locator("#progress")).to_have_text("0 / 6");expect(summary).to_be_focused();page.keyboard.press("Enter")
    # Native keyboard controls keep focus in the game as a lane completes,
    # a failed action stops play, and the final undo becomes disabled.
    a,b=page.locator("#lane0 button"),page.locator("#lane1 button")
    a.focus();page.keyboard.press("Enter");page.locator("#undo").press("Enter");expect(a).to_be_focused()
    for key in "ABBB": (a if key=="A" else b).press("Enter")
    expect(b).to_be_disabled();expect(a).to_be_focused()
    a.press("Enter");a.press("Enter");expect(page.locator("#next")).to_be_focused()
    if width == 320:
        expect(page.locator("#next")).to_be_enabled()
        expect(page.locator("#info")).to_have_attribute("data-outcome", "won")
        expect(page.locator("#next")).to_be_in_viewport(ratio=1)
        page.keyboard.press("a")
        expect(page.locator("#next")).to_be_focused()
        expect(page.locator("#progress")).to_have_text("6 / 6")
    page.locator("#reset").click();a.focus()
    # Keyboard, real casting animation, loss, post-loss input disabled, undo and reset.
    page.keyboard.press("a")
    expect(page.locator("#progress")).to_have_text("1 / 6")
    expect(page.locator("#lane0 .mold-value")).to_have_text("5 / 10")
    animation = page.locator(".casting .mold").evaluate("e => getComputedStyle(e, '::after').animationName")
    assert animation == ("none" if reduced else "cast-flash"), animation
    page.keyboard.press("a")
    expect(page.locator("#info")).to_have_attribute("data-outcome", "overflow")
    expect(page.locator("#lane0 button")).to_be_disabled()
    expect(page.locator("#lane1 button")).to_be_disabled()
    expect(page.locator("#undo")).to_be_focused()
    page.keyboard.press("b")
    expect(page.locator("#progress")).to_have_text("2 / 6")
    page.get_by_role("button", name="Annuler").click()
    expect(page.locator("#info")).to_have_attribute("data-outcome", "playing")
    expect(page.locator("#progress")).to_have_text("1 / 6")
    expect(page.get_by_role("button", name="Forge B +8")).to_be_enabled()
    page.get_by_role("button", name="Recommencer").click()
    expect(page.locator("#progress")).to_have_text("0 / 6")
    # Shortage consumes the entire queue without filling a mold. The prior
    # implementation allowed another keyboard assignment past this terminal state.
    if width == 320:
        for choice in "BBBABA":
            page.keyboard.press(choice.lower())
        expect(page.locator("#info")).to_have_attribute("data-outcome", "shortage")
        expect(page.locator("#progress")).to_have_text("6 / 6")
        page.keyboard.press("a")
        page.keyboard.press("b")
        expect(page.locator("#progress")).to_have_text("6 / 6")
        expect(page.locator("#info")).to_have_attribute("data-outcome", "shortage")
        page.get_by_role("button", name="Recommencer").click()
    # Win every level from the actual controls; validate that advance resets
    # state, selectors, and values, and all 44px controls remain reachable.
    for index, solution in enumerate(SOLUTIONS):
        expect(page.locator("#level")).to_have_value(str(index))
        for i, choice in enumerate(solution):
            lane = 0 if choice == "A" else 1
            button = page.locator(f"#lane{lane} button")
            expect(button).to_be_enabled()
            if width < 700:
                button.tap()
            else:
                button.click()
            expect(page.locator("#progress")).to_have_text(f"{i+1} / {len(solution)}")
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"),(width,index,i)
        expect(page.locator("#info")).to_have_attribute("data-outcome","won")
        expect(page.locator(".forge[data-state=complete]")).to_have_count(2)
        expect(page.locator("#belt li[aria-current=step]")).to_have_count(0)
        page.keyboard.press("a")
        expect(page.locator("#progress")).to_have_text(f"{len(solution)} / {len(solution)}")
        page.get_by_role("button",name="Annuler").click()
        expect(page.locator("#info")).to_have_attribute("data-outcome","playing")
        expect(page.locator("#next")).to_be_hidden()
        page.locator(f"#lane{0 if solution[-1]=='A' else 1} button").click()
        expect(page.locator("#info")).to_have_attribute("data-outcome","won")
        if index < len(SOLUTIONS)-1:
            page.locator("#next").click()
            expect(page.locator("#progress")).to_have_text(f"0 / {len(SOLUTIONS[index+1])}")
        else:
            expect(page.locator("#next")).to_be_hidden()
    page.locator("#level").select_option("0")
    expect(page.locator("#progress")).to_have_text("0 / 6")
    page.locator("summary").click()
    expect(page.get_by_text("Le bonus de marée alterne", exact=False)).to_be_visible()
    assert not errors, errors
    assert requests and all(url.startswith(origin) for url in requests), requests
    if os.getenv("FORGE_SCREENSHOT"):
        page.locator("summary").click()
        page.screenshot(path=f"/tmp/forge-des-marees-{width}.png", full_page=True)
    page.close()


def main():
    server = ThreadingHTTPServer(("127.0.0.1",0),partial(QuietHandler,directory=GAME))
    worker = Thread(target=server.serve_forever,daemon=True)
    worker.start()
    origin = f"http://127.0.0.1:{server.server_port}/"
    try:
        with sync_playwright() as pw:
            browser = launch(pw)
            for width,height,reduced in ((320,620,True),(390,844,False),(430,932,False),(1440,900,False)):
                check_page(browser,origin,width,height,reduced)
            browser.close()
    finally:
        server.shutdown()
        worker.join(timeout=3)
    print("Forge des marées: cinq commandes, clavier, tactile, annulation et animations vérifiés à 320/390/430/1440px.")


if __name__ == "__main__":
    main()

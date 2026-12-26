"""Actual layout, touch and keyboard on isolated loopback, sandboxed Chromium only."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect
from sandboxed_chromium import launch

GAME = Path(__file__).resolve().parents[1] / "studio/games/imprimerie-des-mots"


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def do_GET(self):
        if self.path == "/favicon.ico":
            self.send_response(204)
            self.end_headers()
            return
        super().do_GET()


def exercise(browser, origin, width, height):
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

    def geometry():
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), width
        for button in page.locator("button:visible,select:visible,summary:visible").all():
            box = button.bounding_box()
            assert box and min(box["width"], box["height"]) >= 44, (width, button.inner_text(), box)
        assert page.locator("#board td").first.evaluate("n=>parseFloat(getComputedStyle(n).fontSize)") >= 20
        # Document coordinates retain meaning even when Playwright scrolls a control into view.
        return page.locator("#board td,#levers button,#level,#undo,#reset,#next,#heading,#notice").evaluate_all(
            "nodes=>nodes.map(n=>{const r=n.getBoundingClientRect();return [r.x+scrollX,r.y+scrollY,r.width,r.height]})")

    def stable(before):
        after = geometry()
        assert len(after) == len(before)
        for a,b in zip(before,after):
            assert all(abs(x-y) <= .5 for x,y in zip(a,b)), (width,a,b)

    def press(lever, direction, keyboard=False):
        button = page.locator(f'#levers button[data-lever="{lever}"][data-dir="{direction}"]')
        if keyboard:
            button.focus()
            page.keyboard.press("Enter")
            expect(button).to_be_focused()
        elif touch:
            button.tap()
        else:
            button.click()

    def words():
        return page.locator("#board-body tr").evaluate_all("rows=>rows.map(r=>Array.from(r.querySelectorAll('td'),x=>x.textContent).join(''))")

    try:
        assert page.goto(origin+"/").status == 200
        expect(page.locator("#level option")).to_have_count(8)
        expect(page.locator("#remaining")).to_have_text("3")
        assert words() == ["RUNS","COIT","LHAE"]
        before = geometry()
        if not touch:
            button=page.locator('#levers button[data-lever="0"][data-dir="-1"]')
            button.scroll_into_view_if_needed()
            box=button.bounding_box()
            page.mouse.move(box["x"]+box["width"]/2,box["y"]+box["height"]/2)
            page.mouse.down()
            stable(before)
            page.mouse.up()
        else:
            press(0,-1)
        expect(page.locator("#remaining")).to_have_text("2")
        stable(before)
        press(2,1,keyboard=True)
        expect(page.locator("#result")).to_have_attribute("data-state","won")
        assert words() == ["CHAT","LUNE","ROIS"]
        expect(page.locator("#next")).to_have_attribute("aria-disabled","false")
        expect(page.locator("#board-body tr[data-exact=true]")).to_have_count(3)
        stable(before)
        page.keyboard.press("Control+z")
        expect(page.locator("#result")).to_have_attribute("data-state","playing")
        stable(before)
        press(2,1,keyboard=True)
        page.locator("#next").click()
        expect(page.locator("#level")).to_have_value("1")
        expect(page.locator("#levers button").first).to_be_focused()
        page.locator("#level").select_option("0")
        before=geometry()
        for _ in range(3):press(0,1)
        expect(page.locator("#result")).to_have_attribute("data-state","lost")
        expect(page.locator("#remaining")).to_have_text("0")
        expect(page.locator("#next")).to_have_attribute("aria-disabled","true")
        stable(before)
        page.locator("#undo").click()
        expect(page.locator("#result")).to_have_attribute("data-state","playing")
        page.locator("#reset").click()
        assert words() == ["RUNS","COIT","LHAE"]
        stable(before)
        # Last level has six non-interactive letter columns, five lever pairs.
        page.locator("#level").select_option("7")
        expect(page.locator("#levers button")).to_have_count(10)
        before=geometry()
        for i in range(5):
            for _ in range(2):
                press(i,1,keyboard=(i%2==0))
                stable(before)
        assert words() == ["PLANTE","FOURMI","BATEAU","MIROIR"]
        expect(page.locator("#remaining")).to_have_text("0")
        expect(page.locator("#result")).to_have_attribute("data-state","won")
        expect(page.locator("#next")).to_have_attribute("aria-disabled","true")
        stable(before)
        assert page.evaluate("localStorage.length===0 && sessionStorage.length===0")
        assert not errors and not external,(width,errors,external)
        print(f"Imprimerie layout {width}×{height}: 44px+, focus, terminal, stabilité et dernier tableau.")
    finally:
        page.close()


def main():
    server=ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=str(GAME)))
    worker=Thread(target=server.serve_forever,daemon=True);worker.start()
    try:
        with sync_playwright() as pw:
            browser=launch(pw)
            try:
                for width,height in ((320,844),(390,844),(430,932),(1280,900)):
                    exercise(browser,f"http://127.0.0.1:{server.server_port}",width,height)
            finally:browser.close()
    finally:server.shutdown();server.server_close();worker.join()


if __name__=="__main__":main()

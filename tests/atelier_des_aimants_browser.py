"""Reviewed first-party candidate on local HTTP, sandboxed Chromium only."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect
from sandboxed_chromium import launch

FOLDER = Path(__file__).resolve().parents[1] / "studio/games/atelier-des-aimants"
PATHS = [
    [(0,"pull"),(1,"push")],
    [(2,"pull"),(0,"pull"),(1,"push"),(2,"push"),(2,"push")],
    [(0,"pull"),(1,"push"),(2,"push"),(2,"push"),(2,"push"),(2,"pull")],
    [(2,"push"),(2,"push"),(2,"pull"),(2,"pull"),(0,"pull"),(1,"push"),(1,"push")],
    [(2,"push"),(1,"push"),(1,"push"),(3,"pull"),(3,"pull"),(2,"push"),(1,"push"),(3,"push")],
    [(1,"push"),(3,"pull"),(2,"pull"),(3,"pull"),(3,"pull"),(2,"push"),(3,"push"),(3,"push"),(3,"push")],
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


def check(browser, base, width):
    page = browser.new_page(viewport={"width":width,"height":844},is_mobile=width<700,
                            has_touch=width<700,reduced_motion="reduce" if width in (320,430) else "no-preference")
    errors, blocked = [], []
    preview_labels = set()
    page.on("pageerror", lambda e:errors.append(str(e)))
    page.on("console", lambda m:errors.append(m.text) if m.type=="error" else None)

    def guard(route):
        u,v=urlsplit(route.request.url),urlsplit(base)
        if (u.scheme,u.netloc)==(v.scheme,v.netloc):
            route.continue_()
        else:
            blocked.append(route.request.url)
            route.abort()

    page.route("**/*",guard)
    try:
        assert page.goto(base+"/").status==200

        def boxes():
            return page.locator("#board,.cell,#pull,#push,#undo,#hint,#reset,#next").evaluate_all(
                """els=>els.map(e=>{const r=e.getBoundingClientRect();return [r.x+scrollX,r.y+scrollY,r.width,r.height]})""")

        def layout():
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"),width
            expect(page.locator(".cell")).to_have_count(25)
            # Genuine dynamic previews: labels must fit within the reserved
            # rows, rather than clipping or shifting the following controls.
            for loc in page.locator(".pulses button small").all():
                preview_labels.add(loc.inner_text())
                assert loc.evaluate("e => e.scrollHeight <= e.clientHeight + 1 && e.scrollWidth <= e.clientWidth + 1"), (width, loc.inner_text())
            for loc in page.locator(".pulses button").all():
                assert loc.bounding_box()["height"] >= 84 - .01, (width, loc.inner_text())
            for loc in page.locator("button:visible,select:visible,summary:visible").all():
                b=loc.bounding_box()
                assert b and min(b["width"],b["height"])>=44-.01,(width,loc.inner_text(),b)

        def stable(before):
            after=boxes()
            assert len(before)==len(after)
            assert all(abs(a-b)<=.25 for x,y in zip(before,after) for a,b in zip(x,y)),(width,before,after)
            layout()

        def press(selector):
            loc=page.locator(selector)
            expect(loc).to_be_enabled()
            if width<700:
                loc.tap()
            else:
                loc.focus()
                page.keyboard.press("Enter")

        def play(pole,direction,before):
            press(f'[data-pole="{pole}"]')
            expect(page.locator(f'[data-pole="{pole}"]')).to_have_attribute("aria-pressed","true")
            stable(before)
            press("#"+direction)
            stable(before)

        layout()
        expect(page.locator("#remaining")).to_have_text("3 / 3")
        expect(page.locator("#push")).to_be_disabled()
        before=boxes()
        page.keyboard.press("r")
        expect(page.locator("#status")).to_contain_text("indisponible")
        expect(page.locator("#remaining")).to_have_text("3 / 3")
        stable(before)
        page.keyboard.press("a")
        page.keyboard.press("a")
        expect(page.locator("#result")).to_have_attribute("data-state","lost")
        expect(page.locator("#reset")).to_be_focused()
        stable(before)
        page.locator("#hint").dispatch_event("click")
        expect(page.locator("#result")).to_have_attribute("data-state","lost")
        press("#undo")
        expect(page.locator("#result")).to_have_attribute("data-state","playing")
        press("#reset")
        stable(before)
        expect(page.locator('[data-pole="0"]')).to_be_focused()
        for i,path in enumerate(PATHS):
            expect(page.locator("#level")).to_have_value(str(i))
            before=boxes()
            press("#hint")
            expect(page.locator("#status")).to_contain_text("Indice")
            stable(before)
            for pole,direction in path:play(pole,direction,before)
            expect(page.locator("#result")).to_have_attribute("data-state","won")
            assert page.locator(".target.filled").count()==page.locator(".target").count()
            expect(page.locator("#next" if i<5 else "#reset")).to_be_focused()
            terminal=page.locator("#status").inner_text()
            page.locator("#pull").dispatch_event("click")
            assert page.locator("#status").inner_text()==terminal
            stable(before)
            press("#undo")
            expect(page.locator("#result")).to_have_attribute("data-state","playing")
            page.locator("#next").dispatch_event("click")
            expect(page.locator("#level")).to_have_value(str(i))
            play(*path[-1],before)
            expect(page.locator("#result")).to_have_attribute("data-state","won")
            if i<5:press("#next")
        press("#reset")
        expect(page.locator("#remaining")).to_have_text("9 / 9")
        expect(page.locator("#result")).to_have_attribute("data-state","playing")
        page.locator("#level").select_option(value="0")
        expect(page.locator("#remaining")).to_have_text("3 / 3")
        layout()
        assert {"Pôle fixe", "Aucun déplacement", "Partie terminée", "1 pièce"} <= preview_labels, (width, preview_labels)
        assert any(label.endswith(" pièces") for label in preview_labels), (width, preview_labels)
        assert not errors and not blocked,(errors,blocked)
        print(width,"OK")
    finally:
        page.context.close()


if __name__=="__main__":
    with ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=str(FOLDER))) as server:
        Thread(target=server.serve_forever,daemon=True).start()
        try:
            with sync_playwright() as pw:
                browser=launch(pw)
                try:
                    for width in (320,390,430,1280):
                        check(browser,f"http://127.0.0.1:{server.server_port}",width)
                finally:browser.close()
        finally:server.shutdown()

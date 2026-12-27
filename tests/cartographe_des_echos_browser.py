"""Reviewed first-party candidate on local HTTP, sandboxed Chromium only."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
from sandboxed_chromium import launch

FOLDER=Path(__file__).resolve().parents[1]/"studio/games/cartographe-des-echos"
PATHS=[([10],[5]),([6,13],[7]),([8,19],[4,9]),([0,13,33],[3,22]),([9,16],[12,23]),([0,15,20],[2,12,14])]


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*_): pass
    def do_GET(self):
        if self.path=="/favicon.ico":
            self.send_response(204);self.end_headers();return
        super().do_GET()


def check(browser,base,width):
    page=browser.new_page(viewport={"width":width,"height":844},is_mobile=width<700,
                          has_touch=width<700,reduced_motion="reduce" if width in (320,430) else "no-preference")
    errors,blocked=[],[]
    page.on("pageerror",lambda e:errors.append(str(e)))
    page.on("console",lambda m:errors.append(m.text) if m.type=="error" else None)
    def guard(route):
        u,v=urlsplit(route.request.url),urlsplit(base)
        if (u.scheme,u.netloc)==(v.scheme,v.netloc):route.continue_()
        else:blocked.append(route.request.url);route.abort()
    page.route("**/*",guard)
    try:
        assert page.goto(base+"/").status==200
        def boxes():
            return page.locator("#board,.cell,#validate,#hint,#undo,#reset,#next").evaluate_all(
                """els=>els.map(e=>{const r=e.getBoundingClientRect();return [r.x+scrollX,r.y+scrollY,r.width,r.height]})""")
        def layout(size):
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"),width
            expect(page.locator(".cell")).to_have_count(size*size)
            for loc in page.locator("button:visible,select:visible,summary:visible").all():
                b=loc.bounding_box()
                assert b and min(b["width"],b["height"])>=44-.01,(width,loc.inner_text(),b)
        def stable(before,size):
            after=boxes()
            assert len(before)==len(after)
            assert all(abs(a-b)<=.25 for x,y in zip(before,after) for a,b in zip(x,y)),(width,before,after)
            layout(size)
        def press(selector):
            loc=page.locator(selector);expect(loc).to_be_enabled()
            if width<700:loc.tap()
            else:loc.focus();page.keyboard.press("Enter")
        def cell(p):return f'[data-cell="{p}"]'
        layout(5);before=boxes()
        page.locator(cell(0)).focus();page.keyboard.press("ArrowRight")
        expect(page.locator(cell(1))).to_be_focused()
        assert page.locator(cell(1)).evaluate("e=>e.matches(':focus-visible') && parseFloat(getComputedStyle(e).outlineWidth)>=3")
        press(cell(17));expect(page.locator("#remaining")).to_have_text("1 / 1");stable(before,5)
        press(cell(13));expect(page.locator("#result")).to_have_attribute("data-state","lost")
        expect(page.locator("#reset")).to_be_focused();stable(before,5)
        page.locator(cell(10)).dispatch_event("click")
        expect(page.locator("#result")).to_have_attribute("data-state","lost")
        press("#undo");expect(page.locator(cell(13))).to_be_focused()
        press("#hint");expect(page.locator(cell(10))).to_have_attribute("data-hint","yes")
        press(cell(10));expect(page.locator("#possible")).to_have_text("1")
        press(cell(0));press("#validate");expect(page.locator("#result")).to_have_attribute("data-state","lost")
        stable(before,5);press("#undo");press(cell(0));press("#reset");stable(before,5)
        for i,(stations,marks) in enumerate(PATHS):
            size=5 if i<3 else 6
            expect(page.locator("#level")).to_have_value(str(i));layout(size);before=boxes()
            press("#hint");expect(page.locator("#status")).to_contain_text("Indice");stable(before,size)
            for p in stations:press(cell(p));stable(before,size)
            expect(page.locator("#possible")).to_have_text("1")
            for p in marks:press(cell(p));expect(page.locator(cell(p))).to_have_attribute("aria-pressed","true");stable(before,size)
            press("#validate");expect(page.locator("#result")).to_have_attribute("data-state","won")
            expect(page.locator("#next" if i<5 else "#reset")).to_be_focused()
            terminal=page.locator("#status").inner_text();page.locator("#hint").dispatch_event("click")
            assert page.locator("#status").inner_text()==terminal
            stable(before,size);press("#undo");expect(page.locator("#result")).to_have_attribute("data-state","playing")
            press("#validate");expect(page.locator("#result")).to_have_attribute("data-state","won")
            if i<5:press("#next")
        press("#reset");layout(6);expect(page.locator("#remaining")).to_have_text("3 / 3")
        page.locator("#level").select_option(value="0");layout(5)
        assert not errors and not blocked,(errors,blocked)
        print(width,"OK")
    finally:page.context.close()


if __name__=="__main__":
    with ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=str(FOLDER))) as server:
        Thread(target=server.serve_forever,daemon=True).start()
        try:
            with sync_playwright() as pw:
                browser=launch(pw)
                try:
                    for width in (320,390,430,1280):check(browser,f"http://127.0.0.1:{server.server_port}",width)
                finally:browser.close()
        finally:server.shutdown()

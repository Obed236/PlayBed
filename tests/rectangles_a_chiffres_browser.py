"""First-party local HTTP test, real Chromium sandbox required."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect
from sandboxed_chromium import launch

FOLDER = Path(__file__).resolve().parents[1] / "studio/games/rectangles-a-chiffres"
SOLUTIONS = [
    [(0,12),(1,13),(2,14),(3,7),(11,15)],
    [(0,4),(1,2),(3,15),(5,14),(8,12)],
    [(0,2),(3,4),(5,6),(7,8),(9,24),(10,13),(15,23)],
    [(0,20),(1,2),(3,13),(4,14),(6,7),(11,17),(18,19),(21,22),(23,24)],
    [(0,15),(4,5),(10,17),(18,23),(24,31),(26,29),(32,35)],
    [(0,2),(3,5),(6,8),(9,11),(12,17),(18,19),(20,23),(24,35)],
]
SIZES = [4,4,5,5,6,6]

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
    page=browser.new_page(viewport={"width":width,"height":844},is_mobile=width<700,
                          has_touch=width<700,reduced_motion="reduce" if width in (320,430) else "no-preference")
    errors, blocked=[],[]
    page.on("pageerror",lambda e: errors.append(str(e)))
    page.on("console",lambda m: errors.append(m.text) if m.type=="error" else None)
    def guard(route):
        u,v=urlsplit(route.request.url),urlsplit(base)
        if (u.scheme,u.netloc)==(v.scheme,v.netloc):route.continue_()
        else:
            blocked.append(route.request.url)
            route.abort()
    page.route("**/*",guard)
    try:
        assert page.goto(base+"/").status==200
        def cell(p):return page.locator(f'[data-cell="{p}"]')
        def press(loc):
            expect(loc).to_be_enabled()
            if width<700:loc.tap()
            else:
                loc.focus()
                page.keyboard.press("Enter")
        def boxes():return page.locator("#board,.cell,#cancel,#undo,#hint,#reset,#next").evaluate_all("els=>els.map(e=>{const r=e.getBoundingClientRect();return [r.x+scrollX,r.y+scrollY,r.width,r.height]})")
        def layout(n):
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"),width
            expect(page.locator(".cell")).to_have_count(n*n)
            for loc in page.locator("button:visible,select:visible,summary:visible").all():
                b=loc.bounding_box()
                assert b and min(b["width"],b["height"])>=43.99,(width,loc.inner_text(),b)
        def stable(before,n):
            after=boxes()
            assert len(before)==len(after)
            assert all(abs(a-b)<=.25 for x,y in zip(before,after) for a,b in zip(x,y)),(width,before,after)
            layout(n)
        def place(a,b,before,n):
            press(cell(b));expect(cell(b)).to_have_attribute("aria-pressed","true");stable(before,n)
            press(cell(a));stable(before,n)
        layout(4)
        before=boxes();cell(0).focus();page.keyboard.press("ArrowRight");expect(cell(1)).to_be_focused();page.keyboard.press("Enter");expect(cell(1)).to_have_attribute("aria-pressed","true");page.keyboard.press("Escape");expect(cell(1)).to_have_attribute("aria-pressed","false");stable(before,4)
        press(cell(0));press(cell(0));expect(page.locator("#status")).to_contain_text("exactement un chiffre");expect(cell(0)).to_have_attribute("aria-pressed","true");press(page.locator("#cancel"));expect(cell(0)).to_be_focused();stable(before,4)
        for i,path in enumerate(SOLUTIONS):
            n=SIZES[i];layout(n);before=boxes();expect(page.locator("#level")).to_have_value(str(i));expect(page.locator("#progress")).to_have_text(f"0 / {n*n}")
            press(page.locator("#hint"));expect(page.locator("#status")).to_contain_text("Indice :");assert page.locator('[data-hint="yes"]').count()>0;stable(before,n)
            for a,b in path:place(a,b,before,n)
            expect(page.locator("#result")).to_have_attribute("data-state","won");expect(page.locator("#selection")).to_contain_text("Grille terminée");expect(page.locator('.cell[aria-disabled="true"]')).to_have_count(n*n);expect(page.locator('.cell[tabindex="0"]')).to_have_count(1);expect(page.locator("#progress")).to_have_text(f"{n*n} / {n*n}");expect(page.locator("#next" if i<5 else "#reset")).to_be_focused()
            terminal=page.locator("#status").inner_text();cell(0).dispatch_event("click");page.locator("#hint").dispatch_event("click");assert page.locator("#status").inner_text()==terminal;stable(before,n)
            press(page.locator("#undo"));expect(page.locator("#result")).to_have_attribute("data-state","playing");expect(page.locator('.cell[aria-disabled="false"]')).to_have_count(n*n);expect(page.locator("#selection")).to_contain_text("premier coin");expect(cell(path[-1][0])).to_be_focused();place(*path[-1],before,n);expect(page.locator("#result")).to_have_attribute("data-state","won")
            if i<5:press(page.locator("#next"))
        press(page.locator("#reset"));expect(page.locator('.cell[aria-disabled="false"]')).to_have_count(36);expect(page.locator("#progress")).to_have_text("0 / 36");expect(cell(0)).to_be_focused();page.locator("#level").select_option(value="0");layout(4)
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

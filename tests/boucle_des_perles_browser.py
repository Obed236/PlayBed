"""Local HTTP and real sandboxed Chromium only; no external resources."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect
from sandboxed_chromium import launch

FOLDER = Path(__file__).resolve().parents[1] / "studio/games/boucle-des-perles"
SOLUTIONS = [
    [1,2,3,7,11,15,14,13,9,5],
    [1,2,3,7,6,10,14,13,12,8,9,5],
    [12,7,2,1,6,5,10,15,20,21,16,17,18,19,14,13],
    [4,3,2,7,8,13,12,11,6,1,0,5,10,15,20,21,22,23,24,19,14,9],
    [9,10,11,5,4,3,2,1,0,6,7,8,14,13,12,18,19,20,26,32,33,27,21,15],
    [18,19,20,21,27,28,22,16,10,4,5,11,17,23,29,35,34,33,32,26,25,31,30,24],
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
        def stable(before):
            after=boxes()
            assert len(before)==len(after)
            assert all(abs(a-b)<=.25 for x,y in zip(before,after) for a,b in zip(x,y)),(width,before,after)
        def place(a,b,before):
            press(cell(a));expect(cell(a)).to_have_attribute("aria-pressed","true");stable(before)
            press(cell(b));stable(before)
        layout(4)
        expect(cell(1)).to_have_attribute("aria-label", "Ligne 1, colonne 2, perle noire, aucun trait")
        expect(cell(5)).to_have_attribute("aria-label", "Ligne 2, colonne 2, perle blanche, aucun trait")
        before=boxes();cell(0).focus();page.keyboard.press("ArrowRight");expect(cell(1)).to_be_focused();page.keyboard.press("Enter");expect(cell(1)).to_have_attribute("aria-pressed","true");page.keyboard.press("Escape");expect(cell(1)).to_have_attribute("aria-pressed","false");stable(before)
        press(cell(0));press(cell(5));expect(page.locator("#status")).to_contain_text("sans diagonale");press(page.locator("#cancel"));expect(cell(0)).to_be_focused();stable(before)
        place(0,1,before);expect(cell(0)).to_have_attribute("data-e","yes");expect(cell(1)).to_have_attribute("data-w","yes");place(0,1,before);expect(cell(0)).to_have_attribute("data-e","no");press(page.locator("#undo"));expect(cell(0)).to_have_attribute("data-e","yes");press(page.locator("#hint"));expect(page.locator("#status")).to_contain_text("Indice : retire");press(page.locator("#reset"));stable(before)
        for i,path in enumerate(SOLUTIONS):
            n=SIZES[i];layout(n);before=boxes();expect(page.locator("#level")).to_have_value(str(i));expect(page.locator("#progress")).to_have_text("0")
            press(page.locator("#hint"));expect(page.locator("#status")).to_contain_text("Indice : ajoute");expect(page.locator('[data-hint="yes"]')).to_have_count(2);stable(before)
            edges=list(zip(path,path[1:]+path[:1]))
            for a,b in edges:place(a,b,before)
            expect(page.locator("#result")).to_have_attribute("data-state","won");expect(page.locator("#selection")).to_contain_text("Boucle terminée");expect(page.locator("#progress")).to_have_text(str(len(path)));expect(page.locator('.cell[aria-disabled="true"]')).to_have_count(n*n);expect(page.locator('.cell[tabindex="0"]')).to_have_count(1);expect(page.locator("#next" if i<5 else "#reset")).to_be_focused()
            terminal=page.locator("#status").inner_text();cell(0).dispatch_event("click");page.locator("#hint").dispatch_event("click");assert page.locator("#status").inner_text()==terminal;stable(before)
            press(page.locator("#undo"));expect(page.locator("#result")).to_have_attribute("data-state","playing");expect(page.locator('.cell[aria-disabled="false"]')).to_have_count(n*n);expect(cell(edges[-1][1])).to_be_focused();place(*edges[-1],before);expect(page.locator("#result")).to_have_attribute("data-state","won")
            if i<5:press(page.locator("#next"))
        press(page.locator("#reset"));expect(page.locator("#progress")).to_have_text("0");expect(cell(0)).to_be_focused();page.locator("#level").select_option(value="0");layout(4)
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

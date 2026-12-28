"""First-party local HTTP test, real Chromium sandbox required."""
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
from sandboxed_chromium import launch
FOLDER=Path(__file__).resolve().parents[1]/"studio/games/cases-effacees"
SOLUTIONS=[[3,5,8,11],[0,3,5,13,15],[1,7,9,10,17,21,24],[1,7,9,10,18,21,24],[0,8,11,13,16,20,27,31,34],[0,3,5,8,12,16,20,23,25,27,34]]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*_):pass
    def do_GET(self):
        if self.path=="/favicon.ico":
            self.send_response(204);self.end_headers();return
        super().do_GET()
def check(browser,base,width):
    page=browser.new_page(viewport={"width":width,"height":844},is_mobile=width<700,has_touch=width<700,
                          reduced_motion="reduce" if width in (320,430) else "no-preference")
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
        def cell(i):return page.locator(f'[data-cell="{i}"]')
        def press(loc):
            expect(loc).to_be_enabled()
            if width<700:loc.tap()
            else:loc.focus();page.keyboard.press("Enter")
        def boxes():
            return page.locator("#board,.cell,#hint,#undo,#reset,#next").evaluate_all("els=>els.map(e=>{const r=e.getBoundingClientRect();return [r.x+scrollX,r.y+scrollY,r.width,r.height]})")
        def layout(n):
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"),width
            expect(page.locator(".cell")).to_have_count(n*n)
            for loc in page.locator("button:visible,select:visible,summary:visible").all():
                b=loc.bounding_box()
                assert b and min(b["width"],b["height"])>=43.99,(width,loc.inner_text(),b)
        def stable(before,n):
            after=boxes();assert len(before)==len(after)
            assert all(abs(a-b)<=.25 for x,y in zip(before,after) for a,b in zip(x,y)),(width,before,after)
            layout(n)
        layout(4)
        initial=boxes()
        cell(0).focus();page.keyboard.press("ArrowRight");expect(cell(1)).to_be_focused()
        page.keyboard.press("C");expect(cell(1)).to_have_attribute("data-mark","2")
        page.keyboard.press("Delete");expect(cell(1)).to_have_attribute("data-mark","0")
        press(cell(0));press(cell(1));expect(page.locator("#message")).to_have_text("Cases noires voisines")
        expect(cell(0)).to_have_attribute("data-conflict","yes")
        press(page.locator("#hint"));expect(page.locator("#status")).to_contain_text("touchent")
        press(page.locator("#undo"));expect(cell(1)).to_be_focused()
        press(page.locator("#reset"));stable(initial,4)
        for i,moves in enumerate(SOLUTIONS):
            n=(4,4,5,5,6,6)[i];layout(n);before=boxes()
            expect(page.locator("#level")).to_have_value(str(i))
            press(page.locator("#hint"));expect(page.locator("#status")).to_contain_text("Indice :")
            expect(page.locator('.cell[data-mark="1"]')).to_have_count(0)
            stable(before,n)
            for p in moves:press(cell(p));stable(before,n)
            expect(page.locator("#result")).to_have_attribute("data-state","won")
            expect(page.locator("#message")).to_have_text("Victoire !")
            expect(page.locator('.cell[aria-disabled="true"]')).to_have_count(n*n)
            expect(page.locator('.cell[tabindex="0"]')).to_have_count(1)
            expect(page.locator("#next" if i<5 else "#reset")).to_be_focused()
            terminal=page.locator("#status").inner_text();cell(0).dispatch_event("click")
            assert page.locator("#status").inner_text()==terminal
            stable(before,n)
            press(page.locator("#undo"));expect(cell(moves[-1])).to_be_focused()
            expect(page.locator("#result")).to_have_attribute("data-state","playing")
            press(cell(moves[-1]));expect(page.locator("#result")).to_have_attribute("data-state","won")
            if i<5:press(page.locator("#next"))
        press(page.locator("#reset"));expect(page.locator(".cell[data-mark='1']")).to_have_count(0)
        expect(cell(0)).to_be_focused();page.locator("#level").select_option(value="0");layout(4)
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

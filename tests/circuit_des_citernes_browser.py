"""Actual circuit entry point on loopback; Chromium sandbox is mandatory."""
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
from sandboxed_chromium import launch

GAME=Path(__file__).resolve().parents[1]/"studio/games/circuit-des-citernes"
WITNESSES=(
 ((0,3,5),(0,6,2),(1,0)),
 ((1,4,0),(3,1,1),(0,2,0)),
 ((4,2,3),(2,4,3),(0,2,2,0)),
 ((2,3,2,2),(1,2,4,2),(2,0,0,1,2)),
 ((4,0,4,3),(4,2,3,2),(2,3,3,0,2,3)),
 ((3,3,1,2),(2,3,2,2),(2,2,3,3,2,4,0)),
 ((0,6,1,0),(1,4,1,1),(1,2,2,3,0,1,0,1)),
 ((2,3,2,2),(4,1,2,2),(2,2,1,2,3,2,0,0,1)),
)


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*_):pass
    def do_GET(self):
        if self.path=="/favicon.ico":
            self.send_response(204);self.end_headers();return
        super().do_GET()


def exercise(browser,origin,width,height,levels):
    touch=width<700
    page=browser.new_page(viewport={"width":width,"height":height},is_mobile=touch,
                          has_touch=touch,reduced_motion="reduce" if width==320 else "no-preference")
    errors,external=[],[]
    page.on("pageerror",lambda e:errors.append(str(e)))
    page.on("console",lambda m:errors.append(m.text) if m.type=="error" else None)
    def guard(route):
        if urlsplit(route.request.url).netloc==urlsplit(origin).netloc:route.continue_()
        else:external.append(route.request.url);route.abort()
    page.route("**/*",guard);page.goto(origin)
    expect(page.get_by_role("heading",name="Circuit des citernes")).to_be_visible()
    valve=lambda i:page.locator(f'button[data-valve="{i}"]')
    def press(locator):
        if touch:locator.tap()
        else:locator.focus();page.keyboard.press("Enter")
    def volumes():
        return tuple(int(c.get_attribute("data-volume")) for c in page.locator(".tank").all())
    def positions(locators):
        return [loc.evaluate("(e)=>{const r=e.getBoundingClientRect();return [r.x+scrollX,r.y+scrollY,r.width,r.height]}") for loc in locators]
    def stable(locators,before):
        after=positions(locators)
        assert all(abs(a-b)<=.5 for aa,bb in zip(before,after) for a,b in zip(aa,bb)),(width,before,after)
    def stable_targets():
        return page.locator(".tank").all()+page.locator(".valve").all()+[page.locator("#heading"),page.locator("#info"),page.locator("#undo"),page.locator("#reset")]
    def layout():
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"),width
        for button in page.locator("button:visible,select:visible,summary:visible").all():
            rect=button.bounding_box()
            assert rect and min(rect["width"],rect["height"])>=44,(width,button.inner_text(),rect)
        assert page.locator("#valves button[tabindex='0']").count()==1
        for group in ("tanks","valves"):
            assert page.locator(f"#{group}").evaluate("(e)=>getComputedStyle(e).gridTemplateColumns.split(' ').length")==2
    def select(index):
        page.locator("#scenario").select_option(str(index))
        expect(page.locator("#result")).to_have_attribute("data-state","playing")
        assert volumes()==WITNESSES[index][0];layout()
    def move(i,keyboard=False):
        target=valve(i)
        src,dest=target.get_attribute("data-from"),target.get_attribute("data-to")
        amount=int(target.get_attribute("data-amount"));assert amount>0
        old=volumes()
        targets=stable_targets();before=positions(targets)
        if keyboard:
            focus=int(page.evaluate("document.activeElement.dataset.valve"))
            for _ in range(abs(i-focus)):page.keyboard.press("ArrowRight" if i>focus else "ArrowLeft")
            assert page.evaluate("document.activeElement.dataset.valve")==str(i)
            page.keyboard.press("Enter")
            assert page.evaluate("document.activeElement.dataset.valve")==str(i)
        else:press(target)
        expect(target).to_have_attribute("data-from",dest);expect(target).to_have_attribute("data-to",src)
        expected=list(old);expected[ord(src)-65]-=amount;expected[ord(dest)-65]+=amount
        assert volumes()==tuple(expected) and sum(volumes())==sum(old)
        stable(targets,before);layout()
    if width==320:
        select(0);blocked=valve(0);expect(blocked).to_have_attribute("aria-disabled","true")
        blocked.scroll_into_view_if_needed();rect=blocked.bounding_box()
        page.touchscreen.tap(rect["x"]+rect["width"]/2,rect["y"]+rect["height"]/2)
        expect(page.locator("#remaining")).to_have_text("2 / 2");expect(page.locator("#info")).to_contain_text("vide")
        move(1);move(1);expect(page.locator("#result")).to_have_attribute("data-state","lost")
        targets=stable_targets();before=positions(targets);press(page.locator("#undo"));stable(targets,before)
        expect(page.locator("#result")).to_have_attribute("data-state","playing")
        assert volumes()==(3,3,2);expect(valve(1)).to_have_attribute("data-from","A")
    if not touch:
        select(0);target=valve(1);target.scroll_into_view_if_needed();targets=stable_targets();before=positions(targets)
        rect=target.bounding_box();page.mouse.move(rect["x"]+rect["width"]/2,rect["y"]+rect["height"]/2)
        page.mouse.down();page.wait_for_timeout(145)
        assert target.evaluate("(e)=>getComputedStyle(e).transform")=="none"
        stable(targets,before);page.mouse.up()
        expect(target).to_have_attribute("data-from","A");stable(targets,before)
        assert volumes()==(3,3,2)
    for index in levels:
        select(index);initial,target,witness=WITNESSES[index]
        if not touch:page.locator("#valves button[tabindex='0']").focus()
        for i in witness:move(i,keyboard=not touch)
        expect(page.locator("#result")).to_have_attribute("data-state","won");assert volumes()==target
        expect(page.locator("#remaining")).to_have_text(f"0 / {len(witness)}")
        expect(page.locator("#matches")).to_have_text(f"{len(target)} / {len(target)} objectifs")
        if index<7:expect(page.locator("#next")).to_be_visible()
        targets=stable_targets();before=positions(targets);page.wait_for_timeout(280);stable(targets,before)
        if touch:press(page.locator("#undo"))
        else:page.keyboard.press("Control+z")
        expect(page.locator("#result")).to_have_attribute("data-state","playing")
        if not touch:
            assert page.evaluate("document.activeElement.dataset.valve")==str(witness[-1])
            page.keyboard.press("Enter")
            expect(page.locator("#result")).to_have_attribute("data-state","won")
        press(page.locator("#reset"));assert volumes()==initial;layout()
    assert not errors,errors
    assert not external,external
    page.close();print(f"Citernes {width}px : volumes, inversions, clavier/tactile, fins et géométrie OK")


def main():
    server=ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=str(GAME)))
    worker=Thread(target=server.serve_forever,daemon=True);worker.start()
    try:
        origin=f"http://127.0.0.1:{server.server_port}/"
        with sync_playwright() as pw:
            browser=launch(pw)
            try:
                for width,height,levels in ((320,720,(0,3,7)),(390,844,(1,4,6)),(430,932,(2,5)),(1280,900,(0,3,7))):
                    exercise(browser,origin,width,height,levels)
            finally:browser.close()
    finally:server.shutdown();server.server_close();worker.join()


if __name__=="__main__":
    main()

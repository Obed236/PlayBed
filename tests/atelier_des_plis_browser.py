"""Actual candidate through loopback only; Chromium sandbox is mandatory."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect
from sandboxed_chromium import launch

GAME = Path(__file__).resolve().parents[1] / "studio/games/atelier-des-plis"
WITNESSES = (
    ((("left",2),), (2,)),
    ((("left",2),("top",2)), (0,)),
    ((("left",1),("bottom",1)), (6,)),
    ((("right",1),("top",1)), (2,8)),
    ((("left",2),("top",1)), (1,)),
    ((("bottom",3),("right",2)), (2,11)),
    ((("left",3),("bottom",2),("right",1)), (5,)),
    ((("top",2),("left",3),("bottom",1)), (3,8)),
)


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass
    def do_GET(self):
        if self.path == "/favicon.ico":
            self.send_response(204)
            self.end_headers()
            return
        super().do_GET()


def exercise(browser, origin, width, height, levels):
    touch = width < 700
    page = browser.new_page(viewport={"width":width,"height":height},is_mobile=touch,
                            has_touch=touch,reduced_motion="reduce" if width==320 else "no-preference")
    errors, external = [], []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: errors.append(m.text) if m.type=="error" else None)
    def guard(route):
        if urlsplit(route.request.url).netloc==urlsplit(origin).netloc:
            route.continue_()
        else:
            external.append(route.request.url)
            route.abort()
    page.route("**/*",guard)
    page.goto(origin)
    expect(page.get_by_role("heading",name="Atelier des plis")).to_be_visible()
    cell=lambda i:page.locator(f'button[data-index="{i}"]')
    def press(locator):
        if touch:
            locator.tap()
        else:
            locator.focus()
            page.keyboard.press("Enter")
    def layout():
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"),width
        for button in page.locator("button:visible,select:visible,summary:visible").all():
            box=button.bounding_box()
            assert box and min(box["width"],box["height"])>=44,(width,button.inner_text(),box)
        cols=int(page.locator("#board").get_attribute("data-cols"))
        assert page.locator("#board").evaluate("(e)=>getComputedStyle(e).gridTemplateColumns.split(' ').length")==cols
        assert page.locator("#board button[tabindex='0']:visible").count()==1
    def positions(locators):
        # Document coordinates ignore the automatic scroll a mobile tap causes.
        return [loc.evaluate("(e)=>{const r=e.getBoundingClientRect();return [r.x+scrollX,r.y+scrollY,r.width,r.height]}") for loc in locators]
    def stable(locators,before):
        after=positions(locators)
        assert all(abs(a-b)<=.5 for aa,bb in zip(before,after) for a,b in zip(aa,bb)),(width,before,after)
    controls=[page.locator("#undo"),page.locator("#reset")]
    # The mode changes from "Retour aux plis" to "Perforation" after
    # the first hole. Reserve and verify its two-line mobile row as well
    # as the notice and actions below it. A moving parent is not allowed.
    fixed_before_result=[page.locator("#fold"),page.locator("#mode"),
                         page.locator("#heading"),page.locator("#info")]
    def punch_targets(index):
        return [cell(index)]+fixed_before_result+controls
    def select(index):
        page.locator("#scenario").select_option(str(index))
        expect(page.locator("#result")).to_have_attribute("data-state","playing")
        layout()
    def fold(side,depth):
        page.locator("#side").select_option(side)
        page.locator("#depth").select_option(str(depth))
        assert page.locator(".cell[data-flap='yes']:visible").count()>0
        assert page.locator(".cell[data-receiving='yes']:visible").count()==page.locator(".cell[data-flap='yes']:visible").count()
        press(page.locator("#fold"))
        layout()
    def punch_at(index):
        if touch:
            press(cell(index))
        else:
            current=int(page.evaluate("document.activeElement.dataset.index"))
            cols=int(page.locator("#board").get_attribute("data-cols"))
            sr,sc=divmod(current,cols);tr,tc=divmod(index,cols)
            for _ in range(abs(tr-sr)):page.keyboard.press("ArrowDown" if tr>sr else "ArrowUp")
            for _ in range(abs(tc-sc)):page.keyboard.press("ArrowRight" if tc>sc else "ArrowLeft")
            assert page.evaluate("document.activeElement.dataset.index")==str(index)
            page.keyboard.press("Enter")
            assert page.evaluate("document.activeElement.dataset.index")==str(index)
        expect(cell(index)).to_have_attribute("data-punched","yes")
    if not touch:
        # Keep a real mouse pointer pressed long enough for active styling.
        # Neither the cell nor the result controls may translate.
        select(0);fold("left",2);press(page.locator("#mode"))
        target=cell(2);target.scroll_into_view_if_needed()
        targets=[target]+fixed_before_result+controls
        before=positions(targets)
        rect=target.bounding_box()
        page.mouse.move(rect["x"]+rect["width"]/2,rect["y"]+rect["height"]/2)
        page.mouse.down()
        page.wait_for_timeout(145)
        assert target.evaluate("(e)=>getComputedStyle(e).transform")== "none"
        stable(targets,before)
        page.mouse.up()
        expect(page.locator("#result")).to_have_attribute("data-state","won")
        stable(targets,before)
        page.wait_for_timeout(300)
        stable(targets,before)
    if width==320:
        # A wrong hole and an exhausted budget are two different true losses.
        press(page.locator("#mode"))
        targets=punch_targets(0);before=positions(targets)
        punch_at(0);stable(targets,before)
        expect(page.locator("#result")).to_have_attribute("data-state","lost")
        expect(page.locator("#info")).to_contain_text("trou est en trop")
        press(page.locator("#undo"))
        expect(page.locator("#result")).to_have_attribute("data-state","playing")
        expect(cell(0)).to_have_attribute("data-punched","no")
        press(page.locator("#mode"))
        expect(page.locator("#board")).to_have_attribute("data-mode","fold")
        select(3)
        press(page.locator("#mode"))
        for index in (2,3):
            targets=punch_targets(index);before=positions(targets)
            punch_at(index);stable(targets,before)
        expect(page.locator("#result")).to_have_attribute("data-state","lost")
        expect(page.locator("#info")).to_contain_text("budget de perforations")
        press(page.locator("#undo"))
        expect(page.locator("#result")).to_have_attribute("data-state","playing")
    for level in levels:
        select(level)
        folds,punches=WITNESSES[level]
        for side,depth in folds:fold(side,depth)
        expect(page.locator("#fold")).to_have_attribute("aria-disabled","true")
        press(page.locator("#mode"))
        expect(page.locator("#board")).to_have_attribute("data-mode","punch")
        assert page.evaluate("Boolean(document.activeElement.dataset.index)")
        for index in punches:
            stable_targets=punch_targets(index)
            before=positions(stable_targets)
            punch_at(index)
            stable(stable_targets,before)
            layout()
        # The result pulse uses a shadow, not a translation; the next button
        # gets a separate row and does not displace Annuler/Recommencer.
        page.wait_for_timeout(300)
        stable(stable_targets,before)
        expect(page.locator("#result")).to_have_attribute("data-state","won")
        expect(page.locator("#info")).to_contain_text("Tous les trous correspondent")
        assert page.locator("#outcome [data-extra='yes']").count()==0
        assert page.locator("#outcome [data-match='yes']").count()==page.locator("#target [data-hole='yes']").count()
        if level<7:expect(page.locator("#next")).to_be_visible()
        if touch:
            press(page.locator("#undo"))
        else:
            page.keyboard.press("Control+z")
            assert page.evaluate("document.activeElement.dataset.index")==str(punches[-1])
        expect(page.locator("#result")).to_have_attribute("data-state","playing")
        expect(cell(punches[-1])).to_have_attribute("data-punched","no")
        if not touch:
            # Repeated Enter without synthetic focus restoration really wins.
            page.keyboard.press("Enter")
            expect(page.locator("#result")).to_have_attribute("data-state","won")
        press(page.locator("#reset"))
        expect(page.locator("#board")).to_have_attribute("data-cols",str(4 if level<4 else 6))
        assert page.locator("#outcome [data-hole='yes']").count()==0
        layout()
    assert not errors,errors
    assert not external,external
    page.close()
    print(f"Atelier des plis {width}px : plis, trous, fins, annulation et cibles OK")


def main():
    server=ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=str(GAME)))
    thread=Thread(target=server.serve_forever,daemon=True);thread.start()
    try:
        origin=f"http://127.0.0.1:{server.server_port}/"
        with sync_playwright() as pw:
            browser=launch(pw)
            try:
                for width,height,levels in ((320,720,(0,3,7)),(390,844,(1,4,6)),(430,932,(2,5)),(1280,900,(0,3))):
                    exercise(browser,origin,width,height,levels)
            finally:browser.close()
    finally:server.shutdown();server.server_close();thread.join()


if __name__=="__main__":
    main()

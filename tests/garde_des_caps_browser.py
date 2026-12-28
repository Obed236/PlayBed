"""Standalone browser acceptance of the reviewed first-party game."""
import functools
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright, expect
from sandboxed_chromium import launch

GAME = Path(__file__).resolve().parents[1] / "studio/games/garde-des-caps"


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


def main():
    server = ThreadingHTTPServer(("127.0.0.1",0), functools.partial(Handler,directory=GAME))
    thread=Thread(target=server.serve_forever,daemon=True);thread.start()
    base=f"http://127.0.0.1:{server.server_port}/"
    try:
        with sync_playwright() as p:
            b=launch(p)
            errors=[]
            for width,height in ((320,568),(390,844),(430,932),(1280,900)):
                page=b.new_page(viewport={"width":width,"height":height}, has_touch=width<500,reduced_motion="reduce")
                page.route("**/*",lambda route:route.continue_() if route.request.url.startswith(base) else route.abort())
                page.on("pageerror",lambda e:errors.append(str(e)))
                page.on("console",lambda m:errors.append(m.text) if m.type=="error" else None)
                assert page.goto(base).status==200
                coast=page.locator("#coast button")
                hand=page.locator("#hand button")
                expect(coast).to_have_count(5);expect(hand).to_have_count(4)
                expect(page.locator("#turn")).to_have_text("Tour 1 / 4")
                expect(page.locator("#undo")).to_be_disabled()
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                for el in coast.all()+hand.all():
                    box=el.bounding_box();assert box["width"]>=44 and box["height"]>=44
                    assert el.get_attribute("aria-label")
                    assert el.evaluate("(el)=>el.scrollWidth <= el.clientWidth+1")
                expect(hand.nth(1)).to_have_attribute("aria-pressed","false")
                assert coast.evaluate_all("els=>els.every(e=>parseFloat(getComputedStyle(e).fontSize)>=12&&parseFloat(getComputedStyle(e.children[4]).fontSize)>=12)")
                hand.nth(2).focus()
                if width==320:
                    # Start with the reserve visible on a short phone, not the coast.
                    hand.nth(2).evaluate("el=>el.scrollIntoView({block:'start'})")
                    expect(hand.nth(2)).to_be_in_viewport()
                page.keyboard.press("Enter");expect(coast.nth(0)).to_be_focused()
                if width==320:
                    expect(coast.nth(0)).to_be_in_viewport(ratio=1)
                if width<500: hand.nth(2).tap();coast.nth(1).tap()
                else: hand.nth(2).focus();hand.nth(2).press("Enter");coast.nth(1).focus();coast.nth(1).press("Space")
                expect(page.locator("#turn")).to_have_text("Tour 2 / 4")
                expect(coast.nth(1)).to_be_disabled()
                expect(hand.nth(2)).to_be_disabled()
                expect(page.locator("#info")).to_contain_text("Le robot pose")
                assert page.locator('#coast button[data-placed="human"]').count()==1
                assert page.locator('#coast button[data-reply="robot"]').count()==1
                # Programmatically dispatch old disabled controls; no move allowed.
                coast.nth(1).dispatch_event("click")
                hand.nth(2).dispatch_event("click")
                expect(page.locator("#turn")).to_have_text("Tour 2 / 4")
                assert page.locator(".new-post").first.evaluate("(e)=>getComputedStyle(e).animationName")=="none"
                page.locator("#undo").click()
                expect(page.locator("#turn")).to_have_text("Tour 1 / 4")
                expect(hand.nth(2)).to_have_attribute("aria-pressed","true")
                expect(hand.nth(2)).to_be_focused()
                expect(page.locator("#human-score")).to_have_text("0")
                expect(page.locator("#robot-score")).to_have_text("0")
                wins=[[(2,1),(0,2),(1,0),(3,4)],[(0,0),(1,2),(2,3),(3,4)],[(0,1),(1,2),(2,3),(3,0)]]
                for ix,moves in enumerate(wins):
                    page.locator("#map").select_option(index=ix)
                    for pid,cap in moves:
                        hand.nth(pid).click();coast.nth(cap).click()
                    expect(page.locator("#turn")).to_have_text("Fin de partie")
                    expect(page.locator("#info")).to_contain_text("Victoire")
                    expect(page.locator("#coast button:disabled")).to_have_count(5)
                    expect(page.locator("#hand button:disabled")).to_have_count(4)
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                page.locator("#undo").click()
                expect(page.locator("#turn")).to_have_text("Tour 4 / 4")
                page.locator("#reset").click()
                for i in range(4): hand.nth(i).click();coast.nth(i).click()
                expect(page.locator("#info")).to_contain_text("Défaite")
                page.locator("#again").click()
                expect(page.locator("#turn")).to_have_text("Tour 1 / 4")
                expect(page.locator("#info")).to_contain_text("Le robot pose")
                robot_before=page.locator('#coast button[data-reply="robot"]').get_attribute("aria-label")
                coast.nth(0).click();page.locator("#undo").click()
                expect(page.locator('#coast button[data-reply="robot"]')).to_have_attribute("aria-label",robot_before)
                page.locator("#again").click()
                expect(page.locator("#info")).to_contain_text("À toi de commencer")
                expect(page.locator("#robot-score")).to_have_text("0")
                page.close()
            assert not errors,errors
            b.close()
    finally:server.shutdown();thread.join()
    print("Garde des caps: 320/390/430/1280 px, 3 cartes, victoire/défaite, annulation et revanche, toucher/clavier.")


if __name__=="__main__":main()

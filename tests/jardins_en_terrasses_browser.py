"""Actual standalone game, isolated HTTP and no external network."""
import functools
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright,expect
GAME=Path(__file__).resolve().parents[1]/"studio/games/jardins-en-terrasses"

class Handler(SimpleHTTPRequestHandler):
    def log_message(self,*_):pass

def main():
    server=ThreadingHTTPServer(("127.0.0.1",0),functools.partial(Handler,directory=GAME))
    t=Thread(target=server.serve_forever,daemon=True);t.start();base=f"http://127.0.0.1:{server.server_port}/"
    try:
        with sync_playwright() as p:
            b=p.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH") or None,args=["--no-sandbox"])
            errors=[]
            paths=["4r1 5r2 8r1 1r0 3r2 0r2 2r3 7r2 6r0","7r3 8r2 5r3 10r0 2r0 6r0 1r1 0r0 3r2 9r2 4r2 11r0","10r0 6r2 14r2 2r3 13r1 7r3 12r3 8r2 11r0 4r1 9r1 15r0 1r0 0r2 5r3 3r0","10r3 14r0 15r1 13r1 11r3 12r3 9r3 7r2 6r2 8r3 5r1 3r3 4r1 1r2 0r3 2r1"]
            for width,height in ((320,568),(390,844),(430,932),(1280,900)):
                page=b.new_page(viewport={"width":width,"height":height},has_touch=width<500,reduced_motion="reduce")
                page.route("**/*",lambda route:route.continue_() if route.request.url.startswith(base) else route.abort())
                page.on("pageerror",lambda e:errors.append(str(e)))
                page.on("console",lambda m:errors.append(m.text) if m.type=="error" else None)
                assert page.goto(base).status==200
                grid=page.locator("#grid button")
                expect(grid).to_have_count(9)
                expect(page.locator("#progress")).to_have_attribute("value","0")
                expect(page.locator("#current")).to_have_attribute("aria-label","Parcelle à poser : nord soleil, est soleil, sud pierre, ouest source")
                assert "Bords imposés" in grid.first.get_attribute("aria-label")
                expect(page.locator("#undo")).to_be_disabled()
                # Illegal corner refuses without consuming score or progress.
                grid.first.click();expect(page.locator("#info")).to_contain_text("Pose refusée")
                expect(page.locator("#score")).to_have_text("0")
                expect(page.locator("#progress")).to_have_attribute("value","0")
                # Touch and keyboard, rotation and undo must restore the exact orientation.
                if width<500:page.locator("#rotate").tap()
                else:page.keyboard.press("r")
                initial=page.locator("#current").get_attribute("aria-label")
                if width<500:grid.nth(4).tap()
                else:grid.nth(4).focus();grid.nth(4).press("Enter")
                expect(page.locator("#progress")).to_have_attribute("value","1")
                expect(grid.nth(4)).to_be_disabled()
                grid.nth(4).dispatch_event("click")
                expect(page.locator("#progress")).to_have_attribute("value","1")
                assert page.locator(".newly-placed .tile").evaluate("(e)=>getComputedStyle(e).animationName")=="none"
                page.keyboard.press("Control+z")
                expect(page.locator("#current")).to_have_attribute("aria-label",initial)
                expect(page.locator("#score")).to_have_text("0")
                expect(grid.nth(4)).to_be_focused()
                page.locator("#reset").click()
                # Known reachable impasse and undo-reopen.
                def move(token):
                    cell,rot=map(int,token.split("r"))
                    for _ in range(rot):
                        page.keyboard.press("r")
                    assert "ready" in (grid.nth(cell).get_attribute("class") or ""), token
                    grid.nth(cell).click()
                for token in "0r1 1r2 4r0 5r3".split():move(token)
                expect(page.locator("#result")).to_have_attribute("data-state","lost")
                expect(page.locator("#rotate")).to_be_disabled()
                expect(page.locator("#grid button:disabled")).to_have_count(9)
                page.locator("#undo").click()
                expect(page.locator("#result")).to_have_attribute("data-state","playing")
                page.locator("#reset").click()
                for i,solution in enumerate(paths):
                    expect(page.locator("#level")).to_have_value(str(i))
                    count=len(solution.split())
                    expect(grid).to_have_count(count)
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                    for el in grid.all():
                        rect=el.bounding_box();assert rect["width"]>=44 and rect["height"]>=44, (width,rect)
                    for token in solution.split():move(token)
                    expect(page.locator("#result")).to_have_attribute("data-state","won")
                    expect(page.locator("#progress")).to_have_attribute("value",str(count))
                    expect(page.locator("#grid button:disabled")).to_have_count(count)
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                    if i<3:page.locator("#next").click()
                    else:expect(page.locator("#next")).to_be_hidden()
                page.locator("#level").select_option("0")
                expect(page.locator("#score")).to_have_text("0")
                page.close()
            page=b.new_page(viewport={"width":390,"height":844},reduced_motion="no-preference")
            page.goto(base)
            page.locator("#rotate").click()
            assert page.locator("#current .tile").evaluate("(e)=>getComputedStyle(e).animationName")=="turn-parcel"
            page.locator("#grid button").nth(4).click()
            assert page.locator(".newly-placed .tile").evaluate("(e)=>getComputedStyle(e).animationName")=="settle-parcel"
            page.emulate_media(reduced_motion="reduce")
            assert page.locator(".newly-placed .tile").evaluate("(e)=>getComputedStyle(e).animationName")=="none"
            page.close()
            assert not errors,errors
            b.close()
    finally:server.shutdown();t.join()
    print("Jardins en terrasses: quatre terrasses, impasse/annulation, rotation, refus, clavier/tactile, mouvement réduit; 320/390/430/1280px.")

if __name__=="__main__":main()

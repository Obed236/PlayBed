"""Actual standalone candidate page, served locally with no external requests."""
import functools
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
import os
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright,expect
GAME=Path(__file__).resolve().parents[1]/"studio/games/col-azur"

class Handler(SimpleHTTPRequestHandler):
    def log_message(self,*_):pass

def main():
    server=ThreadingHTTPServer(("127.0.0.1",0),functools.partial(Handler,directory=GAME))
    t=Thread(target=server.serve_forever,daemon=True);t.start();base=f"http://127.0.0.1:{server.server_port}/"
    try:
        with sync_playwright() as p:
            b=p.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH") or None,args=["--no-sandbox"])
            errors=[]
            for width,height in ((320,568),(390,844),(430,932),(1280,900)):
                page=b.new_page(viewport={"width":width,"height":height},has_touch=width<500,reduced_motion="reduce")
                page.route("**/*",lambda route:route.continue_() if route.request.url.startswith(base) else route.abort())
                page.on("pageerror",lambda e:errors.append(str(e)))
                page.on("console",lambda m:errors.append(m.text) if m.type=="error" else None)
                assert page.goto(base).status==200
                expect(page.locator("#profile [role=listitem]")).to_have_count(12)
                expect(page.locator("#profile [aria-current=step]")).to_have_attribute("aria-label","Secteur 1, Plat, actuel")
                expect(page.locator("#s1")).to_have_text("10 / 12")
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                for el in page.locator("nav button").all():
                    box=el.bounding_box();assert box["width"]>=44 and box["height"]>=44
                    assert el.evaluate("(el)=>el.scrollWidth <= el.clientWidth+1")
                if width<500:page.locator("#b2").tap()
                else:page.keyboard.press("3")
                expect(page.locator("#s1")).to_have_text("6 / 12")
                page.locator("#b2").click()
                expect(page.locator("#b2")).to_be_disabled()
                page.keyboard.press("3")
                expect(page.locator("#s0")).to_have_text("3 / 12")
                page.locator("#b2").dispatch_event("click")
                expect(page.locator("#s0")).to_have_text("3 / 12")
                page.keyboard.press("Escape")
                expect(page.locator("#pause")).to_have_text("Reprendre")
                expect(page.locator("nav button:disabled")).to_have_count(3)
                page.keyboard.press("1")
                expect(page.locator("#s0")).to_have_text("3 / 12")
                page.locator("#pause").click()
                page.evaluate("Object.defineProperty(document,'hidden',{value:true,configurable:true});document.dispatchEvent(new Event('visibilitychange'));delete document.hidden")
                expect(page.locator("#pause")).to_have_text("Reprendre")
                page.locator("#reset").click()
                expect(page.locator("#s0")).to_have_text("1 / 12")
                expect(page.locator("#s2")).to_have_text("0 m")
                expect(page.locator("#pause")).to_have_text("Pause")
                for ix,(sequence,distance) in enumerate([("332113113313",104),("311321331133",106),("213313113133",105)]):
                    expect(page.locator("#course")).to_have_value(str(ix))
                    for key in sequence:page.keyboard.press(key)
                    expect(page.locator("#info")).to_contain_text("Victoire !")
                    expect(page.locator("#s2")).to_have_text(str(distance)+" m")
                    expect(page.locator("nav button:disabled")).to_have_count(3)
                    expect(page.locator("#profile [aria-current=step]")).to_have_count(0)
                    page.keyboard.press("1");expect(page.locator("#s2")).to_have_text(str(distance)+" m")
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                    if ix==2:
                        page.locator("#retry").click();expect(page.locator("#course")).to_have_value("2")
                        expect(page.locator("#s0")).to_have_text("1 / 12")
                    else:page.locator("#reset").click()
                for _ in range(12):page.keyboard.press("1")
                expect(page.locator("#info")).to_contain_text("Course perdue")
                page.locator("#course").select_option("0")
                expect(page.locator("#s2")).to_have_text("0 m")
                page.close()
            # Actual animation and live preference change.
            page=b.new_page(viewport={"width":390,"height":844},reduced_motion="no-preference")
            page.goto(base);before=page.locator("canvas").evaluate("(c)=>c.toDataURL()")
            page.locator("#b2").click();page.wait_for_timeout(150)
            assert page.locator("canvas").evaluate("(c)=>c.toDataURL()") != before
            page.emulate_media(reduced_motion="reduce");page.wait_for_timeout(100)
            current=page.locator("canvas").evaluate("(c)=>c.toDataURL()");page.wait_for_timeout(300)
            assert current==page.locator("canvas").evaluate("(c)=>c.toDataURL()")
            assert not errors,errors
            b.close()
    finally:server.shutdown();t.join()
    print("Col Azur: 3 parcours, victoires/défaite, clavier/tactile, pause/reprise et mouvement réduit, 320/390/430/1280px.")

if __name__=="__main__":main()

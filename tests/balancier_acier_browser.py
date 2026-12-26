"""Browser tests for the standalone candidate, no external traffic."""
import functools
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright, expect
GAME = Path(__file__).resolve().parents[1] / "studio/games/balancier-acier"
class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *_): pass

def main():
    server = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Handler, directory=GAME))
    t = Thread(target=server.serve_forever, daemon=True); t.start()
    base = f"http://127.0.0.1:{server.server_port}/"
    errors, blocked = [], []
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH") or None, args=["--no-sandbox"])
            def prepare(page):
                page.on("pageerror", lambda e: errors.append(str(e)))
                def route(r):
                    if r.request.url.startswith(base): r.continue_()
                    else: blocked.append(r.request.url); r.abort()
                page.route("**/*",route)
                assert page.goto(base).status == 200
            for w,h in ((320,568),(390,844),(430,932),(1280,900)):
                page = b.new_page(viewport={"width":w,"height":h}, has_touch=w<500, reduced_motion="reduce")
                prepare(page)
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                for el in page.locator("nav button,#reset,#pause,#course").all():
                    box=el.bounding_box(); assert box["height"]>=44 and box["width"]>=44
                    assert el.evaluate("(el)=>el.scrollWidth <= el.clientWidth+1")
                expect(page.locator("#progress")).to_have_text("0 / 12")
                page.keyboard.press("ArrowRight")
                expect(page.locator("#progress")).to_have_text("1 / 12")
                page.keyboard.press("Escape")
                expect(page.locator("#pause")).to_have_text("Reprendre")
                expect(page.locator("nav button:disabled")).to_have_count(3)
                page.keyboard.press("ArrowLeft")
                expect(page.locator("#progress")).to_have_text("1 / 12")
                page.locator("#pause").click()
                page.evaluate("Object.defineProperty(document,'hidden',{value:true,configurable:true});document.dispatchEvent(new Event('visibilitychange'));delete document.hidden")
                expect(page.locator("#pause")).to_have_text("Reprendre")
                page.locator("#reset").click()
                expect(page.locator("#progress")).to_have_text("0 / 12")
                for ix,path in enumerate(("221133332112","13232121233122","3232121112333311")):
                    page.locator("#course").select_option(str(ix))
                    expect(page.locator("#timeline [aria-current]")).to_have_count(1)
                    for ch in path:
                        button=page.locator({"1":"#left","2":"#hold","3":"#right"}[ch])
                        if w<500: button.tap()
                        elif ch=="2": button.click()
                        else: page.keyboard.press("ArrowLeft" if ch=="1" else "ArrowRight")
                    expect(page.locator("#resultTitle")).to_have_text("Victoire !")
                    expect(page.locator("nav button:disabled")).to_have_count(3)
                    expect(page.locator("#timeline [aria-current]")).to_have_count(0)
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                    if ix<2:
                        expect(page.locator("#next")).to_be_visible()
                        page.locator("#next").click()
                        expect(page.locator("#course")).to_have_value(str(ix+1))
                    else: expect(page.locator("#next")).to_be_hidden()
                page.locator("#retry").click()
                expect(page.locator("#result")).to_be_hidden()
                for _ in range(6): page.keyboard.press("ArrowRight")
                expect(page.locator("#resultTitle")).to_have_text("Mission perdue")
                page.close()
            page=b.new_page(viewport={"width":390,"height":844},reduced_motion="no-preference")
            prepare(page)
            assert page.locator("#beam").evaluate("(el)=>getComputedStyle(el).transitionDuration")!="0s"
            before=page.locator("#beam").evaluate("(el)=>getComputedStyle(el).transform")
            page.locator("#right").click();page.wait_for_timeout(350)
            assert page.locator("#beam").evaluate("(el)=>getComputedStyle(el).transform")!=before
            page.emulate_media(reduced_motion="reduce")
            assert page.locator("#beam").evaluate("(el)=>getComputedStyle(el).transitionDuration")=="0s"
            assert not errors,errors
            assert not blocked,blocked
            b.close()
    finally: server.shutdown();t.join()
    print("Balancier d'acier : 3 missions, victoires/défaite, clavier/tactile, pause/reprise et mouvement réduit, 320/390/430/1280px.")
if __name__=="__main__":main()

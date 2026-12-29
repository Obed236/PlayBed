"""Reviewed isolated game browser test, real sandboxed Chromium."""
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright,expect
from sandboxed_chromium import launch
GAME=Path(__file__).resolve().parents[1]/"studio/games/la-barque-des-gardiens"
SIZES=((320,720),(390,844),(430,932),(844,390),(1280,900))
OPT=(3,5,7,7,9,11)
COUNT=(3,4,3,5,6,7)
class Handler(SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path=="/favicon.ico":
            self.send_response(204);self.end_headers()
        else:super().do_GET()
    def log_message(self,*_):pass
def layout(page,theme,width):
    viewport=page.evaluate("""() => [innerWidth,document.documentElement.clientWidth,document.documentElement.scrollWidth,
             document.body.scrollWidth,visualViewport.width,devicePixelRatio]""")
    assert viewport[0]==viewport[1]==width and max(viewport[2:4])<=width and abs(viewport[4]-width)<=.5 and viewport[5]==1,(width,theme,viewport)
    assert page.evaluate("getComputedStyle(document.documentElement).colorScheme")==theme
    assert page.evaluate("getComputedStyle(document.documentElement).backgroundColor")==("rgb(244, 244, 241)" if theme=="light" else "rgb(21, 22, 25)")
    primary=page.locator("#next") if page.locator("#next").is_visible() else page.locator("#reset") if page.locator("#cross").is_disabled() else page.locator("#cross")
    assert primary.evaluate("e=>getComputedStyle(e).backgroundColor")=="rgb(255, 207, 57)"
    for item in page.locator("button:visible,select:visible,summary:visible").all():
        b=item.bounding_box()
        assert b and min(b["height"],b["width"])>=43.99 and b["x"]>=-.5 and b["x"]+b["width"]<=width+.5,(width,theme,b)
def case(browser,base,width,height,theme):
    ctx=browser.new_context(viewport={"width":width,"height":height},is_mobile=width<700,has_touch=width<700,
          device_scale_factor=1,color_scheme="dark" if theme=="light" else "light",reduced_motion="reduce")
    ctx.route("**/*",lambda route:route.continue_() if route.request.url.startswith(base) else route.abort())
    page=ctx.new_page();errors=[]
    page.on("pageerror",lambda e: errors.append(str(e)))
    page.on("console",lambda m:errors.append(m.text) if m.type=="error" else None)
    try:
        page.goto(base)
        page.evaluate("theme=>document.documentElement.dataset.theme=theme",theme)
        expect(page.get_by_role("heading",name="La barque des gardiens")).to_be_visible()
        for level in (0,5):
            page.locator("#level").select_option(str(level));layout(page,theme,width)
            expect(page.locator("#left button")).to_have_count(COUNT[level])
            expect(page.locator("#right button")).to_have_count(0)
            score=page.locator("#score").inner_text()
            page.locator("#cross").click();expect(page.locator("#info")).to_have_attribute("data-outcome","invalid")
            assert page.locator("#score").inner_text()==score
            cell=page.locator("#left button").nth(0)
            page.keyboard.press("Tab");cell.focus();expect(cell).to_be_focused()
            assert cell.evaluate("e=>e.matches(':focus-visible') && getComputedStyle(e).outlineStyle !== 'none'")
            page.keyboard.press("Enter");expect(cell).to_have_attribute("aria-pressed","true")
            inverse="dark" if theme=="light" else "light"
            page.evaluate("theme=>document.documentElement.dataset.theme=theme",inverse)
            layout(page,inverse,width);expect(cell).to_have_attribute("aria-pressed","true")
            page.evaluate("theme=>document.documentElement.dataset.theme=theme",theme)
            page.locator("#hint").click();assert page.locator("#score").inner_text()==score
            page.locator("#cross").click();expect(page.locator("#score")).to_contain_text("1 · minimum")
            page.keyboard.press("Control+z");assert page.locator("#score").inner_text()==score
            expect(page.locator("#left button")).to_have_count(COUNT[level])
            for _ in range(OPT[level]):
                before=page.locator("#score").inner_text()
                page.locator("#hint").click();expect(page.locator("#info")).to_contain_text("Indice")
                assert page.locator("#score").inner_text()==before
                if width<700: page.locator("#cross").tap()
                else:page.locator("#cross").click()
            expect(page.locator("#info")).to_have_attribute("data-outcome","won")
            expect(page.locator("#info")).to_contain_text("Trajet minimal")
            expect(page.locator("#right button")).to_have_count(COUNT[level]);layout(page,theme,width)
            page.locator("#reset").click();expect(page.locator("#left button")).to_have_count(COUNT[level])
            assert page.locator("#score").inner_text()==score
        assert not errors,errors
    finally:ctx.close()
def main():
    server=ThreadingHTTPServer(("127.0.0.1",0),partial(Handler,directory=GAME))
    worker=Thread(target=server.serve_forever,daemon=True);worker.start()
    base=f"http://127.0.0.1:{server.server_port}/"
    try:
        with sync_playwright() as pw:
            browser=launch(pw)
            try:
                for width,height in SIZES:
                    for theme in ("light","dark"):case(browser,base,width,height,theme)
            finally:browser.close()
    finally:server.shutdown();worker.join(timeout=3);server.server_close()
    print("Barque : 20 victoires/reprises réelles, 10 configurations Chromium")
if __name__=="__main__":main()

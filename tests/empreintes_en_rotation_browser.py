"""Reviewed source package only: real sandboxed Chromium, local network."""
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright,expect
from sandboxed_chromium import launch
GAME=Path(__file__).resolve().parents[1]/"studio/games/empreintes-en-rotation"
SIZES=((320,720),(390,844),(430,932),(844,390),(1280,900))
TARGETS={0:(1,2,4,6),5:(0,4,5,7,13,16,18,22,24)}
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
    assert page.locator("#primary").evaluate("e=>getComputedStyle(e).backgroundColor")=="rgb(255, 207, 57)"
    for item in page.locator("button:visible,select:visible,summary:visible").all():
        b=item.bounding_box()
        assert b and min(b["height"],b["width"])>=43.99 and b["x"]>=-.5 and b["x"]+b["width"]<=width+.5,(width,theme,b)
def marked(page):
    return tuple(page.locator("#board .cell[data-marked=true]").evaluate_all("els=>els.map(e=>Number(e.dataset.cell))"))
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
        expect(page.get_by_role("heading",name="Empreintes en rotation")).to_be_visible()
        for level,target in TARGETS.items():
            page.locator("#level").select_option(str(level));layout(page,theme,width)
            model=marked(page);assert model and model!=target
            page.locator("#primary").click();assert marked(page)==()
            cell=page.locator("#board button").nth(target[0]);cell.focus()
            page.keyboard.press("Tab");cell.focus();expect(cell).to_be_focused()
            assert cell.evaluate("e=>e.matches(':focus-visible') && getComputedStyle(e).outlineStyle !== 'none'")
            page.keyboard.press("Enter");assert marked(page)==(target[0],)
            inverse="dark" if theme=="light" else "light"
            page.evaluate("theme=>document.documentElement.dataset.theme=theme",inverse)
            layout(page,inverse,width);assert marked(page)==(target[0],)
            page.evaluate("theme=>document.documentElement.dataset.theme=theme",theme)
            page.locator("#review").click();assert marked(page)==model
            page.locator("#primary").click();assert marked(page)==(target[0],)
            expect(page.locator("#score")).to_contain_text("Revues 1")
            page.locator("#hint").click();assert marked(page)==(target[0],)
            expect(page.locator("#score")).to_contain_text("indices 1")
            page.keyboard.press("Control+z");assert marked(page)==()
            page.locator("#primary").click();expect(page.locator("#info")).to_have_attribute("data-outcome","invalid")
            for i in target:
                if width<700: page.locator("#board button").nth(i).tap()
                else: page.locator("#board button").nth(i).click()
            page.locator("#primary").click();expect(page.locator("#info")).to_have_attribute("data-outcome","won")
            assert marked(page)==target
            layout(page,theme,width)
            page.locator("#reset").click();assert marked(page)==model
            expect(page.locator("#score")).to_have_text("Revues 0 · indices 0")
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
    print("Empreintes : 20 victoires/reprises réelles, 10 configurations Chromium")
if __name__=="__main__":main()

"""Real, sandboxed isolated Chromium source proof; no external network."""
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright,expect
from sandboxed_chromium import launch

GAME=Path(__file__).resolve().parents[1]/"studio/games/binomes-du-calcul"
SIZES=((320,720),(390,844),(430,932),(844,390),(1280,900))
NUMBERS=((5,6,8,13),(6,8,9,11),(2,4,6,8),(4,7,12,13,18,19),(5,6,7,9,10,15),(2,4,6,14,15,16))
OPS=(("+","-"),("×","+"),("÷","-"),("+","-","×"),("×","÷","-"),("+","×","÷"))
SOLUTIONS=(((8,13,6,5),("+","-")),((8,9,6,11),("+","×")),((6,2,8,4),("÷","-")),
    ((19,18,7,12,4,13),("-","+","×")),((9,15,10,5,7,6),("×","÷","-")),((6,15,14,2,4,16),("×","÷","+")))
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
    primary=page.locator("#next") if page.locator("#next").is_visible() else page.locator("#reset") if page.locator("#check").is_disabled() else page.locator("#check")
    assert primary.evaluate("e=>getComputedStyle(e).backgroundColor")=="rgb(255, 207, 57)"
    for item in page.locator("button:visible,select:visible,summary:visible").all():
        b=item.bounding_box()
        assert b and min(b["height"],b["width"])>=43.99 and b["x"]>=-.5 and b["x"]+b["width"]<=width+.5,(width,theme,b)
def choose(page,kind,i,slot,width):
    for target in (f'[data-pool="{kind}"][data-token="{i}"]',f'[data-kind="{kind}"][data-slot="{slot}"]'):
        if width<700:page.locator(target).tap()
        else:page.locator(target).click()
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
        expect(page.get_by_role("heading",name="Binômes du calcul")).to_be_visible()
        for level in (0,5):
            page.locator("#level").select_option(str(level));layout(page,theme,width)
            expect(page.locator("#progress")).to_have_text(f"0 / {len(OPS[level])}")
            page.locator("#hint").click()
            expect(page.locator("#info")).to_contain_text("Indice")
            assert page.locator('[data-empty=false]').count()==0
            token=page.locator('[data-pool="numbers"][data-token="0"]')
            slot=page.locator('[data-kind="numbers"][data-slot="0"]')
            page.keyboard.press("Tab");token.focus();expect(token).to_be_focused()
            assert token.evaluate("e=>e.matches(':focus-visible') && getComputedStyle(e).outlineStyle !== 'none'")
            page.keyboard.press("Enter");expect(token).to_have_attribute("aria-pressed","true")
            slot.focus();page.keyboard.press("Enter")
            expect(slot).to_have_text(str(NUMBERS[level][0]))
            inverse="dark" if theme=="light" else "light"
            page.evaluate("theme=>document.documentElement.dataset.theme=theme",inverse)
            layout(page,inverse,width);expect(slot).to_have_text(str(NUMBERS[level][0]))
            page.evaluate("theme=>document.documentElement.dataset.theme=theme",theme)
            page.keyboard.press("Control+z");expect(slot).to_have_text("?")
            page.locator("#check").click();expect(page.locator("#info")).to_have_attribute("data-outcome","invalid")
            for kind,values,pool in (("numbers",SOLUTIONS[level][0],NUMBERS[level]),("ops",SOLUTIONS[level][1],OPS[level])):
                for i,value in enumerate(values):choose(page,kind,pool.index(value),i,width)
            page.locator("#check").click();expect(page.locator("#info")).to_have_attribute("data-outcome","won")
            assert page.locator(".equation[data-match=true]").count()==len(OPS[level])
            layout(page,theme,width)
            page.locator("#reset").click();expect(page.locator("#progress")).to_have_text(f"0 / {len(OPS[level])}")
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
    print("Binômes : 20 victoires/reprises réelles, 10 configurations Chromium")
if __name__=="__main__":main()

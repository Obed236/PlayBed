"""Reviewed isolated game browser test, real sandboxed Chromium."""
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright,expect
from sandboxed_chromium import launch
GAME=Path(__file__).resolve().parents[1]/"studio/games/collier-des-sommes"
SIZES=((320,720),(390,844),(430,932),(844,390),(1280,900))
SOLUTIONS=((3,8,1,6),(7,2,9,4,6),(4,11,2,8,5,13),(10,3,14,6,1,9,5),(6,15,2,11,4,13,8,1),(12,3,17,6,1,14,8,4,10))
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
        expect(page.get_by_role("heading",name="Collier des sommes")).to_be_visible()
        for level in (0,5):
            puzzle=SOLUTIONS[level]
            page.locator("#level").select_option(str(level));layout(page,theme,width)
            expect(page.locator(".bead")).to_have_count(len(puzzle))
            expect(page.locator(".bead").nth(0)).to_have_text(str(puzzle[0]))
            expect(page.locator(".bead").nth(0)).to_be_disabled()
            board=page.locator("#board")
            before=board.evaluate("e=>{const r=e.getBoundingClientRect();return [r.x+scrollX,r.y+scrollY,r.width,r.height]}")
            page.locator("#check").click();expect(page.locator("#info")).to_have_attribute("data-outcome","invalid")
            after=board.evaluate("e=>{const r=e.getBoundingClientRect();return [r.x+scrollX,r.y+scrollY,r.width,r.height]}")
            assert all(abs(a-b)<=1 for a,b in zip(before,after))
            first=page.locator(f'.token[data-token="{puzzle[1]}"]')
            page.keyboard.press("Tab");first.focus();expect(first).to_be_focused()
            assert first.evaluate("e=>e.matches(':focus-visible') && getComputedStyle(e).outlineStyle !== 'none'")
            page.keyboard.press("Enter");expect(first).to_have_attribute("aria-pressed","true")
            page.locator(".bead").nth(1).click()
            expect(page.locator(".bead").nth(1)).to_have_text(str(puzzle[1]))
            inverse="dark" if theme=="light" else "light"
            page.evaluate("theme=>document.documentElement.dataset.theme=theme",inverse)
            layout(page,inverse,width);expect(page.locator(".bead").nth(1)).to_have_text(str(puzzle[1]))
            page.evaluate("theme=>document.documentElement.dataset.theme=theme",theme)
            page.keyboard.press("Control+z");expect(page.locator(".bead").nth(1)).to_have_text("?")
            for j,t in enumerate(puzzle[1:],1):
                cell=page.locator(f'.token[data-token="{t}"]')
                slot=page.locator(".bead").nth(j)
                if width<700: cell.tap();slot.tap()
                else: cell.click();slot.click()
            page.locator("#check").click();expect(page.locator("#info")).to_have_attribute("data-outcome","won")
            expect(page.locator("#score")).to_have_text(f"{len(puzzle)} / {len(puzzle)}")
            layout(page,theme,width)
            page.locator("#reset").click();expect(page.locator(".bead").nth(1)).to_have_text("?")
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
    print("Collier : 20 victoires/reprises réelles, 10 configurations Chromium")
if __name__=="__main__":main()

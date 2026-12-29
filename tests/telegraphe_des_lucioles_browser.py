"""Sandboxed local-only Chromium test of the reviewed candidate."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright, expect
from sandboxed_chromium import launch

GAME = Path(__file__).resolve().parents[1] / "studio/games/telegraphe-des-lucioles"
SOLUTIONS = ((0,1,0),(0,1,1),(0,1,1,1),(1,1,0,1),(1,0,0,1,0),(0,1,0,1,0,1))
SIZES = ((320,720),(390,844),(430,932),(844,390),(1280,900))

class Handler(SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/favicon.ico":
            self.send_response(204)
            self.end_headers()
        else:
            super().do_GET()
    def log_message(self, *_):
        pass

def layout(page, theme, width):
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), width
    assert page.evaluate("getComputedStyle(document.documentElement).colorScheme") == theme
    expected = "rgb(244, 244, 241)" if theme == "light" else "rgb(21, 22, 25)"
    assert page.evaluate("getComputedStyle(document.documentElement).backgroundColor") == expected
    primary=page.locator("#next") if page.locator("#next").is_visible() else page.locator("#reset") if page.locator("#check").is_disabled() else page.locator("#check")
    expect(primary).to_be_visible()
    assert primary.evaluate("e=>getComputedStyle(e).backgroundColor")=="rgb(255, 207, 57)"
    assert page.locator(".actions button:visible:enabled").evaluate_all("bs=>bs.filter(b=>getComputedStyle(b).backgroundColor==='rgb(255, 207, 57)').length")==1
    for locator in page.locator("button:visible,select:visible,summary:visible").all():
        box = locator.bounding_box()
        assert box and min(box["width"],box["height"]) >= 43.99 and box["x"] >= -.5 and box["x"]+box["width"] <= width+.5, (width,box)

def case(browser, base, width, height, theme):
    ctx = browser.new_context(viewport={"width":width,"height":height}, has_touch=width<700,
        is_mobile=width<700, color_scheme="dark" if theme=="light" else "light", reduced_motion="reduce")
    ctx.route("**/*",lambda route:route.continue_() if route.request.url.startswith(base) else route.abort())
    page=ctx.new_page()
    errors=[]
    page.on("pageerror",lambda e: errors.append(str(e)))
    page.on("console",lambda m:errors.append(m.text) if m.type=="error" else None)
    try:
        page.goto(base)
        page.evaluate("theme=>document.documentElement.dataset.theme=theme",theme)
        expect(page.get_by_role("heading",name="Télégraphe des lucioles")).to_be_visible()
        layout(page,theme,width)
        page.locator("#check").click()
        expect(page.locator("#info")).to_have_attribute("data-outcome","invalid")
        before=page.locator("#inputs").inner_text()
        page.locator("#hint").click()
        expect(page.locator("#info")).to_contain_text("Indice")
        assert page.locator("#inputs").inner_text()==before
        for i,solution in enumerate(SOLUTIONS):
            page.locator("#level").select_option(str(i))
            layout(page,theme,width)
            controls=page.locator("#inputs button")
            assert controls.count()==len(solution)
            first=next(j for j,value in enumerate(solution) if value)
            cell=controls.nth(first)
            page.keyboard.press("Tab")
            cell.focus()
            expect(cell).to_be_focused()
            assert cell.evaluate("e=>e.matches(':focus-visible') && getComputedStyle(e).outlineStyle !== 'none'")
            page.keyboard.press("Enter")
            expect(cell).to_have_attribute("aria-pressed","true")
            inverse="dark" if theme=="light" else "light"
            page.evaluate("theme=>document.documentElement.dataset.theme=theme",inverse)
            layout(page,inverse,width)
            expect(cell).to_have_attribute("aria-pressed","true")
            page.evaluate("theme=>document.documentElement.dataset.theme=theme",theme)
            page.keyboard.press("Control+z")
            expect(cell).to_have_attribute("aria-pressed","false")
            for j,value in enumerate(solution):
                if value:
                    if width<700: controls.nth(j).tap()
                    else: controls.nth(j).click()
            page.locator("#check").click()
            expect(page.locator("#info")).to_have_attribute("data-outcome","won")
            assert page.locator(".output[data-match=false]").count()==0
            layout(page,theme,width)
            focus=page.locator("#next") if i<len(SOLUTIONS)-1 else page.locator("#reset")
            expect(focus).to_be_focused()
            last=max(j for j,value in enumerate(solution) if value)
            page.keyboard.press("Control+z")
            expect(page.locator("#next")).to_be_hidden()
            expect(page.locator("#check")).to_be_focused()
            expect(page.locator("#check")).to_be_enabled()
            expect(controls.nth(last)).to_have_attribute("aria-pressed","false")
            assert page.locator(".output[data-match=false]").count()>0
            if width<700: controls.nth(last).tap()
            else: controls.nth(last).click()
            page.locator("#check").click()
            expect(page.locator("#info")).to_have_attribute("data-outcome","won")
            expect(focus).to_be_focused()
            page.locator("#reset").click()
            expect(page.locator("#info")).to_have_attribute("data-outcome","playing")
            assert page.locator('#inputs button[aria-pressed=true]').count()==0
        assert not errors,errors
    finally:
        ctx.close()

def main():
    server=ThreadingHTTPServer(("127.0.0.1",0),partial(Handler,directory=GAME))
    worker=Thread(target=server.serve_forever,daemon=True);worker.start()
    base=f"http://127.0.0.1:{server.server_port}/"
    try:
        with sync_playwright() as pw:
            browser=launch(pw)
            try:
                for width,height in SIZES:
                    for theme in ("light","dark"):
                        case(browser,base,width,height,theme)
            finally: browser.close()
    finally:
        server.shutdown();worker.join(timeout=3);server.server_close()
    print("Télégraphe : 60 victoires + 60 annulations et nouvelles victoires, 10 configurations Chromium")
if __name__=="__main__": main()

"""Browser integration for audited original puzzle, no external traffic."""
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
import os
import re
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
GAME=Path(__file__).resolve().parents[1]/"studio/games/prismes-de-minuit"
SAMPLES=[["A4","D4"],["A3","C3","C6"],["B1","C3","C5","D5"],
         ["C1","C2","E2","E3","D6"],["E1","E3","A4","F4","A5","F5"],
         ["B2","C2","A3","C3","D4","D5","B6"]]

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*_):pass
    def do_GET(self):
        if self.path=="/favicon.ico":self.send_response(204);self.end_headers();return
        super().do_GET()

def rotate(page,coord,touch):
    button=page.get_by_role("button",name=re.compile(r"^"+coord+", miroir "))
    if touch:button.tap()
    else:button.focus();page.keyboard.press("Enter")

def check(browser,origin,width,height,reduced=False):
    touch=width<700
    page=browser.new_page(viewport={"width":width,"height":height},is_mobile=touch,has_touch=touch,
                          reduced_motion="reduce" if reduced else "no-preference")
    errors=[];blocked=[]
    page.on("pageerror",lambda e: errors.append(str(e)))
    page.on("console",lambda msg:errors.append(msg.text) if msg.type=="error" else None)
    def guard(route):
        if urlsplit(route.request.url).netloc==urlsplit(origin).netloc:route.continue_()
        else:blocked.append(route.request.url);route.abort()
    page.route("**/*",guard)
    page.add_init_script("""window.animationCalls=0;const nativeAnimate=Element.prototype.animate;
    Element.prototype.animate=function(...args){window.animationCalls++;return nativeAnimate.apply(this,args);};""")
    page.goto(origin)
    expect(page.get_by_role("heading",name="Prismes de minuit")).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    expect(page.locator("canvas#light")).to_be_visible()
    for i,solution in enumerate(SAMPLES):
        expect(page.locator("#level")).to_have_value(str(i))
        expect(page.locator("#turns")).to_have_text("0")
        expect(page.locator("#tiles button")).to_have_count(i+3)
        expect(page.locator("#result")).to_have_attribute("data-state","playing")
        assert page.locator("#tiles button").first.bounding_box()["width"]>=44
        # Both keyboard Space and Enter toggle an orientation. The first wrong
        # rotation can be undone by rotating again, preserving beam path.
        first=page.locator("#tiles button").first
        old=first.get_attribute("data-orientation")
        old_path=page.locator("#path").text_content()
        first.focus();page.keyboard.press("Space")
        expect(page.locator("#turns")).to_have_text("1")
        assert first.get_attribute("data-orientation")!=old
        first.focus();page.keyboard.press("Space")
        expect(page.locator("#turns")).to_have_text("2")
        assert first.get_attribute("data-orientation")==old
        assert page.locator("#path").text_content()==old_path
        page.locator("#reset").click()
        expect(page.locator("#turns")).to_have_text("0")
        for coord in solution:rotate(page,coord,touch)
        expect(page.locator("#result")).to_have_attribute("data-state","won")
        expect(page.locator("#gems")).to_have_text("3/3")
        expect(page.locator("#info")).to_contain_text("Chambre réussie")
        expect(page.locator("#turns")).to_have_text(str(len(solution)))
        expect(page.locator("#tiles button:enabled")).to_have_count(0)
        # Native disabled state prevents pointer/keyboard activation at end.
        page.locator("#tiles button").first.evaluate("(b)=>b.click()")
        expect(page.locator("#turns")).to_have_text(str(len(solution)))
        page.get_by_text("Détail du trajet",exact=True).click()
        expect(page.locator("#path")).to_contain_text("Sortie attendue")
        expect(page.locator("#path")).to_contain_text("Le rayon sort")
        assert page.locator("#path").inner_text().count("éclairé")==3
        page.get_by_text("Détail du trajet",exact=True).click()
        if i<len(SAMPLES)-1:page.locator("#next").click()
        else:expect(page.locator("#next")).not_to_be_visible()
    if reduced:assert page.evaluate("window.animationCalls")==0
    else:assert page.evaluate("window.animationCalls")>0
    page.locator("#level").select_option("0")
    expect(page.locator("#turns")).to_have_text("0")
    expect(page.locator("#result")).to_have_attribute("data-state","playing")
    expect(page.locator("#tiles button:enabled")).to_have_count(3)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert not errors,errors;assert not blocked,blocked
    if os.getenv("PRISMES_SCREENSHOT"):page.screenshot(path=f"/tmp/prismes-{width}.png",full_page=True)
    page.close()
    print(f"Prismes {width}x{height}: six solutions, rotations clavier/tactiles, suivi textuel, relance et {'mouvement réduit' if reduced else 'animation'} OK")

def main():
    server=ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=GAME));Thread(target=server.serve_forever,daemon=True).start()
    try:
        origin=f"http://127.0.0.1:{server.server_port}/"
        with sync_playwright() as pw:
            executable=os.getenv("PLAYBED_CHROMIUM") or os.getenv("CHROMIUM_PATH")
            browser=pw.chromium.launch(**({"executable_path":executable} if executable else {}),args=["--no-sandbox"])
            try:
                for width,height in [(320,680),(390,844),(430,932),(1280,900)]:check(browser,origin,width,height,width==430)
            finally:browser.close()
    finally:server.shutdown();server.server_close()
if __name__=="__main__":main()

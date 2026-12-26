"""Standalone browser checks, all six maps and terminal state across four sizes."""
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
import os
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright,expect
GAME=Path(__file__).resolve().parents[1]/"studio/games/provinces-en-couleurs"
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*_):pass
    def do_GET(self):
        if self.path=="/favicon.ico":self.send_response(204);self.end_headers();return
        super().do_GET()
def main():
    server=ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=GAME))
    t=Thread(target=server.serve_forever,daemon=True);t.start();base=f"http://127.0.0.1:{server.server_port}/"
    try:
        with sync_playwright() as pw:
            executable=os.getenv("PLAYBED_CHROMIUM") or os.getenv("CHROMIUM_PATH")
            b=pw.chromium.launch(**({"executable_path":executable} if executable else {}),args=["--no-sandbox"])
            errors=[];blocked=[]
            for w,h in ((320,568),(390,844),(430,932),(1280,900)):
                touch=w<500
                page=b.new_page(viewport={"width":w,"height":h},is_mobile=touch,has_touch=touch,
                                reduced_motion="reduce" if w==430 else "no-preference")
                def guard(r):
                    if r.request.url.startswith(base):r.continue_()
                    else:blocked.append(r.request.url);r.abort()
                page.route("**/*",guard);page.on("pageerror",lambda e:errors.append(str(e)))
                page.on("console",lambda msg:errors.append(msg.text) if msg.type=="error" else None)
                assert page.goto(base).status==200
                expect(page.locator("#map g.province")).to_have_count(4)
                expect(page.locator("#regions button")).to_have_count(4)
                expect(page.locator("#regions button:disabled")).to_have_count(3)
                expect(page.locator("#left")).to_have_text("3")
                page.locator("#validate").click();expect(page.locator("#info")).to_contain_text("Aucune validation consommée")
                expect(page.locator("#left")).to_have_text("3")
                d=page.locator('[data-province="D"]')
                expect(d).to_have_attribute("aria-label","Province D, sans couleur, voisines : A, C")
                # Paint by actual graphic, then erase and keyboard undo; focus retained.
                page.keyboard.press("4");page.locator('#map g[data-region="D"] rect').first.tap() if touch else page.locator('#map g[data-region="D"] rect').first.click()
                expect(page.locator('#map g[data-region="D"]')).to_have_class("province c3 editable")
                d.focus();page.keyboard.press("0");page.keyboard.press("Enter")
                expect(d).to_be_focused();expect(d).to_have_text("D")
                page.keyboard.press("Control+z");expect(d).to_be_focused();expect(d).to_have_text("◆ D")
                page.keyboard.press("1");page.keyboard.press("Enter")
                for remaining in (2,1,0):
                    page.locator("#validate").click();expect(page.locator("#left")).to_have_text(str(remaining))
                    expect(page.locator("#faults li").first).to_be_visible()
                expect(page.locator("#result")).to_have_attribute("data-state","lost")
                expect(page.locator("#undo")).to_be_disabled();page.keyboard.press("Control+z")
                expect(page.locator("#left")).to_have_text("0")
                expect(page.locator("#result")).to_have_attribute("data-state","lost")
                page.locator("#reset").click();expect(page.locator("#left")).to_have_text("3")
                solutions=("0213","12013","033123","0233122","01122031","01322001122")
                for ix,solution in enumerate(solutions):
                    page.locator("#level").select_option(str(ix))
                    expect(page.locator("#regions button")).to_have_count(len(solution))
                    for el in page.locator("#palette button,#regions button,.controls button:visible,#level").all():
                        box=el.bounding_box();assert box["width"]>=44 and box["height"]>=44,(w,box,el.evaluate("(e)=>e.outerHTML"))
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                    for r,c in zip("ABCDEFGHIJK",solution):
                        button=page.locator('[data-province="'+r+'"]')
                        if button.is_disabled():continue
                        if touch:
                            page.locator('[data-focus-key="color-'+c+'"]').tap()
                            button.tap()
                        else:
                            button.focus();page.keyboard.press(str(int(c)+1));page.keyboard.press("Enter")
                        expect(page.locator('#map g[data-region="'+r+'"]')).to_contain_text(r)
                        assert "c"+c in (page.locator('#map g[data-region="'+r+'"]').get_attribute("class") or "").split()
                    page.locator("#validate").click();expect(page.locator("#result")).to_have_attribute("data-state","won")
                    expect(page.locator("#info")).to_contain_text("Victoire !")
                    expect(page.locator("#undo")).to_be_disabled()
                    expect(page.locator("#regions button:enabled")).to_have_count(0)
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                    if ix<5:
                        page.locator("#next").click();expect(page.locator("#level")).to_have_value(str(ix+1))
                    else:expect(page.locator("#next")).to_be_hidden()
                page.locator("#reset").click()
                transition=page.locator("#map .district").first.evaluate("(e)=>getComputedStyle(e).transitionDuration")
                assert transition==("0s" if w==430 else "0.18s")
                if os.getenv("PROVINCES_SCREENSHOT"):page.screenshot(path=f"/tmp/provinces-{w}.png",full_page=True)
                page.close()
            assert not errors,errors;assert not blocked,blocked;b.close()
    finally:server.shutdown();t.join()
    print("Provinces : six cartes, victoire, défaite terminale, gomme, annulation et focus clavier/tactile 320/390/430/1280px.")
if __name__=="__main__":main()

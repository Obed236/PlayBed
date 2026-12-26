"""Actual local Chromium, six parades, terminal state and keyboard/touch focus."""
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
import os
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright,expect
from sandboxed_chromium import launch
GAME=Path(__file__).resolve().parents[1]/"studio/games/ordre-du-defile"
SOLUTIONS=(
 ("Elsa","Célia","Félix","Dario","Alba","Bruno"),
 ("Elsa","Félix","Bruno","Célia","Dario","Alba"),
 ("Célia","Dario","Félix","Gina","Alba","Bruno","Elsa"),
 ("Dario","Elsa","Félix","Célia","Bruno","Alba","Gina"),
 ("Bruno","Alba","Elsa","Dario","Félix","Gina","Célia"),
 ("Bruno","Alba","Elsa","Célia","Gina","Dario","Félix"))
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
            b=launch(pw)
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
                expect(page.locator("#order button")).to_have_count(6);expect(page.locator("#bank button")).to_have_count(6)
                expect(page.locator("#left")).to_have_text("3")
                page.locator("#validate").click();expect(page.locator("#info")).to_contain_text("Aucun essai consommé")
                expect(page.locator("#left")).to_have_text("3")
                # Native keyboard placement then focus advances, removal returns focus, undo keeps budget.
                page.locator('#bank [data-person="Alba"]').focus();page.keyboard.press("Enter")
                expect(page.locator('#order [data-position="0"] .name')).to_have_text("Alba")
                expect(page.locator('#bank [data-person="Bruno"]')).to_be_focused()
                animation=page.locator(".slot.arrived .avatar").evaluate("(e)=>getComputedStyle(e).animationName")
                assert animation==("none" if w==430 else "appear")
                page.locator('#order [data-position="0"]').focus();page.keyboard.press("Enter")
                expect(page.locator('#bank [data-person="Alba"]')).to_be_focused()
                page.keyboard.press("Control+z")
                expect(page.locator('#order [data-position="0"] .name')).to_have_text("Alba")
                expect(page.locator('#order [data-position="0"]')).to_be_focused()
                page.locator("#reset").click()
                for name in reversed(SOLUTIONS[0]):page.locator('#bank [data-person="'+name+'"]').click()
                for n in (2,1,0):
                    page.locator("#validate").click();expect(page.locator("#left")).to_have_text(str(n));expect(page.locator("#clues .fault").first).to_be_visible()
                expect(page.locator("#result")).to_have_attribute("data-state","lost")
                expect(page.locator("#undo")).to_be_disabled();page.keyboard.press("Control+z")
                expect(page.locator("#left")).to_have_text("0");expect(page.locator("#result")).to_have_attribute("data-state","lost")
                page.locator("#reset").click();expect(page.locator("#left")).to_have_text("3")
                for i,solution in enumerate(SOLUTIONS):
                    page.locator("#level").select_option(str(i))
                    expect(page.locator("#bank button")).to_have_count(len(solution))
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                    for el in page.locator("#bank button,#order button,.controls button:visible,#level").all():
                        box=el.bounding_box();assert box["width"]>=44 and box["height"]>=44,(w,box)
                    # Folding clues does not change order; re-open to preserve availability.
                    page.locator("#cluePanel summary").click();expect(page.locator("#clues")).not_to_be_visible()
                    page.locator("#cluePanel summary").click();expect(page.locator("#clues")).to_be_visible()
                    for pos,name in enumerate(solution):
                        button=page.locator('#bank [data-person="'+name+'"]')
                        if touch:button.tap()
                        else:button.focus();page.keyboard.press("Enter")
                        expect(page.locator('#order [data-position="'+str(pos)+'"] .name')).to_have_text(name)
                    expect(page.locator("#validate")).to_be_focused()
                    page.locator("#validate").click();expect(page.locator("#result")).to_have_attribute("data-state","won")
                    expect(page.locator("#info")).to_contain_text("Victoire !")
                    expect(page.locator("#undo")).to_be_disabled();expect(page.locator("#order button:enabled")).to_have_count(0)
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                    if i<5:
                        page.locator("#next").click();expect(page.locator("#level")).to_have_value(str(i+1))
                    else:expect(page.locator("#next")).to_be_hidden()
                page.locator("#reset").click()
                if os.getenv("DEFILE_SCREENSHOT"):page.screenshot(path=f"/tmp/defile-{w}.png",full_page=True)
                page.close()
            assert not errors,errors;assert not blocked,blocked;b.close()
    finally:server.shutdown();t.join()
    print("Défilé : six victoires, défaite terminale, retrait/undo, indices, focus et tactile/clavier aux quatre dimensions.")
if __name__=="__main__":main()

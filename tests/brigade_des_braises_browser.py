"""Standalone browser checks on local HTTP, without outside traffic."""
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
import os
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright,expect
GAME=Path(__file__).resolve().parents[1]/"studio/games/brigade-des-braises"
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*_): pass
    def do_GET(self):
        if self.path=="/favicon.ico":
            self.send_response(204);self.end_headers();return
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
                expect(page.locator("#board button")).to_have_count(25)
                expect(page.locator("#board button[tabindex='0']")).to_have_count(1)
                expect(page.locator("#turn")).to_have_text("0 / 7")
                expect(page.locator("#water")).to_have_text("2 / 2")
                expect(page.locator("#houses")).to_have_text("2 / 2")
                expect(page.locator("#wind")).to_have_text("Est + Sud")
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                for el in page.locator("#board button,nav button,#reset,#pause,#mission").all():
                    box=el.bounding_box();assert box["width"]>=44 and box["height"]>=44
                    assert el.evaluate("(el)=>el.scrollWidth <= el.clientWidth+1")
                animation=page.locator(".tile.flame .fire").first.evaluate("(el)=>getComputedStyle(el).animationName")
                assert animation==("none" if w==430 else "flame")
                # Invalid terrain is focusable for map navigation, but cannot
                # spend water or a turn. Native Enter invokes the guarded action.
                stone=page.locator('[data-cell="2"]')
                expect(stone).to_have_attribute("aria-disabled","true")
                expect(stone).to_have_attribute("aria-label",__import__("re").compile("Pierre, non arrosable"))
                stone.focus();page.keyboard.press("Enter")
                expect(page.locator("#turn")).to_have_text("0 / 7")
                expect(page.locator("#status")).to_contain_text("Aucun tour consommé")
                page.locator('[data-cell="0"]').focus();page.keyboard.press("ArrowDown")
                expect(page.locator('[data-cell="5"]')).to_be_focused()
                page.keyboard.press("Enter")
                expect(page.locator("#turn")).to_have_text("1 / 7")
                expect(page.locator("#water")).to_have_text("1 / 2")
                expect(page.locator('[data-cell="5"]')).to_have_class("tile brush wet")
                expect(page.locator('[data-cell="5"]')).to_have_attribute("aria-label",__import__("re").compile("protégée pour encore 1 tour"))
                # Paused and invalid actions cannot change the turn.
                page.keyboard.press("Escape");expect(page.locator("#pause")).to_have_text("Reprendre")
                expect(page.locator("#board [aria-disabled='false']")).to_have_count(0)
                expect(page.locator("#pause")).to_have_attribute("aria-pressed","true")
                if w==430:
                    assert page.locator(".tile.flame .fire").first.evaluate("e=>getComputedStyle(e).animationName")=="none"
                else:
                    assert page.locator(".tile.flame .fire").first.evaluate("e=>getComputedStyle(e).animationPlayState")=="paused"
                page.locator('[data-cell="17"]').dispatch_event("click")
                expect(page.locator("#turn")).to_have_text("1 / 7")
                page.locator("#pause").click()
                expect(page.locator("#pause")).to_have_attribute("aria-pressed","false")
                page.evaluate("Object.defineProperty(document,'hidden',{value:true,configurable:true});document.dispatchEvent(new Event('visibilitychange'));delete document.hidden")
                expect(page.locator("#pause")).to_have_text("Reprendre")
                page.locator("#reset").click();expect(page.locator("#turn")).to_have_text("0 / 7")
                wins=[[5,17,"refill",23],[16,0,2,"refill",7,14],[12,"wait",21,1]]
                for ix,path in enumerate(wins):
                    page.locator("#mission").select_option(str(ix))
                    if ix==2:expect(page.locator("#refill")).to_be_disabled()
                    for action in path:
                        button=page.locator(f'[data-cell="{action}"]' if isinstance(action,int) else "#"+action)
                        if isinstance(action,int):expect(button).to_have_attribute("aria-disabled","false")
                        if touch:button.tap()
                        elif isinstance(action,int):button.focus();page.keyboard.press("Space")
                        else:button.click()
                        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"),(w,ix,action)
                    expect(page.locator("#resultTitle")).to_have_text("Victoire !")
                    expect(page.locator("#result")).to_have_attribute("data-state","won")
                    # Hidden/terminal actions are guarded, even a direct event.
                    turn=page.locator("#turn").inner_text()
                    page.locator("#wait").dispatch_event("click")
                    expect(page.locator("#turn")).to_have_text(turn)
                    expect(page.locator("#board [aria-disabled='false']")).to_have_count(0)
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                    if ix<2:
                        page.locator("#next").click();expect(page.locator("#mission")).to_have_value(str(ix+1))
                    else:expect(page.locator("#next")).to_be_hidden()
                page.locator("#mission").select_option("0")
                for _ in range(7):
                    if page.locator("#result").is_visible():break
                    page.locator("#wait").click()
                expect(page.locator("#resultTitle")).to_have_text("Mission perdue")
                expect(page.locator("#result")).to_have_attribute("data-state","lost")
                expect(page.locator("#resultText")).to_contain_text("Un bâtiment a pris feu.")
                page.locator("#retry").click();expect(page.locator("#result")).to_be_hidden()
                expect(page.locator("#turn")).to_have_text("0 / 7")
                for action in (16,"wait",7,"wait","refill",18,"wait"):
                    page.locator(f'[data-cell="{action}"]' if isinstance(action,int) else "#"+action).click()
                expect(page.locator("#resultTitle")).to_have_text("Mission perdue")
                expect(page.locator("#resultText")).to_contain_text("Le front n'est pas maîtrisé à temps.")
                expect(page.locator("#houses")).to_have_text("2 / 2")
                page.locator("#retry").click()
                if os.getenv("BRIGADE_SCREENSHOT"):page.screenshot(path=f"/tmp/brigade-{w}.png",full_page=True)
                page.close()
            assert not errors,errors;assert not blocked,blocked
            b.close()
    finally:server.shutdown();t.join()
    print("Brigade : trois victoires, défaite, navigation clavier et tactile, pause/reprise, mouvement réduit et 320/390/430/1280px.")
if __name__=="__main__":main()

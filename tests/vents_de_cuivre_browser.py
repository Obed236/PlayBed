"""Independent actual Chromium tests: all four routes, keyboard/touch, losses, animation."""
from datetime import datetime, timedelta, timezone
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
import os
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright,expect
from sandboxed_chromium import launch
GAME=Path(__file__).resolve().parents[1]/"studio/games/vents-de-cuivre"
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
                page=b.new_page(viewport={"width":w,"height":h},is_mobile=touch,has_touch=touch,reduced_motion="reduce")
                def guard(r):
                    if r.request.url.startswith(base):r.continue_()
                    else:blocked.append(r.request.url);r.abort()
                page.route("**/*",guard);page.on("pageerror",lambda e:errors.append(str(e)))
                page.on("console",lambda msg:errors.append(msg.text) if msg.type=="error" else None)
                assert page.goto(base).status==200
                expect(page.locator("#val0")).to_have_text("1 / 4");expect(page.locator("#val1")).to_have_text("3 / 3")
                expect(page.locator("#position")).to_have_text("Colonne 0 · niveau 1")
                expect(page.locator("#target")).to_have_text("Lettre 1 : 3 · niveau 2")
                guide=page.locator("#objectives-guide")
                guide.locator("summary").focus();page.keyboard.press("Enter")
                assert guide.evaluate("e=>e.open")
                expect(page.locator("#objective-list li")).to_have_count(3)
                expect(page.locator("#objective-list li").nth(1)).to_contain_text("colonne 8, niveau 2")
                expect(page.locator("#objective-list li").last).to_contain_text("colonne 12, niveau 1")
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                page.keyboard.press("Enter");assert not guide.evaluate("e=>e.open")
                expect(page.locator("#preview0")).to_contain_text("Col. 2")
                expect(page.locator("#b2")).to_be_disabled()
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                for el in page.locator("nav button,#reset,#pause,#undo").all():
                    box=el.bounding_box();assert box["width"]>=44 and box["height"]>=44
                    assert el.evaluate("(el)=>el.scrollWidth <= el.clientWidth+1")
                page.keyboard.press("2");expect(page.locator("#position")).to_have_text("Colonne 1 · niveau 1")
                page.keyboard.press("Escape");expect(page.locator("#pause")).to_have_text("Reprendre")
                expect(page.locator("nav button:disabled")).to_have_count(3)
                page.keyboard.press("1");expect(page.locator("#position")).to_have_text("Colonne 1 · niveau 1")
                page.locator("#pause").click()
                page.evaluate("Object.defineProperty(document,'hidden',{value:true,configurable:true});document.dispatchEvent(new Event('visibilitychange'));delete document.hidden")
                expect(page.locator("#pause")).to_have_text("Reprendre")
                page.locator("#reset").click();expect(page.locator("#position")).to_have_text("Colonne 0 · niveau 1")
                for path,reason in (("11","Courrier manqué."),("211312","Terrain dépassé."),("211322","Trop haut pour atterrir.")):
                    page.locator("#reset").click()
                    for k in path:page.keyboard.press(k)
                    expect(page.locator("#etat")).to_contain_text(reason)
                    expect(page.locator("#etat")).to_have_class("lost");expect(page.locator("#next")).to_be_hidden()
                    expect(page.locator("nav button:disabled")).to_have_count(3)
                    expect(page.locator("#undo")).to_be_focused()
                    page.locator("#undo").click();expect(page.locator("#etat")).not_to_have_class("lost")
                page.locator("#reset").click()
                for ix,path in enumerate(("21133222","113222223","1121333","1113323")):
                    expect(page.locator("#val0")).to_have_text(f"{ix+1} / 4")
                    for k in path:
                        if touch:page.locator("#b"+str(int(k)-1)).tap()
                        else:page.keyboard.press(k)
                    expect(page.locator("#etat")).to_contain_text("Livraison réussie !")
                    expect(page.locator("#etat")).to_have_class("won")
                    expect(page.locator("#position")).to_have_text("Colonne 12 · niveau 1")
                    expect(page.locator("#val2")).to_have_text("2 / 2")
                    expect(page.locator("#next")).to_be_visible()
                    expect(page.locator("#next")).to_be_focused()
                    expect(page.locator("#objective-list li").first).to_contain_text("récupérée")
                    expect(page.locator("#objective-list li").last).to_contain_text("atteinte")
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                    page.locator("#next").click()
                    expect(page.locator("#b1")).to_be_focused()
                    expect(page.locator("#objective-list li").first).to_contain_text("à récupérer")
                expect(page.locator("#val0")).to_have_text("1 / 4")
                if os.getenv("VENTS_SCREENSHOT"):page.screenshot(path=f"/tmp/vents-{w}.png",full_page=True)
                page.close()
            page=b.new_page(viewport={"width":390,"height":844},reduced_motion="no-preference")
            # Test the real canvas rendering against virtual animation time,
            # not host scheduling jitter (the four gameplay cases use real input).
            origin_time=datetime.now(timezone.utc)
            page.clock.install(time=origin_time)
            page.goto(base)
            page.clock.pause_at(origin_time+timedelta(seconds=30))
            before=page.locator("canvas").evaluate("(el)=>el.toDataURL()")
            page.locator("#b1").dispatch_event("click");page.clock.run_for(100)
            during=page.locator("canvas").evaluate("(el)=>el.toDataURL()");assert during!=before
            page.clock.run_for(350);after=page.locator("canvas").evaluate("(el)=>el.toDataURL()");assert during!=after
            page.emulate_media(reduced_motion="reduce")
            page.locator("#b0").dispatch_event("click")
            instant=page.locator("canvas").evaluate("(el)=>el.toDataURL()")
            page.clock.run_for(350);assert instant==page.locator("canvas").evaluate("(el)=>el.toDataURL()")
            page.close();assert not errors,errors;assert not blocked,blocked
            b.close()
    finally:server.shutdown();t.join()
    print("Vents : quatre victoires, trois défaites, annulation, pause, mouvement réduit, clavier/tactile 320/390/430/1280px.")
if __name__=="__main__":main()

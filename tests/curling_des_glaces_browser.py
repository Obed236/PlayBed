"""Actual local Chromium at four layouts, local match and robot, animation."""
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
import os
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright,expect
from sandboxed_chromium import launch
GAME=Path(__file__).resolve().parents[1]/"studio/games/curling-des-glaces"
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
                expect(page.locator("#turn")).to_have_text("Tour : Toi")
                expect(page.locator("#projection")).to_contain_text("17,7 m")
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                for el in page.locator("button:visible,select,input").all():
                    box=el.bounding_box();assert box["width"]>=44 and box["height"]>=44,(w,box)
                    assert el.evaluate("(el)=>el.scrollWidth <= el.clientWidth+1")
                page.locator("#sweep").select_option("1");expect(page.locator("#projection")).not_to_contain_text("17,7 m")
                page.locator("#sweep").select_option("0")
                expect(page.locator("#aim")).to_have_attribute("aria-valuetext","Centre")
                expect(page.locator("#power")).to_have_attribute("aria-valuetext","7 sur 10")
                page.keyboard.press("Escape");expect(page.locator("#pause")).to_have_text("Reprendre");expect(page.locator("#pause")).to_have_attribute("aria-pressed","true");expect(page.locator("#shoot")).to_be_disabled()
                page.locator("#pause").click()
                # Real solo round, robot automatically takes its turn and is not manually playable.
                page.locator("#shoot").tap() if touch else page.locator("#shoot").click()
                expect(page.locator("#redShots")).to_have_text("3 pierres")
                expect(page.locator("#yellowShots")).to_have_text("3 pierres",timeout=12000)
                expect(page.locator("#turn")).to_have_text("Tour : Toi",timeout=12000)
                page.locator(".stone-details summary").click()
                expect(page.locator("#stones")).to_contain_text("du centre")
                expect(page.locator("#stones")).to_contain_text("m")
                page.locator(".stone-details summary").click()
                if os.getenv("CURLING_SCREENSHOT"):page.screenshot(path=f"/tmp/curling-{w}.png",full_page=True)
                page.locator("#mode").select_option("local")
                expect(page.locator("#turn")).to_have_text("Tour : Rouge")
                for e in range(3):
                    expect(page.locator("#end")).to_have_text(f"{e+1} / 3")
                    for n in range(8):
                        expect(page.locator("#turn")).to_have_text("Tour : "+("Rouge" if n%2==0 else "Jaune"))
                        power=page.locator("#power");power.press("Home")
                        if n%2==0:
                            for _ in range(6):power.press("ArrowRight")
                        if touch:page.locator("#shoot").tap()
                        else:page.locator("#shoot").press("Enter")
                    expect(page.locator("#result")).to_be_visible()
                    expect(page.locator("#redScore")).to_have_text(str(4*(e+1)))
                    expect(page.locator("#yellowScore")).to_have_text("0")
                    expect(page.locator("#shoot")).to_be_disabled()
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                    if e<2:
                        expect(page.locator("#resultTitle")).to_have_text("Manche terminée")
                        page.locator("#next").click()
                    else:
                        expect(page.locator("#resultTitle")).to_have_text("Victoire : Rouge")
                        expect(page.locator("#retry")).to_be_visible()
                page.locator("#retry").click();expect(page.locator("#redScore")).to_have_text("0")
                if w==320:
                    # Three blank ends produce a local draw, retaining the
                    # hammer. No hidden control can advance a finished match.
                    page.locator("#power").press("Home")
                    for e in range(3):
                        for n in range(8):
                            page.locator("#shoot").tap()
                        expect(page.locator("#redScore")).to_have_text("0")
                        expect(page.locator("#yellowScore")).to_have_text("0")
                        expect(page.locator("#hammer")).to_have_text("Dernier : Jaune")
                        if e<2:page.locator("#next").click()
                    expect(page.locator("#resultTitle")).to_have_text("Match nul")
                    page.locator("#next").dispatch_event("click")
                    expect(page.locator("#end")).to_have_text("3 / 3")
                    expect(page.locator("#shoot")).to_be_disabled()
                    page.locator("#retry").click()
                    expect(page.locator("#end")).to_have_text("1 / 3")
                page.close()
            page=b.new_page(viewport={"width":390,"height":844},reduced_motion="no-preference")
            page.route("**/*",guard);page.on("pageerror",lambda e:errors.append(str(e)))
            page.on("console",lambda msg:errors.append(msg.text) if msg.type=="error" else None)
            page.goto(base);page.locator("#mode").select_option("local")
            before=page.locator("canvas").evaluate("(el)=>el.toDataURL()")
            page.locator("#shoot").click();page.wait_for_timeout(200)
            during=page.locator("canvas").evaluate("(el)=>el.toDataURL()");assert during!=before
            expect(page.locator("#shoot")).to_be_disabled()
            expect(page.locator("#redShots")).to_have_text("4 pierres")
            # Pause is a true suspension: no jump to the final position, no
            # counter change, no extra turn. Resume finishes this very throw.
            page.keyboard.press("Escape")
            expect(page.locator("#turn")).to_have_text("Partie en pause")
            frozen=page.locator("canvas").evaluate("(el)=>el.toDataURL()")
            page.wait_for_timeout(500)
            assert frozen==page.locator("canvas").evaluate("(el)=>el.toDataURL()")
            expect(page.locator("#redShots")).to_have_text("4 pierres")
            expect(page.locator("#yellowShots")).to_have_text("4 pierres")
            page.locator("#pause").click()
            expect(page.locator("#turn")).to_have_text("Tour : Jaune",timeout=5000)
            end=page.locator("canvas").evaluate("(el)=>el.toDataURL()")
            assert end!=frozen
            expect(page.locator("#redShots")).to_have_text("3 pierres")
            expect(page.locator("#yellowShots")).to_have_text("4 pierres")
            expect(page.locator("#shoot")).to_be_enabled()
            # Visibility pause also freezes the same trajectory, then resume.
            page.locator("#shoot").click()
            page.wait_for_timeout(150)
            page.evaluate("Object.defineProperty(document,'hidden',{value:true,configurable:true});document.dispatchEvent(new Event('visibilitychange'));delete document.hidden")
            expect(page.locator("#pause")).to_have_text("Reprendre")
            hiddenFrame=page.locator("canvas").evaluate("(el)=>el.toDataURL()")
            page.wait_for_timeout(350)
            assert hiddenFrame==page.locator("canvas").evaluate("(el)=>el.toDataURL()")
            expect(page.locator("#yellowShots")).to_have_text("4 pierres")
            page.locator("#pause").click()
            expect(page.locator("#turn")).to_have_text("Tour : Rouge",timeout=5000)
            expect(page.locator("#yellowShots")).to_have_text("3 pierres")
            page.emulate_media(reduced_motion="reduce");page.locator("#shoot").click()
            instant=page.locator("canvas").evaluate("(el)=>el.toDataURL()");page.wait_for_timeout(250)
            assert instant==page.locator("canvas").evaluate("(el)=>el.toDataURL()")
            # Reset during an animated human shot cancels the forecast and
            # pending robot; no old timer is allowed to fire into the new game.
            page.emulate_media(reduced_motion="no-preference")
            page.locator("#mode").select_option("solo")
            page.locator("#shoot").click();page.wait_for_timeout(120)
            page.locator("#reset").click();page.wait_for_timeout(1400)
            expect(page.locator("#redShots")).to_have_text("4 pierres")
            expect(page.locator("#yellowShots")).to_have_text("4 pierres")
            expect(page.locator("#turn")).to_have_text("Tour : Toi")
            # Pause synchronously just before the robot timer can fire;
            # dispatching the human shoot button while paused must do nothing.
            page.emulate_media(reduced_motion="reduce")
            page.evaluate("document.getElementById('shoot').click();document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape'}))")
            expect(page.locator("#pause")).to_have_text("Reprendre")
            page.locator("#shoot").dispatch_event("click")
            page.wait_for_timeout(350)
            expect(page.locator("#redShots")).to_have_text("3 pierres")
            expect(page.locator("#yellowShots")).to_have_text("4 pierres")
            page.locator("#pause").click()
            expect(page.locator("#turn")).to_have_text("Tour : Toi",timeout=12000)
            expect(page.locator("#yellowShots")).to_have_text("3 pierres")
            # Finish all three real solo ends with the actual scheduled robot.
            for e in range(3):
                expect(page.locator("#end")).to_have_text(f"{e+1} / 3")
                for _ in range(5):
                    expect(page.locator("#shoot:enabled, #result:not([hidden])").first).to_be_visible(timeout=12000)
                    if page.locator("#result").is_visible(): break
                    page.locator("#shoot").click()
                expect(page.locator("#result")).to_be_visible(timeout=12000)
                expect(page.locator("#redShots")).to_have_text("0 pierres")
                expect(page.locator("#yellowShots")).to_have_text("0 pierres")
                if e<2:
                    expect(page.locator("#resultTitle")).to_have_text("Manche terminée")
                    page.locator("#next").click()
                else:
                    expect(page.locator("#resultTitle")).to_have_text(__import__("re").compile("Victoire|Défaite|Match nul"))
                    expect(page.locator("#retry")).to_be_visible()
            page.close();assert not errors,errors;assert not blocked,blocked;b.close()
    finally:server.shutdown();t.join()
    print("Curling : robot solo, duel local trois manches, scores et victoire, pause, mouvement réduit, clavier/tactile 320/390/430/1280px.")
if __name__=="__main__":main()

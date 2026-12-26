"""Actual quarantined entrypoint, Chromium sandbox explicitly enabled, local HTTP only."""
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
import os,math
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
from sandboxed_chromium import launch
GAME=Path(__file__).resolve().parents[1]/"studio/games/safari-des-cimes"
ALBUM=[1,3,2,3,1,2]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*_): pass
    def do_GET(self):
        if self.path=="/favicon.ico":self.send_response(204);self.end_headers();return
        super().do_GET()
def birds(t,mode="expedition"):
    u=t*(1.35 if mode=="expedition" else 1)
    return [(math.floor(420+310*math.sin(u*.022*n+n*2)+.5),math.floor(180+101*math.cos(u*.037+n*2.7)+.5)) for n in (1,2,3)]
def check(browser,origin,width,height):
    touch=width<700
    page=browser.new_page(viewport={"width":width,"height":height},is_mobile=touch,has_touch=touch,
                          reduced_motion="reduce" if width==320 else "no-preference")
    errors=[];blocked=[]
    page.on("pageerror",lambda e: errors.append(str(e)))
    page.on("console",lambda msg:errors.append(msg.text) if msg.type=="error" else None)
    def guard(route):
        if urlsplit(route.request.url).netloc==urlsplit(origin).netloc:route.continue_()
        else:blocked.append(route.request.url);route.abort()
    page.route("**/*",guard);page.goto(origin)
    expect(page.get_by_role("heading",name="Safari des cimes")).to_be_visible()
    def press(a):
        b=page.locator("#"+a);expect(b).to_be_enabled()
        if touch:b.tap()
        else:b.focus();page.keyboard.press("Enter")
    def check_layout():
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        for b in page.locator("button:visible").all():
            z=b.bounding_box();assert z["width"]>=44 and z["height"]>=44,(width,b.inner_text(),z)
    def aim(x,y):
        canvas=page.locator("#view");b=canvas.bounding_box()
        if touch:canvas.tap(position={"x":b["width"]*x/840,"y":b["height"]*y/360})
        else:canvas.click(position={"x":b["width"]*x/840,"y":b["height"]*y/360})
    def photo():
        if touch:press("b0")
        else:page.locator("#view").focus();page.keyboard.press("Enter")
    check_layout();expect(page.locator("#mode")).to_have_value("expedition")
    page.locator("#step").check();press("go")
    expect(page.locator("#b1")).to_be_enabled()
    aim(*birds(0)[0]);expect(page.locator("#legende")).to_contain_text("Cadrage prêt")
    photo();expect(page.locator("#val0")).to_have_text("1 / 6")
    # Expedition's next photo is crowded until time advances.
    aim(*birds(10)[2]);expect(page.locator("#legende")).to_contain_text("Autre oiseau")
    expect(page.locator("#etat")).to_contain_text("Dans le cadre : oiseau 1")
    photo();expect(page.locator("#val0")).to_have_text("1 / 6")
    expect(page.locator("#val1")).to_have_text("7 / 9")
    expect(page.locator("#etat")).to_contain_text("autre oiseau")
    press("reset");press("go")
    t=0
    for i,n in enumerate(ALBUM):
        # Wait until this species is isolated according to independent oracle.
        while True:
            p=birds(t)[n-1]
            if not any(j!=n-1 and abs(o[0]-p[0])<=80 and abs(o[1]-p[1])<=56 for j,o in enumerate(birds(t))):break
            press("b1");t+=1
        aim(*p)
        expect(page.locator("#legende")).to_contain_text("Cadrage prêt")
        photo()
        expect(page.locator("#val0")).to_have_text(f"{i+1} / 6")
        t+=10
    expect(page.locator("#etat")).to_contain_text("Victoire")
    expect(page.locator("#etat")).to_contain_text("Album complet")
    expect(page.locator("#val1")).to_have_text("3 / 9")
    assert page.locator("#portrait0").evaluate("(e)=>e.getContext('2d').getImageData(40,28,1,1).data[3]") == 255
    expect(page.locator("#b0")).to_be_disabled()
    expect(page.locator("#go")).to_be_focused()
    if width==320:page.screenshot(path="/tmp/safari-320.png",full_page=True)
    press("reset");assert page.locator("#portrait0").evaluate("(e)=>e.getContext('2d').getImageData(40,28,1,1).data[3]") == 0
    page.locator("#mode").select_option("balade")
    press("go")
    for i in range(6):
        aim(80,304);photo()
    expect(page.locator("#etat")).to_contain_text("Défaite")
    expect(page.locator("#val1")).to_have_text("3 / 9")
    expect(page.locator("#b0")).to_be_disabled()
    press("reset");press("go")
    for n in ALBUM[:4]:aim(*birds(0,"balade")[n-1]);photo()
    for _ in range(5):aim(80,304);photo()
    expect(page.locator("#val0")).to_have_text("4 / 6")
    expect(page.locator("#val1")).to_have_text("0 / 9")
    expect(page.locator("#etat")).to_contain_text("Victoire ! Défi réussi")
    expect(page.locator("#b0")).to_be_disabled()
    press("reset");press("go")
    # Real keyboard aiming, no camera. Move to left then right, verify delta.
    page.locator("#view").focus();before=page.locator("#legende").inner_text()
    page.keyboard.press("ArrowRight");assert page.locator("#legende").inner_text()!=before
    page.keyboard.press("ArrowLeft");expect(page.locator("#legende")).to_have_text(before)
    page.keyboard.press("Escape")
    expect(page.locator("#go")).to_have_text("Commencer")
    expect(page.locator("#b0")).to_be_disabled()
    page.locator("#step").uncheck();press("go")
    before=page.locator("#legende").inner_text()
    moving_status=page.locator("#etat").inner_text()
    page.wait_for_timeout(250);assert page.locator("#legende").inner_text()!=before
    expect(page.locator("#etat")).to_have_text(moving_status)
    check_layout()
    press("go");frozen=page.locator("#legende").inner_text()
    page.wait_for_timeout(180);expect(page.locator("#legende")).to_have_text(frozen)
    expect(page.locator("#go")).to_have_text("Reprendre")
    expect(page.locator("#b0")).to_be_disabled()
    check_layout()
    assert not errors,errors
    assert not blocked,blocked
    page.close();print(f"{width}x{height}: exposition, exclusion, album 6/9, défaite, clavier/tactile, pause et reprise, CSP OK",flush=True)
if __name__=="__main__":
    server=ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=str(GAME)))
    Thread(target=server.serve_forever,daemon=True).start()
    try:
        with sync_playwright() as p:
            b=launch(p)
            for width,height in [(320,680),(390,844),(430,932),(1280,900)]:check(b,f"http://127.0.0.1:{server.server_port}/",width,height)
            b.close()
    finally:server.shutdown()

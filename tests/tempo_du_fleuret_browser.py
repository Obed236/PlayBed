"""Actual candidate entrypoint, deterministic RNG fixture, no external traffic."""
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
import os
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
from sandboxed_chromium import launch
GAME=Path(__file__).resolve().parents[1]/"studio/games/tempo-du-fleuret"
ACTIONS=["avance","retrait","fente","parade","feinte"]
WIN=["fente","fente","avance","fente","fente","avance","parade","fente","avance","parade","fente","avance","fente","parade"]
LOST=["parade","avance","feinte","feinte","retrait","avance","parade","feinte","parade","feinte","avance","feinte","parade","retrait","parade","feinte","fente","retrait","avance","avance","feinte","parade","feinte","feinte"]
DRAW=["fente","avance","avance","feinte","parade","fente","avance","fente","feinte","retrait","parade","avance","fente","avance","feinte","retrait","avance","parade","feinte","fente","retrait","fente","parade","avance"]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*_): pass
    def do_GET(self):
        if self.path=="/favicon.ico":self.send_response(204);self.end_headers();return
        super().do_GET()
def check(browser,origin,width,height):
    touch=width<700
    page=browser.new_page(viewport={"width":width,"height":height},is_mobile=touch,has_touch=touch,
                          reduced_motion="reduce" if width==430 else "no-preference")
    errors=[];blocked=[]
    page.on("pageerror",lambda e: errors.append(str(e)))
    page.on("console",lambda msg:errors.append(msg.text) if msg.type=="error" else None)
    def guard(route):
        if urlsplit(route.request.url).netloc==urlsplit(origin).netloc:route.continue_()
        else:blocked.append(route.request.url);route.abort()
    page.route("**/*",guard)
    page.add_init_script("""window.testSeed=4938268;Math.random=()=>window.testSeed/4294967296;
    window.animations=0;const native=Element.prototype.animate;Element.prototype.animate=function(...args){window.animations++;return native.apply(this,args);};""")
    page.goto(origin)
    expect(page.get_by_role("heading",name="Tempo du fleuret")).to_be_visible()
    expect(page.locator("#score0")).to_have_text("0")
    def press(a):
        b=page.locator("#"+a)
        expect(b).to_be_enabled()
        if touch:b.tap()
        elif a in ACTIONS:page.keyboard.press(str(ACTIONS.index(a)+1))
        else:b.focus();page.keyboard.press("Enter")
    def check_layout():
        assert page.evaluate("innerWidth")==width and page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        for b in page.locator("button:visible").all():
            z=b.bounding_box();assert z["width"]>=44 and z["height"]>=44,(width,b.inner_text(),z)
    check_layout()
    if os.getenv("FLEURET_SCREENSHOT"):page.screenshot(path=f"/tmp/fleuret-{width}-ready.png",full_page=True)
    labels={"avance":"Avancer","retrait":"Reculer","fente":"Fente","parade":"Parade","feinte":"Feinte"}
    for a in WIN:
        press(a)
        expect(page.locator("#human-last")).to_have_text(labels[a])
        expect(page.locator("#info")).to_contain_text("Adversaire : ")
        assert page.locator("#robot-last").inner_text() in labels.values()
        assert page.locator("#piste").get_attribute("data-distance")==page.locator("#distance-meter").get_attribute("data-distance")
        assert page.locator("#piste .body").evaluate_all("els=>els.every(e=>e.getAnimations().length<=1)")

    expect(page.locator("#result")).to_have_attribute("data-state","won")
    expect(page.locator("#info")).to_contain_text("Victoire")
    expect(page.locator("#result-title")).to_contain_text("Victoire")
    expect(page.locator("#score0")).to_have_text("5")
    expect(page.locator("#score1")).to_have_text("0")
    expect(page.locator("#round")).to_have_text("14 / 24")
    expect(page.locator("#restart")).to_be_focused()
    expect(page.locator(".commands button:enabled")).to_have_count(0)
    page.keyboard.press("1")
    expect(page.locator("#score0")).to_have_text("5")
    assert page.evaluate("window.animations")==(0 if width==430 else 28)
    check_layout()
    if os.getenv("FLEURET_SCREENSHOT"):page.screenshot(path=f"/tmp/fleuret-{width}-won.png",full_page=True)
    page.evaluate("window.testSeed=0")
    press("restart")
    expect(page.locator("#score0")).to_have_text("0")
    assert page.locator("#piste .body").evaluate_all("els=>els.every(e=>e.getAnimations().length===0)")
    for a in LOST:press(a)
    expect(page.locator("#result")).to_have_attribute("data-state","lost")
    expect(page.locator("#score0")).to_have_text("2")
    expect(page.locator("#score1")).to_have_text("3")
    page.evaluate("window.testSeed=3703701")
    press("restart")
    for a in DRAW:press(a)
    expect(page.locator("#result")).to_have_attribute("data-state","draw")
    expect(page.locator("#score0")).to_have_text("3")
    expect(page.locator("#score1")).to_have_text("3")
    expect(page.locator("#round")).to_have_text("24 / 24")
    press("restart")
    expect(page.locator("#round")).to_have_text("1 / 24")
    if width!=430:
        press("avance");page.emulate_media(reduced_motion="reduce");page.wait_for_timeout(70)
        assert page.locator("#piste .body").evaluate_all("els=>els.every(e=>e.getAnimations().length===0)")
        count=page.evaluate("window.animations");press("parade");assert page.evaluate("window.animations")==count
    else:assert page.evaluate("window.animations")==0
    press("restart");expect(page.locator("#human-last")).to_have_text("En garde")
    assert not errors,errors
    assert not blocked,blocked
    page.close();print(f"{width}x{height}: victoire à 5, défaite par limite, égalité, touches bloquées après fin, clavier/tactile, CSP, motion OK",flush=True)
if __name__=="__main__":
    server=ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=str(GAME)))
    Thread(target=server.serve_forever,daemon=True).start()
    try:
        with sync_playwright() as p:
            b=launch(p)
            for width,height in [(320,680),(390,844),(430,932),(1280,900)]:check(b,f"http://127.0.0.1:{server.server_port}/",width,height)
            b.close()
    finally:server.shutdown();server.server_close()

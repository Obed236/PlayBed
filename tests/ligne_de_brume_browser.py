"""Browser integration for trusted first-party fishing game; all traffic is local."""
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
import os
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
GAME=Path(__file__).resolve().parents[1]/"studio/games/ligne-de-brume"

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*_):pass
    def do_GET(self):
        if self.path=="/favicon.ico":self.send_response(204);self.end_headers();return
        super().do_GET()

def press(page,selector,touch):
    button=page.locator(selector)
    if touch:button.tap()
    else:button.click()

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
    page.add_init_script("""window.fishY=[];const ellipse=CanvasRenderingContext2D.prototype.ellipse;
    CanvasRenderingContext2D.prototype.ellipse=function(x,y,...args){window.fishY.push(y);return ellipse.call(this,x,y,...args);};""")
    page.goto(origin)
    expect(page.get_by_role("heading",name="Ligne de brume")).to_be_visible()
    expect(page.locator("#result")).to_have_attribute("data-state","ready")
    expect(page.locator("#s0")).to_have_text("0 / 3")
    expect(page.locator("#s1")).to_have_text("50")
    expect(page.locator("#s2")).to_have_text("18 m")
    assert page.locator("#step").is_checked()==reduced
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    for ident in ("#b0","#b1","#b2","#start","#reset"):
        box=page.locator(ident).bounding_box();assert box["width"]>=44 and box["height"]>=44
    assert page.locator("#gauge").get_attribute("aria-valuetext")=="50, zone sûre de 10 à 90"
    # Real-time mode, persistent touch control, pause via actual key.
    page.locator("#step").uncheck()
    press(page,"#start",touch)
    expect(page.locator("#start")).to_have_text("Pause")
    expect(page.locator("#step")).to_be_disabled()
    press(page,"#b0",touch)
    expect(page.locator("#b0")).to_have_attribute("aria-pressed","true")
    expect(page.locator("#s2")).not_to_have_text("18 m")
    page.keyboard.press("Escape")
    expect(page.locator("#start")).to_have_text("Reprendre")
    expect(page.locator("#result")).to_have_attribute("data-state","paused")
    paused=(page.locator("#s2").inner_text(),page.locator("#s1").inner_text())
    page.wait_for_timeout(550)
    assert paused==(page.locator("#s2").inner_text(),page.locator("#s1").inner_text())
    press(page,"#start",touch)
    expect(page.locator("#s2")).not_to_have_text(paused[0])
    # Simulate the documented visibility event without creating a real inactive tab.
    page.evaluate("""()=>{Object.defineProperty(document,'hidden',{configurable:true,value:true});
    document.dispatchEvent(new Event('visibilitychange'));}""")
    expect(page.locator("#result")).to_have_attribute("data-state","paused")
    paused=(page.locator("#s2").inner_text(),page.locator("#s1").inner_text())
    page.wait_for_timeout(350)
    assert paused==(page.locator("#s2").inner_text(),page.locator("#s1").inner_text())
    page.evaluate("delete document.hidden")
    press(page,"#reset",touch)
    expect(page.locator("#s2")).to_have_text("18 m")
    page.locator("#step").check()
    # Step mode: a single command advances exactly one tick, never schedules more.
    press(page,"#start",touch)
    press(page,"#b0",touch)
    expect(page.locator("#s2")).to_have_text("17 m")
    expect(page.locator("#s1")).to_have_text("58")
    expect(page.locator("#info")).to_contain_text("Tension 58")
    page.wait_for_timeout(300)
    expect(page.locator("#s2")).to_have_text("17 m")
    page.keyboard.press("Control+1")
    expect(page.locator("#s2")).to_have_text("17 m")
    press(page,"#reset",touch)
    # Lose one fish through slack and the next through too much tension.
    for key in ["3","1"]:
        press(page,"#start",touch)
        page.locator("#start").focus()
        for _ in range(16):
            if page.locator("#b0").is_disabled():break
            page.keyboard.press(key)
    expect(page.locator("#result")).to_have_attribute("data-state","lost")
    expect(page.locator("#loss")).to_have_text("2 / 2")
    expect(page.locator("#info")).to_contain_text("Partie perdue")
    expect(page.locator("#b1")).to_be_disabled()
    page.keyboard.press("1")
    expect(page.locator("#loss")).to_have_text("2 / 2")
    press(page,"#start",touch) # Replay starts a fresh game directly.
    expect(page.locator("#result")).to_have_attribute("data-state","active")
    expect(page.locator("#loss")).to_have_text("0 / 2")
    # Win all three. Every action is a real key event, not an injected state.
    for i in range(3):
        if i:press(page,"#start",touch)
        page.locator("#start").focus()
        for _ in range(250):
            if page.locator("#b0").is_disabled():break
            tension=int(page.locator("#s1").inner_text())
            page.keyboard.press("3" if tension>=68 else "1")
        expect(page.locator("#s0")).to_have_text(f"{i+1} / 3")
    expect(page.locator("#result")).to_have_attribute("data-state","won")
    expect(page.locator("#info")).to_contain_text("Victoire")
    expect(page.locator("#loss")).to_have_text("0 / 2")
    expect(page.locator("#b0")).to_be_disabled()
    if reduced:assert page.evaluate("new Set(window.fishY).size")==1
    else:assert page.evaluate("new Set(window.fishY).size")>1
    press(page,"#reset",touch)
    expect(page.locator("#s2")).to_have_text("18 m")
    expect(page.locator("#s1")).to_have_text("50")
    expect(page.locator("#result")).to_have_attribute("data-state","ready")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert not errors,errors;assert not blocked,blocked
    if os.getenv("LIGNE_SCREENSHOT"):page.screenshot(path=f"/tmp/ligne-{width}.png",full_page=True)
    page.close()
    print(f"Ligne de brume {width}x{height}: pause réelle, pas à pas, 2 pertes, victoire, reprise, {'mouvement réduit' if reduced else 'animation'} OK",flush=True)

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

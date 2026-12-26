"""Browser integration for original rope game; test genuine input and no network."""
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
import os
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
GAME=Path(__file__).resolve().parents[1]/"studio/games/elan-de-corde"
PATHS=[
 "coast right release catch coast left release coast coast coast",
 "right coast release catch left right release catch coast left release coast coast coast",
 "coast right release catch left right coast release catch coast right coast release catch right release coast coast"
]
LIMITS=[24,34,45]
KEYS={"left":"ArrowLeft","right":"ArrowRight","release":"r","catch":"a"}
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*_):pass
    def do_GET(self):
        if self.path=="/favicon.ico":self.send_response(204);self.end_headers();return
        super().do_GET()

def press(page,action,touch):
    button=page.locator("#"+action)
    expect(button).to_be_enabled()
    if touch:button.tap()
    elif action in KEYS:page.keyboard.press(KEYS[action])
    else:button.focus();page.keyboard.press("Enter")

def check(browser,origin,width,height,reduced):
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
    page.add_init_script("""window.rafCalls=0;const nativeRaf=requestAnimationFrame;
    window.requestAnimationFrame=function(fn){window.rafCalls++;return nativeRaf(fn)};""")
    page.goto(origin)
    expect(page.get_by_role("heading",name="Élan de corde")).to_be_visible()
    expect(page.locator("#scene")).to_be_visible()
    expect(page.locator("#release")).to_be_disabled()
    expect(page.locator("#catch")).to_be_disabled()
    expect(page.locator("#remaining")).to_have_text("24")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    for ident in ("#left","#coast","#right","#release","#catch","#reset"):
        box=page.locator(ident).bounding_box();assert box["width"]>=44 and box["height"]>=44
        assert page.locator(ident).evaluate("(e)=>e.scrollWidth<=e.clientWidth+1")
    page.keyboard.press("r");page.keyboard.press("a")
    expect(page.locator("#remaining")).to_have_text("24")
    page.keyboard.press("Control+ArrowLeft")
    expect(page.locator("#remaining")).to_have_text("24")
    for i,solution in enumerate(PATHS):
        expect(page.locator("#level")).to_have_value(str(i))
        expect(page.locator("#anchor")).to_have_text(f"1/{i+2}")
        expect(page.locator("#remaining")).to_have_text(str(LIMITS[i]))
        catches=0
        for action in solution.split():
            if action=="catch":
                expect(page.locator("#cue")).to_contain_text("À portée")
                expect(page.locator("#visual-desc")).to_contain_text("Accrochage possible")
            press(page,action,touch)
            if action=="catch":
                catches+=1;expect(page.locator("#anchor")).to_have_text(f"{catches+1}/{i+2}")
        expect(page.locator("#result")).to_have_attribute("data-state","won")
        expect(page.locator("#info")).to_contain_text("Victoire")
        expect(page.locator("#remaining")).to_have_text(str(LIMITS[i]-len(solution.split())))
        expect(page.locator(".impulses button:enabled")).to_have_count(0)
        expect(page.locator(".rope-actions button:enabled")).to_have_count(0)
        page.keyboard.press("r")
        expect(page.locator("#result")).to_have_attribute("data-state","won")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        if i<len(PATHS)-1:page.locator("#next").click()
        else:expect(page.locator("#next")).not_to_be_visible()
    # Real loss from exhausting the budget while still on the rope.
    page.locator("#level").select_option("0")
    for _ in range(24):press(page,"coast",touch)
    expect(page.locator("#result")).to_have_attribute("data-state","lost")
    expect(page.locator("#remaining")).to_have_text("0")
    expect(page.locator("#info")).to_contain_text("L'élan est épuisé")
    page.locator("#reset").click()
    expect(page.locator("#remaining")).to_have_text("24")
    expect(page.locator("#anchor")).to_have_text("1/2")
    expect(page.locator("#result")).to_have_attribute("data-state","playing")
    # Miss the catch by flying without grabbing the next rope.
    for a in ["coast","right","release"]:press(page,a,touch)
    for _ in range(20):
        if page.locator("#coast").is_disabled():break
        press(page,"coast",touch)
    expect(page.locator("#result")).to_have_attribute("data-state","lost")
    expect(page.locator("#info")).to_contain_text("Mission perdue")
    # Projection is also available as concise text, not solely a dashed path.
    page.locator("#reset").click()
    press(page,"coast",touch);press(page,"right",touch)
    page.get_by_text("Repères de position",exact=True).click()
    expect(page.locator("#forecast-help")).to_contain_text("accrochage prévu dans 1 coup")
    page.get_by_text("Repères de position",exact=True).click()
    if not reduced:
        # Rapid consecutive inputs must keep the actual rope length near 70,
        # not interpolate a chord through the anchor as the old animation did.
        page.locator("#reset").click();page.locator("#coast").focus();page.keyboard.press("Enter")
        page.wait_for_timeout(35);page.keyboard.press("ArrowRight");page.wait_for_timeout(40)
        radius=page.locator("#rope").evaluate("e=>Math.hypot(+e.getAttribute('x2')- +e.getAttribute('x1'),+e.getAttribute('y2')- +e.getAttribute('y1'))")
        assert abs(radius-70)<1.5,radius
    # The third course permits a negative x. Neither that valid swing nor a
    # terminal westward fall may disappear behind the map's clipping edge.
    page.locator("#level").select_option("2")
    def inside_player(x,y):
        expect(page.locator("#player")).to_have_attribute("transform",f"translate({x} {y})")
        left,top,w,h=map(float,page.locator("#scene").get_attribute("viewBox").split())
        assert left+12<=x<=left+w-12 and top+12<=y<=top+h-12,(left,top,x,y)
    for a in ["coast","right","left","left","left","left"]:press(page,a,touch)
    inside_player(-3,48)
    page.locator("#reset").click()
    for a in ["coast","coast","left","left","left","release","coast"]:press(page,a,touch)
    expect(page.locator("#result")).to_have_attribute("data-state","lost")
    inside_player(-32,70)
    page.locator("#level").select_option("0")
    for a in ["coast","left","release"]+["coast"]*6:press(page,a,touch)
    expect(page.locator("#result")).to_have_attribute("data-state","lost")
    inside_player(186,275)
    if reduced:assert page.evaluate("window.rafCalls")==0
    else:assert page.evaluate("window.rafCalls")>0
    page.locator("#reset").click()
    expect(page.locator("#remaining")).to_have_text("24")
    expect(page.locator("#scene #player")).to_have_attribute("transform","translate(36 81)")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert not errors,errors;assert not blocked,blocked
    if os.getenv("ELAN_SCREENSHOT"):page.screenshot(path=f"/tmp/elan-{width}.png",full_page=True)
    page.close()
    print(f"Élan {width}x{height}: 3 victoires, ancrages, défaites, caméra, prévision, reset, clavier/tactile, {'mouvement réduit' if reduced else 'animation'} OK",flush=True)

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

"""Browser integration for original finite-urn mining strategy, no external traffic."""
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
import os
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
GAME=Path(__file__).resolve().parents[1]/"studio/games/la-veine-bleue"
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*_):pass
    def do_GET(self):
        if self.path=="/favicon.ico":self.send_response(204);self.end_headers();return
        super().do_GET()

def press(page,ident,touch):
    button=page.locator("#"+ident)
    if touch:button.tap()
    elif ident in ("b0","b1","b2"):page.keyboard.press(str(int(ident[-1])+1))
    else:button.click()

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
    # Test-only fixed draws, never a production game setting.
    page.add_init_script("""window.drawValue=0;Math.random=()=>window.drawValue;
    window.animationCalls=0;const nativeAnimate=Element.prototype.animate;
    Element.prototype.animate=function(...args){window.animationCalls++;return nativeAnimate.apply(this,args);};""")
    page.goto(origin)
    expect(page.get_by_role("heading",name="La Veine bleue")).to_be_visible()
    expect(page.locator("#val0")).to_have_text("1 / 3")
    expect(page.locator("#val2")).to_have_text("0 / 30")
    expect(page.locator("#b1")).to_be_disabled()
    expect(page.locator("#b2")).to_be_disabled()
    expect(page.locator("#probability")).to_contain_text("3 / 13")
    for ident in ("#b0","#b1","#b2","#reset"):
        box=page.locator(ident).bounding_box();assert box["width"]>=44 and box["height"]>=44
        assert page.locator(ident).evaluate("(e)=>e.scrollWidth<=e.clientWidth+1")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.keyboard.press("Control+1")
    expect(page.locator("#azur")).to_have_text("6")
    # Draw an azur crystal: a point is only acquired after returning.
    press(page,"b0",touch)
    expect(page.locator("#azur")).to_have_text("5")
    expect(page.locator("#val1")).to_have_text("2")
    expect(page.locator("#val2")).to_have_text("0 / 30")
    expect(page.locator("#probability")).to_contain_text("3 / 12")
    press(page,"b2",touch)
    expect(page.locator("#val2")).to_have_text("2 / 30")
    expect(page.locator("#val0")).to_have_text("2 / 3")
    expect(page.locator("#last")).to_contain_text("Azur")
    expect(page.locator("#azur")).to_have_text("6")
    # Two rocks with one support between them; the third causes collapse.
    page.evaluate("window.drawValue=.999")
    press(page,"b0",touch)
    expect(page.locator("#risk")).to_contain_text("Fissurée")
    expect(page.locator("#roche")).to_have_text("2")
    expect(page.locator("#probability")).to_contain_text("2 / 12")
    press(page,"b1",touch)
    expect(page.locator("#risk")).to_contain_text("Stable")
    expect(page.locator("#outil")).to_contain_text("Étai utilisé")
    press(page,"b0",touch)
    expect(page.locator("#risk")).to_contain_text("Fissurée")
    expect(page.locator("#b1")).to_be_disabled()
    press(page,"b0",touch)
    expect(page.locator("#val0")).to_have_text("3 / 3")
    expect(page.locator("#val2")).to_have_text("2 / 30")
    expect(page.locator("#last")).to_contain_text("Roche, Roche, Roche")
    expect(page.locator("#outil")).to_contain_text("Étai utilisé")
    for _ in range(2):press(page,"b0",touch)
    expect(page.locator("#etat")).to_contain_text("Défaite")
    expect(page.locator(".commands button:enabled")).to_have_count(0)
    page.keyboard.press("1")
    expect(page.locator("#val2")).to_have_text("2 / 30")
    press(page,"reset",touch)
    expect(page.locator("#val2")).to_have_text("0 / 30")
    expect(page.locator("#outil")).to_contain_text("Étai disponible")
    # Uniform-index zero gives all six azur then four pépites, auto-bank 28.
    page.evaluate("window.drawValue=0")
    for _ in range(10):press(page,"b0",touch)
    expect(page.locator("#val2")).to_have_text("28 / 30")
    expect(page.locator("#val0")).to_have_text("2 / 3")
    expect(page.locator("#val1")).to_have_text("0")
    press(page,"b0",touch)
    expect(page.locator("#val2")).to_have_text("28 / 30")
    expect(page.locator("#val1")).to_have_text("2")
    expect(page.locator("#etat")).not_to_contain_text("Victoire")
    press(page,"b2",touch)
    expect(page.locator("#val2")).to_have_text("30 / 30")
    expect(page.locator("#etat")).to_contain_text("Victoire")
    expect(page.locator(".commands button:enabled")).to_have_count(0)
    expect(page.locator("#legende")).to_contain_text("12 éléments non extraits")
    if reduced:assert page.evaluate("window.animationCalls")==0
    else:assert page.evaluate("window.animationCalls")>0
    press(page,"reset",touch)
    expect(page.locator("#val2")).to_have_text("0 / 30")
    expect(page.locator("#probability")).to_contain_text("3 / 13")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert not errors,errors;assert not blocked,blocked
    if os.getenv("VEINE_SCREENSHOT"):page.screenshot(path=f"/tmp/veine-{width}.png",full_page=True)
    page.close()
    print(f"La Veine bleue {width}x{height}: extraction sans remise, étai, éboulement, score acquis, victoire/défaite, clavier/tactile {'et mouvement réduit' if reduced else 'et animation'} OK",flush=True)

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

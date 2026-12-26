"""Actual candidate entrypoint, no external traffic."""
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
import os
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
from sandboxed_chromium import launch
GAME=Path(__file__).resolve().parents[1]/"studio/games/perles-des-abysses"
WIN=[[1,0,1,1,0,0],[1,2,2,3,2,3],[1,0,1,0,0,0],[1,0,1,2,2,3],[1,1,2,2,3,2],[1,0,0,0,1,0]]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*_): pass
    def do_GET(self):
        if self.path=="/favicon.ico":self.send_response(204);self.end_headers();return
        super().do_GET()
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
    page.route("**/*",guard)
    # Capture each real CSS animation during its render's microtask, before
    # a slow browser runner can advance its compositor clock.
    page.add_init_script("""window.qaArrival = new WeakMap();
      new MutationObserver(()=>{
        for(const e of document.querySelectorAll('.cell.here,#result[data-state=won]')){
          const a=e.getAnimations().find(a=>a.animationName==='arrival');
          if(a && window.qaArrival.get(e)!==a){window.qaArrival.set(e,a);a.pause();}
        }
      }).observe(document,{subtree:true,childList:true,attributes:true,attributeFilter:['class','data-state']});
    """)
    page.goto(origin)
    expect(page.get_by_role("heading",name="Perles des abysses")).to_be_visible()
    def press(a):
        b=page.locator(a);expect(b).to_be_enabled()
        if touch:b.tap()
        else:b.focus();page.keyboard.press("Enter")
    def descend(col):
        sel=f'.cell[data-col="{col}"]:enabled';expect(page.locator(sel)).to_have_count(1)
        if touch:press(sel)
        else:page.keyboard.press(str(col+1))
    def check_layout():
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        for b in page.locator("button:visible").all():
            z=b.bounding_box();assert z["width"]>=44 and z["height"]>=44,(width,b.inner_text(),z)
    def check_arrival(selector):
        # The target must retain its full hit size throughout the actual
        # animation, not merely after a compositor-dependent delay.
        element=page.locator(selector)
        if width==320:
            assert element.evaluate("(e)=>getComputedStyle(e).animationName")=="none"
            check_layout()
            return
        assert element.evaluate("(e)=>getComputedStyle(e).animationName")=="arrival"
        assert element.evaluate("(e)=>Boolean(window.qaArrival.get(e))")
        try:
            for fraction in (0,.5,1):
                transform=element.evaluate("""(e,f)=>{
                  const a=window.qaArrival.get(e);
                  a.currentTime=a.effect.getTiming().duration*f;
                  return getComputedStyle(e).transform;
                }""",fraction)
                if fraction==0:
                    assert transform!="none",transform
                check_layout()
        finally:
            element.evaluate("(e)=>window.qaArrival.get(e).play()")
    check_layout()
    expect(page.locator("#surface")).to_be_disabled()
    descend(1)
    check_arrival(".cell.here")
    expect(page.locator("#left")).to_have_text("20")
    expect(page.locator('.cell[data-col="1"]:enabled')).to_be_focused()
    if touch:press("#surface")
    else:page.keyboard.press("r")
    expect(page.locator("#result")).to_have_attribute("data-state","lost")
    expect(page.locator("#info")).to_contain_text("surface atteinte")
    expect(page.locator(".surface-cell.here")).to_have_count(1)
    press("#undo")
    expect(page.locator("#result")).to_have_attribute("data-state","playing")
    expect(page.locator("#left")).to_have_text("20")
    page.keyboard.press("Control+z")
    expect(page.locator("#left")).to_have_text("22")
    for col in [1,0,0,0,1,0]:
        if page.locator("#result").get_attribute("data-state")=="lost":break
        descend(col)
    expect(page.locator("#result")).to_have_attribute("data-state","lost")
    expect(page.locator("#info")).to_contain_text("réserve insuffisante")
    expect(page.locator(".cell:enabled")).to_have_count(0)
    press("#undo")
    expect(page.locator("#result")).to_have_attribute("data-state","playing")
    press("#reset")
    for i,route in enumerate(WIN):
        expect(page.locator("#level")).to_have_value(str(i))
        for col in route:descend(col)
        if touch:press("#surface")
        else:page.keyboard.press("r")
        expect(page.locator("#result")).to_have_attribute("data-state","won")
        expect(page.locator("#info")).to_contain_text("Victoire")
        expect(page.locator(".surface-cell.here")).to_have_count(1)
        expect(page.locator(".cell:enabled")).to_have_count(0)
        check_arrival("#result")
        if width==320 and i==5:
            assert page.locator("#result").evaluate("(e)=>getComputedStyle(e).animationName")=="none"
            page.screenshot(path="/tmp/perles-320.png",full_page=True)
        if i<5:press("#next");expect(page.locator(".cell:enabled").first).to_be_focused()
    expect(page.locator("#next")).to_be_hidden()
    press("#reset")
    expect(page.locator("#left")).to_have_text("28")
    assert not errors,errors
    assert not blocked,blocked
    page.close();print(f"{width}x{height}: six victoires, deux pertes, annulations, surface, reset, clavier/tactile, CSP, responsive OK",flush=True)
if __name__=="__main__":
    server=ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=str(GAME)))
    Thread(target=server.serve_forever,daemon=True).start()
    try:
        with sync_playwright() as p:
            b=launch(p)
            for width,height in [(320,680),(390,844),(430,932),(1280,900)]:check(b,f"http://127.0.0.1:{server.server_port}/",width,height)
            b.close()
    finally:server.shutdown()

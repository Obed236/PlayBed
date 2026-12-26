"""Actual quarantined game, Chromium sandbox explicitly enabled, local HTTP only."""
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
import os
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
from sandboxed_chromium import launch
GAME=Path(__file__).resolve().parents[1]/"studio/games/mosaiques-rivales"
LOCAL_WIN=[(0,1,1,0),(0,0,0,1),(1,3,0,0),(1,0,1,0),(2,1,3,3),(2,4,2,2),(2,4,0,1),(2,5,2,0),(2,0,4,3),(2,3,5,1)]
LOCAL_LOSS=[(2,1,2,0),(2,3,0,1),(0,4,2,1),(1,0,3,0),(0,0,0,1),(0,3,5,1),(2,2,4,0),(0,2,2,2)]
LOCAL_DRAW=[(1,5,1,0),(0,0,4,1),(1,2,3,0),(0,4,4,3),(2,0,3,3),(2,4,0,0),(0,1,0,1),(1,3,0,2),(2,3,4,1),(1,0,1,1)]
SOLO_WIN=[(0,0,2,1),(1,3,2,0),(2,4,2,2),(0,4,4,2)]
SOLO_LOSS=[(0,1,1,0),(1,3,0,0),(1,4,2,2),(0,2,4,0),(0,3,5,3)]
SOLO_DRAW=[(0,4,2,0),(1,3,4,3),(0,0,2,2),(0,3,5,1)]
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
    page.route("**/*",guard);page.add_init_script("window.testSeed=319158;Math.random=()=>window.testSeed/4294967296")
    # Capture actual result animation before the browser compositor can
    # advance it, even on a busy CI runner.
    page.add_init_script("""window.qaMotifs = new WeakMap();
      new MutationObserver(()=>{
        for(const e of document.querySelectorAll('.cell[data-pattern=yes],#result:not([data-state=playing])')){
          const a=e.getAnimations().find(a=>a.animationName==='motif');
          if(a && window.qaMotifs.get(e)!==a){window.qaMotifs.set(e,a);a.pause();}
        }
      }).observe(document,{subtree:true,childList:true,attributes:true,attributeFilter:['class','data-state','data-pattern']});
    """)
    page.goto(origin)
    expect(page.get_by_role("heading",name="Mosaïques rivales")).to_be_visible()
    def press(a):
        b=page.locator(a);expect(b).to_be_enabled()
        if touch:b.tap()
        else:b.focus();page.keyboard.press("Enter")
    def check_layout():
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        for b in page.locator("button:visible").all():
            z=b.bounding_box();assert z["width"]>=44 and z["height"]>=44,(width,b.inner_text(),z)
    def check_terminal_motion():
        terminal=page.locator("#result")
        if width==320:
            assert terminal.evaluate("(e)=>getComputedStyle(e).animationName")=="none"
            check_layout()
            return
        assert terminal.evaluate("(e)=>getComputedStyle(e).animationName")=="motif"
        assert terminal.evaluate("(e)=>Boolean(window.qaMotifs.get(e))")
        # Sample result and all newly completed motif cells together;
        # every visible target retains at least 44 pixels throughout.
        targets=page.locator("#result,.cell[data-pattern=yes]")
        try:
            for fraction in (0,.5,1):
                transforms=targets.evaluate_all("""(elements,f)=>{
                  return elements.map(e=>{
                    const a=window.qaMotifs.get(e);
                    if(!a)return null;
                    a.currentTime=a.effect.getTiming().duration*f;
                    return getComputedStyle(e).transform;
                  });
                }""",fraction)
                if fraction==0:
                    assert any(t and t!="none" for t in transforms),transforms
                check_layout()
        finally:
            targets.evaluate_all("elements=>elements.forEach(e=>window.qaMotifs.get(e)?.play())")
    scored_motion_checked=False
    def move(m,solo=False):
        nonlocal scored_motion_checked
        slot,r,c,rot=m
        if solo:expect(page.locator("#active")).to_have_text("Tour : Toi",timeout=10000)
        if touch:press(f'[data-piece="{slot}"]')
        else:
            page.locator(".cell[tabindex='0']").focus()
            page.keyboard.press(str(slot+1))
        for _ in range(rot):
            if touch:press("#rotate")
            else:page.keyboard.press("r")
        if touch:press(f'[data-index="{r*6+c}"]')
        else:
            page.locator(f'[data-index="{r*6+c}"]').focus()
            page.keyboard.press("Enter")
        expect(page.locator("#preview")).to_contain_text("Pose valide")
        preview=page.locator("#preview").inner_text()
        points=int(preview.split(" : ")[1].split(" ")[0])
        assert (page.locator(".cell[data-forecast=yes]").count()>0)==(points>0)
        if points:
            assert sum(int(x.rsplit("+",1)[1]) for x in page.locator("#forecast").inner_text().split(" · "))==points
        if touch:press("#place")
        else:page.keyboard.press("p")
        # A first genuine local scoring move also checks the actual
        # animated board cells while they remain interactive.
        if not solo and points>0 and not scored_motion_checked and page.locator("#result").get_attribute("data-state")=="playing":
            targets=page.locator(".cell[data-pattern=yes]")
            assert targets.count()>0
            if width==320:
                assert targets.evaluate_all("els=>els.every(e=>getComputedStyle(e).animationName==='none')")
                check_layout()
            else:
                assert targets.evaluate_all("els=>els.every(e=>Boolean(window.qaMotifs.get(e)))")
                try:
                    for fraction in (0,.5,1):
                        targets.evaluate_all("""(elements,f)=>elements.forEach(e=>{
                          const a=window.qaMotifs.get(e);
                          a.currentTime=a.effect.getTiming().duration*f;
                        })""",fraction)
                        check_layout()
                finally:
                    targets.evaluate_all("elements=>elements.forEach(e=>window.qaMotifs.get(e).play())")
            scored_motion_checked=True
    check_layout()
    page.screenshot(path=f"/tmp/mosa-qa/{width}-ready.png",full_page=True)
    expect(page.locator("#place")).to_be_disabled()
    # Invalid anchor: piece crosses board edge. Verify no mutation.
    press('[data-index="35"]');expect(page.locator("#place")).to_be_disabled()
    expect(page.locator("#preview")).to_contain_text("impossible")
    if not touch:
        page.keyboard.press("ArrowUp");expect(page.locator('[data-index="29"]')).to_be_focused()
        page.keyboard.press("ArrowRight");expect(page.locator('[data-index="29"]')).to_be_focused()
        page.locator('[data-index="24"]').focus()
        page.keyboard.press("ArrowLeft");expect(page.locator('[data-index="24"]')).to_be_focused()
    page.locator("#mode").select_option("local")
    for route,scenario,result,scores in [(LOCAL_WIN,0,"won",(19,17)),(LOCAL_LOSS,1,"lost",(0,5)),(LOCAL_DRAW,0,"draw",(3,3))]:
        page.locator("#scenario").select_option(str(scenario));press("#reset")
        for m in route:move(m)
        expect(page.locator("#result")).to_have_attribute("data-state",result)
        check_terminal_motion()
        expect(page.locator("#score0")).to_have_text(str(scores[0]));expect(page.locator("#score1")).to_have_text(str(scores[1]))
        expect(page.locator("#place")).to_be_disabled()
        expect(page.locator("#reset")).to_be_focused()
        page.keyboard.press("p");expect(page.locator("#score0")).to_have_text(str(scores[0]))
    page.evaluate("window.testSeed=319158")
    page.locator("#mode").select_option("solo");page.locator("#scenario").select_option("1")
    for m in SOLO_WIN:move(m,True)
    expect(page.locator("#result")).to_have_attribute("data-state","won");check_terminal_motion();expect(page.locator("#score0")).to_have_text("8");expect(page.locator("#score1")).to_have_text("6")
    # Other scenario, real robot draw.
    page.evaluate("window.testSeed=525672");page.locator("#scenario").select_option("2")
    for m in SOLO_DRAW:move(m,True)
    expect(page.locator("#result")).to_have_attribute("data-state","draw")
    check_terminal_motion()
    expect(page.locator("#score0")).to_have_text("14");expect(page.locator("#score1")).to_have_text("14")
    page.screenshot(path=f"/tmp/mosa-qa/{width}-draw.png",full_page=True)
    if width==320:
        assert page.locator("#result").evaluate("(e)=>getComputedStyle(e).animationName")=="none"
        page.screenshot(path="/tmp/mosaiques-320.png",full_page=True)
    check_layout()
    if width==430:
        page.evaluate("window.testSeed=281610");page.locator("#scenario").select_option("0")
        for m in SOLO_LOSS:move(m,True)
        expect(page.locator("#result")).to_have_attribute("data-state","lost")
        expect(page.locator("#score0")).to_have_text("9");expect(page.locator("#score1")).to_have_text("17")
        press("#reset")
        move(SOLO_LOSS[0],True)
        page.locator("#mode").select_option("local")
        page.wait_for_timeout(300)
        expect(page.locator("#turn")).to_have_text("1 / 10")
        expect(page.locator("#score0")).to_have_text("0")
        expect(page.locator("#score1")).to_have_text("0")
    press("#reset")
    expect(page.locator("#score0")).to_have_text("0")
    assert scored_motion_checked
    assert not errors,errors
    assert not blocked,blocked
    page.close();print(f"{width}x{height}: local victoire/défaite/égalité, robot victoire/égalité, 3 scénarios, refus, focus, clavier/tactile, CSP, motion OK",flush=True)
if __name__=="__main__":
    Path("/tmp/mosa-qa").mkdir(exist_ok=True)
    server=ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=str(GAME)))
    Thread(target=server.serve_forever,daemon=True).start()
    try:
        with sync_playwright() as p:
            b=launch(p)
            for width,height in [(320,680),(390,844),(430,932),(1280,900)]:check(b,f"http://127.0.0.1:{server.server_port}/",width,height)
            b.close()
    finally:server.shutdown()

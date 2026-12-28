"""Browser integration for the trusted first-party Reflets polaires candidate."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect
from sandboxed_chromium import launch

GAME=Path(__file__).resolve().parents[1]/"studio/games/reflets-polaires"
PATHS=["BBDH","DHHGBH","HDBBHGGG","BBGHGGGHDB","GGGHHGBBDDDB","GGBGGHDHHHBDDH"]
KEYS={"G":"ArrowLeft","D":"ArrowRight","H":"ArrowUp","B":"ArrowDown"}
LIMITS=[7,9,11,13,15,17]

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*_):pass
    def do_GET(self):
        if self.path=="/favicon.ico":
            self.send_response(204);self.end_headers();return
        super().do_GET()

def move(page,char,touch):
    if touch:page.locator(f'[data-dir="{KEYS[char]}"]').tap()
    else:page.keyboard.press(KEYS[char])

def check(browser,origin,width,height,reduced=False):
    touch=width<700
    page=browser.new_page(viewport={"width":width,"height":height},is_mobile=touch,has_touch=touch,
                          reduced_motion="reduce" if reduced else "no-preference")
    errors=[];blocked=[]
    page.on("pageerror",lambda e: errors.append(str(e)))
    page.on("console",lambda msg: errors.append(msg.text) if msg.type=="error" else None)
    def guard(route):
        if urlsplit(route.request.url).netloc==urlsplit(origin).netloc:route.continue_()
        else:blocked.append(route.request.url);route.abort()
    page.route("**/*",guard)
    page.add_init_script("""window.animationCalls=0;const nativeAnimate=Element.prototype.animate;
    Element.prototype.animate=function(...args){window.animationCalls++;return nativeAnimate.apply(this,args);};""")
    page.goto(origin)
    expect(page.get_by_role("heading",name="Reflets polaires")).to_be_visible()
    expect(page.get_by_role("group",name="Banquise de cinq lignes et cinq colonnes").get_by_role("img")).to_have_count(25)
    expect(page.locator("#grid .explorer")).to_have_count(2)
    expect(page.locator("#grid .goal")).to_have_count(2)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert page.locator("[data-dir]").first.bounding_box()["height"]>=44
    assert page.locator("#grid").bounding_box()["width"]>=250
    assert page.locator("#grid .goal").evaluate_all("els=>els.every(e=>parseFloat(getComputedStyle(e).fontSize)>=12)")
    summary=page.locator("summary");summary.focus();page.keyboard.press("Enter");page.keyboard.press("ArrowUp")
    expect(page.locator("#count")).to_have_text(str(LIMITS[0]));expect(summary).to_be_focused();page.keyboard.press("Enter")
    for i,solution in enumerate(PATHS):
        expect(page.locator("#level")).to_have_value(str(i))
        expect(page.locator("#count")).to_have_text(str(LIMITS[i]))
        # Select has its native keyboard navigation; use an ordinary focus
        # target for arrow-key play, and a real touchscreen tap on mobile.
        page.locator("#reset").focus()
        for char in solution:move(page,char,touch)
        expect(page.locator("#result")).to_have_attribute("data-state","won")
        expect(page.locator("#grid .arrived")).to_have_count(2)
        expect(page.locator("#info")).to_contain_text("réussie")
        expect(page.locator('[data-dir]:enabled')).to_have_count(0)
        expect(page.locator("#count")).to_have_text(str(LIMITS[i]-len(solution)))
        # Buttons are disabled and keyboard cannot change a concluded game.
        page.keyboard.press("ArrowRight")
        expect(page.locator("#count")).to_have_text(str(LIMITS[i]-len(solution)))
        page.locator("#undo").click()
        expect(page.locator("#result")).to_have_attribute("data-state","playing")
        expect(page.locator("#count")).to_have_text(str(LIMITS[i]-len(solution)+1))
        expect(page.locator("#next")).not_to_be_visible()
        move(page,solution[-1],touch)
        expect(page.locator("#result")).to_have_attribute("data-state","won")
        if i<len(PATHS)-1:
            page.locator("#next").click()
        else:expect(page.locator("#next")).not_to_be_visible()
    # On a real board, both a blocked move and a collision must preserve
    # positions and budget. Find reachable examples without editing UI state.
    for reason in ("blocked","collision"):
        page.locator("#level").select_option("0")
        page.locator("#reset").focus()
        path=page.evaluate("""reason=>{let q=[[Reflets.start(0),[]]], seen=new Set();for(let i=0;i<q.length;i++){let [s,p]=q[i];if(s.status!=='playing')continue;let k=JSON.stringify([s.positions,s.history.length]);if(seen.has(k))continue;seen.add(k);for(let [letter,dir] of Object.entries({G:'ArrowLeft',D:'ArrowRight',H:'ArrowUp',B:'ArrowDown'})){let n=Reflets.move(s,dir);if(n.reason===reason)return [...p,letter];if(n.reason==='moved')q.push([n.state,[...p,letter]])}}throw Error('no blocked route')}""",reason)
        for char in path[:-1]:move(page,char,touch)
        old_budget=page.locator("#count").inner_text()
        old_labels=page.locator('#grid [aria-label*="explorateur"]').evaluate_all("els=>els.map(e=>e.getAttribute('aria-label'))")
        assert len(old_labels)==2
        move(page,path[-1],touch)
        expect(page.locator("#count")).to_have_text(old_budget)
        expect(page.locator("#info")).to_contain_text("Aucun coup utilisé")
        assert page.locator('#grid [aria-label*="explorateur"]').evaluate_all("els=>els.map(e=>e.getAttribute('aria-label'))")==old_labels
    # Deterministic loss on level 1: take legal detours until budget is used.
    page.locator("#level").select_option("0")
    page.locator("#reset").focus()
    # Search a path of real state transitions, not fabricated UI state.
    path=page.evaluate("""()=>{let q=[[Reflets.start(0),[]]], seen=new Set();for(let i=0;i<q.length;i++){let [s,p]=q[i];if(s.status==='lost')return p;if(s.status==='won')continue;let k=JSON.stringify([s.positions,s.history.length]);if(seen.has(k))continue;seen.add(k);for(let [letter,dir] of Object.entries({G:'ArrowLeft',D:'ArrowRight',H:'ArrowUp',B:'ArrowDown'})){let n=Reflets.move(s,dir);if(n.reason==='moved')q.push([n.state,[...p,letter]])}}throw Error('no losing route')}""")
    for char in path:move(page,char,touch)
    expect(page.locator("#result")).to_have_attribute("data-state","lost")
    expect(page.locator("#count")).to_have_text("0")
    expect(page.locator("#info")).to_contain_text("Mission perdue")
    expect(page.locator("[data-dir]:enabled")).to_have_count(0)
    page.locator("#undo").click()
    expect(page.locator("#result")).to_have_attribute("data-state","playing")
    expect(page.locator("#count")).to_have_text("1")
    page.locator("#reset").click()
    expect(page.locator("#count")).to_have_text("7")
    # Keyboard ignored while select is focused and modified arrows do not move.
    page.locator("#level").focus()
    page.keyboard.press("ArrowDown")
    expect(page.locator("#level")).to_have_value("1")
    expect(page.locator("#count")).to_have_text("9")
    page.locator("#reset").focus();page.keyboard.press("Control+ArrowLeft")
    expect(page.locator("#count")).to_have_text("9")
    if reduced:assert page.evaluate("window.animationCalls")==0
    else:assert page.evaluate("window.animationCalls")>0
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert not errors,errors
    assert not blocked,blocked
    if os.getenv("REFLETS_SCREENSHOT"):page.screenshot(path=f"/tmp/reflets-{width}.png",full_page=True)
    page.close()
    print(f"Reflets polaires {width}x{height}: six victoires, annulations, défaite, réinitialisation, accessibilité et {'mouvement réduit' if reduced else 'animation'} OK")

def main():
    server=ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=GAME))
    Thread(target=server.serve_forever,daemon=True).start()
    try:
        origin=f"http://127.0.0.1:{server.server_port}/"
        with sync_playwright() as pw:
            browser=launch(pw)
            try:
                for width,height in [(320,680),(390,844),(430,932),(1280,900)]:check(browser,origin,width,height,width==430)
            finally:browser.close()
    finally:server.shutdown();server.server_close()
if __name__=="__main__":main()

"""Actual trajectory candidate entrypoint, sandboxed local Chromium only."""
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
import os
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
from sandboxed_chromium import launch
GAME=Path(__file__).resolve().parents[1]/"studio/games/skate-des-dunes"
ACTIONS=["freiner","rouler","accelerer","saut","grand-saut"]
WIN=[
"saut accelerer rouler accelerer saut freiner rouler accelerer rouler rouler",
"freiner saut accelerer accelerer rouler grand-saut rouler rouler freiner freiner saut accelerer accelerer rouler",
"saut accelerer accelerer rouler rouler saut rouler rouler freiner saut rouler rouler accelerer freiner accelerer"]
HIGH="saut accelerer accelerer rouler rouler saut rouler rouler freiner grand-saut freiner"
LOW="saut freiner freiner accelerer freiner"
TANGENT="saut accelerer accelerer rouler saut freiner accelerer rouler freiner grand-saut"
LOSSES=[(0,"freiner saut accelerer accelerer rouler","trop rapide"),(0,"saut accelerer accelerer rouler rouler saut rouler rouler rouler","arrivée doit"),(0,"saut accelerer accelerer rouler grand-saut rouler rouler rouler rouler","zone d'atterrissage"),(1,"freiner saut accelerer accelerer rouler saut rouler rouler rouler saut","collision avec une dune"),(1,"freiner freiner freiner grand-saut freiner freiner freiner accelerer freiner freiner freiner freiner freiner freiner grand-saut freiner freiner freiner accelerer freiner freiner freiner freiner freiner freiner saut freiner freiner","limite de coups")]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*_):pass
    def do_GET(self):
        if self.path=="/favicon.ico":self.send_response(204);self.end_headers();return
        super().do_GET()
def check(browser,origin,width,height):
    touch=width<700;reduced=width==430
    page=browser.new_page(viewport={"width":width,"height":height},is_mobile=touch,has_touch=touch,reduced_motion="reduce" if reduced else "no-preference")
    errors=[];blocked=[];bad=[]
    page.on("pageerror",lambda e: errors.append(str(e)));page.on("console",lambda msg:errors.append(msg.text) if msg.type=="error" else None)
    page.on("response",lambda r:bad.append(r.url) if r.status>=400 else None)
    def guard(route):
        if urlsplit(route.request.url).netloc==urlsplit(origin).netloc:route.continue_()
        else:blocked.append(route.request.url);route.abort()
    page.route("**/*",guard)
    page.add_init_script("window.rafCount=0;const native=requestAnimationFrame;window.requestAnimationFrame=function(fn){window.rafCount++;return native(fn)}")
    page.goto(origin)
    expect(page.get_by_role("heading",name="Skate des dunes")).to_be_visible()
    def press(a):
        b=page.locator("#"+a);expect(b).to_be_enabled()
        if touch:b.tap()
        elif a in ACTIONS:page.keyboard.press(str(ACTIONS.index(a)+1))
        else:b.focus();page.keyboard.press("Enter")
    def run(route):
        for a in route.split():press(a)
    def prepare(i):
        page.locator("#level").select_option(str(i));press("reset");expect(page.locator("#rouler")).to_be_focused()
    def check_layout():
        assert page.evaluate("innerWidth")==width and page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        box=page.locator("#track").bounding_box();assert abs(box["width"]/box["height"]-320/230)<.02,box
        assert page.locator("#world").evaluate("node=>node.parentElement.getAttribute('clip-path')")=="url(#track-window)"
        for b in page.locator("button:visible").all():
            z=b.bounding_box();assert z["width"]>=44 and z["height"]>=44,(width,b.inner_text(),z)
    def inside_player(x,y):
        # Await exact rendered endpoint rather than bypassing CSP with eval loops.
        if not reduced:page.wait_for_timeout(300)
        world=page.locator('#world').evaluate("e=>e.transform.baseVal.getItem(0).matrix.e")
        pos=page.locator('#skater').evaluate("e=>[e.transform.baseVal.getItem(0).matrix.e,e.transform.baseVal.getItem(0).matrix.f]")
        assert abs(pos[0]-(17+x*28.6))<.01 and abs(pos[1]-(150-y*11))<.01,(x,y,pos)
        assert 14<=pos[0]+world<=306 and 37<=pos[1]<=225,(world,pos)
    check_layout()
    page.get_by_text("Prévision du prochain coup (facultatif)",exact=True).click()
    expect(page.locator('#preview-list li')).to_have_count(5)
    expect(page.locator('#preview-list')).to_contain_text('colonne 2')
    page.get_by_text("Prévision du prochain coup (facultatif)",exact=True).click()
    if os.getenv('SKATE_SCREENSHOT'):page.screenshot(path=f'/tmp/skate-{width}-ready.png',full_page=True)
    press("pause");expect(page.locator("#pause")).to_have_text("Reprendre")
    expect(page.locator(".commands button:enabled")).to_have_count(0)
    page.keyboard.press("3");expect(page.locator("#turn")).to_have_text("0 / 24")
    if touch:press("pause")
    else:page.keyboard.press("p")
    expect(page.locator("#pause")).to_have_text("Pause")
    # Endpoint-only collision would skip the rock at x=3 in this second move.
    run("accelerer accelerer");expect(page.locator('#result')).to_have_attribute('data-state','lost')
    expect(page.locator('#feedback')).to_contain_text('obstacle');expect(page.locator('#position')).to_contain_text('Position 3 / 24')
    expect(page.locator('.commands button:enabled')).to_have_count(0);page.keyboard.press('3');expect(page.locator('#turn')).to_have_text('2 / 24')
    inside_player(3,0);assert len(page.locator('#trail').get_attribute('points').split())==2;press('reset')
    press('saut');expect(page.locator('#grand-saut')).to_be_disabled();before=page.locator('#turn').inner_text();page.keyboard.press('5');expect(page.locator('#turn')).to_have_text(before)
    inside_player(1,3)
    press('reset')
    for i,route in enumerate(WIN):
        expect(page.locator('#level')).to_have_value(str(i));run(route)
        expect(page.locator('#result')).to_have_attribute('data-state','won');expect(page.locator('#feedback')).to_contain_text('Victoire')
        expect(page.locator('#pads')).to_have_text('3 / 3' if i==2 else '2 / 2');expect(page.locator('#pad-list [data-valid=true]')).to_have_count(3 if i==2 else 2)
        expect(page.locator('.commands button:enabled')).to_have_count(0);check_layout()
        if i<2:press('next');expect(page.locator('#rouler')).to_be_focused()
    expect(page.locator('#next')).to_be_hidden()
    if os.getenv('SKATE_SCREENSHOT'):page.screenshot(path=f'/tmp/skate-{width}-won.png',full_page=True)
    # Highest jump and a deep terminal fall stay on the viewport, with real
    # coordinates, not decorative clamping or a teleported endpoint.
    prepare(1);run(HIGH);expect(page.locator('#position')).to_contain_text('altitude 8');inside_player(26,8)
    prepare(0);run(LOW);expect(page.locator('#feedback')).to_contain_text('creux');inside_player(6,-5)
    prepare(2);run(TANGENT);expect(page.locator('#position')).to_contain_text('En l’air');expect(page.locator('#pads')).to_have_text('2 / 3');inside_player(24,4)
    trail=[tuple(map(float,p.split(','))) for p in page.locator('#trail').get_attribute('points').split()]
    assert len(trail)==3 and all(abs(a-b)<.01 for actual,expected in zip(trail,[(17+22*28.6,150),(17+23*28.6,128),(17+24*28.6,106)]) for a,b in zip(actual,expected)),trail
    if reduced:
        for i,path,reason in LOSSES:
            prepare(i);run(path);expect(page.locator('#result')).to_have_attribute('data-state','lost');expect(page.locator('#feedback')).to_contain_text(reason)
        assert page.evaluate('window.rafCount')==0
    else:
        assert page.evaluate('window.rafCount')>0
        prepare(0);press('saut');page.emulate_media(reduced_motion='reduce');page.wait_for_timeout(70);count=page.evaluate('window.rafCount');press('accelerer');assert page.evaluate('window.rafCount')==count
    prepare(2);expect(page.locator('#turn')).to_have_text('0 / 33')
    assert not errors,errors;assert not blocked,blocked;assert not bad,bad
    page.close();print(f"Skate {width}x{height}: trois victoires, obstacle balayé, creux, sommet, contact en montée, zones, pause/reprise, terminal, clavier/tactile, caméra et mouvement OK",flush=True)
if __name__=="__main__":
    server=ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=str(GAME)));Thread(target=server.serve_forever,daemon=True).start()
    try:
        with sync_playwright() as p:
            b=launch(p)
            try:
                for width,height in [(320,680),(390,844),(430,932),(1280,900)]:check(b,f"http://127.0.0.1:{server.server_port}/",width,height)
            finally:b.close()
    finally:server.shutdown();server.server_close()

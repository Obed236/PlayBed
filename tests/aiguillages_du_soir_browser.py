"""Real input, actual wins and failures, sandboxed local Chromium only."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect
from sandboxed_chromium import launch

GAME=Path(__file__).resolve().parents[1]/"studio/games/aiguillages-du-soir"
DIRECT=["tick tick tick J tick","tick tick tick tick J2 tick tick J3 tick","tick tick tick tick J1 tick tick J2 tick tick J3 tick"]
DETOUR=[None,"J1 tick tick tick tick tick J2 tick tick J3 tick","J0 tick tick tick tick tick J1 tick tick J2 tick tick J3 tick"]
COLLISION=[None,"J1 tick tick tick J1 tick","J0 tick tick tick J0 tick"]
IMPASSE=["J tick tick tick","tick tick tick tick tick","tick tick tick tick tick"]
LIMITS=[6,10,12]
TICKS=[4,7,9]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*_):pass
    def do_GET(self):
        if self.path=="/favicon.ico":self.send_response(204);self.end_headers();return
        super().do_GET()

def press(page,selector,touch):
    button=page.locator(selector);expect(button).to_be_enabled()
    button.tap() if touch else button.click()

def path(page,route,touch):
    for step in route.split():
        if step=="tick":
            if touch:press(page,"#advance",True)
            else:page.locator("#advance").focus();page.keyboard.press("Enter")
        else:
            selector=f'[data-switch="{step}"]'
            if touch:press(page,selector,True)
            else:
                key=page.locator(selector).get_attribute("aria-keyshortcuts");page.keyboard.press(key)

def prepare(page,index,touch):
    page.locator("#level").select_option(str(index));press(page,"#reset",touch)
    expect(page.locator("#tick")).to_have_text(f"0 / {LIMITS[index]}")
    press(page,"#start",touch);expect(page.locator("#phase")).to_have_text("En marche")

def check(browser,origin,width,height,reduced=False):
    touch=width<700
    page=browser.new_page(viewport={"width":width,"height":height},is_mobile=touch,has_touch=touch,reduced_motion="reduce" if reduced else "no-preference")
    errors=[];blocked=[];responses=[]
    page.on("pageerror",lambda e:errors.append(str(e)));page.on("console",lambda m:errors.append(m.text) if m.type=="error" else None)
    page.on("response",lambda response:responses.append(response.url) if response.status>=400 else None)
    def guard(route):
        if urlsplit(route.request.url).netloc==urlsplit(origin).netloc:route.continue_()
        else:blocked.append(route.request.url);route.abort()
    page.route("**/*",guard)
    page.add_init_script("window.rafCount=0;const nativeRaf=requestAnimationFrame;window.requestAnimationFrame=function(fn){window.rafCount++;return nativeRaf(fn)}")
    page.goto(origin)
    expect(page.get_by_role("heading",name="Aiguillages du soir")).to_be_visible()
    assert page.evaluate("innerWidth")==width and page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    expect(page.locator("#advance")).to_be_disabled();expect(page.locator("#paced")).not_to_be_checked()
    guide=page.locator("#route-guide")
    for index,edge_count,train_count in ((0,3,2),(1,8,3),(2,10,4)):
        page.locator("#level").select_option(str(index))
        guide.locator("summary").focus();page.keyboard.press("Enter")
        assert guide.evaluate("e=>e.open")
        expect(page.locator("#route-list li")).to_have_count(edge_count)
        expect(page.locator("#departures li")).to_have_count(train_count)
        expect(page.locator("#route-list li").first).to_contain_text("liaison fixe")
        if index==1:
            expect(page.locator("#route-list li").filter(has_text="Détour vers Aig. 2")).to_have_count(1)
            expect(page.locator("#departures li").last).to_contain_text("créneau 3")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.keyboard.press("Enter");assert not guide.evaluate("e=>e.open")
    page.locator("#level").select_option("0")
    for ident in ("#level","#start","#advance","#reset","[data-switch]"):
        box=page.locator(ident).first.bounding_box();assert box and box["width"]>=44 and box["height"]>=44
    # Default manual cadence never advances without action. Keyboard Enter on
    # an actual switch remains native, and its focus survives rerender.
    press(page,"#start",touch);page.wait_for_timeout(1600);expect(page.locator("#tick")).to_have_text("0 / 6")
    switch=page.locator('[data-switch="J"]');switch.focus();page.keyboard.press('Enter');expect(switch).to_have_attribute('aria-pressed','true')
    assert switch.evaluate('e=>e===document.activeElement');expect(page.locator("#tick")).to_have_text("0 / 6")
    page.keyboard.press('1');expect(switch).to_have_attribute('aria-pressed','false')
    page.keyboard.press('Escape');expect(page.locator('#phase')).to_have_text('Pause');expect(page.locator('#advance')).to_be_disabled()
    page.keyboard.press('Control+1');expect(switch).to_have_attribute('aria-pressed','false')
    for index,count in [(0,2),(1,3),(2,4)]:
        prepare(page,index,touch)
        path(page,DIRECT[index],touch)
        expect(page.locator('#phase')).to_have_text('Arrivée');expect(page.locator('#arrivals')).to_have_text(f'{count} / {count}')
        expect(page.locator('#feedback')).to_contain_text('Victoire')
        expect(page.locator('#tick')).to_have_text(f'{TICKS[index]} / {LIMITS[index]}')
        expect(page.locator('#advance')).to_be_disabled();expect(page.locator('.switch:enabled')).to_have_count(0)
        expect(page.locator('.train-arrived')).to_have_count(count)
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        if index<2:
            expect(page.locator('#next')).to_be_visible();press(page,'#next',touch);expect(page.locator('#level')).to_have_value(str(index+1))
        else:expect(page.locator('#next')).to_be_hidden()
        prepare(page,index,touch);path(page,IMPASSE[index],touch)
        expect(page.locator('#phase')).to_have_text('Incident');expect(page.locator('#feedback')).to_contain_text('Impasse');expect(page.locator('.incident-ring')).to_have_count(1)
        if COLLISION[index]:
            prepare(page,index,touch);path(page,COLLISION[index],touch)
            expect(page.locator('#phase')).to_have_text('Incident');expect(page.locator('#feedback')).to_contain_text('Collision');expect(page.locator('.incident-ring')).to_have_count(1)
            prepare(page,index,touch);path(page,DETOUR[index],touch)
            expect(page.locator('#phase')).to_have_text('Arrivée');expect(page.locator('#arrivals')).to_have_text(f'{count} / {count}')
            expect(page.locator('#tick')).to_have_text(f'{TICKS[index]+1} / {LIMITS[index]}')
    # The optional cadence runs only if explicitly enabled, and pause stops it.
    prepare(page,0,touch)
    if reduced:
        expect(page.locator('#paced')).to_be_disabled();assert page.evaluate('window.rafCount')==0
    else:
        page.locator('#paced').check();expect(page.locator('#tick')).to_have_text('1 / 6',timeout=3000)
        page.keyboard.press('Escape');expect(page.locator('#phase')).to_have_text('Pause')
        stopped=page.locator('#tick').inner_text();page.wait_for_timeout(1650);expect(page.locator('#tick')).to_have_text(stopped)
        page.emulate_media(reduced_motion='reduce');expect(page.locator('#paced')).to_be_disabled();expect(page.locator('#paced')).not_to_be_checked()
        assert page.evaluate('window.rafCount')>0
    page.locator('#level').select_option('2');press(page,'#reset',touch)
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    assert not errors,errors;assert not blocked,blocked;assert not responses,responses
    if os.getenv('AIGUILLES_SCREENSHOT'):page.screenshot(path=f'/tmp/aiguillages-{width}.png',full_page=True)
    page.close();print(f"Aiguillages {width}x{height}: 3 victoires directes, 2 détours, 3 impasses, 2 convergences, commandes clavier/tactile/niveau et cadence OK",flush=True)

def main():
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=GAME));Thread(target=server.serve_forever,daemon=True).start()
    try:
        origin=f'http://127.0.0.1:{server.server_port}/'
        with sync_playwright() as pw:
            browser=launch(pw)
            try:
                for width,height in [(320,680),(390,844),(430,932),(1280,900)]:check(browser,origin,width,height,width==430)
            finally:browser.close()
    finally:server.shutdown();server.server_close()
if __name__=='__main__':main()

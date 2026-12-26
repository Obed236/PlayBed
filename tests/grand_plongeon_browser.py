"""Actual local candidate UI in sandboxed Chromium; no egress."""
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
from sandboxed_chromium import launch

GAME=Path(__file__).resolve().parents[1]/'studio/games/grand-plongeon'
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*_): pass
    def do_GET(self):
        if self.path=='/favicon.ico':
            self.send_response(204);self.end_headers();return
        super().do_GET()

def press(page,selector,touch):
    button=page.locator(selector);expect(button).to_be_enabled()
    button.tap() if touch else button.click()

def jump(page,round,good,touch):
    press(page,'#go',touch)
    n=(180*round-80)//20 if good else 0
    for i in range(16):
        choice=min(2,max(0,n-2*i))
        button=page.locator(f'#b{choice}')
        box=button.bounding_box();assert box and box['width']>=44 and box['height']>=44
        if touch: button.tap()
        else: page.keyboard.press(str(choice+1))
    expect(page.locator('#etat')).to_contain_text('100 points' if good else '0 points')
    expect(page.locator('nav button:enabled')).to_have_count(0)
    expect(page.locator('#go')).to_be_focused()

def check(browser,origin,width,height):
    touch=width<700
    reduced=width==430
    page=browser.new_page(viewport={'width':width,'height':height},is_mobile=touch,has_touch=touch,
                          reduced_motion='reduce' if reduced else 'no-preference')
    errors=[];blocked=[];bad=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.on('console',lambda m:errors.append(m.text) if m.type=='error' else None)
    page.on('response',lambda r:bad.append(r.url) if r.status>=400 else None)
    def guard(route):
        if urlsplit(route.request.url).netloc==urlsplit(origin).netloc:route.continue_()
        else:blocked.append(route.request.url);route.abort()
    page.route('**/*',guard)
    page.add_init_script("window.rafCount=0;const nativeRaf=requestAnimationFrame;window.requestAnimationFrame=function(fn){window.rafCount++;return nativeRaf(fn)}")
    page.goto(origin)
    expect(page.get_by_role('heading',name='Grand Plongeon')).to_be_visible()
    assert page.evaluate('innerWidth')==width and page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    if reduced:expect(page.locator('#step')).to_be_checked()
    else:page.locator('#step').check()
    # Full solo win and loss, complete local duel with both outcomes and tie.
    for round in range(1,4):jump(page,round,True,touch)
    expect(page.locator('#score')).to_have_text('Total 300 / 300')
    expect(page.locator('#etat')).to_contain_text('Défi réussi')
    press(page,'#go',touch);expect(page.locator('#score')).to_have_text('Total 0 / 300')
    for round in range(1,4):jump(page,round,False,touch)
    expect(page.locator('#etat')).to_contain_text('Objectif manqué')
    press(page,'#reset',touch);page.locator('#duo').check()
    for good1,good2,result in ((True,False,'Victoire du joueur 1'),(False,True,'Victoire du joueur 2'),(True,True,'Égalité')):
        for round in range(1,4):
            jump(page,round,good1,touch);jump(page,round,good2,touch)
        expect(page.locator('#etat')).to_contain_text(result)
        press(page,'#reset',touch)
    page.locator('#duo').uncheck()
    press(page,'#go',touch);page.keyboard.press('2');expect(page.locator('#val2')).to_have_text('25°')
    page.keyboard.press('Escape');expect(page.locator('#etat')).to_contain_text('En pause')
    page.keyboard.press('3');expect(page.locator('#val2')).to_have_text('25°')
    press(page,'#go',touch);page.keyboard.press('1');expect(page.locator('#val2')).to_have_text('30°')
    press(page,'#reset',touch)
    # Real-time mode, no collapse in controls during animation; pause halts time.
    page.locator('#step').uncheck();press(page,'#go',touch)
    expect(page.locator('#val2')).to_have_text('5°',timeout=2000)
    box=page.locator('#b1').bounding_box();assert box and box['height']>=44 and box['width']>=44
    page.keyboard.press('Escape');angle=page.locator('#val2').inner_text();page.wait_for_timeout(900)
    expect(page.locator('#val2')).to_have_text(angle)
    press(page,'#go',touch);page.wait_for_timeout(500)
    page.evaluate("Object.defineProperty(document,'hidden',{value:true,configurable:true});document.dispatchEvent(new Event('visibilitychange'))")
    expect(page.locator('#etat')).to_contain_text('En pause');angle=page.locator('#val2').inner_text()
    page.wait_for_timeout(600);expect(page.locator('#val2')).to_have_text(angle)
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    if reduced:
        assert page.evaluate('window.rafCount')==0
    elif not touch:
        # Finish a genuinely timed jump, then immediately start the next.
        page.evaluate("Object.defineProperty(document,'hidden',{value:false,configurable:true})")
        press(page,'#reset',touch);press(page,'#go',touch)
        expect(page.locator('#etat')).to_contain_text('points',timeout=9000)
        press(page,'#go',touch);expect(page.locator('#val0')).to_have_text('2 / 3')
        expect(page.locator('#val2')).to_have_text('0°')
        page.keyboard.press('Escape');assert page.evaluate('window.rafCount')>0
    assert not errors,errors;assert not blocked,blocked;assert not bad,bad
    page.close();print(f'Grand Plongeon {width}: solo + duel gagnant/perdant/nul, clavier/tactile, pause et cibles OK',flush=True)

def main():
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=GAME))
    Thread(target=server.serve_forever,daemon=True).start()
    try:
        origin=f'http://127.0.0.1:{server.server_port}/'
        with sync_playwright() as pw:
            browser=launch(pw)
            try:
                for width,height in ((320,680),(390,844),(430,932),(1280,900)):check(browser,origin,width,height)
            finally:browser.close()
    finally:server.shutdown();server.server_close()
if __name__=='__main__':main()

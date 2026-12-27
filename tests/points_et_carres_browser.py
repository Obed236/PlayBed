"""Candidate UI on real sandboxed Chromium, loopback only; no state injection."""
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
from sandboxed_chromium import launch

GAME=Path(__file__).resolve().parents[1]/'studio/games/points-et-carres'
LOCAL=[([0,11,1,10,6,7,2,5,3,8,4,9],[4,0]),([8,6,2,1,0,10,3,4,5,7,9,11],[1,3]),([0,4,1,10,7,5,6,3,2,11,8,9],[2,2])]
SOLO=[([0,2,3,11,6,8,10],[3,1]),([0,2,3,4,11],[0,4]),([0,2,3,4,8,11],[2,2])]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*_): pass
    def do_GET(self):
        if self.path=='/favicon.ico':self.send_response(204);self.end_headers();return
        super().do_GET()

def check(browser,origin,width,height):
    touch=width<700
    page=browser.new_page(viewport={'width':width,'height':height},is_mobile=touch,has_touch=touch,reduced_motion='reduce' if width in (320,430) else 'no-preference')
    errors=[];external=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.on('console',lambda m:errors.append(m.text) if m.type=='error' else None)
    def guard(route):
        if urlsplit(route.request.url).netloc==urlsplit(origin).netloc:route.continue_()
        else:external.append(route.request.url);route.abort()
    page.route('**/*',guard)
    page.goto(origin)
    expect(page.get_by_role('heading',name='Points et carrés')).to_be_visible()
    def layout(n):
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'),width
        assert page.locator('.edge').count()==2*n*(n+1)
        assert page.locator('.square').count()==n*n
        for loc in page.locator('button:visible,select:visible,summary:visible').all():
            b=loc.bounding_box();assert b and min(b['width'],b['height'])>=43.99,(width,loc.get_attribute('class'),b)
    def geometry():
        return page.evaluate('''() => [...document.querySelectorAll('#board,.edge,select,#reset')].map(e=>{const r=e.getBoundingClientRect();return [r.x+scrollX,r.y+scrollY,r.width,r.height]})''')
    def stable(before):
        after=geometry();assert len(before)==len(after) and all(abs(a-b)<.25 for aa,bb in zip(before,after) for a,b in zip(aa,bb)),(width,before,after)
    def press(id):
        loc=page.locator(f'[data-edge="{id}"]');expect(loc).to_be_enabled(timeout=10000)
        if touch:loc.tap()
        else:loc.focus();page.keyboard.press('Enter')
        expect(loc).to_be_disabled()
    layout(3)
    page.locator('#mode').select_option('local');page.locator('#size').select_option('2');layout(2)
    # Keyboard targets and visible ring; no pointer dragging needed.
    first=page.locator('[data-edge="0"]');page.keyboard.press('Tab');first.focus()
    assert first.evaluate("e=>e.matches(':focus-visible')&&parseFloat(getComputedStyle(e).outlineWidth)>=3")
    page.keyboard.press('ArrowRight');assert page.evaluate("document.activeElement.matches('.edge:not(:disabled)')&&document.activeElement.dataset.edge!=='0'")
    for seq,scores in LOCAL:
        page.locator('#size').select_option('3');page.locator('#size').select_option('2');before=geometry()
        for id in seq:press(id);stable(before)
        expect(page.locator('#turn')).to_have_text('Partie terminée')
        expect(page.locator('#score0')).to_have_text(str(scores[0]));expect(page.locator('#score1')).to_have_text(str(scores[1]))
        assert page.locator('.edge:enabled').count()==0
        expect(page.locator('#status')).to_contain_text('Égalité' if scores[0]==scores[1] else 'Victoire')
        page.locator('#reset').click();expect(page.locator('#turn')).to_contain_text('joueur B');layout(2)
    for seq,scores in SOLO:
        page.locator('#mode').select_option('solo');page.locator('#size').select_option('3');page.locator('#size').select_option('2');before=geometry()
        for id in seq:
            expect(page.locator('#turn')).to_have_text('À toi de jouer',timeout=10000);press(id);stable(before)
        expect(page.locator('#turn')).to_have_text('Partie terminée',timeout=10000)
        expect(page.locator('#score0')).to_have_text(str(scores[0]));expect(page.locator('#score1')).to_have_text(str(scores[1]));stable(before)
        assert page.locator('.edge:enabled').count()==0;layout(2)
    # Longest board with every independent touch target: real complete duel.
    page.locator('#mode').select_option('local');page.locator('#size').select_option('3');before=geometry()
    for id in range(24):press(id);stable(before)
    expect(page.locator('#turn')).to_have_text('Partie terminée')
    assert sum(int(page.locator(f'#score{i}').inner_text()) for i in range(2))==9
    assert not errors,errors;assert not external,external
    page.context.close()

if __name__=='__main__':
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(GAME)))
    worker=Thread(target=server.serve_forever,daemon=True);worker.start()
    try:
        with sync_playwright() as pw:
            browser=launch(pw)
            try:
                for width,height in ((320,700),(390,844),(430,932),(1280,900)):
                    check(browser,f'http://127.0.0.1:{server.server_port}/',width,height)
            finally:browser.close()
    finally:server.shutdown();worker.join();server.server_close()
    print('Points et carrés : 320/390/430/1280, 44px, clavier, stabilité des cibles, solo/duo et revanche.')

"""Reviewed first-party candidate on isolated loopback, sandboxed Chromium."""
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
from sandboxed_chromium import launch
GAME=Path(__file__).resolve().parents[1]/'studio/games/signaux-du-port'
SOLUTIONS=[[0,5,10],[1,6,11,12],[0,3,5,10,15],[2,4,7,9,13],[0,2,7,8,13,15],[1,3,4,6,9,11,14]]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*_):pass
    def do_GET(self):
        if self.path=='/favicon.ico':
            self.send_response(204);self.end_headers();return
        super().do_GET()
def touch(page,i):
    lamp=page.locator('.lamp').nth(i);expect(lamp).to_be_enabled()
    rect=lamp.bounding_box();assert rect and rect['height']>=44 and rect['width']>=44
    lamp.tap()
def visible_focus(locator):
    expect(locator).to_be_focused()
    assert locator.evaluate("e=>e.matches(':focus-visible') && parseFloat(getComputedStyle(e).outlineWidth)>=2")
def go_to(page,i):
    # Arrow navigation from actual focused position, no synthetic focus/DOM state.
    current=page.locator('.lamp').evaluate_all("els=>els.indexOf(document.activeElement)")
    assert current>=0
    for _ in range(abs(i//4-current//4)):page.keyboard.press('ArrowDown' if i//4>current//4 else 'ArrowUp')
    for _ in range(abs(i%4-current%4)):page.keyboard.press('ArrowRight' if i%4>current%4 else 'ArrowLeft')
    visible_focus(page.locator('.lamp').nth(i))
def check(browser,origin,width,height):
    mobile=width<700;reduced=width==430
    page=browser.new_page(viewport={'width':width,'height':height},is_mobile=mobile,has_touch=mobile,reduced_motion='reduce' if reduced else 'no-preference')
    errors=[];blocked=[];bad=[]
    page.on('pageerror',lambda event:errors.append(str(event)))
    page.on('console',lambda msg:errors.append(msg.text) if msg.type=='error' else None)
    page.on('response',lambda r:bad.append(r.url) if r.status>=400 else None)
    def guard(route):
        if urlsplit(route.request.url).netloc==urlsplit(origin).netloc:route.continue_()
        else:blocked.append(route.request.url);route.abort()
    page.route('**/*',guard);page.goto(origin)
    expect(page.get_by_role('heading',name='Signaux du port')).to_be_visible()
    assert page.evaluate('innerWidth')==width and page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    lamps=page.locator('.lamp');expect(lamps).to_have_count(16)
    for i in range(16):
        rect=lamps.nth(i).bounding_box();assert rect and rect['height']>=44 and rect['width']>=44
    # True keyboard focus from initial tab sequence; one move and Ctrl+Z.
    page.keyboard.press('Tab');visible_focus(page.locator('#level'))
    page.keyboard.press('Tab');visible_focus(lamps.nth(0))
    before=lamps.evaluate_all("els=>els.map(e=>e.getAttribute('aria-pressed'))")
    page.keyboard.press('Enter');visible_focus(lamps.nth(0))
    expect(page.locator('#left')).to_have_text('4')
    assert sum(a!=b for a,b in zip(before,lamps.evaluate_all("els=>els.map(e=>e.getAttribute('aria-pressed'))")))==7
    page.keyboard.press('Control+z');visible_focus(lamps.nth(0));expect(page.locator('#left')).to_have_text('5')
    assert before==lamps.evaluate_all("els=>els.map(e=>e.getAttribute('aria-pressed'))")
    # Repeat same cell to exhaust budget, then undo and reset.
    for _ in range(5):page.keyboard.press('Space')
    visible_focus(page.locator('#undo'));expect(page.locator('#result')).to_have_attribute('data-state','lost')
    expect(page.locator('.lamp:enabled')).to_have_count(0)
    page.keyboard.press('Enter');expect(page.locator('#result')).to_have_attribute('data-state','playing')
    expect(page.locator('#left')).to_have_text('1')
    page.keyboard.press('Tab');visible_focus(page.locator('#reset'));page.keyboard.press('Enter');visible_focus(lamps.nth(0))
    expect(page.locator('#left')).to_have_text('5')
    # Win all six levels, using real touch or keyboard arrows/Enter.
    for round,route in enumerate(SOLUTIONS):
        expect(page.locator('#level')).to_have_value(str(round))
        for i in route:
            if mobile:touch(page,i)
            else:
                go_to(page,i);page.keyboard.press('Enter')
        expect(page.locator('#result')).to_have_attribute('data-state','won')
        expect(page.locator('.lamp.on')).to_have_count(16)
        expect(page.locator('#left')).to_have_text('2')
        next_button=page.locator('#next' if round<5 else '#reset')
        expect(next_button).to_be_focused()
        for selector in ('#undo','#reset','#next') if round<5 else ('#undo','#reset'):
            rect=page.locator(selector).bounding_box();assert rect and rect['width']>=44 and rect['height']>=44
        if round<5:
            # undo from next hidden after the award, focus returns to grid.
            page.keyboard.press('Control+z');expect(page.locator('#result')).to_have_attribute('data-state','playing')
            expect(lamps.nth(0)).to_be_focused()
            if mobile:touch(page,route[-1])
            else:go_to(page,route[-1]);page.keyboard.press('Enter')
            expect(next_button).to_be_focused()
            page.keyboard.press('Enter');expect(lamps.nth(0)).to_be_focused()
        else:
            expect(page.locator('#info')).to_contain_text('Dernier quai réussi')
            expect(page.locator('#next')).to_be_hidden()
            page.keyboard.press('Enter');expect(lamps.nth(0)).to_be_focused()
            expect(page.locator('#result')).to_have_attribute('data-state','playing')
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    if reduced:
        assert page.locator('.bulb').first.evaluate("e=>getComputedStyle(e).transitionDuration")== '0s'
    assert not errors,errors;assert not blocked,blocked;assert not bad,bad
    assert page.evaluate("localStorage.length===0 && sessionStorage.length===0")
    page.close();print(f'Signaux {width}: six quais, défaites/annulation, clavier/tactile/focus, cibles 44 px',flush=True)
def main():
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=GAME));Thread(target=server.serve_forever,daemon=True).start()
    try:
        origin=f'http://127.0.0.1:{server.server_port}/'
        with sync_playwright() as pw:
            browser=launch(pw)
            try:
                for width,height in ((320,680),(390,844),(430,932),(1280,900)):check(browser,origin,width,height)
            finally:browser.close()
    finally:server.shutdown();server.server_close()
if __name__=='__main__':main()

"""Real loopback Chromium, native input, no state injection, sandbox required."""
from functools import lru_cache, partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect
from sandboxed_chromium import launch

GAME=Path(__file__).resolve().parents[1]/'studio/games/duel-de-nim'


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*_): pass
    def do_GET(self):
        if self.path=='/favicon.ico': self.send_response(204);self.end_headers();return
        super().do_GET()


@lru_cache(None)
def winning(board):
    for i,n in enumerate(board):
        for take in range(1,n+1):
            after=board[:i]+(n-take,)+board[i+1:]
            if not winning(after):return True
    return False


def optimal(board):
    for i,n in enumerate(board):
        for take in range(1,n+1):
            if not winning(board[:i]+(n-take,)+board[i+1:]):return i,take
    return next((i,1) for i,n in enumerate(board) if n)


def check(browser,origin,width,height):
    mobile=width<650
    page=browser.new_page(viewport={'width':width,'height':height},is_mobile=mobile,has_touch=mobile,
                          reduced_motion='reduce' if width in (320,430) else 'no-preference')
    errors=[];external=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.on('console',lambda m:errors.append(m.text) if m.type=='error' else None)
    def guard(route):
        if urlsplit(route.request.url).netloc==urlsplit(origin).netloc:route.continue_()
        else:external.append(route.request.url);route.abort()
    page.route('**/*',guard)
    def press(selector):
        node=page.locator(selector)
        if mobile:node.tap()
        else:node.focus();page.keyboard.press('Enter')
    def heaps():return tuple(page.locator('.pile:visible .pile-count').evaluate_all('els=>els.map(e=>Number(e.textContent))'))
    def layout():
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'),width
        for control in page.locator('button:visible,select:visible,summary:visible').all():
            box=control.bounding_box();assert box and min(box['width'],box['height'])>=44-.01,(width,control.inner_text(),box)
        return page.locator('#level,#mode,#status,.pile:visible,.quantities button,#preview,#take,#result-title,#last,#reset').evaluate_all(
            'nodes=>nodes.map(n=>{const r=n.getBoundingClientRect();return [r.x+scrollX,r.y+scrollY,r.width,r.height]})')
    def stable(before):
        after=layout();assert len(after)==len(before)
        assert all(abs(a-b)<=.25 for x,y in zip(before,after) for a,b in zip(x,y)),(width,before,after)
    def move(i,n,before):
        starting=heaps()
        press(f'[data-heap="{i}"]');press(f'[data-amount="{n}"]')
        expect(page.locator(f'[data-heap="{i}"]')).to_have_attribute('aria-pressed','true')
        expect(page.locator(f'[data-amount="{n}"]')).to_have_attribute('aria-pressed','true')
        expect(page.locator(f'[data-heap="{i}"] [data-preview=true]')).to_have_count(n)
        stable(before);press('#take');stable(before)
        if page.locator('#mode').input_value()=='local':
            assert heaps()==starting[:i]+(starting[i]-n,)+starting[i+1:]
    try:
        assert page.goto(origin+'/').status==200
        expect(page.locator('h1')).to_have_text('Duel de Nim')
        expect(page.locator('#level option')).to_have_count(5)
        expect(page.locator('[data-amount]')).to_have_count(8)
        # Keyboard targets remain genuine buttons; arrows and digits scoped.
        page.locator('[data-heap="0"]').focus();page.keyboard.press('ArrowDown')
        expect(page.locator('[data-heap="1"]')).to_be_focused()
        page.locator('[data-amount="1"]').focus();page.keyboard.press('3')
        expect(page.locator('[data-amount="3"]')).to_be_focused()
        expect(page.locator('#preview')).to_contain_text('Tas B : 3 jetons')
        page.locator('#mode').select_option('local');before=layout();assert heaps()==(3,4,5)
        for first in ('A','B'):
            expect(page.locator('#turn')).to_have_text('Joueur '+first)
            expect(page.locator('#starter')).to_have_text('Départ : Joueur '+first)
            for i,n in enumerate((3,4,5)):move(i,n,before)
            expect(page.locator('#result')).to_have_attribute('data-state','won')
            expect(page.locator('#status')).to_contain_text('Victoire du joueur '+first)
            expect(page.locator('#take')).to_have_attribute('aria-disabled','true')
            press('#reset');stable(before)
        # Every table is playable solo; robot starts on the two balanced tables.
        for index in range(5):
            page.locator('#mode').select_option('solo');page.locator('#level').select_option(str(index))
            page.wait_for_function("['Toi','Terminé'].includes(document.querySelector('#turn').textContent)")
            expect(page.locator('#starter')).to_have_text('Départ : '+('Robot' if index in (1,4) else 'Toi'))
            before=layout();turns=0
            while page.locator('#result').get_attribute('data-state')=='playing':
                board=heaps();i,n=optimal(board);move(i,n,before)
                page.wait_for_function("['Toi','Terminé'].includes(document.querySelector('#turn').textContent)");stable(before)
                turns+=1;assert turns<=15
            expect(page.locator('#result')).to_have_attribute('data-state','won')
            expect(page.locator('#status')).to_contain_text('Victoire !')
        # A bad strategy is punished. No blind easy robot.
        page.locator('#level').select_option('0');before=layout();turns=0
        while page.locator('#result').get_attribute('data-state')=='playing':
            i=next(i for i,n in enumerate(heaps()) if n);move(i,1,before)
            page.wait_for_function("['Toi','Terminé'].includes(document.querySelector('#turn').textContent)");stable(before)
            turns+=1;assert turns<=12
        expect(page.locator('#result')).to_have_attribute('data-state','lost')
        expect(page.locator('#status')).to_contain_text('Tu as perdu')
        # Real in-flight robot callback cancelled on mode switch; external focus retained.
        if width==1280:
            page.locator('#level').select_option('1')
            expect(page.locator('#turn')).to_have_text('Robot')
            page.locator('#mode').select_option('local');page.locator('#mode').focus();board=heaps()
            page.wait_for_timeout(350);assert heaps()==board;expect(page.locator('#mode')).to_be_focused()
        assert page.evaluate('localStorage.length===0 && sessionStorage.length===0')
        assert not errors and not external,(errors,external)
    finally:page.context.close()


if __name__=='__main__':
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(GAME)))
    worker=Thread(target=server.serve_forever,daemon=True);worker.start()
    try:
        with sync_playwright() as pw:
            browser=launch(pw)
            try:
                for width,height in ((320,620),(390,844),(430,932),(1280,900)):
                    check(browser,f'http://127.0.0.1:{server.server_port}',width,height)
            finally:browser.close()
    finally:server.shutdown();worker.join();server.server_close()
    print('Duel de Nim : 4 tailles, clavier/tactile, cibles stables, duel, robot, focus et revanche.')

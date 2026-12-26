"""Candidate UI on real sandboxed Chromium, loopback only; no state injection."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect
from sandboxed_chromium import launch

GAME = Path(__file__).resolve().parents[1] / 'studio/games/ricochets-du-quai'
BEST = [[('SE', 7), ('N', 7), ('SE', 7)], [('NO', 7), ('E', 7), ('SE', 7)], [('SO', 7), ('O', 7), ('SE', 7)]]
WORST = [[('N', 3)]*3, [('N', 3)]*3, [('E', 3), ('N', 3), ('N', 3)]]
MAX = [16, 17, 16]


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def do_GET(self):
        if self.path == '/favicon.ico':
            self.send_response(204)
            self.end_headers()
            return
        super().do_GET()


def check(browser, origin, width, height, index):
    touch = width < 700
    reduced = width in (320, 430)
    page = browser.new_page(viewport={'width': width, 'height': height}, is_mobile=touch,
                            has_touch=touch, reduced_motion='reduce' if reduced else 'no-preference')
    errors, external = [], []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None)

    def guard(route):
        if urlsplit(route.request.url).netloc == urlsplit(origin).netloc:
            route.continue_()
        else:
            external.append(route.request.url)
            route.abort()

    page.route('**/*', guard)
    page.goto(origin)
    expect(page.get_by_role('heading', name='Les Ricochets du quai')).to_be_visible()
    page.locator('#level').select_option(str(index))

    def press(selector):
        loc = page.locator(selector)
        expect(loc).to_be_enabled()
        if touch:
            loc.tap()
        else:
            loc.focus()
            page.keyboard.press('Enter')

    def positions():
        return page.evaluate("""() => [...document.querySelectorAll('#board,button,select')].map(el=>{
            const r=el.getBoundingClientRect();return [r.x+scrollX,r.y+scrollY,r.width,r.height];})""")

    def stable(before):
        after = positions()
        assert len(after) == len(before)
        assert all(abs(a-b) < .25 for old, new in zip(before, after) for a,b in zip(old,new)), (width,before,after)

    def layout():
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), width
        for loc in page.locator('button:visible,select:visible,summary:visible').all():
            box = loc.bounding_box()
            assert box and min(box['width'],box['height']) >= 44-.01, (width,loc.inner_text(),box)
        assert page.locator('.cell').count() == 36
        assert page.locator('[data-palet="yes"]').count() == 1
        assert page.locator('[data-dir][aria-pressed=true]').count() == 1
        assert page.locator('[data-power][aria-pressed=true]').count() == 1

    def shot(action, player=0):
        d,p = action
        before = positions()
        press(f'[data-dir="{d}"]')
        press(f'[data-power="{p}"]')
        stable(before)
        preview = int(page.locator('#preview-points').inner_text().split()[0])
        score = int(page.locator(f'#score{player}').inner_text())
        assert page.locator('[data-landing=yes]').count() == 1
        expect(page.locator('#route')).not_to_be_empty()
        press('#fire')
        expect(page.locator('#result')).not_to_have_attribute('data-state','moving',timeout=2000)
        expect(page.locator(f'#score{player}')).to_have_text(str(score+preview))
        stable(before)
        layout()

    layout()
    if not touch:
        page.locator('[data-dir=N]').focus()
        page.keyboard.press('PageUp')
        expect(page.locator('[data-dir=NE]')).to_be_focused()
        expect(page.locator('[data-dir=NE]')).to_have_attribute('aria-pressed','true')
    for move in BEST[index]:
        shot(move)
    expect(page.locator('#result')).to_have_attribute('data-state','won')
    expect(page.locator('#score0')).to_have_text(str(MAX[index]))
    expect(page.locator('#fire')).to_be_disabled()
    expect(page.locator('#status')).to_contain_text('Victoire')
    press('#reset')
    expect(page.locator('#score0')).to_have_text('0')
    for move in WORST[index]:
        shot(move)
    expect(page.locator('#result')).to_have_attribute('data-state','lost')
    page.locator('#mode').select_option('local')
    for move in BEST[index]:
        expect(page.locator('#turn')).to_contain_text('joueur A')
        shot(move, 0)
        expect(page.locator('#turn')).to_contain_text('joueur B')
        shot(move, 1)
    expect(page.locator('#result')).to_have_attribute('data-state','draw')
    expect(page.locator('#status')).to_contain_text('Égalité')
    expect(page.locator('#shots0')).to_have_text('3/3 impulsions')
    expect(page.locator('#shots1')).to_have_text('3/3 impulsions')
    press('#reset')
    expect(page.locator('#turn')).to_contain_text('joueur B')
    expect(page.locator('#score0')).to_have_text('0')
    expect(page.locator('#score1')).to_have_text('0')
    assert not errors and not external, (width,errors,external)
    page.context.close()


def main():
    server = ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(GAME)))
    thread = Thread(target=server.serve_forever,daemon=True);thread.start()
    try:
        origin=f'http://127.0.0.1:{server.server_port}/'
        with sync_playwright() as pw:
            browser=launch(pw)
            try:
                for width,height,index in ((320,620,0),(390,844,1),(430,932,2),(1280,900,0)):
                    check(browser,origin,width,height,index)
            finally:
                browser.close()
    finally:
        server.shutdown();thread.join();server.server_close()
    print('Ricochets : quatre tailles, trajectoire, 44 px, solo et duel local vérifiés.')


if __name__ == '__main__':
    main()

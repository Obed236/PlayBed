"""Real, sandboxed browser contract for the reviewed standalone package."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright, expect
from sandboxed_chromium import launch

GAME = Path(__file__).resolve().parents[1] / 'studio/games/cribbage'


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


def geometry(page):
    return page.locator('#hand button, #action').evaluate_all(
        'nodes=>nodes.map(n=>{const r=n.getBoundingClientRect();return [r.x,r.y,r.width,r.height]})')


def stable(a,b):
    assert len(a)==len(b)
    assert all(abs(x-y)<=.25 for u,v in zip(a,b) for x,y in zip(u,v)), (a,b)


def check(browser, base, width):
    context=browser.new_context(viewport={'width':width,'height':844},is_mobile=width<700,has_touch=width<700,reduced_motion='reduce')
    page=context.new_page()
    # Deterministic deck sampling, not mutation of match state.
    page.add_init_script('Math.random=()=>.042')
    errors=[];external=[]
    page.on('pageerror',lambda e: errors.append(str(e)))
    def route(request):
        if request.request.url.startswith(base+'/'):
            request.continue_()
        else:
            external.append(request.request.url)
            request.abort()
    page.route('**/*',route)
    try:
        page.goto(base+'/')
        expect(page.get_by_role('heading',name='Cribbage')).to_be_visible()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        for rect in page.locator('button,select,summary').evaluate_all('nodes=>nodes.map(n=>{const r=n.getBoundingClientRect();return [r.width,r.height]})'):
            assert min(rect)>=44-.01,(width,rect)
        page.locator('#mode').select_option('duel')
        cards=page.locator('#hand button')
        action=page.locator('#action')
        expect(cards).to_have_count(6)
        expect(page.locator('#hand [data-hidden="yes"]')).to_have_count(6)
        expect(page.locator('#status')).to_contain_text('Joueur 1')
        expect(action).to_have_text('Afficher ma main')
        action.click()
        expect(page.locator('#hand [data-hidden="no"]')).to_have_count(6)
        expect(cards.first).to_be_focused()
        before=geometry(page)
        page.keyboard.press('ArrowRight')
        expect(cards.nth(1)).to_be_focused()
        page.keyboard.press('Enter')
        expect(cards.nth(1)).to_have_attribute('aria-pressed','true')
        expect(action).to_be_disabled()
        page.keyboard.press('ArrowLeft')
        page.keyboard.press('Space')
        expect(action).to_be_enabled()
        stable(before,geometry(page))
        action.click()
        expect(page.locator('#hand [data-hidden="yes"]')).to_have_count(6)
        expect(page.locator('#status')).to_contain_text('Joueur 2')
        expect(action).to_have_text('Afficher ma main')
        action.click()
        cards.nth(0).click();cards.nth(1).click();action.click()
        expect(page.locator('#cut')).not_to_have_text('Cachée')
        expect(page.locator('#hand [data-hidden="yes"]')).to_have_count(6)
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        # Play a complete real match; no hidden card or score state injected.
        for _ in range(650):
            status=page.locator('#status').inner_text()
            if 'gagne' in status:
                break
            label=action.inner_text()
            if label=='Afficher ma main':
                expect(page.locator('#hand [data-hidden="yes"]')).to_have_count(6)
                action.click()
            elif label=='Donner 2 cartes':
                cards.nth(0).click();cards.nth(1).click();action.click()
            elif label=='Choisis une carte':
                enabled=page.locator('#hand button:enabled')
                assert enabled.count()>0
                enabled.first.click()
            elif label in ('Compter la main','Compter le crib','Manche suivante'):
                action.click()
            else:
                raise AssertionError((status,label))
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        else:
            raise AssertionError('Partie non terminée')
        expect(page.locator('#status')).to_contain_text('gagne')
        winner = 0 if 'Joueur 1 gagne' in page.locator('#status').inner_text() else 1
        expect(page.locator(f'#score{winner}')).to_have_text('121 / 121')
        assert int(page.locator(f'#score{1-winner}').inner_text().split('/')[0]) < 121
        expect(action).to_have_text('Revanche')
        expect(page.locator('#hand [data-hidden="yes"]')).to_have_count(6)
        action.click()
        expect(page.locator('#score0')).to_have_text('0 / 121');expect(page.locator('#score1')).to_have_text('0 / 121')
        expect(page.locator('#status')).to_contain_text('Joueur 2')
        # Solo callback must not steal focus from selection mode.
        page.locator('#mode').select_option('solo')
        cards.nth(0).click();cards.nth(1).click();action.click()
        page.locator('#mode').focus()
        expect(page.locator('#status')).to_have_text('Pose une carte sans dépasser 31.')
        expect(page.locator('#mode')).to_be_focused()
        assert not errors and not external,(errors,external)
    finally:
        context.close()


def main():
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=GAME))
    worker=Thread(target=server.serve_forever,daemon=True);worker.start()
    try:
        with sync_playwright() as pw:
            browser=launch(pw)
            try:
                for width in (320,390,430,1280):
                    check(browser,f'http://127.0.0.1:{server.server_port}',width)
            finally:
                browser.close()
    finally:
        server.shutdown();server.server_close();worker.join()
    print('Cribbage: navigateur sandboxé, quatre tailles, règles, clavier, passation et revanche.')


if __name__=='__main__':
    main()

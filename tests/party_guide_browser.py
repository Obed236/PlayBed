"""Public guide in real sandboxed Chromium; no room creation or user data."""
import os
from pathlib import Path
import tempfile
from threading import Thread
from urllib.parse import urlsplit, parse_qs
from playwright.sync_api import sync_playwright,expect
from werkzeug.serving import make_server
from sandboxed_chromium import launch

PATH='/guides/jouer-a-playbed-party'


def check(browser,base,width,height):
    page=browser.new_page(viewport={'width':width,'height':height},is_mobile=width<700,has_touch=width<700,reduced_motion='reduce')
    errors=[];blocked=[]
    page.on('pageerror',lambda error:errors.append(str(error)))
    def guard(route):
        if route.request.url.startswith(base+'/'):route.continue_()
        else:blocked.append(route.request.url);route.abort()
    page.route('**/*',guard)
    try:
        page.goto(base+PATH)
        expect(page.get_by_role('heading',name='Jouer à PlayBed Party',exact=True)).to_be_visible()
        expect(page.locator('[data-party-guide-game]')).to_have_count(26)
        expect(page.locator('[data-guest-invite=yes]')).to_have_count(26)
        expect(page.locator('[data-classroom=yes]')).to_have_count(12)
        expect(page.locator('[data-party-duration]')).to_have_count(26)
        expect(page.locator('#party-village [data-party-duration]')).to_have_text('35 s la nuit, 65 s le jour')
        for theme in ('dark','light'):
            if page.locator('html').get_attribute('data-theme')!=theme:
                page.locator('#themeToggle').click()
            expect(page.locator('html')).to_have_attribute('data-theme',theme)
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'),(width,theme)
            links=page.locator('.party-guide-toc a,.party-guide-actions a,.party-guide-intro > a')
            for rect in links.evaluate_all('els=>els.map(e=>{const r=e.getBoundingClientRect();return [r.x,r.width,r.height]})'):
                assert rect[0]>=-.5 and min(rect[1],rect[2])>=43.99 and rect[0]+rect[1]<=width+.5,(width,theme,rect)
        # All fragment targets exist, and native keyboard navigation moves
        # focus to the selected activity (not a synthetic JS jump).
        links=page.locator('.party-guide-toc a')
        assert len(set(links.evaluate_all('els=>els.map(e=>e.getAttribute("href"))')))==26
        nav=page.locator('a[href="#party-bingo"]').first
        nav.focus();page.keyboard.press('Tab');page.keyboard.press('Shift+Tab')
        expect(nav).to_be_focused()
        assert nav.evaluate('e=>e.matches(":focus-visible") && parseFloat(getComputedStyle(e).outlineWidth)>=3')
        page.keyboard.press('Enter');page.wait_for_url(base+PATH+'#party-bingo')
        activity=page.locator('#party-bingo');expect(activity).to_be_focused()
        position=activity.locator('h3').evaluate('e=>({y:e.getBoundingClientRect().top,header:document.querySelector(".pb-header-shell").getBoundingClientRect().bottom})')
        assert position['y']>=position['header']-1 and position['y']<height-44,(width,position)
        activity.get_by_role('link',name='Retour au sommaire').click();page.wait_for_url(base+PATH+'#sommaire-party')
        expect(page.locator('#sommaire-party')).to_be_focused()
        # Reach the guide from the catalogue without authentication, then the
        # precise protected salon through its play CTA, never a room mutation.
        page.goto(base+'/jeux?mode=online&q=Bingo')
        card=page.locator('[data-game-slug="party-bingo"]')
        expect(card.get_by_role('link',name='Règles')).to_be_visible()
        card.get_by_role('link',name='Règles').click();page.wait_for_url(base+PATH+'#party-bingo')
        expect(page.locator('#party-bingo')).to_be_visible()
        page.locator('#party-bingo').get_by_role('link',name='Jouer à Bingo').click()
        page.wait_for_url(lambda url:urlsplit(url).path=='/compte/invite')
        expect(page.locator('#guest-pseudo')).to_be_visible()
        assert parse_qs(urlsplit(page.url).query)['next']==['/salles?jeu=party&party_game=bingo']
        assert not errors and not blocked,(errors,blocked)
    finally:page.context.close()


if __name__=='__main__':
    with tempfile.TemporaryDirectory() as temp:
        os.environ.update(PLAYBED_SQLITE_PATH=str(Path(temp)/'party-guide.db'),DATABASE_URL='',SECRET_KEY='guide-browser-fictitious',SESSION_COOKIE_SECURE='0',PLAYBED_ADSENSE_ENABLED='0')
        from wsgi import app
        server=make_server('127.0.0.1',0,app,threaded=True)
        worker=Thread(target=server.serve_forever,daemon=True);worker.start()
        base=f'http://127.0.0.1:{server.server_port}'
        try:
            with sync_playwright() as pw:
                browser=launch(pw)
                try:
                    for width,height in ((320,844),(390,844),(430,844),(1280,900)):
                        check(browser,base,width,height)
                        print(f'{width} guide public: liens, focus, taille et retour salon exact vérifiés')
                finally:browser.close()
        finally:server.shutdown();worker.join();server.server_close()

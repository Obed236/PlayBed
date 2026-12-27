"""Actual mobile launch modes: every affected title, compact controls, genuine starts."""
import os
from pathlib import Path
import tempfile
from threading import Thread

from playwright.sync_api import expect, sync_playwright
from werkzeug.serving import make_server
from guest_browser_onboarding import choose_guest_on_page
from sandboxed_chromium import launch

FAMILIES=(
    (('puissance4','reversi'),{'solo','local','online'},'.strategy-play'),
    (('echecs','dames'),{'solo','local','online'},'.classics-play'),
    (('bataille-navale',),{'solo','online'},'#nc-game'),
    (('huit-americain',),{'solo','local','online'},'#nc-lobby'),
    (('go','hex','dames-chinoises','renard-poules','lignes-action','ataxx'),{'solo','local'},'.ag-play'),
    (('gomoku','awale','backgammon','moulin'),{'solo','local'},'.bp-play'),
    (('dominos','president'),{'solo','local'},'#tt-match'),
    (('rami',),{'solo'},'#tt-match'),
)


def check(browser,base,width,height,theme):
    page=browser.new_page(viewport={'width':width,'height':height},is_mobile=True,has_touch=True,reduced_motion='reduce')
    page.add_init_script(f"localStorage.setItem('playbed-theme','{theme}')")
    page.route('**/*',lambda route:route.continue_() if route.request.url.startswith(base+'/') else route.abort())
    page.set_extra_http_headers({'X-Forwarded-For':f'198.18.96.{70+width%100}'})
    errors=[];page.on('pageerror',lambda error:errors.append(str(error)))
    def fits(control,limit=None):
        expect(control).to_be_visible()
        rect=control.bounding_box()
        assert rect and min(rect['width'],rect['height'])>=44-.01,(width,height,page.url,rect)
        bottom=height if limit is None else limit
        assert rect['y']>=-1 and rect['y']+rect['height']<=bottom+1,(width,height,page.url,rect,bottom)
        result=control.evaluate("""e=>{const r=e.getBoundingClientRect(),at=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);return !!at&&e.contains(at)}""")
        assert result,(page.url,control.evaluate('e=>e.outerHTML'))
    def menu_check(slug,modes):
        page.goto(base+'/start/'+slug)
        menu=page.locator('.pb-launch-menu')
        expect(menu).to_be_visible()
        expect(page.locator('html')).to_have_attribute('data-theme',theme)
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'),page.url
        page.evaluate('window.scrollTo(0,0)')
        buttons=menu.locator('button[data-mode]')
        assert set(buttons.evaluate_all('els=>els.map(e=>e.dataset.mode)'))==modes
        for button in buttons.all():fits(button)
        for parameter in menu.locator('select,input:not([type=hidden])').all():
            if parameter.is_visible():fits(parameter)
        if 'online' in modes:
            join=menu.locator(':is(.strategy-join,.classics-join,#nc-join) button')
            fits(join)
        art=menu.locator('div[aria-hidden=true]')
        expect(art).to_have_count(1)
        if height<=740:expect(art).not_to_be_visible()
        else:
            expect(art).to_be_visible()
            assert art.bounding_box()['y']>=max(b.bounding_box()['y']+b.bounding_box()['height'] for b in buttons.all())
        for summary in menu.locator('summary').all():
            # Rules remain accessible and collapsed; they no longer crowd modes.
            expect(summary).to_be_visible()
            assert summary.bounding_box()['height']>=44
    try:
        # The route from the actual catalogue first establishes the pseudo once.
        page.goto(base+'/start/puissance4')
        choose_guest_on_page(page,base,'/start/puissance4',f'compactlaunch{width}')
        for slugs,modes,_ in FAMILIES:
            for slug in slugs:menu_check(slug,modes)
        # One genuine start per family, including a real online capacity.
        for slug,mode,play in (
            ('puissance4','solo','.strategy-play'),('echecs','solo','.classics-play'),
            ('bataille-navale','solo','#nc-game'),('huit-americain','online','#nc-lobby'),
            ('go','local','.ag-play'),('backgammon','solo','.bp-play'),('dominos','local','#tt-match'),
        ):
            page.goto(base+'/start/'+slug)
            if slug=='echecs':page.locator('#classics-level').select_option('difficile')
            if slug=='huit-americain':page.locator('#nc-cap').fill('4')
            if slug=='dominos':page.locator('#tt-count').select_option('3')
            page.locator(f'.pb-launch-menu button[data-mode={mode}]').click()
            expect(page.locator(play)).to_be_visible(timeout=12000)
            expect(page.locator('.pb-launch-menu')).not_to_be_visible()
            if slug=='huit-americain':
                code=page.locator('#nc-lobby-code').inner_text()
                assert len(code)==5 and code.isdigit()
                assert page.request.get(base+'/api/naval-cards/huit-americain?code='+code).json()['capacity']==4
        # Public rules/SEO entry still reaches the same game with no extra step.
        page.goto(base+'/jeux/grille-binaire')
        start=page.get_by_role('link',name='Jouer maintenant')
        page.evaluate('window.scrollTo(0,0)')
        dock=page.locator('.pb-mobile-nav')
        limit=dock.bounding_box()['y'] if dock.is_visible() else height
        fits(start,limit)
        expect(page.get_by_role('heading',name='Règles',exact=True)).to_be_visible()
        start.click()
        expect(page.locator('#plateau')).to_be_visible()
        assert not errors,errors
    finally:page.context.close()


if __name__=='__main__':
    with tempfile.TemporaryDirectory() as folder, sync_playwright() as pw:
        os.environ.update(PLAYBED_SQLITE_PATH=str(Path(folder)/'launch.db'),DATABASE_URL='',SECRET_KEY='launch-menu-fixture',SESSION_COOKIE_SECURE='0')
        from app import app
        server=make_server('127.0.0.1',0,app,threaded=True)
        thread=Thread(target=server.serve_forever,daemon=True);thread.start()
        try:
            browser=launch(pw)
            try:
                for width,height,theme in ((320,568,'dark'),(390,844,'light')):
                    check(browser,f'http://127.0.0.1:{server.server_port}',width,height,theme)
            finally:browser.close()
        finally:server.shutdown();thread.join();server.server_close()
    print('Lancements : 19 jeux, 2 mobiles, modes/paramètres, départs réels et règles publiques.')

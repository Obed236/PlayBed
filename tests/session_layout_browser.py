"""Real mobile game shell checks with isolated room fixtures."""
import os
import tempfile
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect
from werkzeug.serving import make_server
from sandboxed_chromium import launch


def check(browser,base,width):
    pg=browser.new_page(viewport={'width':width,'height':844},
                        has_touch=width<700,is_mobile=width<700,reduced_motion='reduce')
    errors=[]
    pg.on('pageerror',lambda error:errors.append(str(error)))
    pg.route('**/*',lambda route:route.continue_() if route.request.url.startswith(base+'/') else route.abort())
    pg.set_extra_http_headers({'X-Forwarded-For':f'198.51.100.{width%230+10}'})
    try:
        pg.goto(base+'/salles')
        pg.locator('#guest-pseudo').fill('shellqa'+str(width))
        pg.locator('#guest-pseudo-form button').click()
        pg.wait_for_url(base+'/salles')
        for game in ('action-verite','party','imposteur'):
            pg.goto(base+'/salles')
            pg.locator(f'[data-pick="{game}"]').click()
            form=pg.locator(f'[data-create="{game}"]')
            if game=='action-verite':form.locator('[name=age]').fill('22')
            if game=='party':form.locator('[name=game]').select_option('bingo')
            form.locator('button[type=submit]').click()
            pg.wait_for_url(lambda url:urlsplit(url).path not in ('/salles','/imposteur/creer','/action-verite/classe/creer'))
            expect(pg.locator('body')).to_have_class(__import__('re').compile(r'\bpb-session-page\b'))
            expect(pg.locator('.pb-site-footer')).to_have_count(0)
            expect(pg.locator('.pb-header-shell')).to_be_visible()
            assert pg.evaluate('document.documentElement.scrollWidth <= innerWidth'),(width,game)
            if width<700:
                expect(pg.locator('.pb-mobile-nav')).to_be_visible()
                assert pg.evaluate("parseFloat(getComputedStyle(document.body).paddingBottom)")<=100,(width,game)
            if game=='action-verite':
                button=pg.get_by_role('button',name='Fermer la classe')
                button.scroll_into_view_if_needed()
                # Scrolling to the document end must not leave the last action
                # behind the fixed navigation, or a duplicate blank footer.
                pg.evaluate('window.scrollTo(0,document.documentElement.scrollHeight)')
                if width<700:
                    nav=pg.locator('.pb-mobile-nav').bounding_box();rect=button.bounding_box()
                    assert rect and nav and rect['y']+rect['height']<=nav['y']+1,(width,rect,nav)
        pg.goto(base+'/start/pom')
        pg.wait_for_url(base+'/play/pom')
        expect(pg.locator('.pb-site-footer')).to_have_count(0)
        if width<700:expect(pg.locator('.pb-mobile-nav')).to_be_hidden()
        pg.goto(base+'/jeux')
        expect(pg.locator('.pb-site-footer')).to_have_count(1)
        assert not errors,errors
    finally:
        pg.context.close()


if __name__=='__main__':
    with tempfile.TemporaryDirectory() as temp:
        os.environ.update(PLAYBED_SQLITE_PATH=str(Path(temp)/'layout.db'),DATABASE_URL='',
                          SECRET_KEY='layout-browser-fictional',SESSION_COOKIE_SECURE='0',PLAYBED_ADSENSE_ENABLED='0')
        from wsgi import app
        server=make_server('127.0.0.1',0,app,threaded=True)
        thread=Thread(target=server.serve_forever,daemon=True);thread.start()
        base=f'http://127.0.0.1:{server.server_port}'
        try:
            with sync_playwright() as pw:
                br=launch(pw)
                try:
                    for width in (320,390,430,1280):
                        check(br,base,width)
                        print(f'{width}px : salles de jeu sans footer ni recouvrement, catalogue intact')
                finally:br.close()
        finally:server.shutdown();thread.join();server.server_close()

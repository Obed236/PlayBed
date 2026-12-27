"""Studio public/administrative UI on loopback; never launch candidate code."""
import os
from pathlib import Path
import tempfile
from threading import Thread
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright, expect
from werkzeug.serving import make_server
from sandboxed_chromium import launch


def geometry(page, controls):
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), page.url
    for control in page.locator(controls).all():
        box = control.bounding_box()
        assert box and min(box['width'],box['height']) >= 44, (page.url,box,control.inner_text())


def filters_keyboard(page, selectors):
    page.locator(selectors[0]).focus()
    for selector in selectors[1:]:
        page.keyboard.press('Tab')
        field = page.locator(selector)
        expect(field).to_be_focused()
        assert field.evaluate('e=>getComputedStyle(e).outlineStyle') != 'none'


def check(browser, base):
    from studio.originals import APPROVED
    context = browser.new_context(viewport={'width':320,'height':700}, reduced_motion='reduce', has_touch=True)
    page = context.new_page()
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.route('**/*', lambda route: route.continue_() if route.request.url.startswith(base+'/') else route.abort())
    try:
        for width in (320,390,1280):
            page.set_viewport_size({'width':width,'height':844})
            assert page.goto(base+'/studio').status == 200
            expect(page.locator('main h1')).to_have_text('PLAYBED STUDIO')
            expect(page.locator('#studio-published-count')).to_have_text(str(len(APPROVED)))
            cards = page.locator('[data-studio-game]')
            expect(cards).to_have_count(len(APPROVED))
            assert set(cards.evaluate_all("es=>es.map(e=>e.dataset.studioGame)")) == set(APPROVED)
            assert len(page.locator('a[href="/studio/createur"]').all()) >= 2
            expect(page.locator('link[rel=canonical]')).to_have_attribute('href','https://playbed.fr/studio')
            assert not page.locator('main input[type=password],main form[method=post]').count()
            for card in cards.all():
                slug = card.get_attribute('data-studio-game')
                expect(card.locator('.studio-cover svg')).to_have_count(1)
                expect(card.locator('a').first).to_have_attribute('href','/start/'+slug)
                expect(card.locator('a').last).to_have_attribute('href','/jeux/'+slug)
            geometry(page,'.studio-public .studio-button,.studio-public .studio-nav a,.studio-public .studio-filter input,.studio-public .studio-filter select')
            filters_keyboard(page,['#studio-search','#studio-category','#studio-mode','.studio-filter button'])
            page.locator('#studio-search').fill('ricochets')
            page.locator('.studio-filter button').focus()
            page.keyboard.press('Enter')
            expect(page.locator('[data-studio-game]')).to_have_count(1)
            expect(page.locator('[data-studio-game]')).to_have_attribute('data-studio-game','ricochets-du-quai')
            expect(page.locator('meta[name=robots]')).to_have_attribute('content','noindex,follow')
            page.locator('.studio-card-actions a').last.click()
            assert urlsplit(page.url).path=='/jeux/ricochets-du-quai'
            page.go_back()
            page.locator('.studio-reset').click()
            expect(page.locator('[data-studio-game]')).to_have_count(len(APPROVED))
            # Native theme toggle, and local Studio colors in both themes.
            page.locator('#themeToggle').click()
            geometry(page,'.studio-public .studio-button,.studio-public .studio-nav a')
        page.goto(base+'/createur')
        assert urlsplit(page.url).path == '/studio/createur'
        expect(page.locator('nav.breadcrumb [href="/studio"]')).to_be_visible()
        assert page.locator('link[rel=canonical]').get_attribute('href')=='https://playbed.fr/studio/createur'
        page.locator('nav.breadcrumb [href="/studio"]').click()
        assert page.url==base+'/studio'
        page.goto(base+'/admin/studio')
        assert urlsplit(page.url).path=='/admin/login'
        page.locator('#username').fill('studioqaadmin')
        page.locator('#password').fill('private-local-studio-test')
        page.get_by_role('button',name='Se connecter').click()
        # The existing login may route directly to the dashboard.
        page.goto(base+'/admin/studio')
        expect(page.locator('main h1')).to_have_text('PlayBed Studio')
        for width in (320,390,1280):
            page.set_viewport_size({'width':width,'height':844})
            page.goto(base+'/admin/studio')
            expect(page.locator('#studio-published-count')).to_have_text(str(len(APPROVED)))
            assert page.locator('[data-studio-inventory]').count()>=len(APPROVED)
            expect(page.locator('.nav a[aria-current=page]')).to_have_attribute('href','/admin/studio')
            assert not page.locator('main form[method=post],main input[type=file]').count()
            geometry(page,'.studio-admin .studio-nav a,.studio-admin .studio-button,.studio-admin .studio-filter select,.studio-admin .studio-filter input')
            filters_keyboard(page,['#studio-admin-search','#studio-admin-category','#studio-admin-status','.studio-filter button'])
            page.locator('#studio-admin-search').fill('ricochets')
            page.locator('.studio-filter button').focus()
            page.keyboard.press('Enter')
            expect(page.locator('[data-studio-inventory]')).to_have_count(1)
            expect(page.locator('[data-studio-inventory]')).to_have_attribute('data-studio-inventory','ricochets-du-quai')
            row=page.locator('[data-studio-inventory]')
            expect(row.locator('details summary')).to_be_visible()
            row.locator('details summary').focus()
            page.keyboard.press('Enter')
            expect(row.locator('details')).to_have_attribute('open','')
            assert all(len(value)==64 for value in row.locator('details code').all_inner_texts())
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
            page.locator('#studio-admin-search').fill('aucun-titre-fictif-qa')
            page.locator('.studio-filter button').click()
            expect(page.locator('[data-studio-inventory]')).to_have_count(0)
            expect(page.locator('.studio-empty')).to_be_visible()
            page.locator('.studio-reset').click()
            assert page.locator('[data-studio-inventory]').count()>=len(APPROVED)
            assert page.locator('.studio-docs pre code').count()>0
        assert not errors, errors
    finally:
        context.close()


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as folder, sync_playwright() as pw:
        os.environ.update(PLAYBED_SQLITE_PATH=str(Path(folder)/'studio.db'), DATABASE_URL='',
                          SECRET_KEY='studio-browser-fixture', SESSION_COOKIE_SECURE='0',
                          PLAYBED_ADMIN_USERNAME='studioqaadmin', PLAYBED_ADMIN_PASSWORD='private-local-studio-test',
                          PLAYBED_ADMIN_PASSWORD_HASH='')
        from wsgi import app
        os.environ.pop('PLAYBED_ADMIN_PASSWORD')
        server=make_server('127.0.0.1',0,app,threaded=True)
        worker=Thread(target=server.serve_forever,daemon=True);worker.start()
        try:
            browser=launch(pw)
            try:
                check(browser,f'http://127.0.0.1:{server.server_port}')
            finally:
                browser.close()
        finally:
            server.shutdown();worker.join();server.server_close()
    print('Studio : filtres, liens, clavier, thèmes, 320/390/1280, console lecture seule et empreintes.')

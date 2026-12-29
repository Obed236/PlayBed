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
        def hidden_public():
            forbidden='a[href="/studio"],a[href^="/studio/"],a[href^="/studio?"],a[href="/createur"],a[href^="/admin"]'
            for path in ('/','/jeux','/a-propos','/plan-du-site','/jeux/ricochets-du-quai'):
                response=page.goto(base+path)
                assert response.status==200
                assert not page.locator(forbidden).count(), path
                assert not page.locator('[data-studio-catalogue], [data-studio-inventory]').count()
                assert '/studio/createur#person' not in page.content()
            for path in ('/studio','/studio/createur','/createur'):
                response=page.goto(base+path)
                assert response.status==404 and urlsplit(page.url).path==path
                assert 'no-store' in response.headers['cache-control']
                assert 'noindex' in response.headers['x-robots-tag']
                assert '/admin' not in page.locator('body').inner_text()
        for width in (320,390,1280):
            page.set_viewport_size({'width':width,'height':844})
            hidden_public()
        page.goto(base+'/admin/studio/createur')
        assert urlsplit(page.url).path=='/admin/login'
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
            from catalog_routes import ARCHIVED_DRILLS
            from core import GAMES
            from party_games import PARTY_GAMES
            page.get_by_role('link',name='Catalogue complet').click()
            assert urlsplit(page.url).query == 'tab=catalogue'
            expect(page.locator('#studio-catalogue-public')).to_have_text(str(len(set(GAMES)-ARCHIVED_DRILLS)+len(PARTY_GAMES)))
            expect(page.locator('#studio-catalogue-archive')).to_have_text(str(len(ARCHIVED_DRILLS)))
            expect(page.locator('#studio-catalogue-invitation')).to_have_text('0')
            expect(page.locator('#studio-catalogue-account')).to_have_text('0')
            expect(page.locator('#studio-catalogue-direct')).to_have_text(str(len(set(GAMES)-ARCHIVED_DRILLS)+len(PARTY_GAMES)))
            expect(page.locator('#studio-catalogue-archive_direct')).to_have_text(str(len(ARCHIVED_DRILLS)))
            rows=page.locator('[data-studio-catalogue]')
            expected=set(GAMES)|{'party-'+slug for slug in PARTY_GAMES}
            expect(rows).to_have_count(len(expected))
            assert set(rows.evaluate_all('rs=>rs.map(r=>r.dataset.studioCatalogue)'))==expected
            assert not page.locator('main form[method=post],main input[type=file]').count()
            geometry(page,'.studio-catalogue .studio-nav a,.studio-catalogue .studio-button,.studio-catalogue select,.studio-catalogue input[type=search]')
            filters_keyboard(page,['#studio-catalogue-search']+['#studio-catalogue-filter-'+key for key in ('collection','category','mode','access','state')]+['.studio-catalogue-filter button'])
            page.locator('#studio-catalogue-filter-access').select_option('invitation')
            page.locator('.studio-catalogue-filter button').click()
            expect(rows).to_have_count(0)
            expect(page.locator('.studio-empty').first).to_be_visible()
            page.locator('#studio-catalogue-filter-access').select_option('direct')
            page.locator('.studio-catalogue-filter button').click()
            expect(rows).to_have_count(len(expected))
            assert set(rows.evaluate_all('rs=>rs.map(r=>r.dataset.studioCatalogue)'))==expected
            assert set(rows.evaluate_all('rs=>rs.map(r=>r.dataset.access)'))=={'direct'}
            page.locator('.studio-reset').click()
            expect(rows).to_have_count(len(expected))
            page.locator('#studio-catalogue-filter-collection').select_option('archive')
            page.locator('.studio-catalogue-filter button').click()
            expect(rows).to_have_count(len(ARCHIVED_DRILLS))
            assert set(rows.evaluate_all('rs=>rs.map(r=>r.dataset.studioCatalogue)'))==set(ARCHIVED_DRILLS)
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
            page.get_by_role('link',name='Inventaire des paquets').click()
            assert urlsplit(page.url).path=='/admin/studio' and not urlsplit(page.url).query
            expect(page.locator('[data-studio-inventory]').first).to_be_visible()
            # Creator lives inside the existing admin shell; public playing pages remain clean even with admin cookie.
            page.get_by_role('link',name='Fondateur',exact=True).click()
            assert urlsplit(page.url).path=='/admin/studio/createur'
            expect(page.locator('#creator-title')).to_have_text('Fondateur de PlayBed')
            expect(page.locator('meta[name=robots]')).to_have_attribute('content','noindex,nofollow,noarchive')
            assert not page.locator('.studio-creator img,.studio-creator a[href^="http"]').count()
            geometry(page,'.studio-creator .studio-nav a,.studio-creator .studio-button')
            expect(page.locator('main form[method=post]')).to_have_count(2)
            assert not page.locator('main input[type=file]').count()
            geometry(page,'.studio-creator form input[type=text],.studio-creator textarea,.studio-creator form select,.studio-creator form button')
            page.locator('#creator-display-label').fill('Atelier fictif QA')
            page.locator('#creator-bio').fill('Texte de contrôle fictif')
            page.get_by_role('button',name='Enregistrer',exact=True).click()
            expect(page.locator('#creator-display-label')).to_have_value('Atelier fictif QA')
            expect(page.locator('#creator-bio')).to_have_value('Texte de contrôle fictif')
            page.locator('#creator-display-label').fill('')
            page.locator('#creator-bio').fill('')
            page.get_by_role('button',name='Enregistrer',exact=True).click()
            expect(page.locator('#creator-display-label')).to_have_value('')
            expect(page.locator('#creator-bio')).to_have_value('')
            expect(page.locator('#credit-visibility')).to_have_value('private')
            page.locator('#credit-display-name').fill('Fondateur fictif QA')
            page.locator('#credit-visibility').select_option('public')
            page.get_by_role('button',name='Enregistrer le crédit',exact=True).click()
            expect(page.locator('#credit-display-name')).to_have_value('Fondateur fictif QA')
            visitor=browser.new_page(viewport={'width':width,'height':844})
            visitor.route('**/*',lambda route:route.continue_() if route.request.url.startswith(base+'/') else route.abort())
            try:
                response=visitor.goto(base+'/a-propos'); assert 'no-store' in response.headers['cache-control']
                expect(visitor.locator('#founder-credit')).to_have_text('Fondateur fictif QA, fondateur de PlayBed et de PlayBed Studio.')
                assert not visitor.locator('a[href^="/studio"],a[href^="/admin"],a[href="/createur"]').count()
                assert visitor.evaluate('document.documentElement.scrollWidth <= innerWidth')
                page.locator('#credit-visibility').select_option('private')
                page.locator('#credit-display-name').fill('')
                page.get_by_role('button',name='Enregistrer le crédit',exact=True).click()
                expect(page.locator('#credit-display-name')).to_have_value('')
                visitor.reload()
                expect(visitor.locator('#founder-credit')).to_have_count(0)
            finally:visitor.context.close()
            page.get_by_role('link',name='Inventaire des paquets').click()
            expect(page.locator('[data-studio-inventory]').first).to_be_visible()
            hidden_public()
        assert not errors, errors
    finally:
        context.close()


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as folder, sync_playwright() as pw:
        os.environ.update(PLAYBED_SQLITE_PATH=str(Path(folder)/'studio.db'), DATABASE_URL='',
                          SECRET_KEY='studio-browser-fixture', SESSION_COOKIE_SECURE='0',
                          PLAYBED_ADMIN_USERNAME='studioqaadmin', PLAYBED_ADMIN_PASSWORD='private-local-studio-test',
                          PLAYBED_ADMIN_PASSWORD_HASH='', PLAYBED_FOUNDER_DISPLAY_NAME='')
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
    print('Studio privé : accès, inventaires, fondateur, filtres, clavier, 320/390/1280 et empreintes.')

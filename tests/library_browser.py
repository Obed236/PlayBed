"""Exercise the curated library and real game controls in Chromium."""
import os
import re
import tempfile
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright, expect
from werkzeug.serving import make_server

TEMP = tempfile.TemporaryDirectory()
os.environ.update(PLAYBED_SQLITE_PATH=str(Path(TEMP.name) / 'library.db'), SECRET_KEY='library-test-only', SESSION_COOKIE_SECURE='0', DATABASE_URL='')
from app import app
from legacy_identity_fixture import legacy_game_scenarios
_legacy_fixture = legacy_game_scenarios(app)
_legacy_fixture.__enter__()


def main():
    server = make_server('127.0.0.1', 0, app, threaded=True)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f'http://127.0.0.1:{server.server_port}'
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or None, args=['--no-sandbox'])
            for width in (320, 390, 1440):
                page = browser.new_page(viewport={'width': width, 'height': 844})
                errors=[]
                page.on('pageerror', lambda error: errors.append(str(error)))
                page.route('**/*', lambda route: route.continue_() if route.request.url.startswith(base + '/') else route.abort())
                assert page.goto(base).status == 200
                expect(page.locator('.library-hero')).to_be_visible()
                assert page.locator('.library-grid .library-tile').count() >= 16
                for path in ('/','/jeux','/salles'):
                    assert page.goto(base+path).status == 200
                    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), (width,path)
                    assert page.locator('main h1').count() == 1
                    assert not re.search(r'[\U0001f000-\U0001faff\u2600-\u27bf\ufe0f\u2013\u2014]', page.locator('main').inner_text()), path
                page.goto(base+'/jeux')
                cards=page.locator('[data-game-card]')
                expect(cards).to_have_count(101)
                page.locator('[data-mode-filter="online"]').click()
                online_count = page.locator('[data-game-card][data-game-modes~="online"]').count()
                expect(page.locator('[data-game-card]:visible')).to_have_count(online_count)
                page.locator('[data-mode-filter="all"]').click()
                page.locator('#gameSearch').fill('demineur')
                expect(page.locator('[data-game-card]:visible')).to_have_count(1)
                page.locator('[data-favorite-game="demineur"]').click()
                page.locator('#gameSearch').fill('')
                page.locator('#favoritesOnly').check()
                expect(page.locator('[data-game-card]:visible')).to_have_count(1)
                page.locator('#favoritesOnly').uncheck()
                page.locator('[data-game-card][data-game-slug="party-bingo"] .tile-cover').click()
                assert '/salles' in page.url and 'party_game=bingo' in page.url
                expect(page.locator('form[data-create=party] select[name=game]')).to_have_value('bingo')
                page.goto(base+'/jeux')
                page.locator('[data-game-card][data-game-slug="snake"] .tile-cover').click()
                expect(page.locator('#aaCanvas')).to_be_visible()
                page.locator('#aaStart').click()
                expect(page.locator('#aaPause')).to_be_enabled()
                page.locator('#aaPause').click()
                expect(page.locator('#aaOverlay')).to_be_visible()
                page.goto(base+'/')
                expect(page.locator('#recentGames')).to_contain_text('Snake')
                expect(page.locator('#favoriteGames')).to_contain_text('Démineur')
                page.goto(base+'/start/casse-briques')
                page.locator('[data-mode="duel"]').click()
                page.locator('#aaStart').click()
                page.locator('#aaLaunch').click()
                expect(page.locator('#aaPause')).to_be_enabled()
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), width
                assert not errors, errors
                if os.getenv('PLAYBED_LIBRARY_SCREENSHOTS'):
                    page.evaluate('localStorage.clear()')
                    page.goto(base+'/')
                    page.screenshot(path=f'/tmp/playbed5-home-{width}.png', full_page=True)
                    page.goto(base+'/jeux')
                    page.screenshot(path=f'/tmp/playbed5-catalog-{width}.png', full_page=True)
                page.close()
            browser.close()
    finally:
        server.shutdown()
        thread.join()
    print('Library, filters, favorites, recents and action browser tests OK at 320, 390, 1440px')


if __name__ == '__main__':
    main()

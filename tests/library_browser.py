"""Exercise the curated library and real game controls in Chromium."""
import os
import re
import tempfile
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright, expect
from werkzeug.serving import make_server
from sandboxed_chromium import launch

TEMP = tempfile.TemporaryDirectory()
os.environ.update(PLAYBED_SQLITE_PATH=str(Path(TEMP.name) / 'library.db'), SECRET_KEY='library-test-only', SESSION_COOKIE_SECURE='0', DATABASE_URL='')
from app import app
from studio.originals import ORIGINALS
from catalog_routes import PAGE_SIZE
TOTAL=100+len(ORIGINALS)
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
            browser = launch(p)
            for width in (320, 390, 1440):
                page = browser.new_page(viewport={'width': width, 'height': 844})
                errors=[]
                page.on('pageerror', lambda error: errors.append(str(error)))
                page.route('**/*', lambda route: route.continue_() if route.request.url.startswith(base + '/') else route.abort())
                assert page.goto(base).status == 200
                expect(page.locator('.library-hero')).to_be_visible()
                assert page.locator('.library-grid .library-tile').count() >= 16
                discovery=page.locator('#discoverSection')
                cards=discovery.locator('.library-tile')
                expect(cards).to_have_count(8)
                expected=['duel-des-passages','expressions-en-scene','tours-de-la-ville','safari-des-cimes','echecs','huit-americain','pong','sudoku']
                assert cards.evaluate_all("els=>els.map(e=>e.dataset.gameSlug)")==expected
                all_cards=page.locator('[data-game-meta]').evaluate_all("els=>els.map(e=>e.dataset.gameSlug)")
                assert len(all_cards)==len(set(all_cards))==20
                expect(cards.first).to_have_attribute('data-game-modes','solo local groupe')
                expect(page.locator('.library-hero')).to_contain_text('Ludo')
                expect(page.get_by_role('heading',name='PlayBed Party')).to_be_visible()
                for i,slug in enumerate(expected):
                    card=cards.nth(i);cover=card.locator('.tile-cover');title=card.locator('h3 a');favorite=card.locator('.tile-favorite');rules=card.locator('.tile-footer a')
                    expect(cover).to_have_attribute('href','/start/'+slug)
                    expect(rules).to_have_attribute('href','/jeux/'+slug)
                    expect(cover.locator('.game-cover-art')).to_be_visible()
                    assert card.evaluate("e=>{const r=e.getBoundingClientRect();return r.left>=0&&r.right<=innerWidth+.01;}")
                    # Keyboard order follows the native DOM, no carousel or focus trap.
                    cover.focus();page.keyboard.press('Tab');expect(title).to_be_focused()
                    page.keyboard.press('Shift+Tab');expect(cover).to_be_focused()
                    assert cover.evaluate("e=>getComputedStyle(e,'::before').borderTopWidth")=='3px'
                    page.keyboard.press('Tab');expect(title).to_be_focused()
                    page.keyboard.press('Tab');expect(favorite).to_be_focused()
                    page.keyboard.press('Tab');expect(rules).to_be_focused()
                    if i<7:
                        page.keyboard.press('Tab');expect(cards.nth(i+1).locator('.tile-cover')).to_be_focused()
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'),width
                for path in ('/','/jeux','/salles'):
                    assert page.goto(base+path).status == 200
                    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), (width,path)
                    assert page.locator('main h1').count() == 1
                    assert not re.search(r'[\U0001f000-\U0001faff\u2600-\u27bf\ufe0f\u2013\u2014]', page.locator('main').inner_text()), path
                page.goto(base+'/jeux')
                cards=page.locator('[data-game-card]')
                expect(cards).to_have_count(36)
                for number in range(2,(TOTAL+PAGE_SIZE-1)//PAGE_SIZE+1):
                    page.get_by_role('link',name='Suivante').click()
                    expect(cards).to_have_count(min(PAGE_SIZE,TOTAL-(number-1)*PAGE_SIZE))
                    assert f'page={number}' in page.url
                expect(page.get_by_role('link',name='Suivante')).to_have_count(0)
                page.goto(base+'/jeux')
                page.locator('label:has(input[name=mode][value=online])').click()
                page.get_by_role('button',name='Rechercher').click()
                expect(page.locator('[data-game-card]')).to_have_count(35)
                assert page.locator('[data-game-card][data-game-modes~="online"]').count()==35
                page.locator('label:has(input[name=mode][value=all])').click()
                page.locator('#gameSearch').fill('demineur')
                page.get_by_role('button',name='Rechercher').click()
                expect(page.locator('[data-game-card]')).to_have_count(1)
                page.locator('[data-favorite-game="demineur"]').click()
                page.goto(base+'/jeux')
                page.locator('#favoritesOnly').click()
                expect(page.locator('#catalogueFavorites #favoriteGames')).to_contain_text('Démineur')
                page.locator('#favoritesOnly').click()
                page.goto(base+'/jeux?q=bingo')
                page.locator('[data-game-card][data-game-slug="party-bingo"] .tile-cover').click()
                assert '/salles' in page.url and 'party_game=bingo' in page.url
                expect(page.locator('form[data-create=party] select[name=game]')).to_have_value('bingo')
                # Recents require a real authenticated game view, even in this legacy fixture.
                page.goto(base+'/compte')
                page.locator("[data-account-view=register]").click()
                form=page.locator('form').filter(has=page.locator('input[value="register"]'))
                form.locator('[name=handle]').fill(f'libraryqa{width}')
                form.locator('[name=password]').fill('Library-test-only-password')
                form.get_by_role('button',name='Créer un compte').click()
                expect(page.locator('#recovery-code')).to_be_visible()
                # Search reaches Snake independently of the size of the first page.
                page.goto(base+'/jeux?q=snake')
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
            fallback=browser.new_page(viewport={'width':320,'height':844},java_script_enabled=False)
            fallback.goto(base+'/jeux')
            fallback.locator('#gameSearch').fill('echecs')
            fallback.locator('label:has(input[name=mode][value=online])').click()
            fallback.get_by_role('button',name='Rechercher').click()
            expect(fallback.locator('[data-game-card]')).to_have_count(1)
            assert fallback.locator('[data-game-slug="echecs"]').count()==1
            fallback.close()
            browser.close()
    finally:
        server.shutdown()
        thread.join()
    print('Library, filters, favorites, recents and action browser tests OK at 320, 390, 1440px')


if __name__ == '__main__':
    main()

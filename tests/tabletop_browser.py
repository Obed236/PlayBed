"""Browser play, mobile layout and local handoff for three tabletop games."""
import os,tempfile
from pathlib import Path
from threading import Thread
from werkzeug.serving import make_server
from sandboxed_chromium import launch
from game_chrome_checks import check_game_chrome
from playwright.sync_api import sync_playwright
TEMP=tempfile.TemporaryDirectory()
os.environ.update(PLAYBED_SQLITE_PATH=str(Path(TEMP.name)/'tabletop.db'),SECRET_KEY='test-tabletop',SESSION_COOKIE_SECURE='0',DATABASE_URL='')
from app import app
from legacy_identity_fixture import legacy_game_scenarios
_legacy_fixture = legacy_game_scenarios(app)
_legacy_fixture.__enter__()
from tabletop_games import register_tabletop_games
if 'tabletop_game' not in app.view_functions:register_tabletop_games(app)
server=make_server('127.0.0.1',0,app,threaded=True)
Thread(target=server.serve_forever,daemon=True).start()
base=f'http://127.0.0.1:{server.server_port}'
try:
 with sync_playwright() as p:
    browser=launch(p)
    for width in (320,390):
        page=browser.new_page(viewport={'width':width,'height':844});errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.route('**/*',lambda r:r.continue_() if r.request.url.startswith(base+'/') else r.abort())
        for game in ('dominos','rami','president'):
            page.goto(base+'/arcade/tabletop/'+game)
            page.locator('[data-mode=solo]').click()
            page.locator('#tt-hand button').first.wait_for()
            check_game_chrome(page,'.tabletop-shell','.tt-header a,.tt-actions button,#tt-reveal,#tt-restart,#tt-count,#tt-hand button,.tt-panel summary')
            if game=='dominos':
                page.locator('#tt-hand button').first.click()
                page.get_by_role('button',name='Poser à gauche').click()
                page.locator('.tt-chain .tt-domino').first.wait_for()
            elif game=='rami':
                page.get_by_role('button',name='Piocher au talon').click()
                page.locator('#tt-hand button').first.click()
                page.get_by_role('button',name='Défausser la carte').click()
            else:
                page.locator('#tt-hand button').first.click()
                page.get_by_role('button',name='Jouer la sélection').click()
            page.wait_for_timeout(800)
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
            check_game_chrome(page,'.tabletop-shell','.tt-header a,.tt-actions button,#tt-reveal,#tt-restart,#tt-count,#tt-hand button,.tt-panel summary')
            if game!='rami':
                page.locator('#tt-back').click()
                page.locator('[data-mode=local]').click()
                page.locator('#tt-reveal').click()
                page.locator('#tt-hand button').first.click()
                page.get_by_role('button',name='Poser à gauche' if game=='dominos' else 'Jouer la sélection').click()
                page.locator('#tt-reveal').wait_for()
                assert page.locator('#tt-hand button').count()==0
        assert not errors,errors
        page.close()
    browser.close()
    print('Tabletop browser 320/390px: solo + local handoff OK')
finally:server.shutdown()

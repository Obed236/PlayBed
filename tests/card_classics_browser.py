import os,tempfile
from pathlib import Path
from threading import Thread
from werkzeug.serving import make_server
from sandboxed_chromium import launch
from game_chrome_checks import check_game_chrome
from playwright.sync_api import sync_playwright
TEMP=tempfile.TemporaryDirectory()
os.environ.update(PLAYBED_SQLITE_PATH=str(Path(TEMP.name)/'card-classics.db'),SECRET_KEY='test-card-classics',SESSION_COOKIE_SECURE='0',DATABASE_URL='')
from app import app
from legacy_identity_fixture import legacy_game_scenarios
_legacy_fixture = legacy_game_scenarios(app)
_legacy_fixture.__enter__()
from card_classics import register_card_classics
if 'card_classic_game' not in app.view_functions:register_card_classics(app)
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
        for game in ('freecell','spider','pyramide','coeurs','whist','belote'):
            page.goto(base+'/arcade/card-classic/'+game)
            if game=='freecell':
                page.locator('.cc-column').first.locator('.cc-card').last.click()
                page.locator('.cc-upper .cc-slot').first.click()
                assert page.locator('.cc-upper .cc-card').count()==1
                page.locator('#cc-undo').click()
                assert page.locator('.cc-upper .cc-card').count()==0
            elif game=='spider':
                page.get_by_role('button',name='Distribuer (5)').click()
                page.get_by_role('button',name='Distribuer (4)').wait_for()
                page.locator('#cc-level').select_option('2')
                page.get_by_role('button',name='Distribuer (5)').wait_for()
            elif game=='pyramide':
                page.locator('.cc-stock-row button').first.click()
                assert page.locator('.cc-stock-row label').first.inner_text()=='23 cartes'
            else:
                page.locator('.cc-hand button:enabled').first.wait_for()
                count=page.locator('.cc-hand button').count()
                page.locator('.cc-hand button:enabled').first.click()
                assert page.locator('.cc-hand button').count()==count-1
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'),game
            check_game_chrome(page,'.cc-shell','.cc-header a,.cc-actions button,.cc-actions select,#cc-again,.cc-rules summary')
        assert not errors,errors
        page.close()
    browser.close()
    print('Card classics mobile 320/390px: six active games, controls and no overflow OK')
finally:server.shutdown()

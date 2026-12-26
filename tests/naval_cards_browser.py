"""Actual mobile play with separate private sessions; temporary SQLite database."""
import os,tempfile
from pathlib import Path
from threading import Thread
from werkzeug.serving import make_server
from playwright.sync_api import sync_playwright
TEMP=tempfile.TemporaryDirectory()
os.environ.update(PLAYBED_SQLITE_PATH=str(Path(TEMP.name)/'naval.db'),SECRET_KEY='test-naval',SESSION_COOKIE_SECURE='0',DATABASE_URL='')
from app import app
from legacy_identity_fixture import legacy_game_scenarios
_legacy_fixture = legacy_game_scenarios(app)
_legacy_fixture.__enter__()
from naval_cards import register_naval_cards
if 'naval_cards_game' not in app.view_functions:register_naval_cards(app)
server=make_server('127.0.0.1',0,app,threaded=True)
Thread(target=server.serve_forever,daemon=True).start()
base=f'http://127.0.0.1:{server.server_port}'
try:
 with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or None,args=['--no-sandbox'])
    a,b=[browser.new_context(viewport={'width':w,'height':844},is_mobile=True,has_touch=True).new_page() for w in (320,390)]
    errors=[]
    for page in [a,b]:
        page.set_default_timeout(12000)
        page.route('**/*',lambda r:r.continue_() if r.request.url.startswith(base+'/') else r.abort())
        page.on('pageerror',lambda e:errors.append(str(e)))
    for game in ['bataille-navale','huit-americain']:
        path=base+'/arcade/naval-cards/'+game
        a.goto(path);b.goto(path)
        a.locator('#nc-name').fill('Jules')
        a.locator('[data-mode=online]').click()
        a.locator('#nc-lobby-code').wait_for()
        code=a.locator('#nc-lobby-code').inner_text()
        assert len(code)==5
        b.locator('#nc-name').fill('Alice')
        b.locator('#nc-code').fill(code)
        b.locator('#nc-join button').click()
        if game=='bataille-navale':
            a.locator('#nc-ready').wait_for();b.locator('#nc-ready').wait_for()
            a.locator('#nc-ready').click();b.wait_for_timeout(1600);b.locator('#nc-ready').click()
            a.locator('#nc-enemy').wait_for()
            a.locator('#nc-enemy button').first.click()
            b.locator('#nc-turn').filter(has_text='Tour de Alice').wait_for()
            b.locator('#nc-enemy button').first.click()
            a.locator('#nc-turn').filter(has_text='Tour de Jules').wait_for()
        else:
            a.locator('#nc-start').wait_for();a.locator('#nc-start').click()
            b.locator('#nc-hand button').first.wait_for()
            a.locator('#nc-draw').click()
            b.locator('#nc-turn').filter(has_text='Tour de Alice').wait_for()
            b.locator('#nc-draw').click()
            a.locator('#nc-turn').filter(has_text='Tour de Jules').wait_for()
        assert a.evaluate('document.documentElement.scrollWidth <= innerWidth')
        assert b.evaluate('document.documentElement.scrollWidth <= innerWidth')
        a.reload();a.locator('#nc-resume').wait_for();a.locator('#nc-resume').click();a.locator('#nc-game').wait_for()
        print(game,'online mobile, turns and reconnect OK')
    a.goto(base+'/arcade/naval-cards/huit-americain')
    a.locator('[data-mode=local]').click();a.locator('#nc-reveal').wait_for();a.locator('#nc-reveal').click()
    assert a.locator('#nc-hand button').count()==7
    a.locator('#nc-draw').click();a.locator('#nc-reveal').wait_for();assert a.locator('#nc-hand button').count()==0
    assert not errors,errors
    browser.close()
finally:server.shutdown()

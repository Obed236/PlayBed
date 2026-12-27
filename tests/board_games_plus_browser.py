import os
import tempfile
from pathlib import Path
from threading import Thread
from werkzeug.serving import make_server
from sandboxed_chromium import launch
from game_chrome_browser_assertions import assert_header
from playwright.sync_api import sync_playwright
TEMP=tempfile.TemporaryDirectory()
os.environ.update(PLAYBED_SQLITE_PATH=str(Path(TEMP.name)/'test.db'),SECRET_KEY='boardplus-browser',SESSION_COOKIE_SECURE='0',DATABASE_URL='')
from app import app
from legacy_identity_fixture import legacy_game_scenarios
_legacy_fixture = legacy_game_scenarios(app)
_legacy_fixture.__enter__()
from board_games_plus import register_board_plus
if 'board_plus_game' not in app.view_functions:register_board_plus(app)
server=make_server('127.0.0.1',5099,app,threaded=True)
Thread(target=server.serve_forever,daemon=True).start()
try:
 with sync_playwright() as p:
    browser=launch(p)
    a=browser.new_context(viewport={'width':375,'height':812},is_mobile=True,has_touch=True).new_page()
    errors=[];a.on('pageerror',lambda e: errors.append(str(e)));a.set_default_timeout(12000)
    for game in ('gomoku','awale','backgammon','moulin'):
      path='http://127.0.0.1:5099/arcade/board-plus/'+game
      a.goto(path);assert_header(a,'.bp-head',rules='.bp-menu summary',modes='.bp-modes button');a.locator('[data-mode=local]').click();a.locator('.bp-board').wait_for()
      if game=='backgammon':
        a.locator('.bp-roll').click()
        a.locator('.bp-point:enabled').first.click()
        a.locator('.bp-point.target:enabled,.bp-off.target:enabled').first.click()
        if a.locator('.bp-choices button').count():a.locator('.bp-choices button').first.click()
      else:a.locator('.bp-board button:enabled').first.click()
      a.locator('.bp-message').wait_for()
      assert a.locator('.bp-board').bounding_box()['width']<=375
      a.screenshot(path='/tmp/boardplus-'+game+'.png')
      a.reload();a.locator('.bp-resume').wait_for();a.locator('.bp-resume').click();a.locator('.bp-board').wait_for()
      a.locator('.bp-back').click();a.locator('[data-mode=solo]').click()
      a.locator('[data-player="2"] strong').filter(has_text='Robot').wait_for()
      if game=='backgammon':
        a.locator('.bp-roll').click();a.locator('.bp-die').first.wait_for(timeout=12000) if a.locator('.bp-die').count() else None
      else:a.locator('.bp-board button:enabled').first.click()
      print(game,'local and solo mobile OK')
    assert not errors,errors
    browser.close()
finally:server.shutdown()

import os
import tempfile
from pathlib import Path
from threading import Thread
from werkzeug.serving import make_server
from sandboxed_chromium import launch
from game_chrome_browser_assertions import assert_header
from playwright.sync_api import sync_playwright
TEMP=tempfile.TemporaryDirectory()
os.environ.update(PLAYBED_SQLITE_PATH=str(Path(TEMP.name)/'test.db'),SECRET_KEY='abstract-browser',SESSION_COOKIE_SECURE='0',DATABASE_URL='')
from app import app
from legacy_identity_fixture import legacy_game_scenarios
_legacy_fixture = legacy_game_scenarios(app)
_legacy_fixture.__enter__()
from abstract_games import register_abstract_games, ABSTRACT_GAMES
if 'abstract_game' not in app.view_functions:register_abstract_games(app)
server=make_server('127.0.0.1',5100,app,threaded=True)
Thread(target=server.serve_forever,daemon=True).start()
try:
 with sync_playwright() as p:
    browser=launch(p)
    a=browser.new_context(viewport={'width':375,'height':812},is_mobile=True,has_touch=True).new_page()
    errors=[];a.on('pageerror',lambda e: errors.append(str(e)));a.set_default_timeout(12000)
    for game in ABSTRACT_GAMES:
      path='http://127.0.0.1:5100/arcade/abstract/'+game
      a.goto(path);assert_header(a,'.ag-head',rules='.ag-menu summary',modes='.ag-modes button');a.locator('[data-mode=local]').click();a.locator('.ag-board').wait_for()
      a.locator('.ag-board button:enabled').first.click()
      if game not in ('go','hex'):a.locator('.ag-board button.target:enabled').first.click()
      a.locator('.ag-status').filter(has_text='Joueur 2').wait_for()
      assert a.locator('.ag-board').bounding_box()['width']<=375
      a.screenshot(path='/tmp/abstract-'+game+'.png')
      a.reload();a.locator('.ag-resume').wait_for();a.locator('.ag-resume').click();a.locator('.ag-board').wait_for()
      a.locator('.ag-back').click();a.locator('[data-mode=solo]').click()
      a.locator('[data-player="2"] strong').filter(has_text='Robot').wait_for()
      a.locator('.ag-board button:enabled').first.click()
      if game not in ('go','hex'):a.locator('.ag-board button.target:enabled').first.click()
      a.locator('.ag-board button.last').first.wait_for()
      print(game,'local + solo + resume mobile OK')
    assert not errors,errors
    browser.close()
finally:server.shutdown()

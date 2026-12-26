import os
import tempfile
from pathlib import Path
TEMP = tempfile.TemporaryDirectory()
os.environ.update(PLAYBED_SQLITE_PATH=str(Path(TEMP.name)/'strategy.db'),SECRET_KEY='test-strategy',SESSION_COOKIE_SECURE='0',DATABASE_URL='')
from app import app
from legacy_identity_fixture import legacy_game_scenarios
_legacy_fixture = legacy_game_scenarios(app)
_legacy_fixture.__enter__()
from strategy_games import register_strategy_games
if 'strategy_game' not in app.view_functions: register_strategy_games(app)
from werkzeug.serving import make_server
from threading import Thread
from playwright.sync_api import sync_playwright
server=make_server('127.0.0.1',5097,app,threaded=True)
Thread(target=server.serve_forever,daemon=True).start()
try:
 with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or None, args=['--no-sandbox'])
    a=browser.new_context(viewport={'width':375,'height':812},is_mobile=True,has_touch=True).new_page()
    b=browser.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True).new_page()
    errors=[]
    a.set_default_timeout(12000)
    b.set_default_timeout(12000)
    a.on('pageerror', lambda e:errors.append(str(e)))
    b.on('pageerror', lambda e:errors.append(str(e)))
    for game in ['puissance4','reversi']:
      path='http://127.0.0.1:5097/arcade/strategy/'+game
      a.goto(path); b.goto(path)
      a.locator('#strategy-name').fill('Obed')
      a.locator('[data-mode=online]').click()
      a.locator('.strategy-code-display').wait_for()
      code=a.locator('.strategy-code-display').inner_text()
      b.locator('#strategy-name').fill('Ami')
      b.locator('#strategy-code').fill(code)
      b.locator('.strategy-join button').click()
      a.locator('.strategy-play').wait_for()
      b.locator('.strategy-play').wait_for()
      assert len(code)==5
      a.locator('.strategy-cell.legal').first.click()
      b.locator(".strategy-turn").filter(has_text="Ami").wait_for()
      b.locator('.strategy-cell.legal').first.click()
      a.locator(".strategy-turn").filter(has_text="Obed").wait_for()
      assert a.locator('.strategy-board').bounding_box()['width']<=375
      a.screenshot(path=str(Path(TEMP.name)/(game+'-mobile.png')))
      # reload and resume existing match
      a.reload()
      a.locator('.strategy-resume').wait_for()
      a.locator('.strategy-resume').click()
      a.locator('.strategy-board').wait_for()
      a.locator('.strategy-menu-back').last.click()
      a.locator('[data-mode=solo]').click()
      a.locator('[data-player="2"] strong').filter(has_text='Robot').wait_for()
      a.locator('.strategy-cell.legal:enabled').first.click()
      a.locator('.strategy-cell[data-value="2"]').first.wait_for()
      print(game, 'online mobile 2 browser, resume, solo OK')
    assert not errors,errors
    browser.close()
finally:
 server.shutdown()

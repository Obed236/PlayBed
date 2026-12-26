"""Private online and solo UI checks through the actual Flask application."""
import os
import tempfile
from pathlib import Path
from threading import Thread
from werkzeug.serving import make_server
from playwright.sync_api import sync_playwright

TEMP=tempfile.TemporaryDirectory()
os.environ.update(PLAYBED_SQLITE_PATH=str(Path(TEMP.name)/'test.db'),SECRET_KEY='classics-browser',SESSION_COOKIE_SECURE='0',DATABASE_URL='')
from app import app
from legacy_identity_fixture import legacy_game_scenarios
_legacy_fixture = legacy_game_scenarios(app)
_legacy_fixture.__enter__()
from classics_games import register_classics_games
if 'classics_game' not in app.view_functions: register_classics_games(app)

server=make_server('127.0.0.1',5098,app,threaded=True)
Thread(target=server.serve_forever,daemon=True).start()
try:
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or None,args=['--no-sandbox'])
        a=browser.new_context(viewport={'width':375,'height':812},is_mobile=True,has_touch=True).new_page()
        b=browser.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True).new_page()
        errors=[]
        for page in (a,b):
            page.on('pageerror',lambda e: errors.append(str(e)))
            page.set_default_timeout(12000)
        for game in ('echecs','dames'):
            path='http://127.0.0.1:5098/arcade/classics/'+game
            a.goto(path);b.goto(path)
            a.locator('#classics-name').fill('Obed');b.locator('#classics-name').fill('Ami')
            a.locator('[data-mode=online]').click()
            a.locator('.classics-room-code').wait_for()
            code=a.locator('.classics-room-code').inner_text();assert len(code)==5
            b.locator('#classics-code').fill(code);b.locator('.classics-join button').click()
            for page in (a,b):page.locator('.classics-board').wait_for()
            # Each turn chooses a legal origin followed by a highlighted destination.
            a.locator('.classics-square:enabled').first.click();a.locator('.classics-square.target').first.click()
            b.locator('.classics-status').filter(has_text='Ami').wait_for()
            b.locator('.classics-square:enabled').first.click();b.locator('.classics-square.target').first.click()
            a.locator('.classics-status').filter(has_text='Obed').wait_for()
            assert a.locator('.classics-board').bounding_box()['width']<=375
            a.screenshot(path='/tmp/classics-'+game+'-mobile.png')
            a.goto(path+'?resume=1');a.locator('.classics-board').wait_for()
            a.locator('.classics-back').last.click();a.locator('[data-mode=solo]').click()
            a.locator('[data-player="2"] strong').filter(has_text='Robot').wait_for()
            a.locator('.classics-square:enabled').first.click();a.locator('.classics-square.target').first.click()
            a.locator('.classics-square.last').first.wait_for()
            print(game,'online mobile, two turns, resume and solo OK')
        assert not errors,errors
        browser.close()
finally:server.shutdown()

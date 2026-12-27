"""Real sandboxed Chromium mobile emulator, two quick taps without page zoom.

This checks Chromium touch actions, not iPhone Safari or physical-device zoom.
The viewport and computed manipulation policy retain native pan/pinch access.
"""
import json
import os
from pathlib import Path
import re
import tempfile
from threading import Thread
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
from sandboxed_chromium import launch
from guest_browser_onboarding import choose_guest_on_page
from werkzeug.serving import make_server


def check(browser,base,width,height):
    page=browser.new_page(viewport={'width':width,'height':height},is_mobile=True,has_touch=True,reduced_motion='reduce')
    page.route('**/*',lambda route:route.continue_() if route.request.url.startswith(base+'/') else route.abort())
    errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    try:
        page.goto(base+'/ludo')
        choose_guest_on_page(page,base,'/ludo',f'ludotouch{width}')
        page.wait_for_url(base+'/ludo')
        form=page.locator('form').filter(has=page.locator('input[name=mode][value=local]'))
        form.locator('[name=capacity]').select_option('2')
        # A touch submit can return before the browser follows the redirect.
        # Derive the exact room from the real POST response, not the old page.url.
        with page.expect_response(lambda r:r.url==base+'/ludo/create' and r.request.method=='POST') as creation:
            form.get_by_role('button',name='Jouer').tap()
        created=creation.value
        assert created.status==302,(created.status,created.url)
        location=created.headers.get('location','')
        assert re.fullmatch(r'/ludo/[A-HJ-NP-Z2-9]{8}',location),location
        room=base+location;code=urlsplit(room).path.rsplit('/',1)[1]
        page.wait_for_url(room,wait_until='domcontentloaded')
        expect(page.locator('main[data-ludo-room]')).to_have_attribute('data-ludo-room',code)
        expect(page.locator('#ludo-board')).to_be_visible()
        expect(page.locator('#ludo-pieces button')).to_have_count(8)
        def room_state():
            # Never mistake an HTML account redirect for an authoritative state.
            response=page.request.get(room+'/state',max_redirects=0)
            assert response.status==200,(response.status,response.url,response.headers.get('location'))
            assert response.headers.get('content-type','').split(';',1)[0]=='application/json',response.url
            assert response.url==room+'/state',response.url
            result=response.json()
            assert result['mode']=='local' and result['started'] and len(result['players'])==2,result
            return result
        room_state()
        # Native viewport remains zoomable; we do not lock the page globally.
        assert page.locator('meta[name=viewport]').get_attribute('content')=='width=device-width, initial-scale=1.0'
        assert page.locator('body').evaluate('e=>getComputedStyle(e).touchAction')=='auto'
        def policy():
            for selector in ('.ludo-playfield','#ludo-board','#ludo-pieces button','#ludo-roll'):
                for node in page.locator(selector).all():
                    value=node.evaluate('e=>getComputedStyle(e).touchAction')
                    assert value in ('manipulation','pan-x pan-y pinch-zoom'),(selector,value)
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
            expect(page.locator('.pb-mobile-nav,.pb-primary-nav')).to_have_count(0)
        def quick_taps():
            board=page.locator('#ludo-board')
            board.scroll_into_view_if_needed();box=board.bounding_box();x=box['x']+box['width']/2;y=box['y']+box['height']/2
            assert page.evaluate('([x,y])=>!document.elementFromPoint(x,y).closest(".ludo-piece")',[x,y])
            before=room_state();scale=page.evaluate('visualViewport.scale')
            page.touchscreen.tap(x,y);page.touchscreen.tap(x,y);page.wait_for_timeout(350)
            assert abs(page.evaluate('visualViewport.scale')-scale)<.01
            after=room_state();assert after['revision']==before['revision'] and after['pieces']==before['pieces']
            assert page.url==room
        policy();quick_taps()
        page.locator('#ludo-fullscreen').tap();expect(page.locator('#ludo-fullscreen')).to_have_attribute('aria-pressed','true')
        policy();quick_taps()
        page.keyboard.press('Escape');expect(page.locator('#ludo-fullscreen')).to_have_attribute('aria-pressed','false')
        # A fabricated legal move in this isolated local room lets us test real
        # board taps deterministically, without relying on a random die roll.
        from database import db_connection
        with db_connection() as conn:
            row=conn.execute('SELECT state FROM ludo_rooms WHERE code=?',(code,)).fetchone()
            data=json.loads(row['state']);data['game'].update(pieces=[[3,-1,-1,-1],[-1,-1,-1,-1]],turn=0,die=4,winner=None)
            conn.execute('UPDATE ludo_rooms SET state=? WHERE code=?',(json.dumps(data),code))
        page.reload();moving=page.locator('[data-piece="0:0"]')
        expect(moving).to_have_attribute('data-progress','3');expect(moving).to_be_enabled()
        before=room_state();scale=page.evaluate('visualViewport.scale')
        moving.scroll_into_view_if_needed()
        box=moving.bounding_box();x=box['x']+box['width']/2;y=box['y']+box['height']/2
        page.touchscreen.tap(x,y);page.touchscreen.tap(x,y)
        expect(moving).to_have_attribute('data-progress','7');page.wait_for_timeout(350)
        after=room_state();assert after['revision']==before['revision']+1
        assert after['pieces'][0][0]==7 and after['pieces'][1]==before['pieces'][1] and after['slots']==before['slots'] and after['palette']==before['palette']
        assert abs(page.evaluate('visualViewport.scale')-scale)<.01
        policy()
        # Native keyboard action remains available on the die after a tap.
        die=page.locator('#ludo-roll');expect(die).to_be_enabled();die.focus()
        with page.expect_response(lambda r:r.url==room+'/state' and r.request.method=='POST') as rolled:
            page.keyboard.press('Enter')
        assert rolled.value.status==200,rolled.value.status
        roll_state=rolled.value.json()
        assert roll_state['revision']==after['revision']+1
        expect(page.locator('#ludo-dice')).to_have_attribute('aria-label',f"Dé : {roll_state['last_die']}")
        assert room_state()['revision']==after['revision']+1
        assert not errors,errors
    finally:page.context.close()


if __name__=='__main__':
    with tempfile.TemporaryDirectory() as folder,sync_playwright() as pw:
        os.environ.update(PLAYBED_SQLITE_PATH=str(Path(folder)/'ludo-touch.db'),DATABASE_URL='',SECRET_KEY='ludo-touch-fixture',SESSION_COOKIE_SECURE='0')
        from wsgi import app
        server=make_server('127.0.0.1',0,app,threaded=True)
        worker=Thread(target=server.serve_forever,daemon=True);worker.start()
        try:
            browser=launch(pw)
            try:
                for width,height in ((320,700),(390,844),(844,390)):
                    check(browser,f'http://127.0.0.1:{server.server_port}',width,height)
            finally:browser.close()
        finally:server.shutdown();worker.join();server.server_close()
    print('Ludo : taps rapprochés, mode écran plein, déplacement unique, dé clavier et politique zoom accessible. Safari physique non testé.')

"""Real, local, sandboxed home QA; optional anonymous preview screenshots.

Set PLAYBED_HOME_PREVIEW_DIR to an explicit local artifact directory.
No cookie/account data is captured; screenshots precede guest registration.
"""
import json
import os
from pathlib import Path
import tempfile
import time
from threading import Thread
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright, expect
from werkzeug.serving import make_server
from sandboxed_chromium import launch
from guest_browser_onboarding import choose_guest_on_page

FEATURED = (
    ('ludo','/ludo'), ('go','/start/go'), ('casse-briques','/start/casse-briques'),
    ('prismes-de-minuit','/start/prismes-de-minuit'),
)

def check(browser, base, width, height, count, preview):
    page=browser.new_page(viewport={'width':width,'height':height},
                          is_mobile=True,has_touch=True,reduced_motion='reduce')
    page.route('**/*',lambda route: route.continue_() if route.request.url.startswith(base+'/') else route.abort())
    errors=[]
    page.on('pageerror',lambda error: errors.append(str(error)))
    try:
        assert page.goto(base+'/').status==200
        page.wait_for_function("!document.documentElement.classList.contains('pb-entry-open')")
        hero=page.locator('.home-generalist')
        cards=hero.locator('.home-game')
        expect(cards).to_have_count(4)
        expect(hero.locator('.home-catalogue')).to_have_text(f'Explorer les {count} jeux →')
        assert [card.get_attribute('data-game-start') for card in cards.all()]==[slug for slug,_ in FEATURED]
        assert [card.get_attribute('href') for card in cards.all()]==[href for _,href in FEATURED]
        for theme in ('dark','light'):
            if page.locator('html').get_attribute('data-theme')!=theme:
                page.locator('#themeToggle').click()
            expect(page.locator('html')).to_have_attribute('data-theme',theme)
            page.evaluate("window.scrollTo(0,0)")
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'),(width,theme)
            dock=page.locator('.pb-mobile-nav').bounding_box()
            assert dock
            boxes=[card.bounding_box() for card in cards.all()]
            assert all(boxes)
            assert max(box['width'] for box in boxes)-min(box['width'] for box in boxes)<=1
            assert all(box['y']>=0 and box['y']+box['height']<=dock['y']+.5 for box in boxes),(width,theme,boxes,dock)
            for control in hero.locator('a').all()+page.locator('.home-guest a').all():
                box=control.bounding_box()
                assert box and min(box['width'],box['height'])>=43.99,(width,theme,box)
            for card in cards.all():
                expect(card.locator('.game-cover-art')).to_be_visible()
            # Capture only the anonymous first screen (no accounts, no real data).
            if preview:
                page.screenshot(path=str(preview/f'playbed-accueil-{width}x{height}-{theme}.png'),animations='disabled')
            hero.locator('.home-catalogue').focus()
            page.keyboard.press('Tab')
            expect(hero.locator('.home-rooms')).to_be_focused()
            for card in cards.all():
                page.keyboard.press('Tab')
                expect(card).to_be_focused()
                assert card.evaluate("e=>e.matches(':focus-visible')&&parseFloat(getComputedStyle(e).outlineWidth)>=3")
        # Actual catalogue navigation and a real guest start from this mosaic.
        hero.locator('.home-catalogue').click()
        assert urlsplit(page.url).path=='/jeux'
        page.goto(base+'/')
        hero.locator('.home-rooms').click()
        page.wait_for_url(lambda url:urlsplit(url).path=='/compte/invite')
        page.goto(base+'/')
        card=cards.nth((320,390,430).index(width))
        slug,href=FEATURED[(320,390,430).index(width)]
        card.click()
        choose_guest_on_page(page,base,href,f'homepreviewqa{width}')
        page.wait_for_url(lambda url:urlsplit(url).path not in ('/compte/invite', '/start/'+slug))
        assert urlsplit(page.url).path != '/compte'
        page.goto(base+'/')
        expect(page.get_by_text('Tu joues en invité.',exact=True)).to_be_visible()
        # Fourth (Studio) route, in the same guest session, must not require login.
        cards.nth(3).click()
        page.wait_for_url(base+'/arcade/originals/prismes-de-minuit/')
        assert not errors,errors
    finally:
        page.context.close()

def check_fresh_guest_catalogue(browser,base,width,height):
    page=browser.new_page(viewport={'width':width,'height':height},
                          is_mobile=True,has_touch=True,reduced_motion='reduce')
    page.route('**/*',lambda route: route.continue_() if route.request.url.startswith(base+'/') else route.abort())
    try:
        assert page.goto(base+'/').status==200
        page.wait_for_function("!document.documentElement.classList.contains('pb-entry-open')")
        page.get_by_role('link',name='Choisir mon pseudo').click()
        page.wait_for_url(lambda url:urlsplit(url).path=='/compte/invite')
        page.locator('#guest-pseudo').fill(f'homecatalogqa{width}')
        page.locator('#guest-pseudo-form').get_by_role('button',name='Jouer en invité').click()
        page.wait_for_url(base+'/jeux')
        expect(page.locator('.pb-primary-nav .pb-profile-link')).to_have_text('Profil invité')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        page.locator('.pb-mobile-nav a[href="/profil"]').click()
        page.wait_for_url(base+'/profil')
    finally:
        page.context.close()

def check_returning_account(browser,base):
    page=browser.new_page(viewport={'width':320,'height':568},
                          is_mobile=True,has_touch=True,reduced_motion='reduce')
    page.route('**/*',lambda route: route.continue_() if route.request.url.startswith(base+'/') else route.abort())
    other=browser.new_context(viewport={'width':320,'height':568},is_mobile=True,has_touch=True,reduced_motion='reduce')
    try:
        # Longest valid handle with wide glyphs. No personal account or data.
        alias='w'*18
        page.goto(base+'/compte?vue=inscription')
        form=page.locator('form').filter(has=page.locator('input[value=register]'))
        form.locator('[name=handle]').fill(alias)
        form.locator('[name=password]').fill('fictional-home-return-account')
        form.get_by_role('button',name='Créer un compte').click()
        expect(page.locator('#recovery-code')).to_be_visible()
        page.goto(base+'/ludo')
        page.locator('label[for="ludo-choice-online"]').tap()
        form=page.locator('[data-entry-panel="online"]')
        form.locator('[name=capacity]').fill('2')
        form.locator('button[type=submit]').tap()
        page.wait_for_url(lambda url: urlsplit(url).path.startswith('/ludo/') and urlsplit(url).path.rsplit('/',1)[1].isdigit() and len(urlsplit(url).path.rsplit('/',1)[1])==5)
        room=page.url
        token=page.locator('.ludo-shell').get_attribute('data-token')
        guest=other.new_page()
        guest.route('**/*',lambda route: route.continue_() if route.request.url.startswith(base+'/') else route.abort())
        guest.goto(base+'/ludo')
        choose_guest_on_page(guest,base,'/ludo','homeguestreturnqa')
        guest.wait_for_url(base+'/ludo')
        guest.locator('label[for="ludo-choice-online"]').tap()
        guest.locator('form.ludo-join [name=code]').fill(room.rsplit('/',1)[1])
        guest.locator('form.ludo-join button[type=submit]').tap()
        guest.wait_for_url(room)
        current=page.request.get(room+'/state').json()
        started=page.request.post(room+'/state',data={'action':'start','revision':current['revision']},headers={'X-Ludo-Token':token})
        assert started.status==200 and started.json()['started'] and started.json()['winner'] is None
        page.goto(base+'/')
        page.wait_for_function("!document.documentElement.classList.contains('pb-entry-open')")
        expect(page.locator('#homeTitle')).to_have_text('Salut, @'+alias+'.')
        resume=page.locator('[data-ludo-resume]')
        expect(resume).to_be_visible()
        for theme in ('dark','light'):
            if page.locator('html').get_attribute('data-theme')!=theme:
                page.locator('#themeToggle').click()
            expect(page.locator('html')).to_have_attribute('data-theme',theme)
            page.evaluate("window.scrollTo(0,0)")
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'),theme
            dock=page.locator('.pb-mobile-nav').bounding_box()
            for control in page.locator('[data-ludo-resume],.home-catalogue,.home-rooms').all():
                box=control.bounding_box()
                assert box and min(box['width'],box['height'])>=43.99,(theme,box)
                assert box['y']>=0 and box['y']+box['height']<=dock['y']+.5,(theme,box,dock)
                assert control.evaluate("""e=>{const r=e.getBoundingClientRect();
                    const t=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2);
                    return t&&e.contains(t)}"""),(theme,box)
        resume.click()
        page.wait_for_url(room)
        # A local fixture sets a valid position one move from victory; the
        # actual server action (normal rules, token and revision) finishes it.
        from database import db_connection
        code=room.rsplit('/',1)[1]
        with db_connection() as conn:
            data=json.loads(conn.execute('SELECT state FROM ludo_rooms WHERE code=?',(code,)).fetchone()['state'])
            data['game'].update(pieces=[[56,56,56,55],[-1]*4],turn=0,die=1,winner=None,ranking=[])
            conn.execute('UPDATE ludo_rooms SET state=? WHERE code=?',(json.dumps(data),code))
        deadline=time.monotonic()+5
        while not (current:=page.request.get(room+'/state').json())['can_play']:
            assert time.monotonic()<deadline,'Départ de partie non prêt'
            time.sleep(.1)
        final=page.request.post(room+'/state',data={'action':'move','revision':current['revision'],'piece':3},
                                headers={'X-Ludo-Token':token})
        assert final.status==200 and final.json()['winner']==0
        page.goto(base+'/')
        expect(page.locator('[data-ludo-resume]')).to_have_count(0)
        expect(page.locator('#homeTitle')).to_have_text('Salut, @'+alias+'.')
        expect(page.locator('.home-catalogue')).to_be_visible()
        expect(page.locator('.home-rooms')).to_be_visible()
        # Never capture this authenticated page, even in preview mode.
    finally:
        other.close();page.context.close()

if __name__=='__main__':
    preview=os.environ.get('PLAYBED_HOME_PREVIEW_DIR')
    preview=Path(preview) if preview else None
    if preview: preview.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as temp,sync_playwright() as pw:
        os.environ.update(PLAYBED_SQLITE_PATH=str(Path(temp)/'home.db'),DATABASE_URL='',
                          SECRET_KEY='home-generalist-local-only',SESSION_COOKIE_SECURE='0')
        from wsgi import app
        from studio.originals import ORIGINALS
        server=make_server('127.0.0.1',0,app,threaded=True)
        worker=Thread(target=server.serve_forever,daemon=True);worker.start()
        try:
            browser=launch(pw)
            try:
                for width,height in ((320,568),(390,844),(430,932)):
                    check(browser,f'http://127.0.0.1:{server.server_port}',width,height,100+len(ORIGINALS),preview)
                    check_fresh_guest_catalogue(browser,f'http://127.0.0.1:{server.server_port}',width,height)
                check_returning_account(browser,f'http://127.0.0.1:{server.server_port}')
            finally: browser.close()
        finally:server.shutdown();worker.join();server.server_close()
    print('Accueil généraliste : quatre jeux réels, mobile 320/390/430, deux thèmes, invité.')

"""Real browser exercise of the new unified room creation and join screen."""
import os, tempfile, pathlib, re
from threading import Thread
from playwright.sync_api import sync_playwright, expect
from werkzeug.serving import make_server
from sandboxed_chromium import launch
TEMP=tempfile.TemporaryDirectory()
os.environ.update(PLAYBED_SQLITE_PATH=str(pathlib.Path(TEMP.name)/'hub.db'),SECRET_KEY='hub-test',SESSION_COOKIE_SECURE='0',DATABASE_URL='')
from app import app


def main():
    server=make_server('127.0.0.1',0,app,threaded=True)
    thread=Thread(target=server.serve_forever,daemon=True);thread.start()
    base=f'http://127.0.0.1:{server.server_port}'
    try:
        with sync_playwright() as p:
            browser=launch(p)
            errors=[]
            pair_no=0
            guest_mode=False
            def pair():
                nonlocal pair_no
                pair_no+=1
                pages=[browser.new_page(viewport={'width':w,'height':844}) for w in (320,390)]
                for index,page in enumerate(pages):
                    page.on('pageerror',lambda error: errors.append(str(error)))
                    page.route('**/*',lambda route:route.continue_() if route.request.url.startswith(base+'/') else route.abort())
                    page.set_extra_http_headers({'X-Forwarded-For':f'198.51.100.{60+pair_no*2+index}'})
                    if guest_mode:
                        page.goto(base+'/salles')
                        expect(page.locator('#guest-pseudo')).to_be_visible()
                        page.locator('#guest-pseudo').fill(f'hubguest{pair_no}{index}')
                        page.locator('#guest-pseudo-form button').click()
                        page.wait_for_url('**/salles')
                        expect(page.locator('.hub-identity strong')).to_have_text(f'hubguest{pair_no}{index}')
                        continue
                    page.goto(base+'/compte')
                    mode='register' if pair_no==1 else 'login'
                    form=page.locator('form').filter(has=page.locator(f'input[value="{mode}"]'))
                    form.locator('[name=handle]').fill(('HubHost','HubGuest')[index])
                    form.locator('[name=password]').fill('room-hub-test-only')
                    form.get_by_role('button',name='Créer un compte' if mode=='register' else 'Se connecter',exact=True).click()
                return pages
            a,b=pair()
            def renew():
                a.context.close();b.context.close()
                return pair()
            def create(game):
                a.goto(base+'/salles')
                assert a.evaluate('document.documentElement.scrollWidth <= innerWidth')
                a.locator(f'[data-pick="{game}"]').click()
                form=a.locator(f'[data-create="{game}"]')
                if game=='action-verite': form.locator('[name=age]').fill('22')
                form.locator('button[type=submit]').click()
            def join(game,code):
                b.goto(base+'/salles')
                b.locator('[data-hub-mode=join]').click()
                b.locator('#hub-join-game').select_option(game)
                b.locator('#hub-code').fill(code)
                if game=='action-verite': b.locator('#hub-join [name=age]').fill('22')
                b.locator('#hub-join button[type=submit]').click()
            for visit_as_guest in (False, True):
                guest_mode=visit_as_guest
                if guest_mode: a,b=renew()
                create('ludo'); expect(a.locator('#ludo-code')).to_be_visible();code=a.locator('#ludo-code').inner_text();join('ludo',code);expect(b.locator('#ludo-code')).to_have_text(code)
                a,b=renew()
                create('puissance4');expect(a.locator('.strategy-code-display')).to_be_visible();code=a.locator('.strategy-code-display').inner_text();join('puissance4',code);expect(b.locator('.strategy-play')).to_be_visible();expect(a.locator('.strategy-play')).to_be_visible()
                a,b=renew()
                create('reversi');expect(a.locator('.strategy-code-display')).to_be_visible();code=a.locator('.strategy-code-display').inner_text();join('reversi',code);expect(b.locator('.strategy-play')).to_be_visible();expect(a.locator('.strategy-play')).to_be_visible()
                a,b=renew()
                create('party');expect(a.locator('#invite')).to_be_visible();code=a.locator('main.party').get_attribute('data-code');join('party',code);expect(b.locator('main.party')).to_have_attribute('data-role','player')
                a,b=renew()
                create('imposteur');a.wait_for_url(re.compile(r'/imposteur/[A-Z2-9]{6}$'));a.wait_for_load_state();code=a.url.rsplit('/',1)[-1];assert len(code)==6;join('imposteur',code);b.wait_for_url('**/imposteur/'+code);b.wait_for_load_state()
                a,b=renew()
                create('action-verite');a.wait_for_url(re.compile(r'/action-verite/classe/[0-9]{4}$'));a.wait_for_load_state();code=a.url.rsplit('/',1)[-1];assert len(code)==4;join('action-verite',code);b.wait_for_url('**/action-verite/classe/'+code);b.wait_for_load_state()
                if 'classics_game' in app.view_functions:
                    for game in ('echecs','dames'):
                        a,b=renew()
                        create(game);expect(a.locator('.classics-room-code')).to_be_visible();code=a.locator('.classics-room-code').inner_text();join(game,code);expect(b.locator('.classics-play')).to_be_visible();expect(a.locator('.classics-play')).to_be_visible()
                if 'naval_cards_game' in app.view_functions:
                    for game in ('bataille-navale','huit-americain'):
                        a,b=renew()
                        create(game);expect(a.locator('#nc-lobby-code')).to_be_visible();code=a.locator('#nc-lobby-code').inner_text();join(game,code)
                        if game=='bataille-navale':
                            expect(b.locator('#nc-game')).to_be_visible();expect(a.locator('#nc-players')).to_contain_text(('hubguest' if guest_mode else '@hubguest'))
                        else:
                            expect(b.locator('#nc-lobby-code')).to_have_text(code);expect(a.locator('#nc-lobby-players')).to_contain_text(('hubguest' if guest_mode else '@hubguest'))
            assert not errors,errors
            browser.close()
    finally:
        server.shutdown();thread.join()
    print('Hub : création et entrée dans les salons disponibles (deux mobiles) OK')

if __name__=='__main__': main()

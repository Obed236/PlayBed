"""Real phase-one guest flow on local SQLite, sandboxed mobile Chromium only."""
import os
from pathlib import Path
import tempfile
from threading import Thread
from urllib.parse import parse_qs, urlsplit
from playwright.sync_api import sync_playwright, expect
from sandboxed_chromium import launch
from guest_browser_onboarding import choose_guest_on_page
from werkzeug.serving import make_server


def check(browser, base, width):
    page=browser.new_page(viewport={'width':width,'height':844},is_mobile=True,has_touch=True,reduced_motion='reduce')
    errors=[]
    page.on('pageerror',lambda error:errors.append(str(error)))
    page.route('**/*',lambda route:route.continue_() if route.request.url.startswith(base+'/') else route.abort())
    def layout(selector):
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'),(width,page.url)
        for control in page.locator(selector).all():
            if control.is_visible():
                box=control.bounding_box()
                assert box and min(box['width'],box['height'])>=44-.01,(width,control.inner_text(),box)
    try:
        page.goto(base+'/jeux?collection=mini-defis&q=Plus%20ou%20Moins')
        page.locator('[data-game-slug="pom"] .tile-cover').tap()
        alias=f'guestqa{width}'
        page.wait_for_url(lambda url: urlsplit(url).path == '/compte/invite')
        assert not page.evaluate("JSON.parse(localStorage.getItem('playbed-recent-v1')||'[]').includes('pom')")
        choose_guest_on_page(page,base,'/start/pom',alias)
        page.wait_for_url('**/play/pom')
        expect(page.locator('#guess')).to_be_visible()
        # Play legitimately by following the game's own feedback (at most seven guesses).
        lo,hi=0,100
        for _ in range(8):
            guess=(lo+hi)//2
            page.locator('#guess').fill(str(guess))
            page.get_by_role('button',name='Valider').click()
            if page.locator('.guest-postgame').count():break
            message=page.locator('.message').inner_text().lower()
            if 'plus' in message:lo=guess+1
            elif 'moins' in message:hi=guess-1
            else:raise AssertionError(message)
        expect(page.locator('.guest-postgame')).to_be_visible()
        expect(page.locator('.pb-game-result')).to_contain_text('gagné')
        layout('.guest-postgame .guest-action')
        page.wait_for_function("JSON.parse(localStorage.getItem('playbed-recent-v1')||'[]').includes('pom')")
        page.locator('.guest-postgame').get_by_role('link',name='Mon profil invité').click()
        page.wait_for_url('**/profil')
        expect(page.locator('h1')).to_have_text(alias)
        expect(page.get_by_role('heading',name='Mes derniers scores privés')).to_be_visible()
        expect(page.get_by_role('link',name='Mon profil public')).to_have_count(0)
        layout('.guest-profile .guest-action,.guest-alias-form input')
        page.goto(base+'/ludo')
        expect(page.locator('input[name=mode][value=online]')).to_have_count(0)
        expect(page.locator('input[name=name]')).to_have_count(0)
        expect(page.locator('input[name=mode][value=solo]')).to_have_count(1)
        expect(page.get_by_role('link',name='Se connecter ou créer un compte')).to_be_visible()
        layout('.ludo-modes button,.ludo-modes select,.ludo-modes .guest-action')
        page.goto(base+'/arcade/classics/echecs')
        expect(page.locator('[data-mode=online]')).to_be_hidden()
        expect(page.locator('.classics-join')).to_be_hidden()
        expect(page.locator('.classics-modes [data-mode=local]')).to_be_visible()
        layout('.guest-online-note .guest-action')
        # An account-only room keeps its exact destination and does not become recent.
        target='/salles?jeu=party&party_game=bingo'
        page.goto(base+target)
        assert urlsplit(page.url).path=='/compte'
        assert parse_qs(urlsplit(page.url).query)['next']==[target]
        expect(page.locator('input[name=guest_login_confirm]')).to_have_count(1)
        expect(page.locator('form').filter(has=page.locator('input[value=register]')).locator('input[name=handle]')).to_have_value(alias)
        expect(page.get_by_role('link',name='Continuer à jouer en invité')).to_be_visible()
        assert not page.evaluate("JSON.parse(localStorage.getItem('playbed-recent-v1')||'[]').includes('party-bingo')")
        layout('.guest-account-intro .guest-action,.party-grid button[type=submit],.party-grid button:not([type])')
        page.get_by_role('link',name='Continuer à jouer en invité').tap()
        page.wait_for_url('**/jeux')
        page.goto(base+'/profil')
        expect(page.locator('#guest-alias')).to_have_value(alias)
        page.get_by_role('link',name='Créer mon compte',exact=True).first.tap()
        form=page.locator('form').filter(has=page.locator('input[value=register]'))
        expect(form.locator('input[name=handle]')).to_have_value(alias)
        # Explicit registration comes only after playing; unique alias per browser.
        form.locator('input[name=password]').fill('fictitious-guest-browser-password')
        form.get_by_role('button',name='Créer un compte').click()
        expect(page.locator('#recovery-code')).to_be_visible()
        page.get_by_role('link',name='Ouvrir mon profil').tap()
        expect(page.locator('h1')).to_have_text('@'+alias)
        assert page.evaluate("JSON.parse(localStorage.getItem('playbed-recent-v1')||'[]').includes('pom')")
        assert not errors,errors
    finally:page.close()


def main():
    with tempfile.TemporaryDirectory() as folder:
        os.environ.update(PLAYBED_SQLITE_PATH=str(Path(folder)/'guest-ui.db'),DATABASE_URL='',SECRET_KEY='guest-ui-fixture',SESSION_COOKIE_SECURE='0')
        from app import app
        server=make_server('127.0.0.1',0,app,threaded=True)
        thread=Thread(target=server.serve_forever,daemon=True);thread.start()
        try:
            with sync_playwright() as pw:
                browser=launch(pw)
                try:
                    for width in (320,390):check(browser,f'http://127.0.0.1:{server.server_port}',width)
                finally:browser.close()
        finally:server.shutdown();thread.join();server.server_close()
    print('Invité : deux tailles mobiles, entrée directe, résultat privé, compte facultatif, modes en ligne réservés et navigation retour.')

if __name__=='__main__':main()

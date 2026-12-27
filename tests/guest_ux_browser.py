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
        expect(page.locator('h1')).to_have_text(alias+' (invité)')
        expect(page.get_by_role('heading',name='Mes derniers scores privés')).to_be_visible()
        expect(page.get_by_role('link',name='Mon profil public')).to_have_count(0)
        layout('.guest-profile .guest-action,.guest-alias-form input')
        page.goto(base+'/ludo')
        expect(page.locator('input[name=mode][value=online]')).to_have_count(1)
        expect(page.locator('input[name=name]')).to_have_count(0)
        expect(page.locator('input[name=mode][value=solo]')).to_have_count(1)
        layout('.ludo-modes button,.ludo-modes select,.ludo-modes .guest-action')
        page.goto(base+'/arcade/classics/echecs')
        expect(page.locator('[data-mode=online]')).to_be_visible()
        expect(page.locator('.classics-join')).to_be_visible()
        expect(page.locator('.classics-modes [data-mode=local]')).to_be_visible()
        layout('.classics-modes button,.classics-join input,.classics-join button')
        # Room access is direct; an explicit visit to the account still retains its target.
        target='/salles?jeu=party&party_game=bingo'
        page.goto(base+target)
        assert urlsplit(page.url).path=='/salles'
        expect(page.locator('form[data-create="party"] select[name="game"]')).to_have_value('bingo')
        expect(page.locator('.hub-identity strong')).to_have_text(alias)
        layout('.hub-shortcuts button,.hub-submit')
        from urllib.parse import quote
        page.goto(base+'/compte?next='+quote(target,safe=''))
        assert urlsplit(page.url).path=='/compte'
        assert parse_qs(urlsplit(page.url).query)['next']==[target]
        expect(page.locator('input[name=guest_login_confirm]')).to_have_count(2)
        expect(page.locator('input[name=guest_login_confirm][value=merge]')).not_to_be_checked()
        expect(page.locator('input[name=guest_login_confirm][value="1"]')).not_to_be_checked()
        expect(page.locator('#connexion input[name=handle]')).to_have_value(alias)
        expect(page.locator('#inscription')).to_have_count(0)
        expect(page.get_by_role('link',name='Continuer à jouer en invité')).to_be_visible()
        assert not page.evaluate("JSON.parse(localStorage.getItem('playbed-recent-v1')||'[]').includes('party-bingo')")
        layout('.account-card .guest-action,.account-card button[type=submit],.account-card button:not([type]),.guest-login-options label,.account-switch a')
        page.get_by_role('link',name='Continuer à jouer en invité').tap()
        page.wait_for_url('**/salles?jeu=party&party_game=bingo')
        page.goto(base+'/profil')
        expect(page.locator('#guest-alias')).to_have_value(alias)
        page.get_by_role('link',name='Rattacher mes scores',exact=True).first.tap()
        page.locator('[data-account-view=register]').tap()
        expect(page.locator('#connexion')).to_have_count(0)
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


def check_auth_views(browser,base):
    """One form at a time, actual links, real browser styles and focus."""
    from urllib.parse import quote
    target='/salles?jeu=party&party_game=bingo'
    for width in (320,390,1280):
        for theme in ('dark','light'):
            page=browser.new_page(viewport={'width':width,'height':844},is_mobile=width<700,has_touch=width<700,reduced_motion='reduce')
            errors=[]
            page.on('pageerror',lambda error:errors.append(str(error)))
            page.route('**/*',lambda route:route.continue_() if route.request.url.startswith(base+'/') else route.abort())
            page.add_init_script(f"localStorage.setItem('playbed-theme','{theme}')")
            try:
                page.goto(base+'/compte?next='+quote(target,safe='')+'&pseudo=fixtureqa')
                def verify(view,title):
                    expect(page.locator('#account-title')).to_have_text(title)
                    expect(page.locator('html')).to_have_attribute('data-theme',theme)
                    assert parse_qs(urlsplit(page.url).query)['next']==[target]
                    for marker in ('connexion','inscription','oubli'):
                        expect(page.locator('#'+marker)).to_have_count(int(marker==view))
                    expect(page.locator('.account-card form')).to_have_count(1)
                    art=page.locator('.guest-choice-decoration')
                    expect(art).to_have_count(int(view!='oubli'))
                    if view!='oubli':
                        expect(art).to_have_attribute('aria-hidden','true')
                        assert art.evaluate("e=>!e.textContent.trim() && e.tabIndex===-1 && getComputedStyle(e).pointerEvents==='none'")
                        assert 'guest-entry-art.svg' in art.evaluate("e=>getComputedStyle(e).backgroundImage")
                        if view=='inscription':
                            help=page.locator('.account-help summary')
                            help.click()
                            expect(art).not_to_be_visible()
                            help.click()
                    expect(page.locator('.account-card input[name=handle]')).to_have_value('fixtureqa')
                    expect(page.locator('.account-card input[name=next]')).to_have_value(target)
                    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
                    controls=page.locator('.account-card input:not([type=hidden]),.account-card button,.account-card [data-account-view],.account-card .guest-account-link,.account-card summary')
                    for control in controls.all():
                        if not control.is_visible():continue
                        control.evaluate("e=>e.scrollIntoView({block:'center',inline:'nearest',behavior:'instant'})")
                        rect=control.bounding_box()
                        assert rect and min(rect['width'],rect['height'])>=44-.01,(width,theme,view,rect)
                    contrast=page.locator('.account-primary').evaluate(r"""e=>{const s=getComputedStyle(e),lum=c=>{const rgb=c.match(/[\d.]+/g).slice(0,3).map(Number).map(v=>{v/=255;return v<=.04045?v/12.92:((v+.055)/1.055)**2.4}); return .2126*rgb[0]+.7152*rgb[1]+.0722*rgb[2]};const a=lum(s.color),b=lum(s.backgroundColor);return (Math.max(a,b)+.05)/(Math.min(a,b)+.05)}""")
                    assert contrast>=4.5,(width,theme,view,contrast)
                    page.locator('.account-card input[name=handle]').focus()
                    page.keyboard.press('Tab')
                    password=page.locator('.account-card input[type=password]').first
                    if view=='oubli':
                        expect(page.locator('.account-card input[name=code]')).to_be_focused()
                        page.keyboard.press('Tab')
                    expect(password).to_be_focused()
                    assert password.evaluate("e=>getComputedStyle(e).outlineStyle")!='none'
                verify('connexion','Se connecter')
                page.locator('[data-account-view=register]').click()
                verify('inscription','Créer un compte')
                page.locator('[data-account-view=login]').click()
                verify('connexion','Se connecter')
                page.locator('[data-account-view=recover]').click()
                verify('oubli','Récupérer mon compte')
                page.locator('[data-account-view=login]').click()
                verify('connexion','Se connecter')
                assert not errors,errors
            finally:page.context.close()


def check_existing_name(browser,base):
    owner=browser.new_page()
    alias='linkedbrowserqa';password='fictitious-existing-browser-password'
    owner.route('**/*',lambda route:route.continue_() if route.request.url.startswith(base+'/') else route.abort())
    try:
        owner.goto(base+'/compte')
        owner.locator('[data-account-view=register]').click()
        registration=owner.locator('form').filter(has=owner.locator('input[value=register]'))
        registration.locator('input[name=handle]').fill(alias)
        registration.locator('input[name=password]').fill(password)
        registration.get_by_role('button',name='Créer un compte').click()
        expect(owner.locator('#recovery-code')).to_be_visible()
    finally:owner.context.close()
    target='/start/pom'
    # The registered name is usable as a distinct guest without a password;
    # entering the account itself continues to require explicit authentication.
    same=browser.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True)
    same.route('**/*',lambda route:route.continue_() if route.request.url.startswith(base+'/') else route.abort())
    try:
        same.goto(base+target)
        same.locator('#guest-pseudo').fill(alias.upper())
        same.locator('#guest-account-link').click()
        expect(same.locator('#connexion input[name=handle]')).to_have_value(alias)
        same.goto(base+target)
        same.locator('#guest-pseudo').fill(alias.upper())
        same.get_by_role('button',name='Jouer en invité',exact=True).click()
        same.wait_for_url('**/play/pom')
        expect(same.locator('#guess')).to_be_visible()
        expect(same.locator('.play-title strong')).to_have_text(alias+' (invité)')
        same.goto(base+'/profil')
        expect(same.locator('h1')).to_have_text(alias+' (invité)')
        same.goto(base+'/ludo')
        expect(same.locator('input[name=mode][value=online]')).to_have_count(1)
        same.locator('label[for="ludo-choice-local"]').click()
        form=same.locator('form').filter(has=same.locator('input[name=mode][value=local]'))
        form.locator('[name=capacity]').fill('2')
        form.locator('button[type=submit],button:not([type])').first.click()
        expect(same.locator('.ludo-seat-label').filter(has_text='Invité : '+alias)).to_be_visible()
        expect(same.locator('.ludo-seat-label').filter(has_text='Joueur 2')).to_be_visible()
        same.goto(base+'/compte')
        expect(same.locator('#connexion input[name=handle]')).to_have_value(alias)
        expect(same.locator('input[name=guest_login_confirm]')).to_have_count(2)
        expect(same.locator('input[name=guest_login_confirm][value=merge]')).not_to_be_checked()
        expect(same.locator('input[name=guest_login_confirm][value="1"]')).not_to_be_checked()
    finally:same.context.close()
    # The alternative is needed on genuinely moderated aliases only.
    blocked='blockedbrowserqa'
    from database import db_connection
    with db_connection() as conn:
        conn.execute('INSERT INTO admin_blocked_pseudos(pseudo,reason,created_at) VALUES (?,?,?)',(blocked,'fixture','2026-01-01'))
    for width in (320,390,1280):
        for theme in ('dark','light'):
            page=browser.new_page(viewport={'width':width,'height':844},is_mobile=width<700,has_touch=width<700,reduced_motion='reduce')
            errors=[];page.on('pageerror',lambda error:errors.append(str(error)))
            page.route('**/*',lambda route:route.continue_() if route.request.url.startswith(base+'/') else route.abort())
            def assert_controls():
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
                expect(page.locator('html')).to_have_attribute('data-theme',theme)
                selectors=['#guest-account-link','#guest-pseudo-form button[type=submit]','.guest-choice-return']
                if page.locator('#guest-suggested-button').count():selectors.append('#guest-suggested-button')
                for selector in selectors:
                    loc=page.locator(selector);expect(loc).to_be_visible()
                    loc.evaluate("e=>e.scrollIntoView({block:'center',inline:'nearest',behavior:'instant'})")
                    result=loc.evaluate("""e=>{const r=e.getBoundingClientRect(),at=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2);return {w:r.width,h:r.height,left:r.left,right:r.right,top:r.top,bottom:r.bottom,viewport:[innerWidth,innerHeight],hit:!!at&&e.contains(at)}}""")
                    assert min(result['w'],result['h'])>=44-.01 and result['hit'],(width,theme,selector,result)
                    assert result['left']>=-1 and result['right']<=result['viewport'][0]+1 and result['top']>=-1 and result['bottom']<=result['viewport'][1]+1,result
                contrast=page.locator('#guest-account-link').evaluate(r"""e=>{const s=getComputedStyle(e),lum=c=>{const rgb=c.match(/[\d.]+/g).slice(0,3).map(Number).map(v=>{v/=255;return v<=.04045?v/12.92:((v+.055)/1.055)**2.4}); return .2126*rgb[0]+.7152*rgb[1]+.0722*rgb[2]};const a=lum(s.color),b=lum(s.backgroundColor);return (Math.max(a,b)+.05)/(Math.min(a,b)+.05)}""")
                assert contrast>=4.5,(width,theme,contrast)
                page.locator('#guest-pseudo').focus()
                page.keyboard.press('Tab')
                expect(page.locator('#guest-pseudo-form button[type=submit]')).to_be_focused()
                page.keyboard.press('Tab')
                expect(page.locator('#guest-account-link')).to_be_focused()
                assert page.locator('#guest-account-link').evaluate("e=>getComputedStyle(e).outlineStyle")!='none'
                if page.locator('#guest-suggested-button').count():
                    for _ in range(3):page.keyboard.press('Shift+Tab')
                    expect(page.locator('#guest-suggested-button')).to_be_focused()
                    assert page.locator('#guest-suggested-button').evaluate("e=>getComputedStyle(e).outlineStyle")!='none'
            try:
                page.add_init_script(f"localStorage.setItem('playbed-theme','{theme}')")
                page.goto(base+target)
                page.wait_for_url(lambda url:urlsplit(url).path=='/compte/invite')
                # Fresh guest entry fits on mobile; explanatory text is opt-in.
                expect(page.locator('.guest-choice-heading h1')).to_have_text('Choisis ton pseudo')
                expect(page.locator('.guest-choice-heading p')).to_have_text('Joue sans compte ni mot de passe.')
                expect(page.locator('#guest-pseudo')).to_have_attribute('aria-describedby','guest-pseudo-hint')
                decoration=page.locator('.guest-choice-decoration')
                expect(decoration).to_have_attribute('aria-hidden','true')
                assert decoration.evaluate("e=>!e.textContent.trim() && e.tabIndex === -1 && getComputedStyle(e).pointerEvents === 'none'")
                assert 'guest-entry-art.svg' in decoration.evaluate("e=>getComputedStyle(e).backgroundImage")
                assert page.request.get(base+'/static/icons/guest-entry-art.svg').ok
                if width<700:
                    assert decoration.bounding_box()['height']>0
                detail=page.locator('.guest-choice-help')
                expect(detail).not_to_have_attribute('open','')
                expect(detail.locator('p')).not_to_be_visible()
                page.evaluate('window.scrollTo(0,0)')
                if width<700:
                    box=page.locator('#guest-account-link').bounding_box()
                    nav=page.locator('.pb-mobile-nav').bounding_box()
                    assert box and nav and box['y']+box['height']<=nav['y'],(width,theme,box,nav)
                detail.locator('summary').click()
                expect(detail.locator('p')).to_contain_text('scores vérifiables')
                expect(detail.locator('p')).to_be_visible()
                detail.locator('summary').click()
                expect(detail.locator('p')).not_to_be_visible()
                assert_controls()
                expect(page.locator('#guest-suggested-button')).to_have_count(0)
                # A typed pseudo is carried immediately, without first failing guest creation.
                page.locator('#guest-pseudo').fill(blocked.upper())
                page.locator('#guest-account-link').click()
                expect(page.locator('#connexion input[name=handle]')).to_have_value(blocked)
                assert parse_qs(urlsplit(page.url).query)['next']==[target]
                page.goto(base+target)
                page.locator('#guest-pseudo').fill(blocked.upper())
                page.get_by_role('button',name='Jouer en invité',exact=True).click()
                expect(page.get_by_role('alert')).to_contain_text('pas disponible en mode invité')
                expect(page.get_by_role('alert')).to_contain_text('jouer sans compte')
                assert_controls()
                expect(page.locator('#guest-suggested-button')).to_be_visible()
                page.locator('#guest-account-link').click()
                assert urlsplit(page.url).path=='/compte' and parse_qs(urlsplit(page.url).query)['next']==[target]
                expect(page.locator('#connexion input[name=handle]')).to_have_value(blocked)
                page.locator('#connexion').get_by_role('link',name='Mot de passe oublié ?').click()
                expect(page.locator('#oubli')).to_be_visible()
                expect(page.locator('#connexion')).to_have_count(0)
                expect(page.locator('#oubli input[name=handle]')).to_have_value(blocked)
                expect(page.locator('#oubli input[name=code]')).to_be_visible()
                # A fresh collision can be resolved immediately without login.
                page.goto(base+target)
                page.locator('#guest-pseudo').fill(blocked.upper())
                page.get_by_role('button',name='Jouer en invité',exact=True).click()
                proposed=page.locator('#guest-suggested-form input[name=pseudo]').input_value()
                assert proposed.startswith('joueur_') and len(proposed)==11,proposed
                expect(page.locator('#guest-suggested-button')).to_have_text('Jouer avec '+proposed)
                page.locator('#guest-suggested-button').click()
                page.wait_for_url('**/play/pom')
                expect(page.locator('#guess')).to_be_visible()
                page.goto(base+'/profil')
                expect(page.locator('h1')).to_have_text(proposed+' (invité)')
                assert not errors,errors
            finally:page.context.close()

def check_existing_account_merge(browser,base):
    # The account already exists before the independent guest enters under
    # the same alias. Only an authenticated, explicit merge can transfer scores.
    alias='mergebrowserqa';password='fictitious-merge-browser-password'
    guest=browser.new_page(viewport={'width':320,'height':844},is_mobile=True,has_touch=True,reduced_motion='reduce')
    owner=browser.new_page(viewport={'width':390,'height':844})
    errors=[]
    for page in (guest,owner):
        page.on('pageerror',lambda error:errors.append(str(error)))
        page.route('**/*',lambda route:route.continue_() if route.request.url.startswith(base+'/') else route.abort())
    try:
        owner.goto(base+'/compte')
        owner.locator('[data-account-view=register]').click()
        form=owner.locator('form').filter(has=owner.locator('input[value=register]'))
        form.locator('input[name=handle]').fill(alias);form.locator('input[name=password]').fill(password)
        form.get_by_role('button',name='Créer un compte').click()
        expect(owner.locator('#recovery-code')).to_be_visible()
        owner.goto(base+'/profil')
        expect(owner.locator('.stat-card').filter(has_text='Points cumulés').locator('strong')).to_have_text('0')
        guest.goto(base+'/start/pom');guest.wait_for_url(lambda url:urlsplit(url).path=='/compte/invite')
        choose_guest_on_page(guest,base,'/start/pom',alias)
        guest.wait_for_url('**/play/pom')
        lo,hi=0,100
        for _ in range(8):
            guess=(lo+hi)//2
            guest.locator('#guess').fill(str(guess));guest.get_by_role('button',name='Valider').click()
            if guest.locator('.guest-postgame').count():break
            message=guest.locator('.message').inner_text().lower()
            if 'plus' in message:lo=guess+1
            elif 'moins' in message:hi=guess-1
            else:raise AssertionError(message)
        expect(guest.locator('.guest-postgame')).to_be_visible()
        guest.goto(base+'/profil')
        points=int(guest.locator('.stat-card').filter(has_text='Points enregistrés').locator('strong').inner_text())
        assert points>0
        guest.goto(base+'/compte?next=/profil')
        login=guest.locator('#connexion')
        expect(login.locator('input[name=handle]')).to_have_value(alias)
        choices=login.locator('input[name=guest_login_confirm]');expect(choices).to_have_count(2)
        assert not any(c.is_checked() for c in choices.all())
        assert guest.evaluate('document.documentElement.scrollWidth <= innerWidth')
        for label in login.locator('.guest-login-options label').all():
            box=label.bounding_box();assert box and min(box['width'],box['height'])>=44-.01
        login.locator('input[value=merge]').check()
        login.locator('input[name=password]').fill('incorrect-browser-password')
        login.get_by_role('button',name='Se connecter').click()
        expect(guest.get_by_role('alert')).to_contain_text('Identifiant ou mot de passe incorrect')
        guest.goto(base+'/profil')
        expect(guest.locator('.stat-card').filter(has_text='Points enregistrés').locator('strong')).to_have_text(str(points))
        guest.goto(base+'/compte?next=/profil');login=guest.locator('#connexion')
        login.locator('input[value=merge]').check();login.locator('input[name=password]').fill(password)
        login.get_by_role('button',name='Se connecter').click();guest.wait_for_url('**/profil')
        expect(guest.locator('h1')).to_have_text('@'+alias)
        expect(guest.locator('.stat-card').filter(has_text='Points cumulés').locator('strong')).to_have_text(str(points))
        owner.reload()
        expect(owner.locator('.stat-card').filter(has_text='Points cumulés').locator('strong')).to_have_text(str(points))
        assert not errors,errors
    finally:
        guest.context.close();owner.context.close()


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
                    check_auth_views(browser,f'http://127.0.0.1:{server.server_port}')
                    check_existing_name(browser,f'http://127.0.0.1:{server.server_port}')
                    check_existing_account_merge(browser,f'http://127.0.0.1:{server.server_port}')
                finally:browser.close()
        finally:server.shutdown();thread.join();server.server_close()
    print('Invité : deux tailles mobiles, entrée directe, résultat privé, compte facultatif, modes en ligne accessibles et navigation retour.')

if __name__=='__main__':main()

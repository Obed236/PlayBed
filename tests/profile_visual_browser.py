"""Profile on real mobile Chromium using local account and guest results."""
import os
import re
from pathlib import Path
import tempfile
from threading import Thread
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright
from werkzeug.serving import make_server
from sandboxed_chromium import launch
from guest_browser_onboarding import choose_guest_on_page


def score(page,base,enter=None):
    target='/start/pom'
    page.goto(base+target)
    if enter:
        choose_guest_on_page(page,base,target,enter)
    page.wait_for_url('**/play/pom')
    lo,hi=0,100
    for _ in range(8):
        guess=(lo+hi)//2
        page.locator('#guess').fill(str(guess))
        page.get_by_role('button',name='Valider').click()
        result=page.locator('.pb-game-result')
        if result.count() and 'gagné' in result.inner_text():
            return
        message=page.locator('.message').inner_text().lower()
        if 'plus' in message:lo=guess+1
        elif 'moins' in message:hi=guess-1
        else:raise AssertionError(message)
    raise AssertionError('The real test game did not finish')


def layout(page,guest):
    root=page.locator('.pb-player-profile')
    expect(root).to_be_visible()
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    assert page.locator('.profile-stats').first.evaluate("e=>getComputedStyle(e).gridTemplateColumns.split(' ').length")==2
    controls=root.locator('.profile-identity a,.profile-daily a,.profile-rank,.profile-disclosure summary,.profile-secondary-panel a,.profile-secondary-panel button,.guest-alias-form input:not([type=hidden]),.guest-alias-form button')
    for control in controls.all():
        if not control.is_visible():continue
        box=control.bounding_box()
        assert box and min(box['width'],box['height'])>=44-.01,(control.evaluate('e=>e.outerHTML'),box)
    page.evaluate('window.scrollTo(0,0)')
    nav=page.locator('.pb-mobile-nav').bounding_box()
    play=root.locator('.profile-play')
    box=play.bounding_box()
    assert nav and box and box['y']+box['height']<=nav['y'],(nav,box)
    colors=play.evaluate("e=>[getComputedStyle(e).backgroundColor,getComputedStyle(e).color]")
    assert colors==['rgb(255, 207, 57)','rgb(25, 25, 27)'],colors
    if guest:
        optional=root.get_by_role('link',name='Rattacher mes scores')
        box=optional.bounding_box();assert box and box['y']+box['height']<=nav['y']
        expect(root.locator('.profile-rank,.growth-bar,.profile-wallet,[data-share-url]')).to_have_count(0)
    else:
        rank=root.locator('.profile-rank');expect(rank).to_be_visible()
        expect(rank.locator('strong')).to_have_text(re.compile(r'^#\d+$'))
        rank_box=rank.bounding_box();identity=root.locator('.profile-identity-row').bounding_box()
        assert rank_box and identity and rank_box['y']>=identity['y']-.25 and rank_box['y']+rank_box['height']<=identity['y']+identity['height']+.25
        daily=root.locator('.profile-daily');box=daily.bounding_box();assert box and box['y']+box['height']<=nav['y'],(box,nav)
        expect(root.locator('.growth-bar')).to_be_visible()
        rank.focus();page.keyboard.press('Tab');expect(play).to_be_focused()
        assert play.evaluate("e=>getComputedStyle(e).outlineStyle")!='none'
    assert root.locator('.profile-disclosure[open]').count()==0


def check_account_switch(owner,other,base,alias,total):
    """Reuse the actual same browser storage and session across logout/login."""
    alias_b='profilesecondqa'
    other.goto(base+'/compte')
    other.locator('[data-account-view=register]').click()
    form=other.locator('#inscription')
    form.locator('[name=handle]').fill(alias_b)
    form.locator('[name=password]').fill('fictitious-profile-browser-password')
    form.get_by_role('button',name='Créer un compte').click()
    expect(other.locator('#recovery-code')).to_be_visible()
    owner.goto(base+'/profil')
    xp_before=owner.locator('.profile-level-heading span').inner_text()
    expect(owner.locator('.profile-results')).to_contain_text('Plus ou Moins')
    # The browser-local recent game remains a shortcut, NOT account history.
    owner.wait_for_function("JSON.parse(localStorage.getItem('playbed-recent-v1')||'[]').includes('pom')")
    local_recents=owner.evaluate("localStorage.getItem('playbed-recent-v1')")
    def logout():
        owner.locator('#compte form[action="/compte/sortir"] button').click()
        owner.wait_for_url(base+'/')
        owner.goto(base+'/profil')
        assert urlsplit(owner.url).path=='/compte'
    def login(name):
        owner.goto(base+'/compte?next=/profil')
        form=owner.locator('#connexion')
        form.locator('[name=handle]').fill(name)
        form.locator('[name=password]').fill('fictitious-profile-browser-password')
        form.get_by_role('button',name='Se connecter').click()
        owner.wait_for_url(base+'/profil')
    logout();login(alias_b)
    expect(owner.locator('h1')).to_have_text('@'+alias_b)
    expect(owner.locator('.stat-card').filter(has_text='Points cumulés').locator('strong')).to_have_text('0')
    expect(owner.locator('.stat-card').filter(has_text='Parties terminées').locator('strong')).to_have_text('0')
    expect(owner.locator('.stat-card').filter(has_text='Série actuelle').locator('strong')).to_have_text('0 j')
    expect(owner.locator('.profile-level-heading span')).to_have_text('0 XP')
    expect(owner.locator('.profile-level-heading strong')).to_have_text('Niveau 1')
    expect(owner.locator('.profile-rank strong')).to_have_text('Non classé')
    expect(owner.locator('.profile-results')).to_have_count(0)
    expect(owner.get_by_text('Aucune partie enregistrée pour l’instant.',exact=True)).to_be_visible()
    expect(owner.locator('.pb-player-profile').get_by_text('Reprendre',exact=False)).to_have_count(0)
    expect(owner.locator('.profile-play')).to_have_attribute('href','/jeux')
    assert owner.evaluate("localStorage.getItem('playbed-recent-v1')")==local_recents
    logout();login(alias)
    expect(owner.locator('h1')).to_have_text('@'+alias)
    expect(owner.locator('.stat-card').filter(has_text='Points cumulés').locator('strong')).to_have_text(str(total))
    expect(owner.locator('.profile-level-heading span')).to_have_text(xp_before)
    expect(owner.locator('.profile-results')).to_contain_text('Plus ou Moins')
    expect(owner.locator('.pb-player-profile').get_by_text('Reprendre',exact=False)).to_have_count(0)


def check(browser,base,width):
    errors=[]
    pages=[]
    alias=('profiletestlong'+str(width))[:18]
    def device(ip):
        page=browser.new_page(viewport={'width':width,'height':844},has_touch=True,is_mobile=True,reduced_motion='reduce')
        page.route('**/*',lambda route:route.continue_() if route.request.url.startswith(base+'/') else route.abort())
        page.set_extra_http_headers({'X-Forwarded-For':f'198.18.96.{ip}'})
        page.add_init_script("if (!localStorage.getItem('playbed-theme')) localStorage.setItem('playbed-theme','dark')")
        page.on('pageerror',lambda error:errors.append(str(error)))
        pages.append(page)
        return page
    try:
        index={320:1,390:2,430:3}[width]
        owner=device(index)
        owner.goto(base+'/compte')
        owner.locator('[data-account-view=register]').click()
        form=owner.locator('#inscription')
        form.locator('[name=handle]').fill(alias)
        form.locator('[name=password]').fill('fictitious-profile-browser-password')
        form.get_by_role('button',name='Créer un compte').click()
        expect(owner.locator('#recovery-code')).to_be_visible()
        score(owner,base)
        owner.goto(base+'/profil')
        expect(owner.locator('h1')).to_have_text('@'+alias)
        points=owner.locator('.stat-card').filter(has_text='Points cumulés').locator('strong')
        total=int(points.inner_text())
        assert total>0
        guest=device(index+10)
        # Same displayed alias, distinct guest identity and private total.
        guest.goto(base+'/start/pom')
        choose_guest_on_page(guest,base,'/start/pom',alias)
        guest.goto(base+'/profil')
        expect(guest.locator('h1')).to_have_text(alias+' (invité)')
        expect(guest.locator('.stat-card').filter(has_text='Points enregistrés').locator('strong')).to_have_text('0')
        score(guest,base)
        guest.goto(base+'/profil')
        assert int(guest.locator('.stat-card').filter(has_text='Points enregistrés').locator('strong').inner_text())>0
        for theme in ('dark','light'):
            for page,is_guest in ((owner,False),(guest,True)):
                page.evaluate("(theme)=>localStorage.setItem('playbed-theme',theme)",theme)
                page.reload()
                expect(page.locator('html')).to_have_attribute('data-theme',theme)
                layout(page,is_guest)
                if is_guest:
                    details=page.locator('.profile-disclosure')
                    details.locator('summary').click()
                    expect(details).to_contain_text('au plus 24 h')
                    expect(details).to_contain_text('Les records locaux')
                    details.locator('summary').click()
                else:
                    details=page.locator('.rank-period-section')
                    details.locator('summary').click()
                    expect(details.locator('.period-rank-grid a')).to_have_count(4)
                    details.locator('summary').click()
                    games=page.locator('.profile-disclosure').filter(has=page.locator('.profile-game-grid'))
                    games.locator('summary').click()
                    expect(games.locator('[data-game-start="pom"]')).to_be_visible()
                    games.locator('summary').click()
                    page.get_by_role('link',name='Mon avatar et mes amis').click()
                    assert urlsplit(page.url).fragment=='compte'
                    expect(page.locator('#compte input[name=avatar]')).to_have_count(6)
                    expect(page.locator('#compte form[action="/compte/sortir"]')).to_be_visible()
        owner.reload()
        expect(owner.locator('.stat-card').filter(has_text='Points cumulés').locator('strong')).to_have_text(str(total))
        if width==390:
            check_account_switch(owner,device(index+20),base,alias,total)
        owner.locator('.profile-play').click()
        assert urlsplit(owner.url).path=='/jeux'
        guest.locator('.profile-play').click()
        assert urlsplit(guest.url).path=='/jeux'
        assert not errors,errors
    finally:
        for page in pages:page.context.close()


if __name__=='__main__':
    with tempfile.TemporaryDirectory() as folder, sync_playwright() as pw:
        os.environ.update(PLAYBED_SQLITE_PATH=str(Path(folder)/'profile-visual.db'),DATABASE_URL='',SECRET_KEY='profile-visual-test',SESSION_COOKIE_SECURE='0')
        from app import app
        server=make_server('127.0.0.1',0,app,threaded=True)
        thread=Thread(target=server.serve_forever,daemon=True);thread.start()
        try:
            browser=launch(pw)
            try:
                for width in (320,390,430):check(browser,f'http://127.0.0.1:{server.server_port}',width)
            finally:browser.close()
        finally:server.shutdown();thread.join();server.server_close()
    print('Profil : compte et invité, vraies parties et rangs, 320/390/430 clair/sombre.')

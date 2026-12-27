"""Real local mobile/desktop navigation, guest and account; Chromium sandboxed."""
import os
from pathlib import Path
import tempfile
from threading import Thread
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright, expect
from werkzeug.serving import make_server
from sandboxed_chromium import launch
from guest_browser_onboarding import choose_guest_on_page

HREFS = ['/', '/jeux', '/salles', '/classement', '/profil']
LABELS = ['Accueil', 'Jeux', 'Salles', 'Classement', 'Profil']


def check(browser, base, width, expected_total):
    mobile = width < 820
    page = browser.new_page(viewport={'width': width, 'height': 844},
                            is_mobile=mobile, has_touch=mobile, reduced_motion='reduce')
    page.route('**/*', lambda route: route.continue_() if route.request.url.startswith(base+'/') else route.abort())
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    nav = page.locator('.pb-mobile-nav' if mobile else '.pb-primary-nav')
    links = nav.locator('a')

    def no_overflow():
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), (width, page.url)

    def rects(locator):
        for control in locator.all():
            if control.is_visible():
                box = control.bounding_box()
                assert box and min(box['width'], box['height']) >= 44-.01, (width, control.inner_text(), box)

    def above_dock(control):
        # Align the actual scroll target at the end of the visible content,
        # not behind the opaque fixed navigation. Check the real hit target.
        expect(control).to_be_visible()
        control.evaluate("e=>e.scrollIntoView({block:'end',inline:'nearest',behavior:'instant'})")
        box=control.bounding_box()
        dockbox=nav.bounding_box()
        assert box and dockbox and min(box['width'],box['height'])>=44-.01
        assert box['y']>=0 and box['y']+box['height']<=dockbox['y']+.5, (width,page.url,box,dockbox)
        assert control.evaluate("""e=>{const r=e.getBoundingClientRect();
            const t=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2);
            return !!t&&e.contains(t)}"""), (width,page.url,control.inner_text())

    def dock(active):
        expect(nav).to_be_visible()
        expect(links).to_have_count(5)
        assert [link.get_attribute('href') for link in links.all()] == HREFS
        # Studio and the creator profile are private, including drawer/footer.
        expect(page.locator('a[href="/studio"],a[href^="/studio/"],a[href^="/studio?"],a[href="/createur"],a[href^="/admin"]')).to_have_count(0)
        expect(nav.locator('a[aria-current]')).to_have_count(1)
        assert nav.locator('a[aria-current]').get_attribute('href') == active
        no_overflow()
        if not mobile:
            expect(page.locator('.pb-mobile-nav')).to_be_hidden()
            return
        assert [link.inner_text().strip() for link in links.all()] == LABELS
        rects(links)
        dimensions = nav.evaluate('''nav => {
          const box=nav.getBoundingClientRect(), bg=getComputedStyle(nav).backgroundColor;
          const rgb=c=>c.match(/[\\d.]+/g).slice(0,3).map(Number);
          const lum=c=>rgb(c).map(n=>n/255).map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4)
                                .reduce((a,v,i)=>a+v*[.2126,.7152,.0722][i],0);
          const contrast=(a,b)=>(Math.max(lum(a),lum(b))+.05)/(Math.min(lum(a),lum(b))+.05);
          return {left:box.left,right:box.right,bottom:box.bottom,width:innerWidth,height:innerHeight,
            tabs:[...nav.querySelectorAll('a')].map(a=>{
              const label=a.lastElementChild, r=a.getBoundingClientRect(), range=document.createRange();range.selectNodeContents(label);
              const spans=[...range.getClientRects()];const css=getComputedStyle(a);
              const icon=a.querySelector('.pb-mobile-icon'), style=getComputedStyle(icon);
              return {label:label.textContent, font:parseFloat(css.fontSize), lines:spans.length,
                inside:spans.every(x=>x.left>=r.left-.5&&x.right<=r.right+.5),
                contrast:contrast(css.color,bg),iconContrast:a.classList.contains('is-active')?contrast(style.color,style.backgroundColor):null,
                width:r.width, height:r.height};
            })};
        }''')
        assert abs(dimensions['left']) <= 1 and abs(dimensions['right']-dimensions['width']) <= 1 and abs(dimensions['bottom']-dimensions['height']) <= 1, dimensions
        assert all(t['font']>=11 and t['inside'] and t['lines']==1 and t['contrast']>=4.5 for t in dimensions['tabs']), dimensions
        assert all(t['iconContrast'] is None or t['iconContrast']>=3 for t in dimensions['tabs']), dimensions
        rects(page.locator('#pbMobileMenuButton,#themeToggle,.pb-brand'))

    def focus_order():
        page.keyboard.press('Tab')
        links.first.focus()
        for i in range(5):
            expect(links.nth(i)).to_be_focused()
            if mobile:
                assert links.nth(i).evaluate('''a=>{const s=getComputedStyle(a);return a.matches(':focus-visible')&&parseFloat(s.outlineWidth)>=3&&parseFloat(s.outlineOffset)<0;}''')
            if i<4: page.keyboard.press('Tab')
        page.keyboard.press('Shift+Tab')
        expect(links.nth(3)).to_be_focused()

    try:
        page.goto(base+'/')
        page.wait_for_function("!document.documentElement.classList.contains('pb-entry-open')")
        expect(page.get_by_text('Joue sans compte.', exact=True)).to_be_visible()
        expect(page.locator('.library-welcome .library-outline')).to_have_text(f'Explorer les {expected_total} jeux →')
        expect(page.locator('#discoverSection .library-tile')).to_have_count(8)
        # Dark + light through the real theme toggle, not injected styling.
        for theme in ('dark','light'):
            if page.locator('html').get_attribute('data-theme') != theme:
                page.locator('#themeToggle').click()
            expect(page.locator('html')).to_have_attribute('data-theme',theme)
            dock('/')
            focus_order()
            if mobile:
                rects(page.locator('main#games .library-outline,main#games .hero-copy .library-action,main#games .hero-room-link,main#games .guest-action,main#games .tile-favorite,main#games .tile-footer a'))
                # The final home links can be scrolled completely above the fixed dock.
                page.evaluate('window.scrollTo(0,document.documentElement.scrollHeight)')
                last=page.locator('main#games .library-end a').last.bounding_box()
                assert last['y']+last['height'] <= nav.bounding_box()['y']+.5, (width,last)
                page.locator('#pbMobileMenuButton').click()
                expect(page.locator('#pbMobileDrawerClose')).to_be_focused()
                page.keyboard.press('Shift+Tab')
                assert page.evaluate("!!document.activeElement.closest('#pbMobileDrawer')")
                page.keyboard.press('Escape')
                expect(page.locator('#pbMobileMenuButton')).to_be_focused()
        # Real navigation and a fresh guest without a legacy auth fixture.
        links.nth(1).click()
        assert urlsplit(page.url).path=='/jeux'
        dock('/jeux')
        page.goto(base+'/start/pom',wait_until='domcontentloaded')
        alias=f'navpolishqa{width}'
        if mobile:
            expect(nav).to_be_visible()
            for selector in ('#guest-pseudo-form button[type=submit]','#guest-account-link','.guest-choice-return'):
                above_dock(page.locator(selector))
        choose_guest_on_page(page,base,'/start/pom',alias)
        page.wait_for_url(base+'/play/pom')
        expect(page.locator('#guess')).to_be_visible()
        if mobile: expect(page.locator('.pb-mobile-nav')).to_be_hidden()
        page.goto(base+'/profil')
        expect(page.locator('h1')).to_have_text(alias+' (invité)')
        dock('/profil')
        if mobile:
            above_dock(page.get_by_role('link',name='Rattacher mes scores',exact=True).first)
            above_dock(page.locator('.guest-alias-form button[type=submit]'))
        page.goto(base+'/compte')
        page.locator("[data-account-view=register]").click()
        form=page.locator('form').filter(has=page.locator('input[value=register]'))
        expect(form.locator('[name=handle]')).to_have_value(alias)
        form.locator('[name=handle]').fill(alias)
        form.locator('[name=password]').fill('fictional-nav-polish-password')
        form.get_by_role('button',name='Créer un compte').click()
        expect(page.locator('#recovery-code')).to_be_visible()
        page.goto(base+'/')
        expect(page.locator('main h1')).to_contain_text('@navpolishqa'+str(width))
        dock('/')
        page.goto(base+'/salles')
        dock('/salles')
        page.goto(base+'/ludo')
        expect(page.locator('.pb-mobile-nav,.pb-primary-nav,.pb-mobile-drawer,.pb-header-shell')).to_have_count(0)
        no_overflow()
        assert not errors,errors
    finally:
        page.context.close()


if __name__=='__main__':
    with tempfile.TemporaryDirectory() as temp, sync_playwright() as pw:
        os.environ.update(PLAYBED_SQLITE_PATH=str(Path(temp)/'nav-polish.db'),DATABASE_URL='',
                          SECRET_KEY='nav-polish-local-only',SESSION_COOKIE_SECURE='0')
        from wsgi import app
        from studio.originals import APPROVED
        expected_total=100+len(APPROVED)
        server=make_server('127.0.0.1',0,app,threaded=True)
        worker=Thread(target=server.serve_forever,daemon=True);worker.start()
        try:
            browser=launch(pw)
            try:
                for width in (320,390,1280): check(browser,f'http://127.0.0.1:{server.server_port}',width,expected_total)
            finally: browser.close()
        finally:server.shutdown();worker.join();server.server_close()
    print('Dock et accueil : 320/390/1280, contrastes et clavier, invité/compte, Ludo immersif, aucun débordement.')

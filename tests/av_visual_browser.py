"""Action ou Vérité real mobile room layout and complete guest flow, isolated SQLite."""
import os
from pathlib import Path
import tempfile
from threading import Thread
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright
from werkzeug.serving import make_server
from sandboxed_chromium import launch
from guest_browser_onboarding import GuestForm, choose_guest_on_page
from html.parser import HTMLParser


class PartyToken(HTMLParser):
    def __init__(self):
        super().__init__()
        self.token=None
    def handle_starttag(self,tag,attrs):
        attrs=dict(attrs)
        if tag=='input' and attrs.get('name')=='party_token':
            self.token=attrs.get('value')


def additional_player(pw,base,code,index):
    """Fill the actual server forms from a separate browser request context."""
    context=pw.request.new_context(extra_http_headers={'X-Forwarded-For':f'198.18.11.{index}'})
    try:
        destination='/action-verite/classe/rejoindre?code='+code
        gate=context.get(base+destination,max_redirects=0)
        assert gate.status==302 and gate.headers['location'].startswith('/compte/invite?')
        form=GuestForm();form.feed(context.get(base+gate.headers['location']).text())
        assert form.inputs['next']['value']==destination
        chosen=context.post(base+'/compte/invite',form={'token':form.inputs['token']['value'],'pseudo':f'avmore{index}', 'next':destination},max_redirects=0)
        assert chosen.status==302 and chosen.headers['location']==destination
        token=PartyToken();token.feed(context.get(base+destination).text())
        assert token.token
        joined=context.post(base+'/action-verite/classe/rejoindre',form={'party_token':token.token,'code':code,'age':'20','content_mode':'classic'},max_redirects=0)
        assert joined.status==302 and joined.headers['location']=='/action-verite/classe/'+code
    finally:
        context.dispose()


def check(browser,pw,base):
    errors=[]
    pages=[]
    def device(width,theme,ip):
        page=browser.new_page(viewport={'width':width,'height':844},has_touch=True,is_mobile=width<700,reduced_motion='reduce')
        page.route('**/*',lambda route:route.continue_() if route.request.url.startswith(base+'/') else route.abort())
        page.set_extra_http_headers({'X-Forwarded-For':f'198.18.10.{ip}'})
        page.add_init_script(f"localStorage.setItem('playbed-theme','{theme}')")
        page.on('pageerror',lambda error:errors.append(str(error)))
        page.on('dialog',lambda dialog:dialog.accept())
        pages.append(page)
        return page
    def layout(page):
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'),page.url
        controls=page.locator('.av-shell button,.av-shell select,.av-shell input:not([type=hidden]):not([type=radio]),.av-shell textarea,.av-level-fieldset label,.av-mode-card a,.av-shell summary')
        for control in controls.all():
            if not control.is_visible():continue
            rect=control.bounding_box()
            assert rect and min(rect['width'],rect['height'])>=44-.01,(page.url,rect,control.evaluate('e=>e.outerHTML'))
        primary=page.locator('.av-shell .primary-button').first
        if primary.count() and primary.is_visible():
            colors=primary.evaluate("e=>[getComputedStyle(e).backgroundColor,getComputedStyle(e).color]")
            assert colors==['rgb(255, 207, 57)','rgb(25, 25, 27)'],colors
    def lobby(page):
        layout(page)
        expect(page.locator('.class-choice,#class-game')).to_have_count(0)
        expect(page.locator('form[action$="/demarrer"]')).to_have_count(1)
        expect(page.get_by_role('button',name='Démarrer Action ou Vérité')).to_be_visible()
        buttons=page.locator('.av-level-choice button').all()
        assert len(buttons)==3
        rects=[button.bounding_box() for button in buttons]
        assert max(r['y'] for r in rects)-min(r['y'] for r in rects)<=.25
        assert max(r['width'] for r in rects)-min(r['width'] for r in rects)<=.25
        assert page.locator('.av-close-room button').evaluate("e=>getComputedStyle(e).backgroundColor")=='rgba(0, 0, 0, 0)'
    try:
        host=device(320,'dark',1)
        host.goto(base+'/action-verite/classe/creer')
        choose_guest_on_page(host,base,'/action-verite/classe/creer','avmobilehost')
        expect(host.locator('#creatorName')).to_have_value('avmobilehost')
        layout(host)
        host.locator('#creatorAge').fill('22')
        host.locator('input[value=very_daring]').check()
        host.locator('form.av-simple-form button').click()
        host.wait_for_url(lambda url:urlsplit(url).path.rsplit('/',1)[1].isdigit())
        path=urlsplit(host.url).path;code=path.rsplit('/',1)[1]
        expect(host.locator('.av-room-count')).to_have_text('1/25 joueurs')
        expect(host.get_by_role('button',name='Démarrer Action ou Vérité')).to_be_disabled()
        expect(host.locator('.class-choice,#class-game')).to_have_count(0)
        expect(host.locator('button[data-copy-code]')).to_have_accessible_name('Copier le code '+code)
        expect(host.locator('.av-level-choice button[value=very_daring]')).to_have_attribute('aria-pressed','true')
        lobby(host)
        guest=device(390,'light',2)
        target='/action-verite/classe/rejoindre?code='+code
        guest.goto(base+target)
        choose_guest_on_page(guest,base,target,'avmobileguest')
        expect(guest.locator('#roomCode')).to_have_value(code)
        expect(guest.locator('#joinName')).to_have_value('avmobileguest')
        layout(guest)
        guest.locator('#joinAge').fill('16');guest.locator('input[value=very_daring]').check()
        guest.locator('form.av-simple-form button').click()
        guest.wait_for_url(base+path)
        expect(guest.locator('.av-level-choice')).to_have_count(0)
        expect(guest.locator('.av-close-room')).to_have_count(0)
        expect(guest.locator('.class-choice,#class-game,form[action$="/demarrer"]')).to_have_count(0)
        expect(guest.locator('.av-room-header')).to_contain_text('Classique · mineur présent')
        host.reload()
        expect(host.locator('.av-room-count')).to_have_text('2/25 joueurs')
        lobby(host);layout(guest)
        host.get_by_role('button',name='Démarrer Action ou Vérité').click()
        expect(host.get_by_role('button',name='Vérité',exact=True)).to_be_visible()
        expect(host.locator('button[data-copy-code]')).to_have_count(0)
        host.get_by_role('button',name='Vérité',exact=True).click()
        expect(host.locator('.av-game-top')).to_contain_text('Niveau Classique')
        expect(host.locator('.av-answer-form')).to_contain_text('visible uniquement dans cette classe')
        layout(host)
        host.get_by_role('button',name='Passer cette question').click()
        expect(host.locator('.av-response-card')).to_contain_text('a choisi de passer')
        host.get_by_role('button',name='Tour suivant').click()
        guest.reload()
        expect(guest.locator('.av-game-top')).to_contain_text('Ton tour')
        guest.get_by_role('button',name='Action',exact=True).click()
        expect(guest.get_by_role('button',name='J’ai fait l’action')).to_be_visible()
        layout(guest)
        guest.get_by_role('button',name='Passer cette action').click()
        expect(guest.locator('.av-response-card')).to_contain_text('a choisi de passer')
        host.reload();host.get_by_role('button',name='Fermer la classe').click()
        host.wait_for_url('**/action-verite')
        # Local setup: all rows and controls remain real; only chosen rows are visible.
        guest.goto(base+'/action-verite/local')
        expect(guest.locator('[data-player-row]:visible')).to_have_count(2)
        guest.locator('#playerCount').select_option('5')
        expect(guest.locator('[data-player-row]:visible')).to_have_count(5)
        layout(guest)
        guest.locator('#playerCount').select_option('2')
        expect(guest.locator('[data-player-row]:visible')).to_have_count(2)
        for i in range(2):
            row=guest.locator('[data-player-row]').nth(i)
            row.locator('[name=player_name]').fill(f'Joueur {i+1}')
            row.locator('[name=player_age]').fill('16' if i else '20')
        guest.get_by_role('button',name='Commencer').click()
        guest.get_by_role('button',name='Action',exact=True).click()
        expect(guest.get_by_role('button',name='Passer / joueur suivant')).to_be_visible()
        layout(guest)
        guest.get_by_role('button',name='Passer / joueur suivant').click()
        # A full adult classroom keeps the compact scrollable player region.
        host.goto(base+'/action-verite/classe/creer');host.locator('#creatorAge').fill('21')
        host.locator('form.av-simple-form button').click()
        host.wait_for_url(lambda url:urlsplit(url).path.rsplit('/',1)[1].isdigit())
        code=host.url.rsplit('/',1)[1]
        for i in range(24):additional_player(pw,base,code,20+i)
        host.reload()
        expect(host.locator('.av-room-count')).to_have_text('25/25 joueurs')
        expect(host.locator('.av-player-chip')).to_have_count(25)
        expect(host.locator('.av-player-list')).to_have_attribute('tabindex','0')
        assert host.locator('.av-player-list').evaluate('e=>e.scrollHeight>e.clientHeight')
        expect(host.locator('.av-room-header')).to_contain_text('Tous majeurs')
        lobby(host)
        host.locator('.av-level-choice button[value=daring]').click()
        expect(host.locator('.av-level-choice button[value=daring]')).to_have_attribute('aria-pressed','true')
        host.get_by_role('button',name='Fermer la classe').click()
        host.wait_for_url('**/action-verite')
        assert not errors,errors
    finally:
        for page in pages:page.context.close()


if __name__=='__main__':
    with tempfile.TemporaryDirectory() as folder, sync_playwright() as pw:
        os.environ.update(PLAYBED_SQLITE_PATH=str(Path(folder)/'av-visual.db'),DATABASE_URL='',SECRET_KEY='av-visual-test',SESSION_COOKIE_SECURE='0')
        from app import app
        server=make_server('127.0.0.1',0,app,threaded=True)
        thread=Thread(target=server.serve_forever,daemon=True);thread.start()
        try:
            browser=launch(pw)
            try:check(browser,pw,f'http://127.0.0.1:{server.server_port}')
            finally:browser.close()
        finally:server.shutdown();thread.join();server.server_close()
    print('Action ou Vérité : deux mobiles, classe mixte, 25 places et jeu local.')

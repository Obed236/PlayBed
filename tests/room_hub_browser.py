"""Real browser exercise of the new unified room creation and join screen."""
import os, tempfile, pathlib, re
from urllib.parse import urlsplit, parse_qs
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
                    if mode=='register':
                        page.locator("[data-account-view=register]").click()
                    form=page.locator('form').filter(has=page.locator(f'input[value="{mode}"]'))
                    form.locator('[name=handle]').fill(('HubHost','HubGuest')[index])
                    form.locator('[name=password]').fill('room-hub-test-only')
                    form.get_by_role('button',name='Créer un compte' if mode=='register' else 'Se connecter',exact=True).click()
                return pages
            a,b=pair()
            # Party-class is an explicit hub mode, not a second choice inside AV.
            a.goto(base+'/salles?jeu=party&party_game=flash')
            mode=a.locator('#hub-party-mode');expect(mode).to_have_value('screen')
            mode.select_option('class')
            form=a.locator('[data-create=party]')
            expect(form.locator('select[name=game] option:not([disabled])')).to_have_count(12)
            expect(form.locator('[name=age]')).to_be_visible()
            form.locator('[name=age]').fill('20');form.locator('select[name=game]').select_option('flash')
            form.locator('button[type=submit]').click()
            expect(a.locator('h1')).to_have_text('Classe Party')
            expect(a.get_by_role('button',name='Démarrer le jeu Party')).to_be_disabled()
            created=urlsplit(a.url);class_path=created.path;code=class_path.rsplit('/',1)[1]
            assert parse_qs(created.query)=={'vue':['party-classe'],'jeu':['flash']}
            assert a.request.get(base+class_path+'/etat').json()['status']=='waiting'
            share=urlsplit(a.locator('#party-class-share').input_value())
            assert parse_qs(share.query)=={'code':[code],'vue':['party-classe']}
            b.goto(base+'/salles?jeu=party&action=join')
            b.locator('#hub-join-party-mode').select_option('class')
            expect(b.locator('#hub-code')).to_have_attribute('maxlength','4')
            b.locator('#hub-code').fill(code);b.locator('#hub-join-age input').fill('16');b.locator('#hub-join button').click()
            expect(b.locator('h1')).to_have_text('Classe Party')
            expect(b.locator('#party-class-game')).to_have_count(0)
            a.reload();expect(a.locator('#party-class-game')).to_have_value('flash')
            expect(a.get_by_role('button',name='Démarrer le jeu Party')).to_be_enabled()
            assert a.request.get(base+class_path+'/etat').json()['status']=='waiting'
            a.get_by_role('button',name='Démarrer le jeu Party').click();expect(a.locator('main[data-role=captain]')).to_be_visible()
            b.reload();expect(b.locator('main[data-role=player]')).to_be_visible()
            a.locator('#next').click();expect(b.locator('#visual')).to_be_visible()
            a.get_by_role('button',name='Retour en classe',exact=True).click()
            expect(a.locator('#party-class-game')).to_be_visible()
            expect(a.locator('h1')).to_have_text('Classe Party')
            a.goto(base+class_path);expect(a.get_by_role('button',name='Démarrer Action ou Vérité')).to_be_visible()
            expect(a.locator('#party-class-game,.class-choice')).to_have_count(0)
            a.once('dialog',lambda dialog:dialog.accept());a.get_by_role('button',name='Fermer la classe').click()
            assert a.request.get(base+class_path+'/etat').status==404
            def renew():
                a.context.close();b.context.close()
                return pair()
            def create(game):
                a.goto(base+'/salles')
                assert a.evaluate('document.documentElement.scrollWidth <= innerWidth')
                a.locator(f'[data-pick="{game}"]').click()
                form=a.locator(f'[data-create="{game}"]')
                if game=='action-verite': form.locator('[name=age]').fill('22')
                if game in ('ludo','huit-americain','imposteur'):
                    field=form.locator('input[name=max_players]' if game=='imposteur' else 'input[name=capacity]')
                    minimum,maximum=(3,12) if game=='imposteur' else (2,4)
                    if game=='ludo':
                        expect(field).to_have_value('4')
                    for attr,value in (('type','number'),('inputmode','numeric'),('min',str(minimum)),('max',str(maximum)),('step','1')):
                        expect(field).to_have_attribute(attr,value)
                    assert field.bounding_box()['height']>=44
                    for value in ('',str(minimum-1),str(maximum+1),str(minimum+.5)):
                        field.fill(value)
                        assert not field.evaluate('e=>e.checkValidity()'),(game,value)
                        form.locator('button[type=submit]').click()
                        assert a.url==base+'/salles'
                        expect(field).to_be_focused()
                    for value in range(minimum,maximum+1):
                        field.fill(str(value))
                        assert field.evaluate('e=>e.checkValidity()'),(game,value)
                    capacity=minimum if guest_mode else maximum
                    field.fill(str(capacity))
                elif game in ('puissance4','reversi','echecs','dames','bataille-navale'):
                    expect(form.get_by_text('Duel : 2 joueurs exactement, toi compris.')).to_be_visible()
                    expect(form.locator('[name=capacity]')).to_have_count(0)
                form.locator('button[type=submit]').click()
            def waiting_layout(page,code_selector,copy_selector,member_selector,status_selector,status):
                code=page.locator(code_selector)
                copy=page.locator(copy_selector)
                expect(code).to_be_visible()
                expect(copy).to_have_text('Copier le lien')
                assert copy.bounding_box()['height']>=44
                expect(page.locator(member_selector)).not_to_be_empty()
                expect(page.locator(status_selector)).to_contain_text(status)
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
            def join(game,code):
                b.goto(base+'/salles')
                b.locator('[data-hub-mode=join]').click()
                b.locator('#hub-join-game').select_option(game)
                expect(b.locator('#hub-code')).to_have_attribute('inputmode','text' if game in ('ludo','party','imposteur') else 'numeric')
                if game=='ludo':
                    # Both code generations must be typeable/pasteable; no
                    # numeric-only mobile keyboard for older invitations.
                    b.locator('#hub-code').fill('abcd2345')
                    assert b.locator('#hub-code').evaluate('e=>e.checkValidity()')
                    b.locator('#hub-code').fill('1234')
                    assert not b.locator('#hub-code').evaluate('e=>e.checkValidity()')
                b.locator('#hub-code').fill(code)
                if game=='action-verite': b.locator('#hub-join [name=age]').fill('22')
                b.locator('#hub-join button[type=submit]').click()
            def follow_fresh_link(game, target, code, width):
                # A genuinely new browser session, not a preselected guest.
                b.context.close()
                page=browser.new_page(viewport={'width':width,'height':844},has_touch=True)
                page.on('pageerror',lambda error: errors.append(str(error)))
                page.route('**/*',lambda route:route.continue_() if route.request.url.startswith(base+'/') else route.abort())
                page.set_extra_http_headers({'X-Forwarded-For':f'198.51.100.{210 if game=="ludo" else 211}'})
                alias='linkguest'+game
                page.goto(base+target)
                if game=='ludo':
                    from urllib.parse import parse_qs,urlsplit
                    assert urlsplit(page.url).path=='/compte/invite'
                    assert parse_qs(urlsplit(page.url).query)['next']==[target]
                    page.locator('#guest-pseudo').fill(alias)
                    page.locator('#guest-pseudo-form button').tap()
                    page.wait_for_url(base+target)
                    expect(page.get_by_text('Pseudo invité : '+alias,exact=True)).to_be_visible()
                    page.locator('form[action="/ludo/join"] button').tap()
                    page.wait_for_url(base+target)
                    expect(page.locator('#ludo-code')).to_have_text(code)
                    before=page.request.get(base+target+'/state').json()
                    assert before['you']==1 and len(before['players'])==2
                    page.reload()
                    expect(page.locator('#ludo-code')).to_have_text(code)
                    after=page.request.get(base+target+'/state').json()
                    assert after['you']==before['you'] and after['players']==before['players']
                    page.goto(base+'/ludo')
                    page.locator('label[for="ludo-choice-online"]').click()
                    field=page.locator('form.ludo-join input[name=code]')
                    expect(field).to_have_attribute('inputmode','text')
                    for value in (code,'abcd2345'):
                        field.fill(value)
                        assert field.evaluate('e=>e.checkValidity()')
                    field.fill('12abc')
                    assert not field.evaluate('e=>e.checkValidity()')
                else:
                    page.locator('#invite-alias').fill(alias)
                    page.get_by_role('button',name='Continuer sans compte').tap()
                    page.wait_for_url(base+target)
                    expect(page.locator('#invite-alias')).to_have_count(0)
                    page.get_by_role('button',name='Rejoindre en invité').tap()
                    room=base+'/party/'+code
                    page.wait_for_url(room)
                    expect(page.locator('main.party')).to_have_attribute('data-role','player')
                    page.reload()
                    expect(page.locator('main.party')).to_have_attribute('data-role','player')
                    page.goto(base+target)
                    page.get_by_role('button',name='Rejoindre en invité').tap()
                    page.wait_for_url(room)
                    expect(page.locator('main.party')).to_have_attribute('data-role','player')
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
                page.goto(base+'/profil')
                expect(page.locator('#guest-alias')).to_have_value(alias)
                return page
            for visit_as_guest in (False, True):
                guest_mode=visit_as_guest
                if guest_mode: a,b=renew()
                create('ludo'); expect(a.locator('#ludo-code')).to_be_visible();code=a.locator('#ludo-code').inner_text()
                assert re.fullmatch(r'[0-9]{5}',code)
                assert a.request.get(base+'/ludo/'+code+'/state').json()['capacity']==(2 if guest_mode else 4)
                waiting_layout(a,'#ludo-code','#ludo-copy','#ludo-players','#ludo-lobby-count',f'1 / {2 if guest_mode else 4} joueurs')
                if guest_mode:
                    b=follow_fresh_link('ludo','/ludo/'+code,code,390)
                else:
                    join('ludo',code);expect(b.locator('#ludo-code')).to_have_text(code)
                a,b=renew()
                create('puissance4');waiting_layout(a,'.strategy-code-display','.strategy-copy','.strategy-lobby-members','.strategy-lobby-status','1/2 joueurs');code=a.locator('.strategy-code-display').inner_text();join('puissance4',code);expect(b.locator('.strategy-play')).to_be_visible();expect(a.locator('.strategy-play')).to_be_visible()
                a,b=renew()
                create('reversi');waiting_layout(a,'.strategy-code-display','.strategy-copy','.strategy-lobby-members','.strategy-lobby-status','1/2 joueurs');code=a.locator('.strategy-code-display').inner_text();join('reversi',code);expect(b.locator('.strategy-play')).to_be_visible();expect(a.locator('.strategy-play')).to_be_visible()
                a,b=renew()
                create('party');expect(a.locator('#invite')).to_be_visible();code=a.locator('main.party').get_attribute('data-code')
                if guest_mode:
                    target=a.locator('#invite a[href^="/party/invite/"]').get_attribute('href')
                    assert target=='/party/invite/'+code
                    b=follow_fresh_link('party',target,code,320)
                else:
                    join('party',code);expect(b.locator('main.party')).to_have_attribute('data-role','player')
                a,b=renew()
                create('imposteur');a.wait_for_url(re.compile(r'/imposteur/[A-Z2-9]{6}$'));a.wait_for_load_state();code=a.url.rsplit('/',1)[-1];assert len(code)==6
                waiting_layout(a,'.im-code','#im-copy-link','.im-players','.im-heading p',f'1/{3 if guest_mode else 12} joueurs')
                # Capture only the attempted clipboard target; never the OS clipboard.
                a.evaluate("Object.defineProperty(navigator,'clipboard',{value:{writeText:async text=>{document.documentElement.dataset.qaCopied=text}}})")
                a.locator('#im-copy-link').click()
                expect(a.locator('#im-copy-status')).to_have_text('Lien copié')
                expect(a.locator('html')).to_have_attribute('data-qa-copied',base+'/imposteur/'+code)
                join('imposteur',code);b.wait_for_url('**/imposteur/'+code);b.wait_for_load_state()
                a,b=renew()
                create('action-verite');a.wait_for_url(re.compile(r'/action-verite/classe/[0-9]{4}$'));a.wait_for_load_state();code=a.url.rsplit('/',1)[-1];assert len(code)==4;join('action-verite',code);b.wait_for_url('**/action-verite/classe/'+code);b.wait_for_load_state()
                if 'classics_game' in app.view_functions:
                    for game in ('echecs','dames'):
                        a,b=renew()
                        create(game);waiting_layout(a,'.classics-room-code','.classics-copy','.classics-lobby-members','.classics-lobby-status','1/2 joueurs');code=a.locator('.classics-room-code').inner_text();join(game,code);expect(b.locator('.classics-play')).to_be_visible();expect(a.locator('.classics-play')).to_be_visible()
                if 'naval_cards_game' in app.view_functions:
                    for game in ('bataille-navale','huit-americain'):
                        a,b=renew()
                        create(game);waiting_layout(a,'#nc-lobby-code','#nc-copy','#nc-lobby-players','#nc-lobby-status',f'1/{2 if game=="bataille-navale" or guest_mode else 4} joueurs');code=a.locator('#nc-lobby-code').inner_text();assert a.request.get(base+'/api/naval-cards/'+game+'?code='+code).json()['capacity']==(2 if game=='bataille-navale' or guest_mode else 4);join(game,code)
                        if game=='bataille-navale':
                            expect(b.locator('#nc-game')).to_be_visible();expect(a.locator('#nc-players')).to_contain_text(('hubguest' if guest_mode else '@hubguest'))
                        else:
                            expect(b.locator('#nc-lobby-code')).to_have_text(code);expect(a.locator('#nc-lobby-players')).to_contain_text(('hubguest' if guest_mode else '@hubguest'))
            # Direct entry points preserve the same capacity and constraints.
            # The 390px guest is already verified; use actual room state, not mocks.
            b.goto(base+'/arcade/naval-cards/huit-americain')
            cap=b.locator('#nc-cap');online=b.locator('[data-mode=online]')
            for value in ('','1','5','2.5'):
                cap.fill(value);assert not cap.evaluate('e=>e.checkValidity()')
                online.click();expect(cap).to_be_focused();expect(b.locator('#nc-menu')).to_be_visible()
            cap.fill('3');online.click();waiting_layout(b,'#nc-lobby-code','#nc-copy','#nc-lobby-players','#nc-lobby-status','1/3 joueurs')
            code=b.locator('#nc-lobby-code').inner_text()
            assert b.request.get(base+'/api/naval-cards/huit-americain?code='+code).json()['capacity']==3
            b.goto(base+'/ludo')
            b.locator('label[for="ludo-choice-online"]').click()
            online_form=b.locator('form').filter(has=b.locator('input[name=mode][value=online]'))
            expect(online_form.locator('[name=capacity]')).to_have_value('4')
            b.locator('label[for="ludo-choice-solo"]').click()
            form=b.locator('form').filter(has=b.locator('input[name=mode][value=solo]'))
            cap=form.locator('[name=capacity]')
            expect(cap).to_have_value('2')
            cap.fill('3');form.locator('button').click()
            b.wait_for_url(re.compile(r'/ludo/[A-HJ-NP-Z2-9]{8}$'))
            state=b.request.get(b.url+'/state').json()
            assert state['capacity']==3 and len(state['players'])==3
            assert sum('Robot ' in player['name'] for player in state['players'])==2
            b.goto(base+'/imposteur/creer')
            cap=b.locator('#maxPlayers');cap.fill('3')
            b.get_by_role('button',name='Créer la salle',exact=True).click()
            b.wait_for_url(re.compile(r'/imposteur/[A-Z2-9]{6}$'))
            waiting_layout(b,'.im-code','#im-copy-link','.im-players','.im-heading p','1/3 joueurs')
            assert b.evaluate('document.documentElement.scrollWidth <= innerWidth')
            assert not errors,errors
            browser.close()
    finally:
        server.shutdown();thread.join()
    print('Hub : création et entrée dans les salons disponibles (deux mobiles) OK')

if __name__=='__main__': main()

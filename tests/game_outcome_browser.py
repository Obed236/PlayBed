"""Exercise real outcomes and rematches at mobile widths; no production writes."""
import os
import tempfile
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright, expect
from werkzeug.serving import make_server
from sandboxed_chromium import launch


def main():
    with tempfile.TemporaryDirectory() as temp:
        os.environ.update(PLAYBED_SQLITE_PATH=str(Path(temp)/'outcomes.db'), SECRET_KEY='outcome-browser-test', DATABASE_URL='', SESSION_COOKIE_SECURE='0')
        from app import app
        server=make_server('127.0.0.1',0,app,threaded=True)
        worker=Thread(target=server.serve_forever,daemon=True);worker.start()
        base=f'http://127.0.0.1:{server.server_port}'
        try:
            with sync_playwright() as pw:
                browser=launch(pw)
                errors=[]
                def device(name,width,reduced):
                    page=browser.new_page(viewport={'width':width,'height':844},reduced_motion=reduced)
                    page.on('pageerror',lambda e:errors.append(str(e)))
                    page.route('**/*',lambda route:route.continue_() if route.request.url.startswith(base+'/') else route.abort())
                    page.add_init_script('''window.resultAnimations=0; const animate=Element.prototype.animate; Element.prototype.animate=function(...args){if(this.classList.contains('pb-game-result'))window.resultAnimations++;return animate.apply(this,args);};''')
                    page.goto(base+'/compte')
                    page.locator("[data-account-view=register]").click()
                    form=page.locator('form').filter(has=page.locator('input[value=register]'))
                    form.locator('[name=handle]').fill(name);form.locator('[name=password]').fill('browser-result-test')
                    form.get_by_role('button',name='Créer un compte').click()
                    expect(page.locator('#recovery-code')).to_be_visible()
                    return page
                host=device('result_host',320,'no-preference'); guest=device('result_guest',390,'reduce')
                host.goto(base+'/arcade/casual/morpion')
                host.locator('[data-mode=local]').click()
                for i in [0,3,1,4,2]:host.locator('.casual-cell').nth(i).click()
                result=host.locator('.pb-game-result')
                expect(result).to_have_text('Victoire de X');expect(result).to_have_attribute('data-outcome','win')
                assert host.evaluate('document.documentElement.scrollWidth <= innerWidth')
                host.get_by_text('Revanche',exact=True).click();expect(result).to_have_count(0)
                for i in [0,1,2,4,3,5,7,6,8]:host.locator('.casual-cell').nth(i).click()
                expect(result).to_have_text('Match nul');expect(result).to_have_attribute('data-outcome','draw')
                # A solved puzzle uses the same component, not a score threshold.
                guest.goto(base+'/arcade/word-logic/hanoi');guest.locator('#wl-level').select_option('3')
                for a,b in [(0,2),(0,1),(2,1),(0,2),(1,0),(1,2),(0,2)]:
                    guest.locator(f'[data-peg="{a}"]').click();guest.locator(f'[data-peg="{b}"]').click()
                expect(guest.locator('.pb-game-result')).to_have_text('Tu as gagné !')
                assert guest.evaluate('resultAnimations')==0
                guest.locator('#wl-new').click();expect(guest.locator('.pb-game-result')).to_have_count(0)
                # Authenticated online chess: actual opponent resigns, both clients
                # get their own outcome, a subsequent poll does not re-animate.
                path=base+'/arcade/classics/echecs';host.goto(path);guest.goto(path)
                host.locator('[data-mode=online]').click();host.locator('.classics-room-code').wait_for();code=host.locator('.classics-room-code').inner_text()
                guest.locator('#classics-code').fill(code);guest.locator('.classics-join button').click()
                for page in [host,guest]:expect(page.locator('.classics-board')).to_be_visible()
                guest.on('dialog',lambda dialog:dialog.accept())
                guest.locator('.classics-resign').click()
                expect(host.locator('.pb-game-result')).to_have_text('Tu as gagné !')
                expect(guest.locator('.pb-game-result')).to_have_text('Tu as perdu')
                host.wait_for_timeout(500);count=host.evaluate('resultAnimations');assert count==1,count
                host.wait_for_timeout(2000);assert host.evaluate('resultAnimations')==count
                assert guest.evaluate('resultAnimations')==0
                assert not errors,errors
                host.locator('.classics-rematch').click()
                expect(host.locator('.pb-game-result')).to_have_count(0)
                assert host.evaluate('document.documentElement.scrollWidth <= innerWidth')
                browser.close()
        finally:
            server.shutdown();worker.join(timeout=3)
    print('Morpion victoire/nulle/revanche, Hanoï résolu, échecs en ligne victoire/défaite/revanche, animation unique et mouvement réduit : OK')

if __name__=='__main__':main()

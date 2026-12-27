"""Visual and ordinary interaction checks; synthetic accounts, virtual points only."""
import os,tempfile
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
from werkzeug.serving import make_server
from sandboxed_chromium import launch


def geometry(page):
    original=page.viewport_size
    for width in (320,390,430,1280):
        page.set_viewport_size({'width':width,'height':844})
        for theme in ('dark','light'):
            page.evaluate("theme=>document.documentElement.dataset.theme=theme",theme)
            result=page.locator('.versus-shell').evaluate(r"""root=>{
                const visible=el=>el.getClientRects().length>0;
                const controls=[...root.querySelectorAll('button,a,input,select,summary')].filter(visible);
                const luminance=color=>color.match(/[\d.]+/g).slice(0,3).map(Number).map(v=>{v/=255;return v<=.04045?v/12.92:((v+.055)/1.055)**2.4}).reduce((sum,v,i)=>sum+v*[.2126,.7152,.0722][i],0);
                const contrast=el=>{const s=getComputedStyle(el),f=luminance(s.color),b=luminance(s.backgroundColor);return (Math.max(f,b)+.05)/(Math.min(f,b)+.05)};
                return {fits:document.documentElement.scrollWidth<=innerWidth,
                    disclosure:visible(root.querySelector('.versus-safety-note')),
                    targets:controls.every(el=>{const r=el.getBoundingClientRect();return r.height>=44&&r.left>=-.5&&r.right<=innerWidth+.5}),
                    contrast:controls.filter(el=>el.matches('.primary-button')&&!el.disabled).every(el=>contrast(el)>=4.5)};
            }""")
            assert all(result.values()),(width,theme,result)
    page.set_viewport_size(original)


def check(browser,base):
    pages=[browser.new_page(viewport={'width':w,'height':844}) for w in (320,390)]
    errors=[]
    try:
        for i,page in enumerate(pages):
            page.route('**/*',lambda route:route.continue_() if route.request.url.startswith(base+'/') else route.abort())
            page.on('pageerror',lambda error:errors.append(str(error)))
            page.goto(base+'/compte?vue=inscription')
            form=page.locator('form').filter(has=page.locator('input[value=register]'))
            form.locator('[name=handle]').fill('defi_qa_'+str(i))
            form.locator('[name=password]').fill('fictitious-visual-account-password')
            form.get_by_role('button',name='Créer un compte').click()
            expect(page.locator('#recovery-code')).to_be_visible()
        a,b=pages
        a.goto(base+'/affronter?jeu=memory')
        expect(a.locator('#versusStake')).to_have_value('100')
        expect(a.locator('.versus-safety-note')).to_contain_text('Aucun argent réel')
        geometry(a)
        a.locator('.versus-rules summary').click();expect(a.locator('.versus-rules ol')).to_be_visible()
        a.locator('.versus-rules summary').click()
        a.get_by_role('button',name='Créer le défi').click()
        expect(a.locator('.versus-match-status')).to_have_text('En attente')
        path=urlsplit(a.url).path
        assert urlsplit(a.locator('#versusShareUrl').input_value()).path==path
        expect(a.locator('.versus-safety-note')).to_be_visible();geometry(a)
        b.goto(base+path);geometry(b)
        b.get_by_role('button',name='Accepter le défi').click()
        expect(b.locator('.versus-match-status')).to_have_text('En cours')
        expect(b.get_by_role('link',name='Jouer ma manche')).to_be_visible();geometry(b)
        b.get_by_role('button',name='Annuler le défi avant de jouer').click()
        # Cancellation has always redirected to the challenge hub. Verify the
        # refunded balance and cancelled history entry there, then reopen it.
        assert urlsplit(b.url).path=='/affronter'
        expect(b.locator('.versus-balance')).to_contain_text('1000 pts')
        history=b.locator(f'a[href="{path}"]')
        expect(history).to_contain_text('Annulé')
        history.click()
        expect(b.locator('.versus-match-status')).to_have_text('Annulé')
        expect(b.locator('.versus-result')).to_contain_text('Les mises ont été rendues');geometry(b)
        a.goto(base+'/affronter');expect(a.locator('.versus-balance')).to_contain_text('1000 pts')
        b.goto(base+'/affronter');expect(b.locator('.versus-balance')).to_contain_text('1000 pts')
        assert not errors,errors
    finally:
        for page in pages:page.context.close()


if __name__=='__main__':
    with tempfile.TemporaryDirectory() as folder,sync_playwright() as pw:
        os.environ.update(PLAYBED_SQLITE_PATH=str(Path(folder)/'versus-visual.db'),DATABASE_URL='',SECRET_KEY='versus-visual-fictitious',SESSION_COOKIE_SECURE='0')
        from wsgi import app
        server=make_server('127.0.0.1',0,app,threaded=True)
        thread=Thread(target=server.serve_forever,daemon=True);thread.start()
        try:
            browser=launch(pw)
            try:check(browser,f'http://127.0.0.1:{server.server_port}')
            finally:browser.close()
        finally:server.shutdown();thread.join()

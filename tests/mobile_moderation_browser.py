"""Real accounts in two browser contexts; moderation UI never changes game ownership."""
import os
import tempfile
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright,expect
from werkzeug.serving import make_server


def run():
    with tempfile.TemporaryDirectory() as temp:
        os.environ.update(PLAYBED_SQLITE_PATH=str(Path(temp)/'moderation.db'),DATABASE_URL='',SECRET_KEY='moderation-test-only',SESSION_COOKIE_SECURE='0',PLAYBED_STUN_URLS='',PLAYBED_TURN_URLS='')
        from app import app
        server=make_server('127.0.0.1',0,app,threaded=True)
        worker=Thread(target=server.serve_forever,daemon=True);worker.start()
        base=f'http://127.0.0.1:{server.server_port}'
        try:
            with sync_playwright() as pw:
                browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH'), args=['--no-sandbox'])
                pages=[browser.new_page(viewport=dict(width=390,height=844)) for _ in range(2)]
                errors=[]
                for page,name in zip(pages,['modhost','modguest']):
                    page.on('pageerror',lambda e: errors.append(str(e)))
                    page.route('**/*',lambda route:route.continue_() if route.request.url.startswith(base+'/') else route.abort())
                    page.goto(base+'/compte')
                    form=page.locator('form').filter(has=page.locator('input[name=mode][value=register]'))
                    form.locator('input[name=handle]').fill(name)
                    form.locator('input[name=password]').fill('moderation-pass-123')
                    form.get_by_role('button',name='Créer un compte',exact=True).click()
                    expect(page.locator('body')).to_contain_text(name)
                host,guest=pages
                host.goto(base+'/ludo')
                form=host.locator('form').filter(has=host.locator('input[value=online]'))
                form.locator('[name=capacity]').select_option('2');form.locator('button').click()
                guest.goto(host.url);guest.get_by_role('button',name='Rejoindre',exact=True).click()
                for page in pages:
                    page.locator('#ludo-chat-toggle').click()
                    expect(page.locator('#ludo-chat-panel')).to_be_visible()
                guest.locator('#ludo-chat-message').fill('Message à signaler');guest.locator('#ludo-chat-form button').click()
                expect(host.locator('#ludo-chat-log')).to_contain_text('Message à signaler')
                host.once('dialog',lambda dialog:dialog.accept())
                host.locator('.ludo-report-message').click()
                expect(host.locator('#ludo-chat-status')).to_have_text('Signalement envoyé.')
                host.locator('#ludo-chat-moderation summary').click()
                host.once('dialog',lambda dialog:dialog.accept())
                host.locator('#ludo-chat-moderation-list').get_by_role('button',name='Bloquer',exact=True).click()
                expect(host.locator('#ludo-chat-log')).not_to_contain_text('Message à signaler')
                guest.locator('#ludo-chat-message').fill('Message masqué');guest.locator('#ludo-chat-form button').click()
                expect(guest.locator('#ludo-chat-log')).to_contain_text('Message masqué')
                host.wait_for_timeout(2000)
                expect(host.locator('#ludo-chat-log')).not_to_contain_text('Message masqué')
                host.locator('#ludo-chat-moderation-list').get_by_role('button',name='Débloquer',exact=True).click()
                expect(host.locator('#ludo-chat-log')).to_contain_text('Message masqué')
                assert not errors,errors
                browser.close()
        finally:
            server.shutdown();worker.join(timeout=3)
    print('Signalement, masquage, déblocage et contrôle mobile avec deux vrais comptes : OK')

if __name__=='__main__':run()

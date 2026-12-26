"""Exercise the generated SDK demo only from a throwaway loopback directory."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect
from sdk.scaffold import create_scaffold


class Quiet(SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path == '/favicon.ico':
            self.send_response(204); self.end_headers(); return
        super().do_GET()
    def log_message(self, *_): pass


def main():
    with TemporaryDirectory() as temp, sync_playwright() as pw:
        folder=Path(temp).resolve()/'sdk-fixture'
        title='Test <img src="https://example.invalid/x">'
        create_scaffold('sdk-fixture',title,'logique','sdk-test-fixture',folder,'Test local')
        server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=folder))
        Thread(target=server.serve_forever,daemon=True).start()
        origin=f'http://127.0.0.1:{server.server_port}'
        browser=pw.chromium.launch(executable_path=os.getenv('PLAYBED_CHROMIUM') or os.getenv('CHROMIUM_PATH'))
        try:
            for width,height,reduced in ((320,680,False),(390,844,False),(430,932,True),(1280,900,False)):
                page=browser.new_page(viewport={'width':width,'height':height},is_mobile=width<700,has_touch=width<700,
                                      reduced_motion='reduce' if reduced else 'no-preference')
                errors=[];external=[]
                page.on('pageerror',lambda error: errors.append(str(error)))
                page.on('console',lambda msg:errors.append(msg.text) if msg.type=='error' else None)
                def route(r):
                    if urlsplit(r.request.url).netloc==urlsplit(origin).netloc:r.continue_()
                    else:external.append(r.request.url);r.abort()
                page.route('**/*',route)
                page.goto(origin+'/'); expect(page.locator('h1')).to_have_text(title)
                assert page.locator('img').count()==0
                assert page.evaluate('innerWidth')==width and page.evaluate('document.documentElement.scrollWidth <= innerWidth')
                assert page.evaluate('PB.createA11y().prefersReducedMotion()')==reduced
                assert page.locator('#pb-start').bounding_box()['height']>=44
                expect(page.locator('#pb-position')).to_have_text('50 %')
                page.locator('#pb-right').click(); expect(page.locator('#pb-position')).to_have_text('60 %')
                expect(page.locator('.pb-visually-hidden[role=status]')).to_have_text('Position : 60 %')
                page.locator('#pb-left').click(); expect(page.locator('#pb-position')).to_have_text('50 %')
                page.locator('#pb-start').click(); expect(page.locator('#pb-start')).to_have_attribute('aria-pressed','true')
                assert page.locator('#pb-track').evaluate('e=>e===document.activeElement')
                if reduced:
                    page.keyboard.press('ArrowRight'); expect(page.locator('#pb-position')).to_have_text('60 %')
                    page.wait_for_timeout(120);expect(page.locator('#pb-position')).to_have_text('60 %')
                else:
                    page.keyboard.down('ArrowRight');page.wait_for_timeout(200);page.keyboard.up('ArrowRight')
                    assert int(page.locator('#pb-position').inner_text().split()[0])>55
                    last=page.locator('#pb-position').inner_text();page.wait_for_timeout(100);expect(page.locator('#pb-position')).to_have_text(last)
                # Real touch on the track, or real mouse when desktop.
                track=page.locator('#pb-track').bounding_box();x=track['x']+track['width']*0.25;y=track['y']+track['height']/2
                if width<700:page.touchscreen.tap(x,y)
                else:page.mouse.click(x,y)
                assert abs(int(page.locator('#pb-position').inner_text().split()[0])-25)<=2
                # The hidden live region has explicit semantics and CSS clipping.
                live=page.locator('.pb-visually-hidden');expect(live).to_have_attribute('aria-atomic','true')
                assert live.bounding_box()['width']<=1
                page.locator('#pb-start').click();expect(page.locator('#pb-start')).to_have_attribute('aria-pressed','false')
                # Real same-origin storage is isolated by game and leaves existing keys intact.
                assert page.evaluate('''() => {localStorage.setItem('site-account','sentinel');localStorage.setItem('__pb_probe__','sentinel');let a=PB.createStorage('one'),b=PB.createStorage('two'),c=PB.createStorage();a.set('record',1);b.set('record',2);c.set('record',3);return a.get('record')===1&&b.get('record')===2&&c.get('record')===3&&a.persistent&&!c.persistent&&localStorage.getItem('site-account')==='sentinel'&&localStorage.getItem('__pb_probe__')==='sentinel'&&localStorage.getItem('record')===null;}''')
                # Duplicate attachment/detach releases held keys; interactive fields keep native input.
                assert page.evaluate('''() => {let input=PB.createInput({left:['ArrowLeft']});const t=document.querySelector('#pb-track');let first=input.attach(t);let second=input.attach(t);first();t.dispatchEvent(new KeyboardEvent('keydown',{code:'ArrowLeft',bubbles:true,cancelable:true}));let held=input.isDown('left');second();return held&&!input.isDown('left');}''')
                # Editing controls remain native, even when input is attached to their ancestor.
                assert page.evaluate('''() => {let input=PB.createInput({left:['ArrowLeft']});let box=document.createElement('div'),field=document.createElement('input');box.append(field);document.body.append(box);input.attach(box);let event=new KeyboardEvent('keydown',{code:'ArrowLeft',bubbles:true,cancelable:true});field.dispatchEvent(event);let result=!event.defaultPrevented&&!input.isDown('left');input.detach();box.remove();return result;}''')
                page.evaluate('window.sdkMotionTest=PB.createA11y()')
                page.emulate_media(reduced_motion='no-preference' if reduced else 'reduce')
                assert page.evaluate('sdkMotionTest.prefersReducedMotion()')== (not reduced)
                assert page.evaluate('''() => {let a=PB.createA11y();a.announce('pending');a.destroy();return !a.announce('destroyed')&&!a.region();}''')
                assert not external and not errors,(external,errors)
                page.close();print(f'SDK {width}x{height}: clavier, tactile/clic, pause, mouvement, annonces, stockage local, CSP OK',flush=True)
        finally:
            browser.close();server.shutdown();server.server_close()


if __name__=='__main__':main()

"""Real reviewed Sabliers UI on a local isolated origin, sandboxed Chromium only.

A deterministic browser clock exercises the actual rAF engine; no game state is
injected. Rectangles are document-space values, not affected by focus scrolling.
"""
from datetime import datetime, timedelta, timezone
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright, expect
from sandboxed_chromium import launch

ROOT=Path(__file__).resolve().parents[1]
FOLDER=ROOT/'studio/games/sablier-de-brume'
TARGETS=((28,28,28),(21,36,27),(29,23,33),(33,33,21),(24.5,30.5,30.5))
GEOMETRY='#action,#undo,#reset,.cup,.cup-label,.valve'


def check(browser, base, width):
    page=browser.new_page(viewport={'width':width,'height':844},is_mobile=width<600,
                          has_touch=width<600,reduced_motion='no-preference')
    errors=[];blocked=[]
    page.on('pageerror',lambda error:errors.append(str(error)))
    def route(request):
        if request.request.url.startswith(base+'/'):
            request.continue_()
        else:
            blocked.append(request.request.url);request.abort()
    page.route('**/*',route)
    try:
        origin=datetime.now(timezone.utc)
        page.clock.install(time=origin)
        assert page.goto(base+'/').status==200
        page.clock.pause_at(origin+timedelta(seconds=30))
        action=page.locator('#action');reset=page.locator('#reset');undo=page.locator('#undo')
        valves=page.locator('.valve');labels=page.locator('.cup-label')
        expect(valves).to_have_count(3)
        def boxes():
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'),width
            return page.locator(GEOMETRY).evaluate_all('''nodes=>nodes.map(e=>{const r=e.getBoundingClientRect();return [r.x+scrollX,r.y+scrollY,r.width,r.height]})''')
        initial=boxes()
        def stable():
            actual=boxes()
            assert len(actual)==len(initial) and all(abs(x-y)<=.25 for a,b in zip(actual,initial) for x,y in zip(a,b)),(width,initial,actual)
            for control in page.locator('#action,#undo,#reset,.valve').all():
                size=control.bounding_box();assert size and min(size['width'],size['height'])>=44,(width,size)
            for label in labels.all():
                assert label.evaluate('e=>e.scrollHeight<=e.clientHeight+1'),(width,label.inner_text())
            for el in page.locator('.goal,.stock-note,.veil-note,.valve,.controls button').all():
                assert el.evaluate('e=>e.scrollWidth<=e.clientWidth+1'),(width,el.inner_text())
        def activate(node):
            # Native keyboard event with deterministic clock paused.
            node.focus();page.keyboard.press('Enter')
        def touch(node):
            node.evaluate("e=>e.scrollIntoView({block:'center',behavior:'instant'})")
            box=node.bounding_box();assert box
            page.touchscreen.tap(box['x']+box['width']/2,box['y']+box['height']/2)
        def advance(ms):page.clock.run_for(round(ms))
        def state(value):expect(page.locator('#stage')).to_have_attribute('data-state',value)
        def pair(mask,duration):
            # Close unwanted valves before opening new ones; real keyboard keys.
            for i in range(3):
                if valves.nth(i).get_attribute('aria-pressed')=='true' and i not in mask:page.keyboard.press(str(i+1))
            for i in mask:
                if valves.nth(i).get_attribute('aria-pressed')=='false':page.keyboard.press(str(i+1))
            stable();advance(duration*1000);stable()
        stable()
        if width<600:touch(action)
        else:activate(action)
        state('running');stable()
        if width<600:touch(valves.first)
        else:activate(valves.first)
        expect(valves.first).to_have_attribute('aria-pressed','true')
        valves.first.focus();advance(4700)
        expect(page.locator('#veil')).to_have_class('veil on');expect(valves.first).to_be_focused()
        assert valves.first.evaluate('''e=>{const r=e.getBoundingClientRect();return getComputedStyle(e).zIndex==='2'&&r.height>=44}''')
        stable();advance(1500);expect(page.locator('#veil')).to_have_class('veil');stable()
        reset.focus();advance(1500);state('between');expect(reset).to_be_focused();stable()
        activate(action);state('ready');activate(action);state('running');valves.nth(1).focus();advance(8000)
        state('between');expect(action).to_be_focused();expect(valves.nth(1)).to_be_disabled();stable()
        activate(reset);state('ready');stable()
        # Lose deliberately, then use undo and replay without moving controls.
        for i in range(5):
            activate(action);state('running');activate(action);stable()
            if i<4:state('between');activate(action);stable()
        state('finished');expect(page.locator('#result')).to_have_attribute('data-state','lost');stable()
        activate(undo);state('ready');stable();activate(reset);stable()
        # Exact independent pair schedule, but allow browser frame quantization.
        for i,targets in enumerate(TARGETS):
            activate(action);state('running');stable()
            for mask in ((0,1),(0,2),(1,2)):
                other=next(j for j in range(3) if j not in mask)
                seconds=(targets[mask[0]]+targets[mask[1]]-targets[other])/15
                pair(mask,seconds)
            for label in labels.all():expect(label).to_have_attribute('data-position','inside')
            activate(action);stable()
            expect(page.locator('#score')).to_have_text(f'{(i+1)*1000} pts')
            if i<4:state('between');activate(action);stable()
        state('finished');expect(page.locator('#result')).to_have_attribute('data-state','won')
        assert page.locator('#result').evaluate("e=>getComputedStyle(e).transform==='none'")
        stable();advance(500);stable();expect(action).to_have_text('Rejouer');activate(action);stable()
        expect(page.locator('#score')).to_have_text('0 pts');assert not errors,errors;assert not blocked,blocked
    finally:page.context.close()


if __name__=='__main__':
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=str(FOLDER)))
    worker=Thread(target=server.serve_forever,daemon=True);worker.start()
    try:
        with sync_playwright() as pw:
            browser=launch(pw)
            try:
                for width in (320,390,430,1280):check(browser,f'http://127.0.0.1:{server.server_port}',width)
            finally:browser.close()
    finally:server.shutdown();worker.join();server.server_close()
    print('Sabliers : 4 tailles, commandes/tactile/clavier, relais gagnant, défaite, focus et géométrie stables.')

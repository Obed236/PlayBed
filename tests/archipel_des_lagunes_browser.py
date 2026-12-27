"""Reviewed offline candidate: genuine sandboxed Chrome, four widths."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from playwright.sync_api import expect, sync_playwright
from sandboxed_chromium import launch
from archipel_des_lagunes_oracle import levels


def rects(page):
    return page.locator('#board button, .actions button, #level').evaluate_all("""els => els.map(e => {
      const r=e.getBoundingClientRect();
      return [r.x+scrollX,r.y+scrollY,r.width,r.height];
    })""")


def stable(expected, actual):
    assert len(expected)==len(actual)
    assert all(abs(a-b)<=.25 for aa,bb in zip(expected,actual) for a,b in zip(aa,bb)), (expected,actual)


def exercise(browser,url,width):
    page=browser.new_page(viewport={'width':width,'height':800},has_touch=True,reduced_motion='reduce')
    errors=[]
    def route_handler(route):
        if route.request.url.startswith(url):route.continue_()
        else:errors.append(route.request.url);route.abort()
    page.route('**/*',route_handler)
    page.on('pageerror',lambda error:errors.append(str(error)))
    page.goto(url)
    cells=page.locator('#board button')
    for k,(_,n,clues,land) in enumerate(levels()):
        expect(cells).to_have_count(n*n)
        geometry=rects(page)
        assert all(w>=44 and h>=44 for _,_,w,h in geometry)
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        assert page.locator('.actions button').evaluate_all('els => els.every(e => e.scrollHeight <= e.clientHeight && e.scrollWidth <= e.clientWidth)')
        first=next(i for i in range(n*n) if i not in clues)
        button=cells.nth(first)
        button.scroll_into_view_if_needed()
        box=button.bounding_box()
        page.mouse.move(box['x']+box['width']/2,box['y']+box['height']/2)
        page.mouse.down()
        stable(geometry,rects(page))
        page.mouse.up()
        expect(button).to_have_class('terre')
        button.tap()
        expect(button).to_have_class('mer')
        page.locator('#undo').tap()
        expect(button).to_have_class('terre')
        expect(button).to_be_focused()
        button.press('Delete')
        expect(button).to_have_class('vide')
        stable(geometry,rects(page))
        page.locator('#restart').tap()
        expect(button).to_be_focused()
        button.press('ArrowDown')
        expect(cells.nth(first+n if first+n<n*n else first)).to_be_focused()
        page.locator('#hint').tap()
        expect(button).to_be_focused()
        expect(button).to_have_class('vide indicated')
        expect(page.locator('#status')).to_contain_text('Indice')
        stable(geometry,rects(page))
        # Make one demonstrably invalid mark, then correct it by reset.
        if k==0:
            # Number at 1 belongs to an island of size 2. Connect land
            # from 1 through 5 and 9 to exceed it.
            cells.nth(5).press('i');cells.nth(9).press('i')
            expect(page.locator('#status')).to_contain_text('trop grande')
            stable(geometry,rects(page))
            page.locator('#restart').tap()
            stable(geometry,rects(page))
        for i in range(n*n):
            if i in clues:continue
            cell=cells.nth(i)
            if width<500:
                cell.tap()
                if i not in land:cell.tap()
            else:cell.press('i' if i in land else 'm')
            stable(geometry,rects(page))
        expect(page.locator('#status')).to_have_text('Archipel réussi !')
        expect(button).to_be_disabled()
        expect(page.locator('#hint')).to_be_disabled()
        expect(page.locator('#undo')).to_be_disabled()
        if k<5:
            expect(page.locator('#next')).to_be_focused()
            page.locator('#next').tap()
        else:
            expect(page.locator('#restart')).to_be_focused()
            expect(page.locator('#next')).to_be_disabled()
            page.locator('#restart').tap()
            expect(button).to_be_enabled()
            stable(geometry,rects(page))
    assert not errors,errors
    page.context.close()


if __name__=='__main__':
    directory=Path(__file__).resolve().parents[1]/'studio/games/archipel-des-lagunes'
    with ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=str(directory))) as server:
        thread=Thread(target=server.serve_forever,daemon=True);thread.start()
        try:
            with sync_playwright() as pw:
                browser=launch(pw)
                try:
                    for width in (320,390,430,1280):exercise(browser,f'http://127.0.0.1:{server.server_port}/',width)
                finally:browser.close()
        finally:server.shutdown();thread.join()

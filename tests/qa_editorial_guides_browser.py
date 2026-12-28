"""Real local WSGI/browser proof of editorial surfaces; no external traffic."""
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import tempfile
from threading import Thread

from playwright.sync_api import expect, sync_playwright
from werkzeug.serving import make_server
from sandboxed_chromium import launch
from guest_browser_onboarding import choose_guest_on_page

SIZES=((320,700),(390,844),(430,932),(844,390),(1280,900))
CASES={'pendu':1,'pom':1,'memory':2,'quiz':2,'snake':0,'spider':0,'coeurs':0}
OUTPUT=Path('/tmp/playbed-editorial-proof')


def capture(page, name, rows, width, height, theme, slug):
    target=OUTPUT/(name+'.png')
    assert not target.exists()
    data=page.screenshot(path=str(target),full_page=True,animations='disabled')
    assert data.startswith(b'\x89PNG\r\n\x1a\n')
    w,h=struct.unpack('>II',data[16:24])
    assert w==width and h>=height,(name,w,h)
    rows.append(dict(file=target.name,slug=slug,theme=theme,viewport=[width,height],
                     pixels=[w,h],sha256=hashlib.sha256(data).hexdigest()))


def check_page(page,base,theme,width,slug,count):
    response=page.goto(base+'/jeux/'+slug)
    assert response and response.status==200
    expect(page.locator('html')).to_have_attribute('data-theme',theme)
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'),(slug,width,theme)
    start=page.get_by_role('link',name='Jouer maintenant',exact=True)
    expect(start).to_be_visible()
    assert start.evaluate('e=>Math.min(e.getBoundingClientRect().width,e.getBoundingClientRect().height)>=43.99')
    nav=page.get_by_role('navigation',name='Guides associés')
    expect(nav).to_have_count(1 if count else 0)
    if count:
        expect(nav.get_by_role('heading',name='Guides associés')).to_be_visible()
        links=nav.get_by_role('link')
        expect(links).to_have_count(count)
        assert len(set(links.evaluate_all('els=>els.map(e=>e.getAttribute("href"))')))==count
        for link in links.all():
            link.scroll_into_view_if_needed()
            expect(link).to_be_visible()
            assert link.evaluate('''e=>{const r=e.getBoundingClientRect();
              return Math.min(r.width,r.height)>=43.99&&r.left>=0&&r.right<=innerWidth+.5}''')
            assert link.inner_text().strip()
        first=links.first
        # Use real Tab navigation from the visible prior start link, not injected focus.
        start.focus()
        page.keyboard.press('Tab')
        for _ in range(60):
            if first.evaluate('e=>document.activeElement===e'): break
            page.keyboard.press('Tab')
        expect(first).to_be_focused()
        assert first.evaluate("e=> e.matches(':focus-visible') && parseFloat(getComputedStyle(e).outlineWidth)>=2")
        page.keyboard.press('Enter')
        expect(page.get_by_role('link',name='Voir le jeu associé')).to_be_visible()
        page.get_by_role('link',name='Voir le jeu associé').click()
        expect(page).to_have_url(base+'/jeux/'+slug)
    if slug=='spider':
        expect(page.get_by_text('Utilise les colonnes libres pour déplacer tes suites, puis remplis-les avant de distribuer.',exact=True)).to_be_visible()
    if slug=='coeurs':
        expect(page.get_by_text('Fournis la couleur demandée si possible. Au premier pli, si tu n’as pas de trèfle, évite les cœurs et la dame de pique si tu le peux. N’entame à cœur que si un cœur a déjà été joué ou s’il ne te reste que des cœurs.',exact=True)).to_be_visible()


def main():
    OUTPUT.mkdir(mode=0o700,parents=False,exist_ok=False)
    rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        os.environ.update(PLAYBED_SQLITE_PATH=str(Path(tmp)/'qa.db'),SECRET_KEY='qa-editorial-test-only',
                          SESSION_COOKIE_SECURE='0',DATABASE_URL='')
        from app import app
        server=make_server('127.0.0.1',0,app,threaded=True)
        Thread(target=server.serve_forever,daemon=True).start()
        base=f'http://127.0.0.1:{server.server_port}'
        try:
            with sync_playwright() as p:
                browser=launch(p)
                for theme in ('light','dark'):
                    for width,height in SIZES:
                        page=browser.new_page(viewport={'width':width,'height':height},
                                              is_mobile=width<1000,has_touch=width<1000,reduced_motion='reduce')
                        page.add_init_script(f"localStorage.setItem('playbed-theme','{theme}')")
                        page.route('**/*',lambda r:r.continue_() if r.request.url.startswith(base+'/') else r.abort())
                        errors=[]
                        page.on('pageerror',lambda e:errors.append(str(e)))
                        for slug,count in CASES.items():
                            check_page(page,base,theme,width,slug,count)
                            page.evaluate('window.scrollTo(0,0)')
                            capture(page,f'{slug}-{theme}-{width}',rows,width,height,theme,slug)
                        page.goto(base+'/arcade/card-classic/coeurs')
                        choose_guest_on_page(page,base,'/arcade/card-classic/coeurs',f'qa{theme}{width}')
                        expect(page.locator('html')).to_have_attribute('data-theme',theme)
                        summary=page.locator('.cc-rules summary')
                        expect(summary).to_be_visible()
                        if not summary.evaluate('e=>e.parentElement.open'): summary.click()
                        expect(page.get_by_text('Fournis la couleur demandée si possible. Au premier pli, si tu n’as pas de trèfle, évite les cœurs et la dame de pique si tu le peux. N’entame à cœur que si un cœur a déjà été joué ou s’il ne te reste que des cœurs.',exact=True)).to_be_visible()
                        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
                        capture(page,f'coeurs-rules-{theme}-{width}',rows,width,height,theme,'coeurs-rules')
                        assert not errors,errors
                        page.close()
                browser.close()
        finally:server.shutdown()
    manifest=dict(candidate=os.getenv('PLAYBED_REVIEW_HEAD') or subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),
                  checkout=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),
                  tree=subprocess.check_output(['git','rev-parse','HEAD^{tree}'],text=True).strip(),captures=rows)
    assert len(rows)==80
    (OUTPUT/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2))
    print('80 images : fiches, guides associés et aide Dame de pique ; thèmes et cinq viewports vérifiés')


if __name__=='__main__':main()

"""Browser proof for linguistic fixes on real local entrypoints, sandboxed only."""
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import tempfile
from threading import Thread
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright
from werkzeug.serving import make_server
from guest_browser_onboarding import choose_guest_on_page
from sandboxed_chromium import launch

SIZES = ((320,700),(390,844),(430,932),(844,390),(1280,900))
OUT = Path('/tmp/playbed-linguistic-proof')
WORD = '/arcade/word-logic/mots-mystere'
EXP = '/arcade/originals/expressions-en-scene/'


def geometry(page, controls):
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    for loc in page.locator(controls).all():
        box = loc.bounding_box()
        assert box and min(box['width'],box['height']) >= 43.99, box
        assert box['x'] >= -.5 and box['x']+box['width'] <= page.viewport_size['width']+.5, box


def shot(page, rows, key, theme, width, height):
    path = OUT / f'{key}-{theme}-{width}.png'
    assert not path.exists()
    page.evaluate('window.scrollTo(0,0)')
    data = page.screenshot(path=str(path),full_page=True,animations='disabled')
    assert data.startswith(b'\x89PNG\r\n\x1a\n')
    w,h = struct.unpack('>II',data[16:24])
    assert w == width and h >= height
    rows.append(dict(file=path.name,theme=theme,viewport=[width,height],pixels=[w,h],
                     sha256=hashlib.sha256(data).hexdigest(),
                     colors=page.evaluate('''() => ({body:getComputedStyle(document.body).backgroundColor,
                        root:getComputedStyle(document.documentElement).backgroundColor,
                        main:getComputedStyle(document.querySelector('main')).color})''')))


def play_words(page, base, theme, width, height, rows):
    page.goto(base+WORD)
    if urlsplit(page.url).path == '/compte/invite':
        choose_guest_on_page(page,base,WORD,f'lingqa{theme}{width}')
    expect(page).to_have_url(base+WORD)
    expect(page.locator('html')).to_have_attribute('data-theme',theme)
    inp=page.locator('#wl-word-input');submit=page.locator('#wl-guess button')
    expect(page.locator('.wl-tile')).to_have_count(30)
    # Æ is normalized on entry, just like œ. AETHER is not a five-letter
    # dictionary answer; test input transformation without adding a fake word.
    for raw, normalized in (('æ','AE'),('Æ','AE')):
        inp.fill(raw);expect(inp).to_have_value(normalized)
        assert ''.join(page.locator('.wl-tile').all_inner_texts()[:2]) == normalized
    inp.fill('');expect(page.locator('#wl-stat-one')).to_have_text('0/6')
    for i,word in enumerate(('aimer','aller','femme','homme','jolie'),1):
        inp.fill(word);expect(inp).to_have_value(word.upper())
        submit.click();expect(page.locator('#wl-stat-one')).to_have_text(f'{i}/6')
    # The five accepted words are not in the unchanged answer bank.
    geometry(page,'.wl-shell .wl-primary:visible,.wl-shell .wl-secondary:visible,.wl-shell .wl-rules summary:visible')
    shot(page,rows,'words-five',theme,width,height)
    for raw,normalized in (('cœur','COEUR'),('SŒUR','SOEUR')):
        page.locator('#wl-new').click();expect(page.locator('#wl-stat-one')).to_have_text('0/6')
        inp.fill(raw);expect(inp).to_have_value(normalized)
        inp.press('Enter');expect(page.locator('#wl-stat-one')).to_have_text('1/6')
        expect(page.locator('.wl-tile').nth(0)).to_have_text(normalized[0])
        assert ''.join(page.locator('.wl-tile').all_inner_texts()[:5])==normalized
        shot(page,rows,'word-'+normalized.lower(),theme,width,height)


def play_expressions(page,base,theme,width,height,rows):
    page.goto(base+EXP)
    if urlsplit(page.url).path == '/compte/invite':
        choose_guest_on_page(page,base,EXP,f'lingexp{theme}{width}')
    expect(page).to_have_url(base+EXP)
    expect(page.locator('html')).to_have_attribute('data-theme',theme)
    expect(page.locator('.pb-studio-game-nav')).to_have_count(1)
    for level,wrong,right,removed in (('3','neige','lune','brume'),('7','rond','pot','sujet')):
        page.locator('#level').select_option(level)
        expect(page.locator('#grid button')).to_have_count(4)
        assert removed not in page.locator('#grid button').all_inner_texts()
        geometry(page,'main button:enabled:visible,main select:visible,main summary:visible')
        wrong_button=page.get_by_role('button',name=f'Compléter avec « {wrong} »')
        wrong_button.click();expect(page.locator('#left')).to_have_text('2')
        expect(page.locator('#result')).to_have_attribute('data-state','playing')
        expect(wrong_button).to_be_disabled()
        shot(page,rows,'expressions-'+level+'-wrong',theme,width,height)
        page.locator('#undo').click();expect(page.locator('#left')).to_have_text('3')
        right_button=page.get_by_role('button',name=f'Compléter avec « {right} »')
        right_button.focus();page.keyboard.press('Enter')
        expect(page.locator('#result')).to_have_attribute('data-state','won')
        expect(page.locator('#phrase')).to_contain_text(right)
        geometry(page,'main button:enabled:visible,main select:visible,main summary:visible')
        shot(page,rows,'expressions-'+level+'-won',theme,width,height)


def main():
    OUT.mkdir(mode=0o700,exist_ok=False)
    rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        os.environ.update(PLAYBED_SQLITE_PATH=str(Path(tmp)/'qa.db'),SECRET_KEY='linguistic-qa-test-only',
                          SESSION_COOKIE_SECURE='0',DATABASE_URL='')
        from app import app
        server=make_server('127.0.0.1',0,app,threaded=True)
        thread=Thread(target=server.serve_forever,daemon=True);thread.start()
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
                        play_words(page,base,theme,width,height,rows)
                        play_expressions(page,base,theme,width,height,rows)
                        assert not errors,errors
                        page.close()
                browser.close()
        finally:
            server.shutdown();thread.join()
    git=lambda *a:subprocess.check_output(['git',*a],text=True).strip()
    assert len(rows)==70
    (OUT/'manifest.json').write_text(json.dumps(dict(candidate=os.getenv('PLAYBED_REVIEW_HEAD') or git('rev-parse','HEAD'),
        checkout=git('rev-parse','HEAD'),tree=git('rev-parse','HEAD^{tree}'),captures=rows),ensure_ascii=False,indent=2))
    print('70 captures : 5 mots acceptés, ligatures œ/Œ, 2 distracteurs, annulation et victoire, 10 configurations.')


if __name__=='__main__':main()

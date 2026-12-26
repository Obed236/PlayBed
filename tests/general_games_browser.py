import os,tempfile,pathlib
from threading import Thread
from playwright.sync_api import sync_playwright,expect
from werkzeug.serving import make_server
TEMP=tempfile.TemporaryDirectory();os.environ.update(PLAYBED_SQLITE_PATH=str(pathlib.Path(TEMP.name)/'general.db'),SECRET_KEY='general-test',SESSION_COOKIE_SECURE='0',DATABASE_URL='')
from app import app
from legacy_identity_fixture import legacy_game_scenarios
_legacy_fixture = legacy_game_scenarios(app)
_legacy_fixture.__enter__()
from general_games import register_general_games
if 'general_game' not in app.view_functions:register_general_games(app)

def main():
    server=make_server('127.0.0.1',0,app,threaded=True);thread=Thread(target=server.serve_forever,daemon=True);thread.start();base=f'http://127.0.0.1:{server.server_port}'
    try:
        with sync_playwright() as p:
            browser=p.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or None,args=['--no-sandbox']);errors=[]
            for width in (320,390):
                page=browser.new_page(viewport={'width':width,'height':844});page.on('pageerror',lambda e:errors.append(str(e)));page.route('**/*',lambda route:route.continue_() if route.request.url.startswith(base+'/') else route.abort())
                def go(slug):
                    assert page.goto(base+'/arcade/general/'+slug).status==200;assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
                go('mots-croises');assert page.locator('#gg-clues button').count()>=5;page.locator('#gg-clues button').first.click();selected=page.locator('.gg-cross-cell.selected input');expect(selected).to_have_count(5)
                for i,c in enumerate('ARBRE'):selected.nth(i).fill(c)
                page.locator('#gg-check').click();expect(page.locator('.gg-cross-cell.correct')).to_have_count(5)
                go('grille-mots');expect(page.locator('.gg-letter')).to_have_count(16);board=page.locator('.gg-letter').all_inner_texts();path=[]
                def walk(word,seq):
                    if len(seq)==len(word):return seq
                    for i,c in enumerate(board):
                        if c==word[len(seq)] and i not in seq and (not seq or (abs(i//4-seq[-1]//4)<=1 and abs(i%4-seq[-1]%4)<=1)):
                            found=walk(word,seq+[i]);
                            if found:return found
                    return []
                for w in ('CAR','ART','RAT','SEL','SON','SIR','SAC','MER','RAM'):
                    path=walk(w,[])
                    if path:break
                assert path
                for i in path:page.locator(f'[data-i="{i}"]').click()
                page.locator('#gg-submit').click();expect(page.locator('#gg-stat1')).to_have_text('3')
                go('anagrammes');expect(page.locator('.gg-letter')).to_have_count(6)
                for c in 'CARTE':page.locator('.gg-letter:not([disabled])').filter(has_text=c).first.click()
                page.locator('#gg-submit').click();expect(page.locator('#gg-stat1')).to_have_text('5')
                go('memoire-sequentielle')
                # Observe the actual visible flash from the moment the game starts.
                # A loaded CI runner can return from click after the 488 ms flash.
                page.evaluate('''() => {
                    window.firstFlash=null;
                    const watcher=new MutationObserver(records=>{
                        for(const {target} of records)if(target.matches('.gg-color.flash')&&target.getClientRects().length&&window.firstFlash===null){
                            window.firstFlash=target.dataset.color;watcher.disconnect();
                        }
                    });
                    document.querySelectorAll('.gg-color').forEach(el=>watcher.observe(el,{attributes:true,attributeFilter:['class']}));
                }''')
                page.locator('#gg-start').click()
                page.wait_for_function('() => window.firstFlash!==null')
                color=page.evaluate('window.firstFlash')
                expect(page.locator('#gg-status')).to_have_text('À toi.')
                page.locator(f'[data-color="{color}"]').click()
                expect(page.locator('#gg-stat1')).to_have_text('1')
                go('tir-arc');page.locator('#gg-canvas').click();page.locator('#gg-fire').click();expect(page.locator('#gg-stat2')).to_have_text('1/10')
                go('anneaux');page.locator('#gg-power').fill('42');page.locator('#gg-fire').click();expect(page.locator('#gg-stat2')).to_have_text('1/10');expect(page.locator('#gg-stat1')).to_have_text('5')
                page.context.close()
            assert not errors,errors;browser.close()
    finally:server.shutdown();thread.join()
    print('Six general games verified in Chromium at 320/390px')
if __name__=='__main__':main()

import os,tempfile,pathlib
from threading import Thread
from playwright.sync_api import sync_playwright,expect
from werkzeug.serving import make_server
from sandboxed_chromium import launch
from game_chrome_checks import check_game_chrome
TEMP=tempfile.TemporaryDirectory();os.environ.update(PLAYBED_SQLITE_PATH=str(pathlib.Path(TEMP.name)/'logic.db'),SECRET_KEY='logic-test',SESSION_COOKIE_SECURE='0',DATABASE_URL='')
from app import app
from legacy_identity_fixture import legacy_game_scenarios
_legacy_fixture = legacy_game_scenarios(app)
_legacy_fixture.__enter__()
from word_logic_games import register_word_logic_games
if 'word_logic_game' not in app.view_functions:register_word_logic_games(app)

def main():
    server=make_server('127.0.0.1',0,app,threaded=True);thread=Thread(target=server.serve_forever,daemon=True);thread.start();base=f'http://127.0.0.1:{server.server_port}'
    try:
        with sync_playwright() as p:
            browser=launch(p);errors=[]
            for width in (320,390,800):
                page=browser.new_page(viewport={'width':width,'height':844});page.on('pageerror',lambda e:errors.append(str(e)));page.route('**/*',lambda route:route.continue_() if route.request.url.startswith(base+'/') else route.abort())
                def go(slug):
                    assert page.goto(base+'/arcade/word-logic/'+slug).status==200
                    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
                    check_game_chrome(page,'.wl-shell','.wl-secondary,.wl-primary,.wl-toolbar select,.wl-directions button,.wl-rules summary','.wl-key')
                go('mots-mystere');expect(page.locator('.wl-tile')).to_have_count(30);page.locator('#wl-word-input').fill('école');page.locator('#wl-guess button').click();expect(page.locator('#wl-stat-one')).to_have_text('1/6');expect(page.locator('.wl-tile.good,.wl-tile.maybe,.wl-tile.miss')).to_have_count(5)
                go('mots-meles');expect(page.locator('.wl-cell')).to_have_count(100);expect(page.locator('#wl-words span')).to_have_count(8);word=page.locator('#wl-words span').first.inner_text();values=page.locator('.wl-cell').all_inner_texts();match=None
                for i in range(100):
                    for dr,dc in ((1,0),(-1,0),(0,1),(0,-1),(1,1),(-1,-1),(1,-1),(-1,1)):
                        y,x=divmod(i,10);ys=y+dr*(len(word)-1);xs=x+dc*(len(word)-1)
                        if 0<=ys<10 and 0<=xs<10 and ''.join(values[(y+dr*j)*10+x+dc*j] for j in range(len(word)))==word:match=(i,ys*10+xs);break
                    if match:break
                assert match;page.locator(f'[data-index="{match[0]}"]').click();page.locator(f'[data-index="{match[1]}"]').click();expect(page.locator('#wl-stat-one')).to_have_text('1/8')
                go('hanoi');page.locator('#wl-level').select_option('3');for_moves=[(0,2),(0,1),(2,1),(0,2),(1,0),(1,2),(0,2)]
                for a,b in for_moves:page.locator(f'[data-peg="{a}"]').click();page.locator(f'[data-peg="{b}"]').click()
                expect(page.locator('#wl-status')).to_contain_text('Tour reconstruite en 7 coups')
                go('labyrinthe');expect(page.locator('.wl-maze-cell')).to_have_count(49);path=page.evaluate('''() => {let grid=[...document.querySelectorAll('.wl-maze-cell')],q=[0],seen=new Map([[0,null]]);for(let k=0;k<q.length;k++){let i=q[k],a=[i-7,i+1,i+7,i-1],styles=getComputedStyle(grid[i]);for(let d=0;d<4;d++)if(parseInt(styles[['borderTopWidth','borderRightWidth','borderBottomWidth','borderLeftWidth'][d]])===0&&!seen.has(a[d])){seen.set(a[d],i);q.push(a[d]);}}let path=[];for(let i=48;i!=null;i=seen.get(i))path.unshift(i);return path.slice(1)}''');assert path
                for i in path:page.locator(f'[data-index="{i}"]').click()
                expect(page.locator('#wl-status')).to_contain_text('Sortie trouvée');page.locator('#wl-next').click();expect(page.locator('.wl-maze-cell')).to_have_count(121)
                page.context.close()
            assert not errors,errors;browser.close()
    finally:server.shutdown();thread.join()
    print('Four word logic games browser verified at 320/390/800 pixels')
if __name__=='__main__':main()

import os,tempfile
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright,expect
from werkzeug.serving import make_server
TEMP=tempfile.TemporaryDirectory()
os.environ.update(PLAYBED_SQLITE_PATH=str(Path(TEMP.name)/'casual.db'),SECRET_KEY='test-casual',SESSION_COOKIE_SECURE='0',DATABASE_URL='')
from app import app
from legacy_identity_fixture import legacy_game_scenarios
_legacy_fixture = legacy_game_scenarios(app)
_legacy_fixture.__enter__()
server=make_server('127.0.0.1',0,app,threaded=True)
Thread(target=server.serve_forever,daemon=True).start()
base=f'http://127.0.0.1:{server.server_port}'
try:
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or None,args=['--no-sandbox'])
        for width in (320,390):
            page=browser.new_page(viewport={'width':width,'height':844});errors=[]
            page.route('**/*',lambda route:route.continue_() if route.request.url.startswith(base+'/') else route.abort())
            page.on('pageerror',lambda e:errors.append(str(e)))
            for game in ('morpion','code-secret','taquin','match3','yams'):
                assert page.goto(base+'/arcade/casual/'+game).status==200
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'),game
                if game=='morpion':
                    page.locator('[data-mode=local]').click()
                    for i in (0,3,1,4,2):page.locator('.casual-cell').nth(i).click()
                    expect(page.locator('#casual-status')).to_have_text('X gagne la manche')
                    page.get_by_text('Revanche',exact=True).click();expect(page.locator('.casual-cell')).to_have_count(9)
                elif game=='code-secret':
                    for i in (0,1,2,3):page.locator('.code-palette button').nth(i).click()
                    page.get_by_text('Valider',exact=True).click();expect(page.locator('.code-row')).to_have_count(2)
                elif game=='taquin':
                    cells=page.locator('.casual-cell');empty=next(i for i,c in enumerate(cells.all_text_contents()) if not c)
                    valid=empty+1 if empty%4!=3 else empty-1;cells.nth(valid).click();expect(page.locator('#casual-stats')).to_contain_text('1')
                elif game=='match3':
                    values=page.locator('.casual-cell').evaluate_all('(cells)=>cells.map(c=>Number(c.dataset.gem))')
                    def matched(b):
                        return any((i%8<6 and b[i]==b[i+1]==b[i+2]) or (i<48 and b[i]==b[i+8]==b[i+16]) for i in range(64))
                    found=False
                    for i in range(64):
                        for j in (i+1,i+8):
                            if j>=64 or abs(i//8-j//8)+abs(i%8-j%8)!=1:continue
                            b=values[:];b[i],b[j]=b[j],b[i]
                            if matched(b):page.locator('.casual-cell').nth(i).click();page.locator('.casual-cell').nth(j).click();found=True;break
                        if found:break
                    assert found;expect(page.locator('#casual-stats')).to_contain_text('19')
                elif game=='yams':
                    page.get_by_text('Lancer les dés',exact=True).click()
                    expect(page.locator('#casual-stats')).to_contain_text('1/3')
                    page.get_by_role('button',name='Marquer Chance',exact=False).click()
                    expect(page.locator('#casual-stats')).to_contain_text('0/3')
                assert not errors,errors
            page.close()
        browser.close()
finally:server.shutdown()
print('Casual games mobile browser OK')

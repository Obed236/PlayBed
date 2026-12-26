"""Actual mobile play with separate private sessions; temporary SQLite database."""
import json,os,tempfile
from pathlib import Path
from threading import Thread
from werkzeug.serving import make_server
from playwright.sync_api import sync_playwright,expect
from sandboxed_chromium import launch
TEMP=tempfile.TemporaryDirectory()
os.environ.update(PLAYBED_SQLITE_PATH=str(Path(TEMP.name)/'naval.db'),SECRET_KEY='test-naval',SESSION_COOKIE_SECURE='0',DATABASE_URL='')
from app import app
from database import db_connection
from legacy_identity_fixture import legacy_game_scenarios
_legacy_fixture = legacy_game_scenarios(app)
_legacy_fixture.__enter__()
from naval_cards import register_naval_cards
if 'naval_cards_game' not in app.view_functions:register_naval_cards(app)
server=make_server('127.0.0.1',0,app,threaded=True)
Thread(target=server.serve_forever,daemon=True).start()
base=f'http://127.0.0.1:{server.server_port}'
try:
 with sync_playwright() as p:
    browser=launch(p)
    a,b=[browser.new_context(viewport={'width':w,'height':844},is_mobile=True,has_touch=True).new_page() for w in (320,390)]
    errors=[]
    for page in [a,b]:
        page.set_default_timeout(12000)
        page.route('**/*',lambda r:r.continue_() if r.request.url.startswith(base+'/') else r.abort())
        page.on('pageerror',lambda e:errors.append(str(e)))
    for game in ['bataille-navale','huit-americain']:
        path=base+'/arcade/naval-cards/'+game
        a.goto(path);b.goto(path)
        a.locator('#nc-name').fill('Jules')
        a.locator('[data-mode=online]').click()
        a.locator('#nc-lobby-code').wait_for()
        code=a.locator('#nc-lobby-code').inner_text()
        assert len(code)==5
        b.locator('#nc-name').fill('Alice')
        b.locator('#nc-code').fill(code)
        b.locator('#nc-join button').click()
        if game=='bataille-navale':
            a.locator('#nc-ready').wait_for();b.locator('#nc-ready').wait_for()
            a.locator('#nc-ready').click();b.wait_for_timeout(1600);b.locator('#nc-ready').click()
            a.locator('#nc-enemy').wait_for()
            a.locator('#nc-enemy button').first.click()
            b.locator('#nc-turn').filter(has_text='Tour de Alice').wait_for()
            b.locator('#nc-enemy button').first.click()
            a.locator('#nc-turn').filter(has_text='Tour de Jules').wait_for()
        else:
            a.locator('#nc-start').wait_for();a.locator('#nc-start').click()
            b.locator('#nc-hand button').first.wait_for()
            a.locator('#nc-draw').click()
            b.locator('#nc-turn').filter(has_text='Tour de Alice').wait_for()
            b.locator('#nc-draw').click()
            a.locator('#nc-turn').filter(has_text='Tour de Jules').wait_for()
        assert a.evaluate('document.documentElement.scrollWidth <= innerWidth')
        assert b.evaluate('document.documentElement.scrollWidth <= innerWidth')
        a.reload();a.locator('#nc-resume').wait_for();a.locator('#nc-resume').click();a.locator('#nc-game').wait_for()
        print(game,'online mobile, turns and reconnect OK')
    a.goto(base+'/arcade/naval-cards/huit-americain')
    a.locator('[data-mode=local]').click();a.locator('#nc-reveal').wait_for();a.locator('#nc-reveal').click()
    assert a.locator('#nc-hand button').count()==7
    a.locator('#nc-draw').click();a.locator('#nc-reveal').wait_for();assert a.locator('#nc-hand button').count()==0
    # Deterministic local handoff with an eight and a final legal card.
    # This fixture makes the stale-choice regression independent of shuffle.
    a.locator('#nc-game [data-back]').click()
    with a.expect_response(lambda r:r.url.endswith('/api/naval-cards/huit-americain') and r.request.method=='POST') as created:
        a.locator('[data-mode=local]').click()
    local_code=created.value.json()['code']
    with db_connection() as conn:
        room=json.loads(conn.execute("SELECT state FROM strategy_rooms WHERE code=?",(local_code,)).fetchone()["state"])
        top=0;hands=[[7,1],[13],[2]]
        used={top,*sum(hands,[])}
        room.update(hands=hands,deck=[i for i in range(52) if i not in used],discard=[top],
                    suit=0,turn=0,phase='play',winner=None,passes=0,last=None)
        room['revision']+=1
        conn.execute("UPDATE strategy_rooms SET state=? WHERE code=?",(json.dumps(room),local_code))
    a.reload();expect(a.locator('#nc-resume')).to_be_visible();a.locator('#nc-resume').click()
    expect(a.locator('#nc-reveal')).to_be_visible();a.locator('#nc-reveal').click()
    a.locator('#nc-hand button[data-motion-key="7"]').click()
    expect(a.locator('#nc-choose')).to_be_visible()
    a.locator('#nc-draw').click()
    expect(a.locator('#nc-handoff')).to_be_visible()
    expect(a.locator('#nc-choose')).to_be_hidden()
    assert a.locator('#nc-hand button').count()==0
    a.locator('#nc-reveal').click()
    a.locator('#nc-hand button[data-motion-key="13"]').click()
    expect(a.locator('#nc-turn')).to_contain_text('gagne !')
    expect(a.locator('#nc-rematch')).to_be_visible()
    a.locator('#nc-game [data-back]').click()
    expect(a.locator('#nc-resume')).to_be_hidden()
    a.goto(base+'/arcade/naval-cards/huit-americain?resume=1')
    expect(a.locator('#nc-error')).to_contain_text('Cette partie est terminée')
    expect(a.locator('#nc-game')).to_be_hidden()
    expect(a.locator('#nc-resume')).to_be_hidden()
    assert not errors,errors
    browser.close()
finally:server.shutdown()

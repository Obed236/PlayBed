"""Actual integrated guest proof after registration, synthetic data only."""
from collections import deque
from itertools import combinations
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
from studio_game_navigation_browser import enter_guest
from studio_four_integrated_browser import set_theme

SLUG="la-barque-des-gardiens"
TITLE="La barque des gardiens"
SIZES=((320,720),(390,844),(430,932),(844,390),(1280,900))
# Independently specified undirected shore constraints and expected minima.
LEVELS=((3,2,((0,1),(0,2),(1,2)),3),
        (4,2,((0,1),(0,2),(0,3),(1,2),(2,3)),5),
        (3,1,((0,1),(0,2)),7),
        (5,2,((0,2),(0,3),(1,4),(2,4)),7),
        (6,2,((0,2),(0,4),(0,5),(1,4),(2,4),(3,4)),9),
        (7,2,((0,2),(0,3),(0,5),(0,6),(1,2),(2,4),(2,6)),11))
OUTPUT=Path("/tmp/playbed-barque-proof")


def layout(page,theme,width):
    expect(page.locator("html")).to_have_attribute("data-theme",theme)
    geometry=page.evaluate("""() => [innerWidth,document.documentElement.clientWidth,document.documentElement.scrollWidth,
        document.body.scrollWidth,visualViewport.width,devicePixelRatio]""")
    print(f"Barque viewport {width} {theme}: {geometry}",flush=True)
    assert geometry[0]==geometry[1]==width and max(geometry[2:4])<=width and abs(geometry[4]-width)<=.5 and geometry[5]==1
    assert page.evaluate("getComputedStyle(document.documentElement).colorScheme")==theme
    assert page.evaluate("getComputedStyle(document.documentElement).backgroundColor")==("rgb(244, 244, 241)" if theme=="light" else "rgb(21, 22, 25)")
    assert page.evaluate("getComputedStyle(document.body).backgroundImage")=="none"
    nav=page.get_by_role("navigation",name="Navigation PlayBed")
    expect(nav).to_have_count(1)
    back=nav.get_by_role("link",name="Retour aux jeux",exact=True)
    assert nav.evaluate("n=>n.getBoundingClientRect().bottom<=document.querySelector('main').getBoundingClientRect().top+.5")
    for item in page.locator("main button:visible,main select:visible,main summary:visible").all()+[back]:
        box=item.bounding_box()
        assert box and min(box["width"],box["height"])>=43.99 and box["x"]>=-.5 and box["x"]+box["width"]<=width+.5,(width,theme,box)
    primary=page.locator("#next") if page.locator("#next").is_visible() else page.locator("#reset") if page.locator("#cross").is_disabled() else page.locator("#cross")
    expect(primary).to_be_visible()
    assert primary.evaluate("e=>getComputedStyle(e).backgroundColor")=="rgb(255, 207, 57)"


def screenshot(page,rows,width,height,theme,level,state):
    page.bring_to_front()
    name=f"{SLUG}-{width}x{height}-{theme}-level{level+1}-{state}.png"
    target=OUTPUT/name
    assert not target.exists()
    data=page.screenshot(path=str(target),full_page=True,animations="disabled",scale="css")
    assert data.startswith(b"\x89PNG\r\n\x1a\n")
    actual_width,actual_height=struct.unpack(">II",data[16:24])
    assert actual_width==width and actual_height>=height,(name,actual_width,actual_height)
    rows.append(dict(file=name,slug=SLUG,state=state,level=level+1,theme=theme,
        viewport=[width,height],pixels=[actual_width,actual_height],sha256=hashlib.sha256(data).hexdigest()))


def legal(state, level):
    n, capacity, edges, _ = level
    right, guard = state
    all_items = frozenset(range(n))
    current = right if guard else all_items - right
    for k in range(min(capacity,len(current))+1):
        for chosen in combinations(sorted(current), k):
            target = right - frozenset(chosen) if guard else right | frozenset(chosen)
            other = target if guard else all_items - target
            if not any(a in other and b in other for a,b in edges):
                yield chosen,(target,not guard)


def path_for(level):
    start=(frozenset(),False)
    goal=(frozenset(range(level[0])),True)
    queue=deque([(start,())]); seen={start}
    while queue:
        state, path=queue.popleft()
        if state==goal:
            assert len(path)==level[3]
            return path
        for load,next_state in legal(state,level):
            if next_state not in seen:
                seen.add(next_state)
                queue.append((next_state,path+((load,next_state),)))
    raise AssertionError("Unsolvable independent level")


def read_state(page,level):
    left=frozenset(int(x) for x in page.locator("#left button").evaluate_all("bs=>bs.map(b=>b.dataset.item)"))
    right=frozenset(int(x) for x in page.locator("#right button").evaluate_all("bs=>bs.map(b=>b.dataset.item)"))
    assert not left & right and left | right == frozenset(range(level[0]))
    guard=page.locator("#right-guard").inner_text()=="Gardien et barque ici"
    assert page.locator("#left-guard").inner_text()==("Rive non surveillée" if guard else "Gardien et barque ici")
    if page.locator("#info").get_attribute("data-outcome")!="won":
        available=frozenset(int(x) for x in page.locator(".crate:enabled").evaluate_all("bs=>bs.map(b=>b.dataset.item)"))
        assert available==(right if guard else left)
    return right,guard


def selection(page):
    return frozenset(int(x) for x in page.locator('.crate[aria-pressed="true"]').evaluate_all("bs=>bs.map(b=>b.dataset.item)"))


def set_load(page,load,width):
    desired=frozenset(load)
    for i in sorted(selection(page)^desired):
        cell=page.locator(f'.crate[data-item="{i}"]')
        if width<700: cell.tap()
        else: cell.click()
    assert selection(page)==desired


def score(page,trips,level,state):
    expect(page.locator("#score")).to_have_text(f"{trips} · minimum {level[3]} · {len(state[0])}/{level[0]}")


def cross(page,load,target,level,trips,width):
    set_load(page,load,width)
    if width<700: page.locator("#cross").tap()
    else: page.locator("#cross").click()
    assert read_state(page,level)==target
    score(page,trips,level,target)
    assert not selection(page)


def board_geometry(page):
    # Document coordinates, independent of Playwright scrolling to a control.
    return page.locator(".route").evaluate("""e=>{const r=e.getBoundingClientRect();
        return [r.left+scrollX,r.top+scrollY,r.width,r.height]}""")


def unchanged_board(page,before):
    after=board_geometry(page)
    assert all(abs(a-b)<=1 for a,b in zip(before,after)),(before,after)


def case(ctx,base,width,height,theme,rows,index):
    page,other=ctx.new_page(),ctx.new_page()
    errors=[]
    for tab in (page,other):
        tab.on("pageerror",lambda e: errors.append(str(e)))
        tab.on("console",lambda m:errors.append(m.text) if m.type=="error" else None)
    other.goto(base+"/jeux")
    set_theme(other,theme)
    enter_guest(page,base,SLUG,f"barqueqa{index}")
    expect(page.get_by_role("heading",name=TITLE,exact=True)).to_be_visible()
    expect(page.locator('script[src^="/static/js/studio-theme.js?"]')).to_have_count(1)
    start=(frozenset(),False)
    for i,level in enumerate(LEVELS):
        path=path_for(level)
        page.locator("#level").select_option(str(i));layout(page,theme,width)
        assert read_state(page,level)==start
        score(page,0,level,start)
        if i in (0,5): screenshot(page,rows,width,height,theme,i,"entry")
        before=board_geometry(page)
        page.locator("#cross").click()
        expect(page.locator("#info")).to_have_attribute("data-outcome","invalid")
        unchanged_board(page,before)
        score(page,0,level,start);assert read_state(page,level)==start
        cell=page.locator('.crate[data-item="0"]')
        page.keyboard.press("Tab");cell.focus();expect(cell).to_be_focused()
        assert cell.evaluate("e=>e.matches(':focus-visible') && getComputedStyle(e).outlineStyle !== 'none'")
        page.keyboard.press("Enter");expect(cell).to_have_attribute("aria-pressed","true")
        cap=level[1]
        set_load(page,range(cap),width)
        before=board_geometry(page)
        page.locator(f'.crate[data-item="{cap}"]').click()
        expect(page.locator("#info")).to_have_attribute("data-outcome","invalid")
        unchanged_board(page,before)
        assert selection(page)==frozenset(range(cap));score(page,0,level,start)
        page.locator("#hint").click()
        expect(page.locator("#info")).to_contain_text("Indice")
        score(page,0,level,start);assert read_state(page,level)==start
        set_load(page,(),width)
        # First route from independent BFS, not the hint.
        cross(page,*path[0],level,1,width)
        inverse="dark" if theme=="light" else "light"
        set_theme(other,inverse);layout(page,inverse,width);assert read_state(page,level)==path[0][1]
        set_theme(other,theme);layout(page,theme,width);assert read_state(page,level)==path[0][1]
        if i in (0,5): screenshot(page,rows,width,height,theme,i,"playing")
        page.keyboard.press("Control+z")
        assert read_state(page,level)==start;score(page,0,level,start)
        assert selection(page)==frozenset(path[0][0])
        for number,(load,target) in enumerate(path,1):
            cross(page,load,target,level,number,width)
        expect(page.locator("#info")).to_have_attribute("data-outcome","won")
        expect(page.locator("#info")).to_contain_text("Trajet minimal")
        layout(page,theme,width)
        if i in (0,5): screenshot(page,rows,width,height,theme,i,"won")
        if i==0:
            expect(page.locator("#next")).to_be_focused()
            page.keyboard.press("Enter")
            expect(page.locator("#level")).to_have_value("1")
            expect(page.locator("#level")).to_be_focused()
            assert read_state(page,LEVELS[1])==start
            page.locator("#level").select_option("0")
            # A legal round trip adds two moves without changing state.
            cross(page,*path[0],level,1,width)
            cross(page,path[0][0],start,level,2,width)
            for number,(load,target) in enumerate(path,3):
                cross(page,load,target,level,number,width)
            expect(page.locator("#info")).to_have_attribute("data-outcome","won")
            expect(page.locator("#info")).to_contain_text("2 au-dessus du minimum")
        page.locator("#reset").click();assert read_state(page,level)==start
        score(page,0,level,start);assert not selection(page)
    page.reload()
    assert read_state(page,LEVELS[0])==start
    page.get_by_role("link",name="Retour aux jeux",exact=True).click()
    page.wait_for_url(base+"/jeux")
    assert not errors,errors
    print(f"Barque guest flow: 6 exact optimal wins/replays {width}x{height} {theme}",flush=True)


def main():
    OUTPUT.mkdir(mode=0o700,exist_ok=False)
    rows=[]
    sha=subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip()
    tree=subprocess.check_output(["git","rev-parse","HEAD^{tree}"],text=True).strip()
    event_path=os.getenv("GITHUB_EVENT_PATH")
    event=json.loads(Path(event_path).read_text()) if event_path else {}
    candidate=event.get("pull_request",{}).get("head",{}).get("sha",sha)
    with tempfile.TemporaryDirectory() as folder,sync_playwright() as pw:
        os.environ.update(PLAYBED_SQLITE_PATH=str(Path(folder)/"barque.db"),DATABASE_URL="",
                          SECRET_KEY="barque-local-visual-fixture-only",SESSION_COOKIE_SECURE="0")
        from wsgi import app
        server=make_server("127.0.0.1",0,app,threaded=True)
        worker=Thread(target=server.serve_forever,daemon=True);worker.start()
        base=f"http://127.0.0.1:{server.server_port}"
        try:
            browser=launch(pw)
            try:
                for index,(width,height) in enumerate(SIZES):
                    for theme in ("light","dark"):
                        ctx=browser.new_context(viewport={"width":width,"height":height},
                           color_scheme="dark" if theme=="light" else "light",
                           has_touch=width<700,is_mobile=width<700,device_scale_factor=1,
                           reduced_motion="reduce",service_workers="block")
                        ctx.route("**/*",lambda r:r.continue_() if r.request.url.startswith(base+"/") else r.abort())
                        try: case(ctx,base,width,height,theme,rows,f"{index}{theme[0]}")
                        finally: ctx.close()
            finally: browser.close()
        finally:
            server.shutdown();worker.join(timeout=3);server.server_close()
    assert len(rows)==60
    (OUTPUT/"manifest.json").write_text(json.dumps(dict(checkout_commit=sha,candidate_commit=candidate,
       tree=tree,count=len(rows),images=rows),ensure_ascii=False,indent=2)+"\n")
    print("Barque : 60 guest optimal wins/replays, 10 non-optimal wins, 60 screenshots, tree",tree)
if __name__=="__main__":main()

"""Actual integrated guest proof after registration, synthetic data only."""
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

SLUG="rubans-retournes"
TITLE="Rubans retournés"
SIZES=((320,720),(390,844),(430,932),(844,390),(1280,900))
STARTS=((-1,3,2),(2,-1,-3),(-2,-3,4,1),(2,1,-3,-4),(-4,-5,3,2,1),(-1,-3,-4,2,-5,-6))
# Independent array BFS reference paths; do not derive expected moves from game UI.
PATHS=((2,3,2),(1,2,3,1,3),(2,3,4,2,3,2),(1,3,4,3,1,4,2,4),
       (1,4,1,3,5,2,4,1,3),(1,5,2,4,6,3,5,1,3,6,3))
OUTPUT=Path("/tmp/playbed-rubans-proof")


def layout(page,theme,width):
    expect(page.locator("html")).to_have_attribute("data-theme",theme)
    geometry=page.evaluate("""() => [innerWidth,document.documentElement.clientWidth,document.documentElement.scrollWidth,
        document.body.scrollWidth,visualViewport.width,devicePixelRatio]""")
    print(f"Rubans viewport {width} {theme}: {geometry}",flush=True)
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
    primary=page.locator("#next") if page.locator("#next").is_visible() else page.locator("#reset") if page.locator("#flip").is_disabled() else page.locator("#flip")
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


def read_board(page):
    return tuple(page.locator("#board button").evaluate_all("""buttons=>buttons.map(b=>Number(b.querySelector('strong').textContent)*(b.dataset.front==='true'?1:-1))"""))


def case(ctx,base,width,height,theme,rows,index):
    page,other=ctx.new_page(),ctx.new_page()
    errors=[]
    for tab in (page,other):
        tab.on("pageerror",lambda e: errors.append(str(e)))
        tab.on("console",lambda m:errors.append(m.text) if m.type=="error" else None)
    other.goto(base+"/jeux")
    set_theme(other,theme)
    enter_guest(page,base,SLUG,f"rubansqa{index}")
    expect(page.get_by_role("heading",name=TITLE,exact=True)).to_be_visible()
    expect(page.locator('script[src^="/static/js/studio-theme.js?"]')).to_have_count(1)
    for i,(start,path) in enumerate(zip(STARTS,PATHS)):
        page.locator("#level").select_option(str(i));layout(page,theme,width)
        assert read_board(page)==start
        assert page.locator("#score").inner_text()==f"0 · minimum {len(path)}"
        if i in (0,5): screenshot(page,rows,width,height,theme,i,"entry")
        page.locator("#hint").click()
        expect(page.locator("#info")).to_contain_text("Indice")
        assert read_board(page)==start
        assert page.locator("#score").inner_text()==f"0 · minimum {len(path)}"
        # Verify explicit user-selected position, keyboard modality and real move.
        button=page.locator("#board button").nth(path[0]-1)
        page.keyboard.press("Tab");button.focus();expect(button).to_be_focused()
        assert button.evaluate("e=>e.matches(':focus-visible') && getComputedStyle(e).outlineStyle !== 'none'")
        page.keyboard.press("Enter");expect(button).to_have_attribute("aria-pressed","true")
        page.locator("#flip").click()
        changed=tuple(-x for x in start[:path[0]][::-1])+start[path[0]:]
        assert read_board(page)==changed
        assert page.locator("#score").inner_text()==f"1 · minimum {len(path)}"
        reverse="dark" if theme=="light" else "light"
        set_theme(other,reverse);layout(page,reverse,width);assert read_board(page)==changed
        set_theme(other,theme);layout(page,theme,width);assert read_board(page)==changed
        if i in (0,5): screenshot(page,rows,width,height,theme,i,"playing")
        page.keyboard.press("Control+z");assert read_board(page)==start
        assert page.locator("#score").inner_text()==f"0 · minimum {len(path)}"
        expected=start
        for k in path:
            target=page.locator("#board button").nth(k-1)
            if width<700: target.tap()
            else: target.click()
            expect(target).to_have_attribute("aria-pressed","true")
            if width<700: page.locator("#flip").tap()
            else: page.locator("#flip").click()
            expected=tuple(-x for x in expected[:k][::-1])+expected[k:]
            assert read_board(page)==expected
        expect(page.locator("#info")).to_have_attribute("data-outcome","won")
        expect(page.locator("#info")).to_contain_text("Solution minimale")
        assert read_board(page)==tuple(range(1,len(start)+1))
        layout(page,theme,width)
        if i in (0,5): screenshot(page,rows,width,height,theme,i,"won")
        if i==0:
            expect(page.locator("#next")).to_be_focused()
            page.keyboard.press("Enter")
            expect(page.locator("#level")).to_have_value("1")
            expect(page.locator("#level")).to_be_focused()
            assert read_board(page)==STARTS[1]
            assert page.locator("#score").inner_text()==f"0 · minimum {len(PATHS[1])}"
            page.locator("#level").select_option("0")
            # Two legal extra flips cancel exactly. The level must still
            # accept the same optimal route, and report a non-optimal win.
            for _ in range(2):
                page.locator("#board button").nth(0).click()
                page.locator("#flip").click()
            assert read_board(page)==start
            expect(page.locator("#score")).to_have_text(f"2 · minimum {len(path)}")
            for k in path:
                page.locator("#board button").nth(k-1).click()
                page.locator("#flip").click()
            assert read_board(page)==tuple(range(1,len(start)+1))
            expect(page.locator("#info")).to_have_attribute("data-outcome","won")
            expect(page.locator("#info")).to_contain_text("2 au-dessus du minimum")
            expect(page.locator("#score")).to_have_text(f"{len(path)+2} · minimum {len(path)}")
        page.locator("#reset").click();assert read_board(page)==start
        assert page.locator("#score").inner_text()==f"0 · minimum {len(path)}"
    page.reload()
    assert read_board(page)==STARTS[0]
    page.get_by_role("link",name="Retour aux jeux",exact=True).click()
    page.wait_for_url(base+"/jeux")
    assert not errors,errors
    print(f"Rubans guest flow: 6 exact optimal wins/replays {width}x{height} {theme}",flush=True)


def main():
    OUTPUT.mkdir(mode=0o700,exist_ok=False)
    rows=[]
    sha=subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip()
    tree=subprocess.check_output(["git","rev-parse","HEAD^{tree}"],text=True).strip()
    event_path=os.getenv("GITHUB_EVENT_PATH")
    event=json.loads(Path(event_path).read_text()) if event_path else {}
    candidate=event.get("pull_request",{}).get("head",{}).get("sha",sha)
    with tempfile.TemporaryDirectory() as folder,sync_playwright() as pw:
        os.environ.update(PLAYBED_SQLITE_PATH=str(Path(folder)/"rubans.db"),DATABASE_URL="",
                          SECRET_KEY="rubans-local-visual-fixture-only",SESSION_COOKIE_SECURE="0")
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
    print("Rubans : 60 guest optimal wins/replays, 10 non-optimal wins, 60 screenshots, tree",tree)
if __name__=="__main__":main()

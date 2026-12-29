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

SLUG="empreintes-en-rotation"
TITLE="Empreintes en rotation"
SIZES=((320,720),(390,844),(430,932),(844,390),(1280,900))
TARGETS=((1,2,4,6),(1,5,6,7),(0,3,6,8,14,15),(1,4,6,10,11,12,15),(2,3,5,7,14,16,17,20,23),(0,4,5,7,13,16,18,22,24))
OUTPUT=Path("/tmp/playbed-empreintes-proof")


def layout(page,theme,width):
    expect(page.locator("html")).to_have_attribute("data-theme",theme)
    geometry=page.evaluate("""() => [innerWidth,document.documentElement.clientWidth,document.documentElement.scrollWidth,
        document.body.scrollWidth,visualViewport.width,devicePixelRatio]""")
    print(f"Empreintes viewport {width} {theme}: {geometry}",flush=True)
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
    assert page.locator("#primary").evaluate("e=>getComputedStyle(e).backgroundColor")=="rgb(255, 207, 57)"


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

def marked(page):
    return tuple(page.locator("#board .cell[data-marked=true]").evaluate_all("els=>els.map(e=>Number(e.dataset.cell))"))

def board_geometry(page):
    # Document coordinates, independent of Playwright scrolling to a control.
    return page.locator("#board").evaluate("""e=>{const r=e.getBoundingClientRect();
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
    enter_guest(page,base,SLUG,f"empreintesqa{index}")
    expect(page.get_by_role("heading",name=TITLE,exact=True)).to_be_visible()
    expect(page.locator('script[src^="/static/js/studio-theme.js?"]')).to_have_count(1)
    for i,target in enumerate(TARGETS):
        page.locator("#level").select_option(str(i));layout(page,theme,width)
        model=marked(page)
        assert model and model!=target
        expect(page.locator("#board button")).to_have_count(0)
        if i in (0,5): screenshot(page,rows,width,height,theme,i,"study")
        page.locator("#primary").click();assert marked(page)==()
        expect(page.locator('#board [role="img"]')).to_have_count(0)
        expect(page.locator("#board button").nth(0)).to_be_focused()
        cell=page.locator("#board button").nth(target[0])
        page.keyboard.press("Tab");cell.focus();expect(cell).to_be_focused()
        assert cell.evaluate("e=>e.matches(':focus-visible') && getComputedStyle(e).outlineStyle !== 'none'")
        page.keyboard.press("Enter");assert marked(page)==(target[0],)
        reverse="dark" if theme=="light" else "light"
        set_theme(other,reverse);layout(page,reverse,width);assert marked(page)==(target[0],)
        set_theme(other,theme);layout(page,theme,width);assert marked(page)==(target[0],)
        if i in (0,5): screenshot(page,rows,width,height,theme,i,"playing")
        page.locator("#review").click();assert marked(page)==model
        expect(page.locator("#board button")).to_have_count(0)
        page.locator("#primary").click();assert marked(page)==(target[0],)
        expect(page.locator("#score")).to_contain_text("Revues 1")
        page.locator("#hint").click();assert marked(page)==(target[0],)
        expect(page.locator("#score")).to_contain_text("indices 1")
        page.keyboard.press("Control+z");assert marked(page)==()
        before=board_geometry(page)
        page.locator("#primary").click();expect(page.locator("#info")).to_have_attribute("data-outcome","invalid")
        unchanged_board(page,before)
        for j in target:
            if width<700: page.locator("#board button").nth(j).tap()
            else: page.locator("#board button").nth(j).click()
        page.locator("#primary").click();expect(page.locator("#info")).to_have_attribute("data-outcome","won")
        assert marked(page)==target
        layout(page,theme,width)
        if i in (0,5): screenshot(page,rows,width,height,theme,i,"won")
        if i<5:
            expect(page.locator("#primary")).to_be_focused()
            page.keyboard.press("Enter");expect(page.locator("#level")).to_have_value(str(i+1))
            expect(page.locator("#level")).to_be_focused();expect(page.locator("#board button")).to_have_count(0)
            page.locator("#level").select_option(str(i))
        page.locator("#reset").click();assert marked(page)==model
        expect(page.locator("#score")).to_have_text("Revues 0 · indices 0")
    page.reload()
    expect(page.locator("#level")).to_have_value("0")
    expect(page.locator("#board button")).to_have_count(0)
    page.get_by_role("link",name="Retour aux jeux",exact=True).click()
    page.wait_for_url(base+"/jeux")
    assert not errors,errors
    print(f"Empreintes guest flow: 6 exact wins/reviews {width}x{height} {theme}",flush=True)


def main():
    OUTPUT.mkdir(mode=0o700,exist_ok=False)
    rows=[]
    sha=subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip()
    tree=subprocess.check_output(["git","rev-parse","HEAD^{tree}"],text=True).strip()
    event_path=os.getenv("GITHUB_EVENT_PATH")
    event=json.loads(Path(event_path).read_text()) if event_path else {}
    candidate=event.get("pull_request",{}).get("head",{}).get("sha",sha)
    with tempfile.TemporaryDirectory() as folder,sync_playwright() as pw:
        os.environ.update(PLAYBED_SQLITE_PATH=str(Path(folder)/"empreintes.db"),DATABASE_URL="",
                          SECRET_KEY="empreintes-local-visual-fixture-only",SESSION_COOKIE_SECURE="0")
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
    print("Empreintes : 60 guest wins/reviews, 60 screenshots, tree",tree)
if __name__=="__main__":main()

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
from binomes_du_calcul_browser import NUMBERS,OPS,SOLUTIONS

SLUG="binomes-du-calcul"
TITLE="Binômes du calcul"
SIZES=((320,720),(390,844),(430,932),(844,390),(1280,900))
OUTPUT=Path("/tmp/playbed-binomes-proof")


def layout(page,theme,width):
    expect(page.locator("html")).to_have_attribute("data-theme",theme)
    geometry=page.evaluate("""() => [innerWidth,document.documentElement.clientWidth,document.documentElement.scrollWidth,
        document.body.scrollWidth,visualViewport.width,devicePixelRatio]""")
    print(f"Binomes viewport {width} {theme}: {geometry}",flush=True)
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
    primary=page.locator("#next") if page.locator("#next").is_visible() else page.locator("#reset") if page.locator("#check").is_disabled() else page.locator("#check")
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

def choose(page,kind,i,slot,width):
    for target in (f'[data-pool="{kind}"][data-token="{i}"]',f'[data-kind="{kind}"][data-slot="{slot}"]'):
        if width<700: page.locator(target).tap()
        else: page.locator(target).click()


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
    enter_guest(page,base,SLUG,f"binomesqa{index}")
    expect(page.get_by_role("heading",name=TITLE,exact=True)).to_be_visible()
    expect(page.locator('script[src^="/static/js/studio-theme.js?"]')).to_have_count(1)
    for i,solution in enumerate(SOLUTIONS):
        page.locator("#level").select_option(str(i));layout(page,theme,width)
        expect(page.locator("#progress")).to_have_text(f"0 / {len(OPS[i])}")
        if i in (0,5): screenshot(page,rows,width,height,theme,i,"entry")
        page.locator("#hint").click()
        expect(page.locator("#info")).to_contain_text("Indice")
        assert page.locator('[data-empty=false]').count()==0
        token=page.locator('[data-pool="numbers"][data-token="0"]')
        slot=page.locator('[data-kind="numbers"][data-slot="0"]')
        page.keyboard.press("Tab");token.focus();expect(token).to_be_focused()
        assert token.evaluate("e=>e.matches(':focus-visible') && getComputedStyle(e).outlineStyle !== 'none'")
        page.keyboard.press("Enter");expect(token).to_have_attribute("aria-pressed","true")
        slot.focus();page.keyboard.press("Enter")
        expect(slot).to_have_text(str(NUMBERS[i][0]))
        reverse="dark" if theme=="light" else "light"
        set_theme(other,reverse);layout(page,reverse,width);expect(slot).to_have_text(str(NUMBERS[i][0]))
        set_theme(other,theme);layout(page,theme,width);expect(slot).to_have_text(str(NUMBERS[i][0]))
        if i in (0,5): screenshot(page,rows,width,height,theme,i,"playing")
        # Transfer an already-used number to another slot, no duplicate.
        choose(page,"numbers",0,1,width)
        expect(slot).to_have_text("?")
        expect(page.locator('[data-kind="numbers"][data-slot="1"]')).to_have_text(str(NUMBERS[i][0]))
        page.keyboard.press("Control+z");expect(slot).to_have_text(str(NUMBERS[i][0]))
        page.keyboard.press("Control+z");expect(slot).to_have_text("?")
        assert page.locator('[data-empty=false]').count()==0
        before=board_geometry(page)
        page.locator("#check").click();expect(page.locator("#info")).to_have_attribute("data-outcome","invalid")
        unchanged_board(page,before)
        for kind,values,pool in (("numbers",solution[0],NUMBERS[i]),("ops",solution[1],OPS[i])):
            # For commutative rows, deliberately use the exchanged
            # operand order in odd configurations to verify equivalence.
            values=list(values)
            if kind=="numbers" and index%2:
                for j,op in enumerate(solution[1]):
                    if op in ("+","×"): values[2*j],values[2*j+1]=values[2*j+1],values[2*j]
            for j,value in enumerate(values):choose(page,kind,pool.index(value),j,width)
        page.locator("#check").click();expect(page.locator("#info")).to_have_attribute("data-outcome","won")
        assert page.locator(".equation[data-match=true]").count()==len(OPS[i])
        layout(page,theme,width)
        if i in (0,5): screenshot(page,rows,width,height,theme,i,"won")
        if i<5:
            expect(page.locator("#next")).to_be_focused()
            page.keyboard.press("Enter");expect(page.locator("#level")).to_have_value(str(i+1))
            expect(page.locator("#level")).to_be_focused()
            assert page.locator('[data-empty=false]').count()==0
            page.locator("#level").select_option(str(i))
        page.locator("#reset").click();expect(page.locator("#progress")).to_have_text(f"0 / {len(OPS[i])}")
        assert page.locator('[data-empty=false]').count()==0
    page.reload()
    expect(page.locator("#level")).to_have_value("0")
    assert page.locator('[data-empty=false]').count()==0
    page.get_by_role("link",name="Retour aux jeux",exact=True).click()
    page.wait_for_url(base+"/jeux")
    assert not errors,errors
    print(f"Binomes guest flow: 6 exact wins/replays {width}x{height} {theme}",flush=True)


def main():
    OUTPUT.mkdir(mode=0o700,exist_ok=False)
    rows=[]
    sha=subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip()
    tree=subprocess.check_output(["git","rev-parse","HEAD^{tree}"],text=True).strip()
    event_path=os.getenv("GITHUB_EVENT_PATH")
    event=json.loads(Path(event_path).read_text()) if event_path else {}
    candidate=event.get("pull_request",{}).get("head",{}).get("sha",sha)
    with tempfile.TemporaryDirectory() as folder,sync_playwright() as pw:
        os.environ.update(PLAYBED_SQLITE_PATH=str(Path(folder)/"binomes.db"),DATABASE_URL="",
                          SECRET_KEY="binomes-local-visual-fixture-only",SESSION_COOKIE_SECURE="0")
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
                        try: case(ctx,base,width,height,theme,rows,index*2+(theme=="dark"))
                        finally: ctx.close()
            finally: browser.close()
        finally:
            server.shutdown();worker.join(timeout=3);server.server_close()
    assert len(rows)==60
    (OUTPUT/"manifest.json").write_text(json.dumps(dict(checkout_commit=sha,candidate_commit=candidate,
       tree=tree,count=len(rows),images=rows),ensure_ascii=False,indent=2)+"\n")
    print("Binômes : 60 guest wins/replays, 60 screenshots, tree",tree)
if __name__=="__main__":main()

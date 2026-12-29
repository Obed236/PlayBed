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


SLUG="collier-des-sommes"
TITLE="Collier des sommes"
SIZES=((320,720),(390,844),(430,932),(844,390),(1280,900))
# Independent recurrence from the fixed anchor and consecutive edge sums.
LEVELS=((3,(11,9,7,9)),(7,(9,11,13,10,13)),(4,(15,13,10,13,18,17)),
        (10,(13,17,20,7,10,14,15)),(6,(21,17,13,15,17,21,9,7)),
        (12,(15,20,23,7,15,22,12,14,22)))
OUTPUT=Path("/tmp/playbed-collier-proof")


def layout(page,theme,width):
    expect(page.locator("html")).to_have_attribute("data-theme",theme)
    geometry=page.evaluate("""() => [innerWidth,document.documentElement.clientWidth,document.documentElement.scrollWidth,
        document.body.scrollWidth,visualViewport.width,devicePixelRatio]""")
    print(f"Collier viewport {width} {theme}: {geometry}",flush=True)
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

def solution(level):
    start,sums=level;out=[start]
    for total in sums[:-1]:out.append(total-out[-1])
    assert len(set(out))==len(out) and out[-1]+out[0]==sums[-1]
    return tuple(out)


def read_board(page):
    return tuple(None if t=="?" else int(t) for t in page.locator(".bead").all_text_contents())


def place(page,t,slot,width):
    token=page.locator(f'.token[data-token="{t}"]')
    target=page.locator(".bead").nth(slot)
    if width<700: token.tap();target.tap()
    else: token.click();target.click()


def geometry(page):
    return page.locator("#board").evaluate("""e=>{const r=e.getBoundingClientRect();return [r.left+scrollX,r.top+scrollY,r.width,r.height]}""")


def case(ctx,base,width,height,theme,rows,index):
    page,other=ctx.new_page(),ctx.new_page()
    errors=[]
    for tab in (page,other):
        tab.on("pageerror",lambda e: errors.append(str(e)))
        tab.on("console",lambda m:errors.append(m.text) if m.type=="error" else None)
    other.goto(base+"/jeux")
    set_theme(other,theme)
    enter_guest(page,base,SLUG,f"collierqa{index}")
    expect(page.get_by_role("heading",name=TITLE,exact=True)).to_be_visible()
    expect(page.locator('script[src^="/static/js/studio-theme.js?"]')).to_have_count(1)
    for i,level in enumerate(LEVELS):
        target=solution(level);start=(target[0],)+(None,)*(len(target)-1)
        page.locator("#level").select_option(str(i));layout(page,theme,width)
        assert read_board(page)==start
        expect(page.locator(".bead").nth(0)).to_be_disabled()
        expect(page.locator("#score")).to_have_text(f"0 / {len(target)}")
        expect(page.locator(".edge").last).to_contain_text("retour à 1")
        expect(page.locator(".edge").last).to_contain_text(f"Somme {level[1][-1]}")
        if i in (0,5): screenshot(page,rows,width,height,theme,i,"entry")
        before=geometry(page)
        page.locator("#check").click();expect(page.locator("#info")).to_have_attribute("data-outcome","invalid")
        assert read_board(page)==start
        assert all(abs(a-b)<=1 for a,b in zip(before,geometry(page)))
        page.locator("#hint").click();expect(page.locator("#info")).to_contain_text("Indice");assert read_board(page)==start
        token=page.locator(f'.token[data-token="{target[1]}"]')
        page.keyboard.press("Tab");token.focus();expect(token).to_be_focused()
        assert token.evaluate("e=>e.matches(':focus-visible') && getComputedStyle(e).outlineStyle !== 'none'")
        page.keyboard.press("Enter");expect(token).to_have_attribute("aria-pressed","true")
        slot=page.locator(".bead").nth(1);slot.focus();page.keyboard.press("Enter")
        expect(slot).to_have_text(str(target[1]))
        reverse="dark" if theme=="light" else "light"
        set_theme(other,reverse);layout(page,reverse,width);expect(slot).to_have_text(str(target[1]))
        set_theme(other,theme);layout(page,theme,width);expect(slot).to_have_text(str(target[1]))
        if i in (0,5): screenshot(page,rows,width,height,theme,i,"playing")
        place(page,target[1],2,width)
        expect(slot).to_have_text("?")
        expect(page.locator(".bead").nth(2)).to_have_text(str(target[1]))
        page.keyboard.press("Control+z");expect(slot).to_have_text(str(target[1]))
        page.keyboard.press("Control+z");assert read_board(page)==start
        wrong=(target[0],target[2],target[1],*target[3:])
        for j,t in enumerate(wrong[1:],1):place(page,t,j,width)
        assert read_board(page)==wrong
        before=geometry(page)
        page.locator("#check").click();expect(page.locator("#info")).to_have_attribute("data-outcome","invalid")
        assert read_board(page)==wrong
        assert all(abs(a-b)<=1 for a,b in zip(before,geometry(page)))
        page.locator("#reset").click();assert read_board(page)==start
        for j,t in enumerate(target[1:],1):place(page,t,j,width)
        assert read_board(page)==target
        page.locator("#check").click();expect(page.locator("#info")).to_have_attribute("data-outcome","won")
        expect(page.locator("#score")).to_have_text(f"{len(target)} / {len(target)}")
        expect(page.locator('.edge[data-match="true"]')).to_have_count(len(target));layout(page,theme,width)
        if i in (0,5): screenshot(page,rows,width,height,theme,i,"won")
        if i<5:
            expect(page.locator("#next")).to_be_focused()
            page.keyboard.press("Enter");expect(page.locator("#level")).to_have_value(str(i+1))
            expect(page.locator("#level")).to_be_focused()
            page.locator("#level").select_option(str(i))
        else:
            expect(page.locator("#reset")).to_be_focused()
        page.locator("#reset").click();assert read_board(page)==start
    page.reload();expect(page.locator("#level")).to_have_value("0")
    page.get_by_role("link",name="Retour aux jeux",exact=True).click()
    page.wait_for_url(base+"/jeux")
    assert not errors,errors
    print(f"Collier guest flow: 6 wins/replays {width}x{height} {theme}",flush=True)


def main():
    OUTPUT.mkdir(mode=0o700,exist_ok=False)
    rows=[]
    sha=subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip()
    tree=subprocess.check_output(["git","rev-parse","HEAD^{tree}"],text=True).strip()
    event_path=os.getenv("GITHUB_EVENT_PATH")
    event=json.loads(Path(event_path).read_text()) if event_path else {}
    candidate=event.get("pull_request",{}).get("head",{}).get("sha",sha)
    with tempfile.TemporaryDirectory() as folder,sync_playwright() as pw:
        os.environ.update(PLAYBED_SQLITE_PATH=str(Path(folder)/"collier.db"),DATABASE_URL="",
                          SECRET_KEY="collier-local-visual-fixture-only",SESSION_COOKIE_SECURE="0")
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
    print("Collier : 60 guest wins/replays, 60 screenshots, tree",tree)
if __name__=="__main__":main()

"""Release-candidate guest proof for Télégraphe; runs only after registration."""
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

SLUG="telegraphe-des-lucioles"
TITLE="Télégraphe des lucioles"
SIZES=((320,720),(390,844),(430,932),(844,390),(1280,900))
# Independently audited target assignments, not derived from runtime solver.
SOLUTIONS=((0,1,0),(0,1,1),(0,1,1,1),(1,1,0,1),(1,0,0,1,0),(0,1,0,1,0,1))
TARGETS=((0,0,1),(0,1,0),(1,1,1,1,0),(1,1,0,1,0),(1,0,0,1,1,1),(1,0,0,0,0,1,0))
OUTPUT=Path("/tmp/playbed-telegraphe-proof")


def layout(page, theme, width):
    expect(page.locator("html")).to_have_attribute("data-theme",theme)
    geometry=page.evaluate("""() => [innerWidth, document.documentElement.clientWidth,
      document.documentElement.scrollWidth, document.body.scrollWidth,visualViewport.width,devicePixelRatio]""")
    print(f"Telegraphe viewport {width} {theme}: {geometry}",flush=True)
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
    assert page.locator(".actions button:visible:enabled").evaluate_all("bs=>bs.filter(b=>getComputedStyle(b).backgroundColor==='rgb(255, 207, 57)').length")==1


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


def case(ctx,base,width,height,theme,rows,index):
    page,other=ctx.new_page(),ctx.new_page()
    errors=[]
    for tab in (page,other):
        tab.on("pageerror",lambda e: errors.append(str(e)))
        tab.on("console",lambda m:errors.append(m.text) if m.type=="error" else None)
    other.goto(base+"/jeux")
    set_theme(other,theme)
    enter_guest(page,base,SLUG,f"telegrapheqa{index}")
    expect(page.get_by_role("heading",name=TITLE,exact=True)).to_be_visible()
    expect(page.locator('script[src^="/static/js/studio-theme.js?"]')).to_have_count(1)
    expect(page.locator("#level")).to_have_value("0")
    for i,solution in enumerate(SOLUTIONS):
        # Never jump the menu to the next level: it must follow a won state.
        expect(page.locator("#level")).to_have_value(str(i));layout(page,theme,width)
        controls=page.locator("#inputs button")
        assert controls.count()==len(solution)
        assert page.locator('#inputs button[aria-pressed=true]').count()==0
        expect(page.locator("#check")).to_be_enabled()
        expect(page.locator("#hint")).to_be_enabled()
        expect(page.locator("#undo")).to_be_disabled()
        expect(page.locator("#next")).to_be_hidden()
        if i in (0,5): screenshot(page,rows,width,height,theme,i,"entry")
        board=page.locator("#relays")
        bounds=board.evaluate("e=>{const r=e.getBoundingClientRect();return [r.x+scrollX,r.y+scrollY,r.width,r.height]}")
        for out,target in zip(page.locator(".output").all(),TARGETS[i]):
            expect(out).to_contain_text(f"Cible {target}")
        expect(page.locator(".output")).to_have_count(len(TARGETS[i]))
        page.locator("#check").click()
        expect(page.locator("#info")).to_have_attribute("data-outcome","invalid")
        after=board.evaluate("e=>{const r=e.getBoundingClientRect();return [r.x+scrollX,r.y+scrollY,r.width,r.height]}")
        assert all(abs(a-b)<=1 for a,b in zip(bounds,after))
        before=page.locator("#inputs").inner_text()
        page.locator("#hint").click()
        expect(page.locator("#info")).to_contain_text("Indice")
        assert page.locator("#inputs").inner_text()==before
        first=next(j for j,value in enumerate(solution) if value)
        cell=controls.nth(first)
        page.keyboard.press("Tab")
        cell.focus();expect(cell).to_be_focused()
        assert cell.evaluate("e=>e.matches(':focus-visible') && getComputedStyle(e).outlineStyle !== 'none'")
        page.keyboard.press("Enter");expect(cell).to_have_attribute("aria-pressed","true")
        reverse="dark" if theme=="light" else "light"
        set_theme(other,reverse);layout(page,reverse,width)
        expect(cell).to_have_attribute("aria-pressed","true")
        set_theme(other,theme);layout(page,theme,width)
        expect(cell).to_have_attribute("aria-pressed","true")
        if i in (0,5): screenshot(page,rows,width,height,theme,i,"playing")
        page.keyboard.press("Control+z");expect(cell).to_have_attribute("aria-pressed","false")
        for j,value in enumerate(solution):
            if value:
                if width<700: controls.nth(j).tap()
                else: controls.nth(j).click()
        page.locator("#check").click()
        expect(page.locator("#info")).to_have_attribute("data-outcome","won")
        assert page.locator(".output[data-match=false]").count()==0
        expect(page.locator("#progress")).to_have_text(f"{len(TARGETS[i])} / {len(TARGETS[i])}")
        for out,target in zip(page.locator(".output").all(),TARGETS[i]):
            expect(out).to_contain_text(f"Actuel {target} · Cible {target}")
        layout(page,theme,width)
        if i in (0,5): screenshot(page,rows,width,height,theme,i,"won")
        expect(page.locator("#check")).to_be_disabled()
        expect(page.locator("#hint")).to_be_disabled()
        victory_focus=page.locator("#next") if i<len(SOLUTIONS)-1 else page.locator("#reset")
        expect(victory_focus).to_be_focused()
        last=max(j for j,value in enumerate(solution) if value)
        page.keyboard.press("Control+z")
        expect(page.locator("#next")).to_be_hidden()
        expect(page.locator("#check")).to_be_enabled()
        expect(page.locator("#check")).to_be_focused()
        expect(page.locator("#info")).to_contain_text("Dernier changement annulé")
        expect(controls.nth(last)).to_have_attribute("aria-pressed","false")
        assert page.locator(".output[data-match=false]").count()>0
        layout(page,theme,width)
        if width<700: controls.nth(last).tap()
        else: controls.nth(last).click()
        page.locator("#check").click()
        expect(page.locator("#info")).to_have_attribute("data-outcome","won")
        expect(victory_focus).to_be_focused()
        if i<len(SOLUTIONS)-1:
            expect(page.locator("#next")).to_be_visible()
            expect(page.locator("#next")).to_be_focused()
            if width<700: page.locator("#next").tap()
            else: page.keyboard.press("Enter")
            expect(page.locator("#level")).to_have_value(str(i+1))
            expect(page.locator("#level")).to_be_focused()
            expect(page.locator("#info")).to_have_attribute("data-outcome","playing")
            assert page.locator('#inputs button[aria-pressed=true]').count()==0
            assert page.locator("#inputs button").count()==len(SOLUTIONS[i+1])
        else:
            expect(page.locator("#next")).to_be_hidden()
            expect(page.locator("#reset")).to_be_focused()
            expect(page.locator("#info")).to_contain_text("Tous les télégraphes sont prêts")
            page.keyboard.press("Enter")
            expect(page.locator("#level")).to_have_value(str(i))
            expect(page.locator("#info")).to_have_attribute("data-outcome","playing")
            assert page.locator('#inputs button[aria-pressed=true]').count()==0
            expect(page.locator("#check")).to_be_enabled()
            expect(page.locator("#hint")).to_be_enabled()
            expect(page.locator("#undo")).to_be_disabled()
            expect(page.locator("#next")).to_be_hidden()
    page.reload()
    expect(page.locator("#level")).to_have_value("0")
    expect(page.locator("#info")).to_have_attribute("data-outcome","playing")
    assert page.locator('#inputs button[aria-pressed=true]').count()==0
    page.get_by_role("link",name="Retour aux jeux",exact=True).click()
    page.wait_for_url(base+"/jeux")
    assert not errors,errors
    print(f"Telegraphe guest flow: 6 sequential wins, 5 next transitions and final replay {width}x{height} {theme}",flush=True)


def main():
    OUTPUT.mkdir(mode=0o700,exist_ok=False)
    rows=[]
    sha=subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip()
    tree=subprocess.check_output(["git","rev-parse","HEAD^{tree}"],text=True).strip()
    event_path=os.getenv("GITHUB_EVENT_PATH")
    event=json.loads(Path(event_path).read_text()) if event_path else {}
    candidate=event.get("pull_request",{}).get("head",{}).get("sha",sha)
    with tempfile.TemporaryDirectory() as folder,sync_playwright() as pw:
        os.environ.update(PLAYBED_SQLITE_PATH=str(Path(folder)/"telegraphe.db"),DATABASE_URL="",
                          SECRET_KEY="telegraphe-local-fixture-only",SESSION_COOKIE_SECURE="0")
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
    print("Télégraphe : 60 sequential guest wins + 60 undo/re-wins, 50 next transitions, 10 final replays, 60 screenshots, tree",tree)
if __name__=="__main__":main()

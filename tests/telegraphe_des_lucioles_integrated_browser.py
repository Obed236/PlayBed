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
    assert page.locator("#check").evaluate("e=>getComputedStyle(e).backgroundColor")=="rgb(255, 207, 57)"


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
    for i,solution in enumerate(SOLUTIONS):
        page.locator("#level").select_option(str(i));layout(page,theme,width)
        controls=page.locator("#inputs button")
        assert controls.count()==len(solution)
        if i in (0,5): screenshot(page,rows,width,height,theme,i,"entry")
        page.locator("#check").click()
        expect(page.locator("#info")).to_have_attribute("data-outcome","invalid")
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
        layout(page,theme,width)
        if i in (0,5): screenshot(page,rows,width,height,theme,i,"won")
        page.locator("#reset").click()
        expect(page.locator("#info")).to_have_attribute("data-outcome","playing")
        assert page.locator('#inputs button[aria-pressed=true]').count()==0
    page.reload()
    expect(page.locator("#info")).to_have_attribute("data-outcome","playing")
    assert page.locator('#inputs button[aria-pressed=true]').count()==0
    page.get_by_role("link",name="Retour aux jeux",exact=True).click()
    page.wait_for_url(base+"/jeux")
    assert not errors,errors
    print(f"Telegraphe guest flow: 6 wins/replays {width}x{height} {theme}",flush=True)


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
    print("Télégraphe : 60 guest wins/replays, 60 screenshots, tree",tree)
if __name__=="__main__":main()

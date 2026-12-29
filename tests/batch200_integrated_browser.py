"""Real sandboxed Chromium entry/play smoke for the exact twenty-source candidate.

Each of the protected app matrix jobs runs five games, at all five viewports
and explicit opposite-OS themes. Every candidate has genuine guest launch,
sealed resource response, native interaction, geometry and theme evidence.
The four Atlas puzzles also traverse victory, undo/re-win and real Suite.
Other authors' game-specific final-state tests are separate QA requirements.
Screenshots are local synthetic evidence; CI encrypts them before upload.
"""
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import tempfile
from threading import Thread
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright
from werkzeug.serving import make_server
from sandboxed_chromium import launch
from studio_game_navigation_browser import enter_guest
from studio_four_integrated_browser import set_theme

ROOT=Path(__file__).resolve().parents[1]
SIZES=((320,720),(390,844),(430,932),(844,390),(1280,900))
PACKS={
    "strategy": ("passages-divisibles","pyramide-des-ecarts","quai-suspendu","point-de-fuite","dominos-du-registre"),
    "puzzles": ("etoiles-des-secteurs","boucle-du-robot","tri-des-wagons","vitraux-fragmentes","tour-du-potier"),
    "tabletop": ("reliefs-en-projection","galaxies-symetriques","lanternes-du-ravin","tissage-des-rubans","malles-du-depart"),
    "party": ("vigies-du-marche","eclat-repere","juste-instant","dalles-du-givre","monnaie-du-comptoir"),
}
ATLAS={"dominos-du-registre": "DominosRules", "etoiles-des-secteurs": "EtoilesRules",
       "reliefs-en-projection": "ReliefsRules", "galaxies-symetriques": "GalaxiesRules"}
OUT=Path("/tmp/playbed-batch200-proof")


def layout(page,theme,width):
    issues=[]
    root=page.locator("html")
    expect(root).to_have_attribute("data-theme",theme)
    geo=page.evaluate("""() => ({width:innerWidth,client:document.documentElement.clientWidth,scroll:document.documentElement.scrollWidth,
      body:document.body.scrollWidth,visual:visualViewport.width,scheme:getComputedStyle(document.documentElement).colorScheme,
      bg:getComputedStyle(document.documentElement).backgroundColor,bodyBg:getComputedStyle(document.body).backgroundColor,
      bodyImage:getComputedStyle(document.body).backgroundImage})""")
    if geo["width"]!=width or geo["client"]!=width or max(geo["scroll"],geo["body"])>width+1 or abs(geo["visual"]-width)>.5:
        issues.append(f"horizontal overflow or viewport: {geo}")
    if geo["scheme"]!=theme:
        issues.append(f"explicit theme {theme} not applied: {geo}")
    expected_bg="rgb(244, 244, 241)" if theme=="light" else "rgb(21, 22, 25)"
    # A solid neutral color can be painted by the root or body. Accept a
    # degenerate gradient only when every stop is the same approved neutral.
    import re
    stops=re.findall(r"rgba?\([^)]*\)",geo["bodyImage"])
    painted=(geo["bodyImage"]=="none" and expected_bg in (geo["bg"],geo["bodyBg"])) or (
        geo["bodyImage"].startswith("linear-gradient(") and len(stops)>=2 and all(x==expected_bg for x in stops)
    )
    if not painted:
        issues.append(f"non-neutral PlayBed background: {geo}")
    primaries=page.locator("main button.primary:visible:enabled").all()
    for primary in primaries:
        if primary.evaluate("e=>getComputedStyle(e).backgroundColor")!="rgb(255, 207, 57)":
            issues.append("primary CTA not PlayBed yellow: "+primary.inner_text().strip())
    nav=page.get_by_role("navigation",name="Navigation PlayBed")
    expect(nav).to_have_count(1)
    back=nav.get_by_role("link",name="Retour aux jeux",exact=True)
    expect(back).to_have_attribute("href","/jeux")
    if not nav.evaluate("n=>n.getBoundingClientRect().bottom<=document.querySelector('main').getBoundingClientRect().top+.5"):
        issues.append("navigation overlaps main")
    for item in page.locator("main button:visible,main select:visible,main summary:visible").all()+[back]:
        box=item.bounding_box()
        if not box:
            issues.append("visible command has no geometry"); continue
        label=(item.get_attribute("aria-label") or item.inner_text()).strip()[:100]
        if box["x"]<-.5 or box["x"]+box["width"]>width+.5:
            issues.append(f"clipped command {label}: {box}")
        # Dense board cells are gameplay objects, explicitly exempt from
        # minimum command width; every non-board command is checked.
        dense=item.evaluate("e=>!!e.closest('#board,.board,.ribbon-board,#choices,.choices') && !e.closest('.actions')")
        if not dense and min(box["width"],box["height"])<43.99:
            issues.append(f"command <44px {label}: {box}")
    return geo,issues


def capture(page,slug,width,height,theme,state,rows):
    name=f"{slug}-{width}x{height}-{theme}-{state}.png"
    path=OUT/name
    assert not path.exists(), name
    data=page.screenshot(path=str(path),full_page=True,animations="disabled",scale="css")
    assert data.startswith(b"\x89PNG\r\n\x1a\n")
    actual_width,actual_height=struct.unpack(">II",data[16:24])
    assert actual_width>=width and actual_height>=height,(name,actual_width,actual_height)
    rows.append(dict(file=name,slug=slug,state=state,theme=theme,viewport=[width,height],
                     pixels=[actual_width,actual_height],sha256=hashlib.sha256(data).hexdigest()))


def tap(page,locator,mobile):
    expect(locator).to_be_enabled()
    if mobile:
        locator.tap()
    else:
        locator.click()


def atlas_solution(page,slug,level):
    return page.evaluate("([key,i])=>{const r=window[key];return r.solve(r.levels[i])[0];}",[ATLAS[slug],level])


def atlas_moves(page,slug,solution,mobile,only_one=False):
    cell=lambda i:page.locator(f'#board button[data-index="{i}"]')
    if slug=="dominos-du-registre":
        for a,b in solution:
            if cell(a).get_attribute("data-paired")=="true":
                continue
            tap(page,cell(a),mobile);tap(page,cell(b),mobile)
            expect(cell(a)).to_have_attribute("data-paired","true")
            if only_one:return
    elif slug=="etoiles-des-secteurs":
        for i in solution:
            if cell(i).get_attribute("data-star")=="true":continue
            tap(page,cell(i),mobile);expect(cell(i)).to_have_attribute("data-star","true")
            if only_one:return
    elif slug=="reliefs-en-projection":
        for i,value in enumerate(solution):
            if cell(i).get_attribute("data-height")==str(value):continue
            tap(page,page.locator(f'#legend button[data-value="{value}"]'),mobile);tap(page,cell(i),mobile)
            expect(cell(i)).to_have_attribute("data-height",str(value))
            if only_one:return
    else:
        for i,value in enumerate(solution):
            if cell(i).get_attribute("data-region")==str(value):continue
            tap(page,page.locator(f'#legend button[data-region="{value}"]'),mobile);tap(page,cell(i),mobile)
            expect(cell(i)).to_have_attribute("data-region",str(value))
            if only_one:return


def check_atlas_victory(page,slug,level,solution,mobile):
    atlas_moves(page,slug,solution,mobile)
    tap(page,page.locator("#check"),mobile)
    expect(page.locator("#info")).to_have_attribute("data-outcome","won")
    focus=page.locator("#reset" if level==5 else "#next")
    expect(focus).to_be_focused()
    page.keyboard.press("Control+z")
    expect(page.locator("#next")).to_be_hidden()
    expect(page.locator("#check")).to_be_focused()
    expect(page.locator("#check")).to_be_enabled()
    atlas_moves(page,slug,solution,mobile)
    tap(page,page.locator("#check"),mobile)
    expect(page.locator("#info")).to_have_attribute("data-outcome","won")
    expect(focus).to_be_focused()
    return focus


def play_smoke(page,slug,mobile):
    first=lambda s:page.locator(s).first
    if slug in ATLAS:
        solution=atlas_solution(page,slug,0)
        atlas_moves(page,slug,solution,mobile,True)
        return
    if slug in ("passages-divisibles","pyramide-des-ecarts"):
        tap(page,first("#bank button:enabled"),mobile)
        b=first("#board .slots button:enabled");tap(page,b,mobile)
        expect(b).to_have_attribute("data-filled","true")
    elif slug=="boucle-du-robot":
        tap(page,page.locator("#N"),mobile);expect(page.locator("#undo")).to_be_enabled()
    elif slug=="tri-des-wagons":
        tap(page,first("#direct:enabled,#store:enabled"),mobile);expect(page.locator("#undo")).to_be_enabled()
    elif slug=="lanternes-du-ravin":
        crew=page.evaluate("()=>{const r=window.RavinRules,l=r.LEVELS[0];return r.solve(l,r.initial()).plan[0]}")
        for i in crew:tap(page,page.locator("#left button").nth(i),mobile)
        expect(page.locator("#cross")).to_be_enabled()
        tap(page,page.locator("#cross"),mobile);expect(page.locator("#undo")).to_be_enabled()
    elif slug=="tissage-des-rubans":
        h=page.evaluate("()=>{const r=window.TissageRubansRules,l=r.LEVELS[0];return r.hint(l,r.fresh(l),0)}")
        tap(page,page.locator("#ribbons button").nth(h["ribbon"]),mobile)
        tap(page,page.locator("#board button").nth(h["cell"]),mobile)
        expect(page.locator("#undo")).to_be_enabled()
    elif slug in ("malles-du-depart","vigies-du-marche"):
        tap(page,first("#board button.pick:enabled"),mobile);expect(page.locator("#undo")).to_be_enabled()
    elif slug=="monnaie-du-comptoir":
        tap(page,first("#coins button[aria-label^='Ajouter']:enabled"),mobile);expect(page.locator("#undo")).to_be_enabled()
    elif slug=="dalles-du-givre":
        d=page.evaluate("()=>{const r=window.GivreRules,l=r.LEVELS[0];return r.solve(l,r.initial(l))[0]}")
        tap(page,page.locator("#"+d),mobile);expect(page.locator("#undo")).to_be_enabled()
    elif slug=="vitraux-fragmentes":
        b=first("#choices button:enabled");tap(page,b,mobile);expect(b).to_have_attribute("aria-pressed","true")
    elif slug=="point-de-fuite":
        canvas=page.locator("#scene")
        canvas.focus();before=page.locator("#position").inner_text()
        if mobile:
            box=canvas.bounding_box();canvas.tap(position={"x":box["width"]*.25,"y":box["height"]*.4})
        else:page.keyboard.press("ArrowRight")
        assert page.locator("#position").inner_text()!=before
    elif slug in ("quai-suspendu","tour-du-potier"):
        tap(page,page.locator("#play"),mobile)
        cmd=page.locator("#left-down" if slug=="quai-suspendu" else "#widen")
        expect(cmd).to_be_enabled()
        cmd.focus();page.keyboard.press("Enter")
        expect(page.locator("#play")).to_be_enabled()
    elif slug=="eclat-repere":
        page.locator("#duration").select_option(index=2)
        tap(page,page.locator("#start"),mobile)
        target=page.locator("#board button[data-flash=true]")
        expect(target).to_have_count(1)
        idx=target.get_attribute("data-index")
        picked=page.locator(f'#board button[data-index="{idx}"]')
        expect(picked).to_be_enabled(timeout=4000)
        tap(page,picked,mobile);expect(picked).to_have_attribute("data-state","found")
    elif slug=="juste-instant":
        tap(page,page.locator("#start"),mobile)
        expect(page.locator("#pause")).to_be_enabled()
        page.wait_for_timeout(150)
        tap(page,page.locator("#pause"),mobile)
    else:
        raise AssertionError("Missing real interaction: "+slug)


def run_case(page,other,base,slug,theme,width,height,rows):
    mobile=width<700 or (width==844 and height==390)
    manifest=json.loads((ROOT/"studio/games"/slug/"manifest.json").read_text())
    path=f"/arcade/originals/{slug}/"
    responses={}
    errors=[]
    def record(r):
        if urlsplit(r.url).path.startswith(path):
            responses[urlsplit(r.url).path.removeprefix(path)]=r
    def error(e):errors.append(str(e))
    def console(m):
        if m.type=="error":errors.append(m.text)
    page.on("response",record);page.on("pageerror",error);page.on("console",console)
    issues=[]
    try:
        # Same verified synthetic guest session, actual start route for each title.
        response=page.goto(base+"/start/"+slug,wait_until="load")
        assert response.status==200 and urlsplit(page.url).path==path,(slug,page.url,response.status)
        expect(page.locator("main h1")).to_have_text(manifest["title"])
        expect(page.locator('script[src^="/static/js/studio-theme.js?"]')).to_have_count(1)
        for name,pin in manifest["files"].items():
            if name=="index.html":continue
            assert name in responses and responses[name].status==200 and hashlib.sha256(responses[name].body()).hexdigest()==pin,(slug,name)
        geo,entry_issues=layout(page,theme,width);issues.extend(entry_issues)
        capture(page,slug,width,height,theme,"entry",rows)
        page.bring_to_front()
        play_smoke(page,slug,mobile)
        geo,active_issues=layout(page,theme,width);issues.extend(active_issues)
        capture(page,slug,width,height,theme,"playing",rows)
        if slug in ATLAS:
            solution=atlas_solution(page,slug,0)
            focus=check_atlas_victory(page,slug,0,solution,mobile)
            issues.extend(layout(page,theme,width)[1]);capture(page,slug,width,height,theme,"won",rows)
            if width==1280 and theme=="light":
                # One truly sequential all-six-level traversal per Atlas game.
                for i in range(1,6):
                    tap(page,focus,mobile);expect(page.locator("#level")).to_have_value(str(i))
                    solution=atlas_solution(page,slug,i)
                    focus=check_atlas_victory(page,slug,i,solution,mobile)
                tap(page,focus,mobile);expect(page.locator("#level")).to_have_value("5")
                expect(page.locator("#next")).to_be_hidden()
        page.get_by_role("link",name="Retour aux jeux",exact=True).click()
        page.wait_for_url(base+"/jeux")
    except Exception as e:
        issues.append(str(e))
        try:
            if urlsplit(page.url).path==path:
                capture(page,slug,width,height,theme,"hold",rows)
        except Exception as screenshot_error:
            issues.append("Cannot capture hold: "+str(screenshot_error))
    finally:
        page.remove_listener("response",record);page.remove_listener("pageerror",error);page.remove_listener("console",console)
    issues.extend(errors)
    return list(dict.fromkeys(issues))


def main():
    pack=os.environ["BATCH200_PACK"]
    assert pack in PACKS
    OUT.mkdir(mode=0o700,exist_ok=False)
    rows=[];cases=[]
    sha=subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip()
    tree=subprocess.check_output(["git","rev-parse","HEAD^{tree}"],text=True).strip()
    epath=os.getenv("GITHUB_EVENT_PATH")
    event=json.loads(Path(epath).read_text()) if epath else {}
    candidate=event.get("pull_request",{}).get("head",{}).get("sha",sha)
    with tempfile.TemporaryDirectory() as folder,sync_playwright() as pw:
        os.environ.update(PLAYBED_SQLITE_PATH=str(Path(folder)/"batch.db"),DATABASE_URL="",
                          SECRET_KEY="batch200-local-fixture-only",SESSION_COOKIE_SECURE="0")
        from wsgi import app
        server=make_server("127.0.0.1",0,app,threaded=True)
        worker=Thread(target=server.serve_forever,daemon=True);worker.start()
        base=f"http://127.0.0.1:{server.server_port}"
        try:
            browser=launch(pw)
            try:
                for idx,(width,height) in enumerate(SIZES):
                    for theme in ("light","dark"):
                        ctx=browser.new_context(viewport={"width":width,"height":height},
                           color_scheme="dark" if theme=="light" else "light",has_touch=width<700 or (width==844 and height==390),is_mobile=width<700 or (width==844 and height==390),
                           device_scale_factor=1,reduced_motion="reduce",service_workers="block")
                        ctx.route("**/*",lambda r:r.continue_() if r.request.url.startswith(base+"/") else r.abort())
                        try:
                            page=ctx.new_page();other=ctx.new_page()
                            page.set_default_timeout(5000);other.set_default_timeout(5000)
                            other.goto(base+"/jeux");set_theme(other,theme)
                            enter_guest(page,base,PACKS[pack][0],f"batch{pack[:3]}{idx}{theme[0]}")
                            for slug in PACKS[pack]:
                                issues=run_case(page,other,base,slug,theme,width,height,rows)
                                cases.append(dict(slug=slug,viewport=[width,height],theme=theme,issues=issues))
                                print(f"Batch200 {slug} {width} {theme}: {'HOLD '+str(issues) if issues else 'PASS guest/interaction/layout'}",flush=True)
                        finally:ctx.close()
            finally:browser.close()
        finally:server.shutdown();worker.join(timeout=3);server.server_close()
    (OUT/"manifest.json").write_text(json.dumps(dict(checkout_commit=sha,candidate_commit=candidate,tree=tree,pack=pack,count=len(rows),images=rows,cases=cases),ensure_ascii=False,indent=2)+"\n")
    assert len(cases)==50
    failed=[c for c in cases if c["issues"]]
    print(f"Batch200 {pack}: {len(cases)-len(failed)}/50 guest/interaction/layout cases, {len(rows)} PNG, tree {tree}",flush=True)
    assert not failed,[(x["slug"],x["viewport"],x["theme"],x["issues"]) for x in failed]

if __name__=="__main__":main()

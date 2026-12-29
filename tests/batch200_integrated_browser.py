"""Real sandboxed Chromium entry/play smoke for the exact twenty-source candidate.

Each of the protected app matrix jobs runs five games, at all five viewports
and explicit opposite-OS themes. Every candidate has genuine guest launch,
sealed resource response, native interaction, geometry and theme evidence.
Victory is exercised through native gameplay for every title and viewport;
all six levels advance through real Suite at desktop light. Atlas puzzles
also check undo/re-win focus. Real-time titles use actual rendered controls.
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


def geometry_probe(page,width):
    """One read-only DOM snapshot; name the real overflowing element."""
    return page.evaluate(r"""width => {
      const root=document.documentElement,body=document.body;
      const visible=e=>e.getClientRects().length>0 && getComputedStyle(e).visibility!=='hidden' && !e.closest('[hidden],.sr-only,.visually-hidden');
      const describe=e=>{const r=e.getBoundingClientRect();return {
        element:e.tagName.toLowerCase()+(e.id?'#'+e.id:'')+(typeof e.className==='string'&&e.className?'.'+e.className.trim().replace(/\s+/g,'.'):'').slice(0,100),
        text:(e.getAttribute('aria-label')||e.textContent||'').trim().replace(/\s+/g,' ').slice(0,80),
        left:+r.left.toFixed(1),right:+r.right.toFixed(1),width:+r.width.toFixed(1),height:+r.height.toFixed(1),
        scrollWidth:e.scrollWidth,clientWidth:e.clientWidth,scrollHeight:e.scrollHeight,clientHeight:e.clientHeight};};
      const issues=[],offenders=[];
      const dimensions={viewport:innerWidth,root:root.clientWidth,rootScroll:root.scrollWidth,body:body.scrollWidth,visual:visualViewport.width};
      if(dimensions.viewport!==width || dimensions.root!==width || Math.abs(dimensions.visual-width)>.5 || Math.max(dimensions.rootScroll,dimensions.body)>width+1)issues.push({problem:'horizontal viewport overflow',...dimensions});
      for(const e of document.querySelectorAll('main h1,main h2,main .gamebar,main .level-label,main .actions,main .options,main label,main select,main button,main summary')){
        if(!visible(e))continue;
        const d=describe(e),command=e.matches('button,select,summary'),dense=e.matches('button')&&!!e.closest('#board,.board,.ribbon-board,#choices,.choices')&&!e.closest('.actions');
        if(d.left<-.5||d.right>width+.5)issues.push({problem:'element outside viewport',...d});
        if(command&&!dense&&Math.min(d.width,d.height)<43.99)issues.push({problem:'command under 44px',...d});
        if(!dense&&d.scrollWidth>d.clientWidth+1)issues.push({problem:'horizontal internal overflow',...d});
        if(command&&!dense&&d.scrollHeight>d.clientHeight+1)issues.push({problem:'vertical command overflow',...d});
      }
      if(issues.length){
        for(const e of document.querySelectorAll('main,main *')){
          if(!visible(e)||e.matches('svg,svg *,option,script,style'))continue;
          const d=describe(e);
          if(d.right>width+.5||d.left<-.5||d.scrollWidth>d.clientWidth+1)offenders.push(d);
          if(offenders.length===16)break;
        }
      }
      return {dimensions,issues,offenders};
    }""",width)


def probe_native_levels(page,width):
    """Check every user-selectable level on narrow screens, then restore it."""
    if width not in (320,390,430):return {"mode":"not-portrait","checked":0},[]
    level=page.locator("select#level")
    if level.count()==0:return {"mode":"progression-only-no-level-selector","checked":0},[]
    assert level.count()==1
    options=lambda:level.locator("option").evaluate_all("els=>els.map(e=>({value:e.value,label:e.textContent,disabled:e.disabled}))")
    original=level.input_value();before=options()
    assert len(before)==6 and len({o['value'] for o in before})==6 and all(not o['disabled'] and o['label'].strip() for o in before),before
    issues=[];checked=[]
    for opt in before:
        level.select_option(value=opt["value"])
        expect(level).to_have_value(opt["value"])
        assert options()==before,"level options changed after selection"
        page.evaluate("window.scrollTo(0,0)")
        result=geometry_probe(page,width)
        checked.append({"value":opt["value"],"label":opt["label"],"dimensions":result["dimensions"],"issues":result["issues"],"offenders":result["offenders"]})
        if result["issues"]:issues.append(f"level {opt['label']} geometry: {json.dumps(result,ensure_ascii=False)}")
    level.select_option(value=original);expect(level).to_have_value(original)
    assert options()==before,"level options changed after restoration"
    page.evaluate("window.scrollTo(0,0)")
    return {"mode":"native-select","initial":original,"checked":len(checked),"levels":checked},issues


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
        if not dense and item.evaluate("e=>e.scrollWidth>e.clientWidth+1||e.scrollHeight>e.clientHeight+1"):
            issues.append(f"command label overflows its own box: {label}")
    # Real CSS cascade check for the contrast regression in the Étoiles legend.
    for sector in page.locator("#legend .sector").all():
        colors=sector.evaluate("""e=>({fg:getComputedStyle(e).color,bg:getComputedStyle(e).backgroundColor,used:e.dataset.used})""")
        def luminance(rgb):
            vals=[int(x)/255 for x in re.findall(r"\d+",rgb)[:3]]
            linear=[x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4 for x in vals]
            return sum(c*k for c,k in zip(linear,(.2126,.7152,.0722)))
        low,high=sorted([luminance(colors["fg"]),luminance(colors["bg"])])
        ratio=(high+.05)/(low+.05)
        if ratio<4.5:issues.append(f"sector contrast {ratio:.2f}:1, {colors}")
    if issues:
        issues.append("overflow diagnostic: "+json.dumps(geometry_probe(page,width),ensure_ascii=False))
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



def exercise_continuous_controls(page,other,slug,mobile):
    """Disable only Playwright's forced focus during the real lifecycle probe.

    Playwright 1.66.1 enables Emulation.setFocusEmulationEnabled on each main
    page by default. Genuine tab deactivate/blur cannot be proved while focus
    is emulated. Restore the driver default after this isolated probe; no
    synthetic event, change to game state, or sandbox override is used.
    """
    sessions=[]
    try:
        for tab in (page,other):
            cdp=tab.context.new_cdp_session(tab);sessions.append(cdp)
            cdp.send("Emulation.setFocusEmulationEnabled",{"enabled":False})
        page.bring_to_front()
        page.wait_for_function("()=>document.hasFocus()&&!document.hidden",polling=50,timeout=5000)
        return exercise_native_lifecycle(page,other,slug,mobile)
    finally:
        for cdp in reversed(sessions):
            try:cdp.send("Emulation.setFocusEmulationEnabled",{"enabled":True})
            finally:cdp.detach()


def exercise_native_lifecycle(page,other,slug,mobile):
    """Native pointer/keyboard hold, actual movement, blur pause, no residual input."""
    canvas=page.locator("#scene");play=page.locator("#play")
    tap(page,play,mobile)
    controls=[page.locator("#left-down"),page.locator("#right-down")] if slug=="quai-suspendu" else [page.locator("#widen")]
    before=canvas.evaluate("e=>e.toDataURL()")
    if mobile:
        # Simultaneous genuine Chromium touch points, not synthetic DOM clicks.
        for b in controls:b.scroll_into_view_if_needed()
        points=[]
        for i,b in enumerate(controls):
            box=b.bounding_box();points.append({"x":box["x"]+box["width"]/2,"y":box["y"]+box["height"]/2,"id":i+1})
        cdp=page.context.new_cdp_session(page)
        try:
            cdp.send("Input.dispatchTouchEvent",{"type":"touchStart","touchPoints":points})
            for b in controls:expect(b).to_have_attribute("aria-pressed","true")
            page.wait_for_timeout(180)
            assert canvas.evaluate("e=>e.toDataURL()")!=before
            cdp.send("Input.dispatchTouchEvent",{"type":"touchEnd","touchPoints":[]})
            for b in controls:expect(b).to_have_attribute("aria-pressed","false")
        finally:cdp.detach()
    else:
        keys=["2","ArrowDown"] if slug=="quai-suspendu" else ["ArrowRight"]
        try:
            for k in keys:page.keyboard.down(k)
            for b in controls:expect(b).to_have_attribute("aria-pressed","true")
            page.wait_for_timeout(180)
            assert canvas.evaluate("e=>e.toDataURL()")!=before
        finally:
            for k in keys:page.keyboard.up(k)
        for b in controls:expect(b).to_have_attribute("aria-pressed","false")
    # Observe genuine browser lifecycle events; do not dispatch synthetic blur
    # or visibilitychange or write game state. Headless Chromium may not
    # actually deactivate the page when another tab is brought forward.
    # Record that limitation distinctly instead of treating it as game proof.
    page.evaluate("""() => {
      const trace=[];const record=type=>trace.push({type,hidden:document.hidden,visibility:document.visibilityState,focus:document.hasFocus(),ms:Math.round(performance.now())});
      window.addEventListener('blur',()=>record('blur'));
      window.addEventListener('focus',()=>record('focus'));
      document.addEventListener('visibilitychange',()=>record('visibilitychange'));
      window.__batch200NativeLifecycle={trace,record};record('before-switch');
    }""")
    other.bring_to_front()
    page.wait_for_timeout(150)
    observed=page.evaluate("""() => {const a=window.__batch200NativeLifecycle;a.record('after-switch');return a.trace;}""")
    try:
        expect(play).to_have_text("Reprendre")
    except AssertionError as error:
        final=page.evaluate("""() => {const a=window.__batch200NativeLifecycle;a.record('pause-timeout');return a.trace;}""")
        deactivated=any(e['hidden'] or not e['focus'] or e['type']=='blur' for e in final[1:])
        raise AssertionError(f"Native tab pause not verified; {'browser deactivation observed' if deactivated else 'browser never demonstrated deactivation'}; lifecycle={json.dumps(final,ensure_ascii=False)}; {error}") from error
    observed=page.evaluate("""() => {const a=window.__batch200NativeLifecycle;a.record('pause-observed');return a.trace;}""")
    assert any(e['hidden'] or not e['focus'] or e['type']=='blur' for e in observed[1:]),f"Pause text changed without observed native deactivation: {observed}"
    frozen=canvas.evaluate("e=>e.toDataURL()")
    page.wait_for_timeout(180)
    assert canvas.evaluate("e=>e.toDataURL()")==frozen
    page.bring_to_front()
    page.wait_for_function("()=>document.hasFocus()&&!document.hidden",polling=50,timeout=5000)
    page.evaluate("""() => window.__batch200NativeLifecycle.record('after-return')""")
    tap(page,play,mobile)
    for b in controls:expect(b).to_have_attribute("aria-pressed","false")
    page.wait_for_timeout(180)
    assert canvas.evaluate("e=>e.toDataURL()")!=frozen
    tap(page,play,mobile)
    expect(play).to_have_text("Reprendre")
    return page.evaluate("""() => {const a=window.__batch200NativeLifecycle;a.record('manual-pause');return a.trace;}""")

def play_smoke(page,other,slug,mobile):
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
        else:page.keyboard.press("Shift+ArrowRight")
        assert page.locator("#position").inner_text()!=before
    elif slug in ("quai-suspendu","tour-du-potier"):
        return exercise_continuous_controls(page,other,slug,mobile)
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



def solve_static_level(page,slug,i,mobile):
    """Use only the read-only rules or visible clues to choose real UI input."""
    tapid=lambda id:tap(page,page.locator("#"+id),mobile)
    next_button=page.locator("#next")
    if slug in ("passages-divisibles","pyramide-des-ecarts"):
        key="PassagesDivisiblesRules" if slug.startswith("passages") else "PyramideEcartsRules"
        moves=page.evaluate("([key,i])=>window[key].solve(window[key].LEVELS[i])[0]",[key,i])
        for pos,v in enumerate(moves):
            tap(page,page.locator("#bank button").filter(has_text=__import__("re").compile("^"+str(v)+"$")).first,mobile)
            tap(page,page.locator("#board .slots button").nth(pos),mobile)
        tapid("check")
    elif slug=="boucle-du-robot":
        moves=page.evaluate("i=>{const r=window.BoucleRobotRules;return r.solve(r.LEVELS[i])[0]}",i)
        for d in moves:tapid(d)
        tapid("check")
    elif slug=="tri-des-wagons":
        moves=page.evaluate("i=>{const r=window.TriWagonsRules;return r.solve(r.LEVELS[i])[0]}",i)
        for d in moves:tapid(d)
    elif slug=="lanternes-du-ravin":
        plan=page.evaluate("i=>{const r=window.RavinRules;return r.solve(r.LEVELS[i],r.initial()).plan}",i)
        names=["Ari","Bela","Célia","Dany","Éli","Flore","Gabin","Hana"]
        import re
        for crew in plan:
            for j in crew:
                tap(page,page.get_by_role("button",name=re.compile("^"+names[j]+r" \(")),mobile)
            tapid("cross")
    elif slug=="tissage-des-rubans":
        moves=page.evaluate("i=>{const r=window.TissageRubansRules,l=r.LEVELS[i];return r.solve(l,r.fresh(l),1)[0]}",i)
        for j,path in enumerate(moves):
            tap(page,page.locator("#ribbons button").nth(j),mobile)
            for cell in path[1:]:tap(page,page.locator("#board button").nth(cell),mobile)
    elif slug=="dalles-du-givre":
        moves=page.evaluate("i=>{const r=window.GivreRules;return r.solve(r.LEVELS[i])}",i)
        for d in moves:tapid(d)
    elif slug=="monnaie-du-comptoir":
        values,quantities=page.evaluate("i=>{const r=window.MonnaieComptoirRules,l=r.LEVELS[i];return [l.values,r.optimum(l).solutions[0]]}",i)
        for v,q in zip(values,quantities):
            for _ in range(q):tap(page,page.get_by_role("button",name=f"Ajouter une pièce de {v} éclats",exact=True),mobile)
    elif slug in ("malles-du-depart","vigies-du-marche"):
        key="MallesRules" if slug.startswith("malles") else "VigiesRules"
        moves=page.evaluate("([key,i])=>window[key].OPTIMA[i].picks",[key,i])
        for j in moves:tap(page,page.locator(f'#board button[data-index="{j}"]'),mobile)
    elif slug=="vitraux-fragmentes":
        index=page.evaluate("""() => {
          const values=e=>[...e.querySelectorAll('.cell')].map(c=>c.dataset.symbol);
          const a=values(document.querySelector('#view-a')),b=values(document.querySelector('#view-b'));
          const choices=[...document.querySelectorAll('#choices button')];
          const matches=choices.map((e,i)=>({i,ok:values(e).every((v,k)=>(a[k]==='masked'||a[k]===v)&&(b[k]==='masked'||b[k]===v))})).filter(x=>x.ok);
          if(matches.length!==1)throw Error('Visible windows do not give unique choice');
          return matches[0].i;
        }""")
        tap(page,page.locator("#choices button").nth(index),mobile);tapid("validate")
        expect(next_button).to_be_focused()
        assert int(page.locator("#score").inner_text().split(" /")[0])==100*(i+1)
        return next_button
    elif slug=="point-de-fuite":
        target,W,H=page.evaluate("i=>[window.PointDeFuite.levels[i].target,window.PointDeFuite.W,window.PointDeFuite.H]",i)
        canvas=page.locator("#scene");box=canvas.bounding_box()
        pos={"x":target[0]*box["width"]/W,"y":target[1]*box["height"]/H}
        if mobile:canvas.tap(position=pos)
        else:canvas.click(position=pos)
        tapid("validate");expect(next_button).to_be_focused()
        assert int(page.locator("#score").inner_text().split(" /")[0])>=95*(i+1)
        return next_button
    else:
        raise AssertionError("Missing complete-play adapter: "+slug)
    if slug in ("passages-divisibles","pyramide-des-ecarts","boucle-du-robot","tri-des-wagons","lanternes-du-ravin","tissage-des-rubans","dalles-du-givre","monnaie-du-comptoir"):
        expect(page.locator("#info")).to_have_attribute("data-outcome","won")
    focus=page.locator("#reset" if i==5 else "#next")
    expect(focus).to_be_focused()
    if i<5:expect(next_button).to_be_visible()
    else:expect(next_button).to_be_hidden()
    return focus


def finish_flash_level(page,mobile):
    page.locator("#duration").select_option(index=2)
    for _ in range(3):
        tap(page,page.locator("#start"),mobile)
        target=page.locator("#board button[data-flash=true]")
        expect(target).to_have_count(1)
        idx=target.get_attribute("data-index");picked=page.locator(f'#board button[data-index="{idx}"]')
        expect(picked).to_be_enabled(timeout=4000)
        tap(page,picked,mobile)
        expect(picked).to_have_attribute("data-state","found")
    expect(page.locator("#progress")).to_have_text("3 / 3")
    return page.locator("#next") if page.locator("#next").is_visible() else page.locator("#reset")


def finish_instant_level(page,mobile):
    # Real rAF timing, slow user-selectable speed and real button presses.
    page.locator("#speed").select_option("3600")
    for trial in range(12):
        if page.locator("#progress").inner_text()=="3 / 3":break
        tap(page,page.locator("#start"),mobile)
        page.wait_for_function("""() => {
          const p=Number(document.querySelector('#track').dataset.position);
          const z=document.querySelector('#zone');
          const start=parseFloat(z.style.left),width=parseFloat(z.style.width);
          return Math.abs(p-(start+width/2))<Math.max(1,width*.18);
        }""",timeout=5000)
        tap(page,page.locator("#start"),mobile)
    expect(page.locator("#progress")).to_have_text("3 / 3")
    return page.locator("#next") if page.locator("#next").is_visible() else page.locator("#reset")


def track_real_time(page,slug,mobile):
    """Read the actual rendered controls/canvas and drive native keyboard input."""
    import time
    if slug=="tour-du-potier":
        page.locator("#speed").select_option("slow")
    tap(page,page.locator("#play"),mobile)
    active=set()
    def choose(keys):
        nonlocal active
        want=set(keys)
        for k in active-want:page.keyboard.up(k)
        for k in want-active:page.keyboard.down(k)
        active=want
    try:
        until=time.monotonic()+25
        while not page.locator("#next").is_visible() and time.monotonic()<until:
            if slug=="tour-du-potier":
                goal,radius=page.evaluate("()=>[Number(document.querySelector('#target').textContent),Number(document.querySelector('#radius').textContent)]")
                diff=goal-radius
                choose(["ArrowRight"] if diff>1 else ["ArrowLeft"] if diff< -1 else [])
            else:
                # The support bar and end cap have distinct flat colors.
                # Scan their actual canvas pixels, not private game state.
                differences=page.evaluate("""() => {
                  const cx=document.querySelector('#scene').getContext('2d');
                  function ys(x,colors){const a=cx.getImageData(x,85,1,242).data,out=[];for(let i=0;i<242;i++){
                     const p=Array.from(a.slice(i*4,i*4+3));if(colors.some(c=>c.every((v,k)=>p[k]===v)))out.push(i+85);
                  }return out;}
                  return [0,1].map(i=>{
                    const t=ys(i===0?110:530,[[255,206,119],[147,231,174]]);
                    const p=ys(i===0?160:480,[[255,207,57],[170,244,181]]);
                    if(!t.length||!p.length)return null;
                    return Math.min(...t)-(Math.min(...p)+Math.max(...p))/2;
                  });
                }""")
                keys=[]
                for idx,diff in enumerate(differences):
                    if diff is not None and abs(diff)>3:keys.append((("1","2"),("ArrowUp","ArrowDown"))[idx][1 if diff>0 else 0])
                choose(keys)
            page.wait_for_timeout(35)
        expect(page.locator("#next")).to_be_visible(timeout=1000)
        expect(page.locator("#next")).to_be_focused()
        if slug=="quai-suspendu":
            assert float(page.locator("#hold").evaluate("e=>e.value"))>=.999
        else:
            assert int(page.locator("#status").inner_text().split(" : ")[1].split(" /")[0])>=85
    finally:
        choose([])
    return page.locator("#next")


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
    issues=[];probe={"mode":"not-reached","checked":0};lifecycle=None
    try:
        # Same verified synthetic guest session, actual start route for each title.
        response=page.goto(base+"/start/"+slug,wait_until="load")
        assert response.status==200 and urlsplit(page.url).path==path,(slug,page.url,response.status)
        expect(page.locator("main h1")).to_have_text(manifest["title"])
        expect(page.locator('script[src^="/static/js/studio-theme.js?"]')).to_have_count(1)
        for name,pin in manifest["files"].items():
            if name=="index.html":continue
            assert name in responses and responses[name].status==200 and hashlib.sha256(responses[name].body()).hexdigest()==pin,(slug,name)
        probe,probe_issues=probe_native_levels(page,width);issues.extend(probe_issues)
        geo,entry_issues=layout(page,theme,width);issues.extend(entry_issues)
        # Native keyboard focus indicator, not a class or style injected by QA.
        back=page.get_by_role("link",name="Retour aux jeux",exact=True)
        page.keyboard.press("Tab");back.focus();expect(back).to_be_focused()
        if not back.evaluate("e=>e.matches(':focus-visible')&&getComputedStyle(e).outlineStyle!=='none'"):
            issues.append("return navigation lacks visible keyboard focus")
        capture(page,slug,width,height,theme,"entry",rows)
        page.bring_to_front()
        lifecycle=play_smoke(page,other,slug,mobile)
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
        else:
            reset_id="restart" if slug in ("quai-suspendu","point-de-fuite") else "replay" if slug in ("tour-du-potier","vitraux-fragmentes") else "reset"
            tap(page,page.locator("#"+reset_id),mobile)
            def finish(i):
                if slug=="eclat-repere":return finish_flash_level(page,mobile)
                if slug=="juste-instant":return finish_instant_level(page,mobile)
                if slug in ("quai-suspendu","tour-du-potier"):return track_real_time(page,slug,mobile)
                return solve_static_level(page,slug,i,mobile)
            focus=finish(0)
            expect(focus).to_be_focused()
            issues.extend(layout(page,theme,width)[1])
            capture(page,slug,width,height,theme,"won",rows)
            if width==1280 and theme=="light":
                for i in range(1,6):
                    tap(page,focus,mobile)
                    focus=finish(i);expect(focus).to_be_focused()
                if slug in ("quai-suspendu","point-de-fuite","tour-du-potier","vitraux-fragmentes"):
                    tap(page,focus,mobile);expect(page.locator("#"+reset_id)).to_be_focused()
                tap(page,page.locator("#"+reset_id),mobile)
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
    return list(dict.fromkeys(issues)),probe,lifecycle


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
                                issues,probe,lifecycle=run_case(page,other,base,slug,theme,width,height,rows)
                                cases.append(dict(slug=slug,viewport=[width,height],theme=theme,issues=issues,level_probe=probe,native_lifecycle=lifecycle))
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

"""Actual integrated WSGI/browser proof, no live data and no external network."""
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import tempfile
from threading import Thread
from urllib.parse import quote

from playwright.sync_api import expect, sync_playwright
from werkzeug.serving import make_server
from sandboxed_chromium import launch
from studio_game_navigation_browser import enter_guest
from leviers_en_equilibre_browser import SOLUTIONS as LEVERS
from duel_des_blasons_browser import WINS
from recto_verso_des_sommes_browser import SOLUTIONS as SUMS
from phares_en_veille_browser import SOLUTIONS as LIGHTS

GAMES = {
    "leviers-en-equilibre": "Leviers en équilibre",
    "duel-des-blasons": "Duel des blasons",
    "recto-verso-des-sommes": "Recto-verso des sommes",
    "phares-en-veille": "Phares en veille",
}
SIZES = ((320,700),(390,844),(430,932),(844,390),(1280,900))
OUTPUT = Path("/tmp/playbed-four-proof")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def screenshot(page, name, rows, width, height, theme, slug, state, *, cover=None):
    target = OUTPUT / (name + ".png")
    assert not target.exists()
    if cover is None:
        data = page.screenshot(path=str(target), full_page=True, animations="disabled")
    else:
        data = cover.screenshot(path=str(target), animations="disabled")
    assert data.startswith(b"\x89PNG\r\n\x1a\n")
    actual_width, actual_height = struct.unpack(">II", data[16:24])
    assert actual_width > 0 and actual_height > 0
    if cover is None:
        assert actual_width == width and actual_height >= height
    rows.append(dict(file=target.name, slug=slug, state=state, theme=theme,
                     viewport=[width,height], pixels=[actual_width,actual_height], sha256=digest(data)))


def assert_theme(page, theme, width, slug):
    expect(page.locator("html")).to_have_attribute("data-theme",theme)
    bg = "rgb(244, 244, 241)" if theme=="light" else "rgb(21, 22, 25)"
    assert page.evaluate("getComputedStyle(document.documentElement).backgroundColor") == bg
    assert page.evaluate("getComputedStyle(document.documentElement).colorScheme") == theme
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    nav=page.get_by_role("navigation",name="Navigation PlayBed")
    expect(nav).to_have_count(1)
    back=nav.get_by_role("link",name="Retour aux jeux",exact=True)
    expect(back).to_have_count(1)
    assert nav.evaluate("n=>n.getBoundingClientRect().bottom <= document.querySelector('main').getBoundingClientRect().top + .5")
    for item in page.locator("main button:visible,main select:visible,main summary:visible").all()+[back]:
        b=item.bounding_box()
        assert b and min(b["height"],b["width"])>=44-.01 and b["x"]>=-.5 and b["x"]+b["width"]<=width+.5,(slug,theme,width,b)
    if slug=="phares-en-veille":
        assert page.locator(".board>*").evaluate_all("els=>els.every(e=>Math.min(e.getBoundingClientRect().width,e.getBoundingClientRect().height)>=44-.01)")
    primary=page.locator("#play" if slug=="duel-des-blasons" else "#check")
    assert primary.evaluate("e=>getComputedStyle(e).backgroundColor")=="rgb(255, 207, 57)"


def focus_contrast(page):
    focus=page.locator("#level")
    expect(focus).to_be_focused()
    actual=focus.evaluate("""e=>{const s=getComputedStyle(e); return {
      visible:e.matches(':focus-visible'),outline:s.outlineStyle,width:parseFloat(s.outlineWidth),
      ring:s.outlineColor,background:s.backgroundColor
    }}""")
    assert actual["visible"] and actual["outline"]!="none" and actual["width"]>=3,actual
    def lum(rgb):
        v=[int(x)/255 for x in rgb.removeprefix("rgb(").removesuffix(")").split(",")]
        return sum((x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4)*c for x,c in zip(v,(.2126,.7152,.0722)))
    lo,hi=sorted((lum(actual["ring"]),lum(actual["background"])))
    assert (hi+.05)/(lo+.05)>=3,actual


def snap(page):
    return page.evaluate("""() => ({
      text: document.querySelector('main').innerText,
      controls: [...document.querySelectorAll('main button,main select')].map(e=>{
        const r=e.getBoundingClientRect();
        return [e.id,e.value,e.disabled,e.hidden,e.getAttribute('aria-pressed'),JSON.stringify(e.dataset),r.width,r.height];
      }),
      focus:[document.activeElement.id,JSON.stringify(document.activeElement.dataset)]
    })""")


def keyboard_action(page, locator):
    page.keyboard.press("Tab")
    locator.focus()
    expect(locator).to_be_focused()
    assert locator.evaluate("e=>e.matches(':focus-visible') && getComputedStyle(e).outlineStyle !== 'none'")
    page.keyboard.press("Enter")


def actions(page, slug):
    # Return a legal sequence of native interactions leading to a win.
    if slug=="leviers-en-equilibre":
        page.locator("#level").select_option("5")
        todo=[]
        for row, solution in enumerate(LEVERS[5]):
            for slot,value in enumerate(solution):
                target=page.locator(f'[data-row="{row}"][data-slot="{slot}"]')
                if target.get_attribute("data-fixed")!="true":
                    todo.append((page.locator(f'[data-mass="{value}"]'),target))
        return todo
    if slug=="duel-des-blasons":
        page.locator("#level").select_option("0")
        return [(page.locator(f'[data-card="{card}"]'),page.locator("#play")) for card in WINS[0]]
    if slug=="recto-verso-des-sommes":
        page.locator("#level").select_option("5")
        todo=[]
        for i,card in enumerate(page.locator(".tile").all()):
            desired=(SUMS[5]>>i)&1
            if int(card.get_attribute("data-face"))!=desired:
                assert card.get_attribute("data-fixed")=="false"
                todo.append((card,None))
        return todo
    page.locator("#level").select_option("5")
    return [(tile,None) for i,tile in enumerate(page.locator(".tile").all()) if (LIGHTS[5]>>i)&1]


def execute(page, pair, width, keyboard=False):
    first,second=pair
    expect(first).to_be_enabled()
    if keyboard: keyboard_action(page,first)
    elif width<700: first.tap()
    else: first.click()
    if second is not None:
        expect(second).to_be_enabled()
        if width<700: second.tap()
        else: second.click()


def set_theme(tab, theme):
    current=tab.locator("html").get_attribute("data-theme")
    if current!=theme:
        tab.locator("#themeToggle").click()
    elif tab.evaluate('localStorage.getItem("playbed-theme")')!=theme:
        tab.locator("#themeToggle").click()
        tab.locator("#themeToggle").click()
    expect(tab.locator("html")).to_have_attribute("data-theme",theme)
    assert tab.evaluate('localStorage.getItem("playbed-theme")')==theme


def game(page,other,base,slug,theme,width,height,rows):
    title=GAMES[slug]
    set_theme(other,theme)
    path=f"/arcade/originals/{slug}/"
    response=page.goto(base+path)
    assert response.status==200 and "nonce-" in response.headers["content-security-policy"]
    expect(page.get_by_role("heading",name=title)).to_be_visible()
    expect(page.locator('script[src^="/static/js/studio-theme.js?"]')).to_have_count(1)
    expect(page.locator(".pb-game-launch")).to_have_count(0)
    todo=actions(page,slug)
    assert len(todo)>=2
    assert_theme(page,theme,width,slug)
    prefix=f"{slug}-{width}x{height}-{theme}"
    page.evaluate("window.scrollTo(0,0)")
    screenshot(page,prefix+"-entry",rows,width,height,theme,slug,"entry")
    execute(page,todo[0],width,True)
    expect(page.locator("#info")).to_have_attribute("data-outcome","playing")
    # Use focus on a stable control; verify that the real storage event changes
    # only the palette, not the game state, focus or control dimensions.
    page.keyboard.press("Tab")
    page.locator("#level").focus()
    focus_contrast(page)
    before=snap(page)
    inverse="dark" if theme=="light" else "light"
    set_theme(other,inverse)
    assert_theme(page,inverse,width,slug)
    focus_contrast(page)
    assert snap(page)==before,(slug,width,"state lost on theme switch")
    set_theme(other,theme)
    assert_theme(page,theme,width,slug)
    focus_contrast(page)
    assert snap(page)==before,(slug,width,"state lost reversing theme switch")
    screenshot(page,prefix+"-playing",rows,width,height,theme,slug,"playing")
    for pair in todo[1:]:
        execute(page,pair,width)
    if slug!="duel-des-blasons":
        page.locator("#check").click()
    expect(page.locator("#info")).to_have_attribute("data-outcome","won")
    expect(page.locator("#next" if slug=="duel-des-blasons" else "#reset")).to_be_focused()
    assert_theme(page,theme,width,slug)
    screenshot(page,prefix+"-won",rows,width,height,theme,slug,"won")
    page.locator("#reset").click()
    expect(page.locator("#info")).to_have_attribute("data-outcome","playing")


def main():
    OUTPUT.mkdir(mode=0o700,exist_ok=False)
    rows=[]
    sha=subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip()
    event_path=os.getenv("GITHUB_EVENT_PATH")
    event=json.loads(Path(event_path).read_text()) if event_path else {}
    candidate=event.get("pull_request",{}).get("head",{}).get("sha",sha)
    tree=subprocess.check_output(["git","rev-parse","HEAD^{tree}"],text=True).strip()
    with tempfile.TemporaryDirectory() as folder, sync_playwright() as pw:
        os.environ.update(PLAYBED_SQLITE_PATH=str(Path(folder)/"four.db"),DATABASE_URL="",
                          SECRET_KEY="four-studio-visual-fixture-only",SESSION_COOKIE_SECURE="0")
        from wsgi import app
        server=make_server("127.0.0.1",0,app,threaded=True)
        worker=Thread(target=server.serve_forever,daemon=True);worker.start()
        base=f"http://127.0.0.1:{server.server_port}"
        try:
            browser=launch(pw)
            try:
                seed=browser.new_context(reduced_motion="reduce")
                seed.route("**/*",lambda r:r.continue_() if r.request.url.startswith(base+"/") else r.abort())
                enter_guest(seed.new_page(),base,next(iter(GAMES)),"fourvisualqa")
                auth=seed.storage_state()
                seed.close()
                for width,height in SIZES:
                    for theme in ("light","dark"):
                        ctx=browser.new_context(storage_state=auth,viewport={"width":width,"height":height},
                            color_scheme="dark" if theme=="light" else "light",has_touch=width<700,
                            is_mobile=width<700,reduced_motion="reduce",service_workers="block")
                        errors=[]
                        ctx.route("**/*",lambda r:r.continue_() if r.request.url.startswith(base+"/") else r.abort())
                        page,other=ctx.new_page(),ctx.new_page()
                        for tab in (page,other):
                            tab.on("pageerror",lambda e: errors.append(str(e)))
                            tab.on("console",lambda m:errors.append(m.text) if m.type=="error" else None)
                        try:
                            other.goto(base+"/jeux")
                            for slug,title in GAMES.items():
                                game(page,other,base,slug,theme,width,height,rows)
                                if width==390:
                                    other.goto(base+"/jeux?q="+quote(title))
                                    set_theme(other,theme)
                                    card=other.locator(f'[data-game-slug="{slug}"] .game-cover-art')
                                    expect(card).to_have_count(1)
                                    screenshot(other,f"{slug}-{theme}-cover",rows,width,height,theme,slug,"cover",cover=card)
                            assert not errors,errors
                        finally:
                            ctx.close()
            finally:
                browser.close()
        finally:
            server.shutdown();worker.join(timeout=3);server.server_close()
    assert len(rows)==128
    (OUTPUT/"manifest.json").write_text(json.dumps(dict(checkout_commit=sha,candidate_commit=candidate,tree=tree,count=len(rows),images=rows),
                                                 ensure_ascii=False,indent=2)+"\n")
    print("120 genuine gameplay PNGs + 8 covers, manifest hashes and source tree",tree)


if __name__=="__main__":
    main()

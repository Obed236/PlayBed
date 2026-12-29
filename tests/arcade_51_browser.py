"""Integrated browser checks for fourteen action and sports arcade games.

Run against an isolated SQLite database:
    PYTHONPATH=. python tests/arcade_51_browser.py
Set CHROMIUM_PATH to use a locally installed Chromium instead of Playwright's.
"""
import os
from pathlib import Path
import tempfile
from threading import Thread

from playwright.sync_api import sync_playwright, expect
from werkzeug.serving import make_server
from sandboxed_chromium import launch


GROUPS = {
    "action": ("snake", "casse-briques"),
    "more": ("pong", "blocs"),
    "sports": ("basket", "air-hockey", "runner", "mini-golf"),
    "sport-classic": ("bowling", "flechettes", "penalty", "billard", "course-auto", "slalom"),
}


def local_multi_touch(page, canvas, ppm, paddle_colors, y_values):
    """Place two independent touch contacts and verify actual rendered mallets."""
    bb = canvas.bounding_box()
    assert bb
    cdp = page.context.new_cdp_session(page)
    cdp.send("Input.dispatchTouchEvent", {
        "type": "touchStart",
        "touchPoints": [
            {"x": bb["x"] + bb["width"] * .2, "y": bb["y"] + bb["height"] * .2, "id": 1},
            {"x": bb["x"] + bb["width"] * .8, "y": bb["y"] + bb["height"] * .8, "id": 2},
        ],
    })
    page.wait_for_function(
        """([id,colors,ys]) => {
          const c = document.getElementById(id).getContext('2d');
          return [80,320].every((x,i) => {
            const rgba=Array.from(c.getImageData(x,ys[i],1,1).data).slice(0,3);
            return rgba.every((v,n)=>v===colors[i][n]);
          });
        }""",
        arg=[ppm, paddle_colors, y_values], timeout=4000,
    )
    cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
    cdp.detach()


def play_more(page, slug):
    if slug == "pong":
        page.locator('[data-difficulty="hard"]').tap()
        expect(page.locator('[data-difficulty="hard"]')).to_have_attribute("aria-pressed", "true")
        page.locator('[data-mode="local"]').tap()
        expect(page.locator("#maDifficulty")).to_be_hidden()
        page.locator("#maStart").tap()
        local_multi_touch(page, page.locator("#maCanvas"), "maCanvas",
                          [[255, 152, 112], [189, 247, 100]], [30,469])
        page.keyboard.down("d")
        page.keyboard.down("ArrowLeft")
        try:
            page.wait_for_function(
                """() => {
                  const cx=document.getElementById('maCanvas').getContext('2d');
                  return cx.getImageData(140,30,1,1).data[0]===255 &&
                         cx.getImageData(260,469,1,1).data[0]===189;
                }""", timeout=2500)
        finally:
            page.keyboard.up("d")
            page.keyboard.up("ArrowLeft")
    else:
        page.locator("#maStart").tap()
        for action in ("rotate","left","drop","right","down","drop"):
            page.locator(f'[data-action="{action}"]').tap()
        assert int(page.locator("#maScore").inner_text()) > 30
        assert int(page.locator("#maBest").inner_text()) >= int(page.locator("#maScore").inner_text())
    return "ma"


def play_sports(page, slug):
    if slug == "air-hockey":
        page.locator('[data-difficulty="hard"]').tap()
        expect(page.locator('[data-difficulty="hard"]')).to_have_attribute("aria-pressed","true")
        page.locator('[data-mode="local"]').tap()
        expect(page.locator("#saDifficulty")).to_be_hidden()
    page.locator("#saStart").tap()
    if slug == "air-hockey":
        local_multi_touch(page, page.locator("#saCanvas"), "saCanvas",
                          [[189,103,75],[117,173,67]], [100,400])
        # Reproduce a neutral recovery with genuine native play and natural
        # deceleration. Corner-specific forced fixtures are covered separately
        # by sports_arcade_logic.cjs; this is the actual DOM/canvas announcement.
        page.locator("#saReset").tap()
        page.locator("#saStart").tap()
        canvas = page.locator("#saCanvas")
        bb=canvas.bounding_box()
        assert bb
        page.touchscreen.tap(bb["x"]+bb["width"]*.2,bb["y"]+bb["height"]*.2)
        status=page.locator("#saStatus")
        expect(status).to_have_text("Palet remis en jeu.",timeout=30000)
        page.wait_for_function("""() => {
            const ctx=document.getElementById('saCanvas').getContext('2d');
            const px=ctx.getImageData(100,190,1,1).data;
            return px[0]===13&&px[1]===25&&px[2]===32;
        }""",timeout=500)
        expect(page.locator("#saStat1")).to_have_text("0")
        expect(page.locator("#saStat3")).to_have_text("0")
        expect(status).to_have_text("",timeout=2500)
        expect(page.locator("#saOverlay")).to_be_hidden()
        expect(page.locator('[data-mode="local"]')).to_have_attribute("aria-pressed","true")
    elif slug == "basket":
        page.locator("#saAngle").fill("-75")
        page.locator("#saPower").fill("73")
        page.locator("#saShoot").tap()
        expect(page.locator("#saShoot")).to_be_disabled()
        expect(page.locator("#saStat1")).to_have_text("1", timeout=5000)
        expect(page.locator("#saShoot")).to_be_enabled(timeout=5000)
        expect(page.locator("#saStat2")).to_have_text("1/10")
    elif slug == "runner":
        page.locator("#saJump").tap()
        page.wait_for_function(
            "() => parseInt(document.getElementById('saStat1').textContent, 10)>0",
            timeout=2500)
    else:
        page.locator("#saAngle").fill("-50")
        page.locator("#saPower").fill("65")
        page.locator("#saShoot").tap()
        expect(page.locator("#saStat2")).to_have_text("1")
        expect(page.locator("#saShoot")).to_be_disabled()
    return "sa"


def play_classic(page, slug):
    if slug in ("penalty","billard"):
        page.locator('[data-mode="local"]').tap()
    page.locator("#scStart").tap()
    if slug == "bowling":
        page.locator("#scShoot").tap()
        expect(page.locator("#scShoot")).to_be_disabled()
        expect(page.locator("#scShoot")).to_be_enabled(timeout=6000)
    elif slug == "flechettes":
        page.locator("#scThrow").tap()
        expect(page.locator("#scStat2")).to_have_text("1")
        assert int(page.locator("#scStat1").inner_text()) < 501
    elif slug == "penalty":
        page.locator('[data-zone="0"]').tap()
        expect(page.locator("#scTitle")).to_have_text("Au gardien")
        page.locator("#scStart").tap()
        page.locator('[data-zone="2"]').tap()
        expect(page.locator("#scStat1")).to_have_text("1")
        expect(page.locator('[data-zone="0"]')).to_be_enabled(timeout=4000)
    elif slug == "billard":
        page.locator("#scShoot").tap()
        expect(page.locator("#scShoot")).to_be_disabled()
        # Verify the local turn eventually passes or retains control after settling.
        expect(page.locator("#scShoot")).to_be_enabled(timeout=14000)
    else:
        bb=page.locator("#scCanvas").bounding_box()
        assert bb
        page.touchscreen.tap(bb["x"]+bb["width"]*.75, bb["y"]+bb["height"]*.75)
        expect(page.locator("#scStat2")).not_to_have_text("0.0 s", timeout=2500)
    return "sc"


def play_action(page, slug):
    page.locator("#aaStart").tap()
    if slug == "snake":
        page.locator('[data-dir="down"]').tap()
    else:
        page.locator("#aaLaunch").tap()
    return "aa"


def check_chrome(page, prefix, slug):
    # The display changes only; canvas backing dimensions and aspect remain
    # under the game engine. Portrait and landscape must retain usable controls.
    root = {"aa":"#arcadeAction", "ma":"#moreArcade", "sa":"#sportsArcade", "sc":"#sportClassic"}[prefix]
    for width,height in ((390,844),(320,568),(430,932),(568,320),(844,390),(932,430)):
        page.set_viewport_size({"width":width,"height":height})
        for theme in ("dark","light"):
            page.evaluate("theme => document.documentElement.dataset.theme = theme",theme)
            result=page.locator(root).evaluate(r"""root=>{
                const canvas=root.querySelector('canvas'), start=root.querySelector('[id$=Start]');
                const frame=canvas.parentElement.getBoundingClientRect(), begin=start.getBoundingClientRect();
                const controls=[...root.querySelectorAll('button,input[type=range]')].filter(el=>el.getClientRects().length>0);
                const lum=color=>color.match(/[\d.]+/g).slice(0,3).map(Number).map(v=>{v/=255;return v<=.04045?v/12.92:((v+.055)/1.055)**2.4}).reduce((sum,v,i)=>sum+v*[.2126,.7152,.0722][i],0);
                const style=getComputedStyle(start), f=lum(style.color), b=lum(style.backgroundColor);
                return {fits:document.documentElement.scrollWidth<=innerWidth,
                    targets:controls.every(el=>{const r=el.getBoundingClientRect();return r.height>=44&&r.width>=44&&r.left>=0&&r.right<=innerWidth+.5}),
                    startInside:begin.top>=frame.top-.5&&begin.bottom<=frame.bottom+.5&&begin.left>=frame.left-.5&&begin.right<=frame.right+.5,
                    primaryContrast:(Math.max(f,b)+.05)/(Math.min(f,b)+.05)>=4.5,
                    canvasSize:canvas.width>0&&canvas.height>0};
            }""")
            assert all(result.values()),(slug,width,height,theme,result)
    page.set_viewport_size({"width":390,"height":844})
    page.evaluate("document.documentElement.dataset.theme = 'dark'")


def check(browser, base):
    for group, slugs in GROUPS.items():
        for slug in slugs:
            context = browser.new_context(viewport={"width":390,"height":844},
                                          is_mobile=True,has_touch=True,service_workers="block")
            page=context.new_page()
            page.set_default_timeout(6000)
            page.route("**/*", lambda route: route.continue_()
                       if route.request.url.startswith(base+"/") else route.abort())
            errors=[]
            page.on("pageerror", lambda error: errors.append(str(error)))
            try:
                # The actual integrated start entry point must dispatch this title.
                result=page.goto(base+"/start/"+slug)
                assert result and result.status==200, slug
                assert page.url==base+f"/arcade/{group}/{slug}", (slug,page.url)
                prefix={"action":play_action,"more":play_more,"sports":play_sports,"sport-classic":play_classic}[group](page,slug)
                page.locator(f"#{prefix}Pause").tap()
                expect(page.locator(f"#{prefix}Title")).to_have_text("En pause")
                page.locator(f"#{prefix}Start").tap()
                expect(page.locator(f"#{prefix}Overlay")).to_be_hidden()
                page.locator(f"#{prefix}Reset").tap()
                expect(page.locator(f"#{prefix}Title")).to_have_text("Prêt à jouer ?")
                for width,height in ((390,844),(320,568)):
                    page.set_viewport_size({"width":width,"height":height})
                    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), (slug,width)
                check_chrome(page,prefix,slug)
                assert not errors, (slug,errors)
                print(slug+": OK",flush=True)
            finally:
                context.close()


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as temp, sync_playwright() as pw:
        os.environ.update(PLAYBED_SQLITE_PATH=str(Path(temp)/"arcade.db"), DATABASE_URL="",
                          SESSION_COOKIE_SECURE="0",SECRET_KEY="arcade-51-browser-tests-only")
        from wsgi import app
        from legacy_identity_fixture import legacy_game_scenarios
        _legacy_fixture = legacy_game_scenarios(app)
        _legacy_fixture.__enter__()
        server=make_server("127.0.0.1",0,app,threaded=True)
        thread=Thread(target=server.serve_forever,daemon=True)
        thread.start()
        try:
            browser=launch(pw, disable_gpu=True)
            try:
                check(browser,f"http://127.0.0.1:{server.server_port}")
            finally:
                browser.close()
        finally:
            server.shutdown()
            thread.join()
            server.server_close()
        print("14 jeux arcade : parcours mobiles et interactions OK")

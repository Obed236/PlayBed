"""Integrated browser checks for the twelve action and sports arcade games.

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


GROUPS = {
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
                prefix={"more":play_more,"sports":play_sports,"sport-classic":play_classic}[group](page,slug)
                page.locator(f"#{prefix}Pause").tap()
                expect(page.locator(f"#{prefix}Title")).to_have_text("En pause")
                page.locator(f"#{prefix}Start").tap()
                expect(page.locator(f"#{prefix}Overlay")).to_be_hidden()
                page.locator(f"#{prefix}Reset").tap()
                expect(page.locator(f"#{prefix}Title")).to_have_text("Prêt à jouer ?")
                for width,height in ((390,844),(320,568)):
                    page.set_viewport_size({"width":width,"height":height})
                    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), (slug,width)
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
            browser=pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"),
                                       args=["--no-sandbox","--disable-gpu"])
            try:
                check(browser,f"http://127.0.0.1:{server.server_port}")
            finally:
                browser.close()
        finally:
            server.shutdown()
            thread.join()
            server.server_close()
        print("12 jeux arcade : parcours mobiles et interactions OK")

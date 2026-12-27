"""Actual local browser QA of the compact historical game presentation."""
import os
from pathlib import Path
import tempfile
from threading import Thread
import re

from playwright.sync_api import sync_playwright, expect
from sandboxed_chromium import launch
from werkzeug.serving import make_server

GAMES = ("pom", "pendu", "vof", "quiz", "memory", "calcul", "melange", "suite", "pair", "chrono")
ALIAS = "compactbrowserqa"


def targets(shell, slug, width, theme):
    for control in shell.locator("a:visible,button:visible,input:visible,summary:visible").all():
        box = control.bounding_box()
        assert box and min(box["width"], box["height"]) >= 44-.01, (slug,width,theme,control.inner_text(),box)


def check(page, base, slug, width, theme):
    response = page.goto(base + "/start/" + slug, wait_until="load")
    assert response.status == 200, (slug,width,theme,response.status)
    expect(page.locator("html")).to_have_attribute("data-theme", theme)
    shell = page.locator(f'.play-shell[data-current-game="{slug}"]')
    expect(shell).to_be_visible()
    title = shell.locator(".play-title")
    expect(title.locator("h1")).to_have_count(1)
    expect(title.locator("strong")).to_have_text(ALIAS + " (invité)")
    expect(title.locator(".game-icon")).to_have_count(0)
    assert shell.evaluate("""el=>{
      const r=el.getBoundingClientRect();
      return r.left>=-.5 && r.right<=document.documentElement.clientWidth+.5 &&
        el.scrollWidth<=el.clientWidth+1;
    }"""), (slug,width,theme)
    back = shell.get_by_role("link",name="Tous les jeux",exact=False)
    expect(back).to_have_count(1)
    expect(back).to_have_attribute("href","/jeux")
    expect(shell.locator('[data-source="restart"]')).to_be_visible()
    options = shell.locator(".play-secondary-actions")
    assert not options.evaluate("n=>n.open")
    targets(shell,slug,width,theme)
    page.keyboard.press("Tab")
    back.focus()
    expect(back).to_be_focused()
    assert back.evaluate("""n=>n.matches(':focus-visible') &&
      getComputedStyle(n).outlineStyle!=='none' && parseFloat(getComputedStyle(n).outlineWidth)>=3""")
    options.locator("summary").tap()
    assert options.evaluate("n=>n.open")
    expect(options.get_by_role("link",name="Classement",exact=True)).to_have_attribute("href","/classement")
    expect(options.get_by_role("link",name="Créer un défi (compte requis)",exact=True)).to_be_visible()
    targets(shell,slug,width,theme)
    options.locator("summary").tap()
    assert not options.evaluate("n=>n.open")
    if slug == "memory":
        cards = shell.locator(".memory-card")
        expect(cards).to_have_count(16)
        cards.nth(0).tap()
        expect(cards.nth(0)).to_have_class(re.compile(r"revealed"))
        cards.nth(1).tap()
        expect(shell.locator("#memoryMoves")).to_have_text("1")
        # A match or mismatch are both legal. No fixed board or timing is injected.
        expect(shell.locator("#memoryGame")).to_be_visible()
        back.tap()
        page.wait_for_url(base+"/jeux")
    elif slug == "chrono":
        shell.get_by_role("button",name="STOP",exact=True).tap()
        expect(shell.locator(".pb-game-result")).to_have_attribute("data-outcome","complete")
        expect(shell.locator(".points-earned")).to_be_visible()
        expect(shell.get_by_role("link",name="Rattacher mes scores",exact=True)).to_be_visible()
        assert options.evaluate("n=>n.open")
        targets(shell,slug,width,theme)
        shell.locator('[data-source="restart"]').tap()
        expect(shell.get_by_role("button",name="STOP",exact=True)).to_be_visible()


def main():
    with tempfile.TemporaryDirectory() as folder:
        os.environ.update(PLAYBED_SQLITE_PATH=str(Path(folder)/"corevisual.db"),
                          DATABASE_URL="",SECRET_KEY="corevisual-browser-test",SESSION_COOKIE_SECURE="0")
        from app import app
        server=make_server("127.0.0.1",0,app,threaded=True)
        worker=Thread(target=server.serve_forever,daemon=True);worker.start()
        base=f"http://127.0.0.1:{server.server_port}"
        try:
            with sync_playwright() as pw:
                browser=launch(pw)
                try:
                    context=browser.new_context(viewport={"width":320,"height":844},
                                                is_mobile=True,has_touch=True,reduced_motion="reduce")
                    try:
                        page=context.new_page()
                        page.route("**/*",lambda route:route.continue_() if route.request.url.startswith(base+"/") else route.abort())
                        page.goto(base+"/start/pom")
                        form=page.locator('form[action="/compte/invite"][method="post"]')
                        form.locator('input[name="pseudo"]').fill(ALIAS)
                        form.get_by_role("button",name="Jouer en invité").click()
                        page.wait_for_url(base+"/play/pom")
                        for width in (320,390,430):
                            page.set_viewport_size({"width":width,"height":844})
                            for theme in ("dark","light"):
                                # Set only the existing visual preference, never
                                # game/session state; real main.js loads the theme.
                                page.evaluate("theme=>localStorage.setItem('playbed-theme',theme)",theme)
                                for slug in GAMES:
                                    check(page,base,slug,width,theme)
                                print(f"Core/extra presentation: 10 games, {width}px, {theme}.",flush=True)
                    finally:
                        context.close()
                finally:
                    browser.close()
        finally:
            server.shutdown();server.server_close();worker.join()


if __name__=="__main__":
    main()

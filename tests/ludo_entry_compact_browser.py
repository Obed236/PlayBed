"""Ludo entry only: real mode selection and submissions on a local fixture."""
import os
from pathlib import Path
import re
import tempfile
from threading import Thread

from playwright.sync_api import sync_playwright,expect
from sandboxed_chromium import launch
from guest_browser_onboarding import choose_guest_on_page
from werkzeug.serving import make_server


def enter(page,base,alias):
    page.route("**/*",lambda route:route.continue_() if route.request.url.startswith(base+"/") else route.abort())
    page.goto(base+"/ludo")
    choose_guest_on_page(page,base,"/ludo",alias)
    page.wait_for_url(base+"/ludo")


def choose(page,mode):
    page.locator(f'label[for="ludo-choice-{mode}"]').tap()
    expect(page.locator(f'#ludo-choice-{mode}')).to_be_checked()
    active=page.locator(f'[data-entry-panel="{mode}"]')
    expect(active).to_be_visible()
    for other in ("solo","local","online"):
        if other!=mode:
            expect(page.locator(f'[data-entry-panel="{other}"]')).to_be_hidden()
    if mode=="online":
        expect(page.locator("form.ludo-join")).to_be_visible()
    else:
        expect(page.locator("form.ludo-join")).to_be_hidden()
    return active


def layout(page,width,height,mode):
    shell=page.locator(".ludo-entry-shell")
    expect(shell.locator(".ludo-entry-identity")).to_have_count(1)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"),(width,mode)
    for control in shell.locator(".ludo-back,.ludo-entry-choice label,.ludo-card input:visible,.ludo-card button:visible").all():
        rect=control.bounding_box()
        assert rect and min(rect["width"],rect["height"])>=44-.01,(width,mode,rect)
        # No scrolling to choose a mode or to reach its creation control.
        if control.evaluate("n=>!!n.closest('.ludo-entry-choices') || !!n.closest('[data-entry-panel]')"):
            assert rect["y"]>=-.5 and rect["y"]+rect["height"]<=height+.5,(width,mode,rect)
    labels=shell.locator(".ludo-entry-choice label").all()
    assert len(labels)==3
    assert max(x.bounding_box()["y"]+x.bounding_box()["height"] for x in labels)<=height
    if mode=="online":
        # The join form is available directly below creation, not a second hero.
        assert shell.locator(".ludo-join").bounding_box()["y"]<height,(width,mode)


def run(browser,base,width,height):
    context=browser.new_context(viewport={"width":width,"height":height},is_mobile=True,has_touch=True,reduced_motion="reduce")
    other=browser.new_context(viewport={"width":width,"height":height},is_mobile=True,has_touch=True,reduced_motion="reduce")
    try:
        page=context.new_page()
        enter(page,base,f"ludonav{width}")
        expect(page.locator("#ludo-choice-solo")).to_be_checked()
        expect(page.locator("[data-ludo-resume]")).to_have_count(0)
        for theme in ("dark","light"):
            page.evaluate("theme=>localStorage.setItem('playbed-theme',theme)",theme)
            page.goto(base+"/ludo")
            expect(page.locator("html")).to_have_attribute("data-theme",theme)
            for mode in ("solo","local","online"):
                form=choose(page,mode)
                page.evaluate("scrollTo(0,0)")
                layout(page,width,height,mode)
                field=form.locator("[name=capacity]")
                for bad in ("1","5","2.5",""):
                    field.fill(bad)
                    assert not field.evaluate("e=>e.checkValidity()"),(width,mode,bad)
                field.fill("3")
                assert field.evaluate("e=>e.checkValidity()")
            radio=page.locator("#ludo-choice-online")
            page.keyboard.press("Tab")
            radio.focus()
            expect(radio).to_be_focused()
            assert page.locator('label[for="ludo-choice-online"]').evaluate(
                "n=>getComputedStyle(n).outlineStyle!=='none' && parseFloat(getComputedStyle(n).outlineWidth)>=3")
        # Submit each real mode, preserving the original capacity and routes.
        for mode in ("solo","local","online"):
            page.goto(base+"/ludo")
            form=choose(page,mode)
            form.locator("[name=capacity]").fill("3" if mode!="online" else "2")
            form.locator('button[type="submit"]').tap()
            page.wait_for_url(re.compile(r"/ludo/[A-HJ-NP-Z2-9]{8}$" if mode!="online" else r"/ludo/[0-9]{5}$"))
            state=page.request.get(page.url+"/state").json()
            assert state["mode"]==mode and state["capacity"]==(3 if mode!="online" else 2),(mode,state)
        room=page.url
        guest=other.new_page()
        enter(guest,base,f"ludojoin{width}")
        choose(guest,"online")
        field=guest.locator("form.ludo-join input[name=code]")
        field.fill("12abc");assert not field.evaluate("e=>e.checkValidity()")
        field.fill(room.rsplit("/",1)[1]);assert field.evaluate("e=>e.checkValidity()")
        guest.locator("form.ludo-join").get_by_role("button",name="Rejoindre").tap()
        guest.wait_for_url(room)
        assert len(page.request.get(room+"/state").json()["players"])==2
        print(f"Ludo entry {width}×{height}: three choices, both themes, all modes and join.",flush=True)
    finally:
        other.close();context.close()


def main():
    with tempfile.TemporaryDirectory() as folder:
        os.environ.update(PLAYBED_SQLITE_PATH=str(Path(folder)/"ludoentry.db"),DATABASE_URL="",
                          SECRET_KEY="ludo-entry-visual-test",SESSION_COOKIE_SECURE="0")
        from app import app
        server=make_server("127.0.0.1",0,app,threaded=True)
        worker=Thread(target=server.serve_forever,daemon=True);worker.start()
        base=f"http://127.0.0.1:{server.server_port}"
        try:
            with sync_playwright() as pw:
                browser=launch(pw)
                try:
                    for width,height in ((320,568),(390,844),(430,932)):
                        run(browser,base,width,height)
                finally:browser.close()
        finally:server.shutdown();server.server_close();worker.join()


if __name__=="__main__":main()

"""Sandboxed local Chromium: actual card controls, theme, geometry, focus."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import expect, sync_playwright
from sandboxed_chromium import launch

GAME=Path(__file__).resolve().parents[1]/"studio/games/recto-verso-des-sommes"
SOLUTIONS=(110,54,1389,46001,14235,61992)


class Handler(SimpleHTTPRequestHandler):
    def log_message(self,*_):
        pass
    def do_GET(self):
        if self.path=="/favicon.ico":
            self.send_response(204)
            self.end_headers()
        else:
            super().do_GET()


def layout(page,width):
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert page.evaluate("innerWidth")==width
    for control in page.locator("button:visible,select:visible,summary:visible").all():
        bounds=control.bounding_box()
        assert bounds and min(bounds["width"],bounds["height"])>=44,bounds
        assert bounds["x"]>=0 and bounds["x"]+bounds["width"]<=width+.5,bounds
    assert page.locator("#check").evaluate("e => getComputedStyle(e).backgroundColor")=="rgb(255, 207, 57)"


def theme(page,name):
    assert page.evaluate("getComputedStyle(document.documentElement).backgroundColor")==(
        "rgb(244, 244, 241)" if name=="light" else "rgb(21, 22, 25)")


def level(page,width,index):
    page.locator("#level").select_option(str(index))
    cards=page.locator(".tile")
    start=[int(c.get_attribute("data-face")) for c in cards.all()]
    before=page.locator("#progress").inner_text()
    page.locator("#hint").click()
    expect(page.locator("#progress")).to_have_text(before)
    assert [int(c.get_attribute("data-face")) for c in cards.all()]==start
    page.locator("#check").click()
    expect(page.locator("#info")).to_have_attribute("data-outcome","invalid")
    keyboard=True
    for j,c in enumerate(cards.all()):
        wanted=(SOLUTIONS[index]>>j)&1
        if c.get_attribute("data-fixed")=="true":
            expect(c).to_be_disabled()
            assert int(c.get_attribute("data-face"))==wanted
        elif int(c.get_attribute("data-face"))!=wanted:
            if keyboard:
                page.keyboard.press("Tab")
                c.focus();expect(c).to_be_focused()
                assert c.evaluate("e => getComputedStyle(e).outlineStyle")!="none"
                page.keyboard.press("Enter")
                keyboard=False
            elif width<700:
                c.tap()
            else:
                c.click()
            expect(c).to_have_attribute("data-face",str(wanted))
            layout(page,width)
    expect(page.locator("#progress")).to_have_text(
        f"{page.locator('.sum').count()} / {page.locator('.sum').count()}")
    page.locator("#check").click()
    expect(page.locator("#info")).to_have_attribute("data-outcome","won")
    expect(page.locator(".tile:enabled")).to_have_count(0)
    expect(page.locator("#next" if index<5 else "#reset")).to_be_focused()
    if index<5:
        page.keyboard.press("Control+z")
        expect(page.locator("#check")).to_be_focused()
    else:
        page.locator("#undo").click()
    expect(page.locator("#check")).to_be_enabled()
    expect(page.locator("#next")).to_be_hidden()
    page.locator("#reset").click()
    assert [int(c.get_attribute("data-face")) for c in cards.all()]==start
    layout(page,width)


def case(browser,base,width,height,color):
    page=browser.new_page(viewport={"width":width,"height":height},color_scheme=color,
                          has_touch=width<700,is_mobile=width<700,reduced_motion="reduce")
    errors,requests=[],[]
    page.on("pageerror",lambda e: errors.append(str(e)))
    page.on("console",lambda m: errors.append(m.text) if m.type=="error" else None)
    page.on("request",lambda r:requests.append(r.url))
    page.route("**/*",lambda route:route.continue_() if route.request.url.startswith(base+"/") else route.abort())
    try:
        page.goto(base+"/")
        expect(page.get_by_role("heading",name="Recto-verso des sommes")).to_be_visible()
        theme(page,color);layout(page,width)
        other="dark" if color=="light" else "light"
        page.evaluate("(t)=>document.documentElement.dataset.theme=t",other)
        theme(page,other);layout(page,width)
        page.evaluate("delete document.documentElement.dataset.theme")
        theme(page,color)
        for i in (range(6) if width==320 and color=="dark" else (0,5)):
            level(page,width,i)
        page.get_by_text("Règles et commandes",exact=True).click()
        expect(page.get_by_text("Une carte possède deux valeurs",exact=False)).to_be_visible()
        layout(page,width)
        assert not errors,errors
        assert requests and all(u.startswith(base+"/") for u in requests)
        print(width,height,color,"OK")
    finally:
        page.context.close()


if __name__=="__main__":
    server=ThreadingHTTPServer(("127.0.0.1",0),partial(Handler,directory=GAME))
    worker=Thread(target=server.serve_forever,daemon=True);worker.start()
    try:
        with sync_playwright() as pw:
            browser=launch(pw)
            try:
                base=f"http://127.0.0.1:{server.server_port}"
                for width,height in ((320,700),(390,844),(430,932),(844,390),(1280,900)):
                    for color in ("light","dark"):
                        case(browser,base,width,height,color)
            finally:
                browser.close()
    finally:
        server.shutdown();worker.join();server.server_close()

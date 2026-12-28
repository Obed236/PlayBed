"""Real sandboxed Chromium on local candidate only; no external resources."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import expect, sync_playwright
from sandboxed_chromium import launch

GAME=Path(__file__).resolve().parents[1]/"studio/games/phares-en-veille"
SOLUTIONS=(718,1508,14904,8866,120602,151893)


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
    for control in page.locator("button:not(.tile):visible,select:visible,summary:visible").all():
        bounds=control.bounding_box()
        assert bounds and min(bounds["width"],bounds["height"])>=44,bounds
        assert bounds["x"]>=0 and bounds["x"]+bounds["width"]<=width+.5,bounds
    # Every grid cell must retain a 44 px target, even on a 320 px viewport.
    all_boxes=page.locator(".board > *").evaluate_all(
        "els=>els.map(e=>{const r=e.getBoundingClientRect();return [r.x,r.y,r.width,r.height]})")
    for x,y,w,h in all_boxes:
        assert min(w,h)>=44 and x>=0 and x+w<=width+.5,(x,y,w,h)
    assert page.locator("#check").evaluate("e => getComputedStyle(e).backgroundColor")=="rgb(255, 207, 57)"


def theme(page,name):
    assert page.evaluate("getComputedStyle(document.documentElement).backgroundColor")==(
        "rgb(244, 244, 241)" if name=="light" else "rgb(21, 22, 25)")


def solve_level(page,width,i):
    page.locator("#level").select_option(str(i))
    tiles=page.locator(".tile")
    count=tiles.count()
    expect(page.locator("#progress")).to_have_text(f"0 / {count}")
    page.locator("#hint").click()
    expect(page.locator("#progress")).to_have_text(f"0 / {count}")
    page.locator("#check").click()
    expect(page.locator("#info")).to_have_attribute("data-outcome","invalid")
    if i==0:
        a,b=tiles.nth(0),tiles.nth(1)
        a.click();b.click()
        expect(a).to_have_attribute("data-conflict","true")
        expect(b).to_have_attribute("data-conflict","true")
        page.locator("#check").click()
        expect(page.locator("#info")).to_contain_text("Deux phares se voient")
        a.click();expect(a).to_have_attribute("data-mark","true")
        a.click();expect(a).to_have_attribute("data-mark","false")
        page.locator("#reset").click()
    keyboard=True
    for j in range(count):
        if not (SOLUTIONS[i]>>j)&1:
            continue
        tile=tiles.nth(j)
        if keyboard:
            page.keyboard.press("Tab")
            tile.focus();expect(tile).to_be_focused()
            assert tile.evaluate("e => getComputedStyle(e).outlineStyle")!="none"
            page.keyboard.press("Enter");keyboard=False
        elif width<700:
            tile.tap()
        else:
            tile.click()
        expect(tile).to_have_attribute("data-lamp","true")
        layout(page,width)
    expect(page.locator("#progress")).to_have_text(f"{count} / {count}")
    expect(page.locator('[data-conflict="true"]')).to_have_count(0)
    page.locator("#check").click()
    expect(page.locator("#info")).to_have_attribute("data-outcome","won")
    expect(page.locator(".tile:enabled")).to_have_count(0)
    expect(page.locator("#next" if i<5 else "#reset")).to_be_focused()
    if i<5:
        page.keyboard.press("Control+z")
        expect(page.locator("#check")).to_be_focused()
    else:
        page.locator("#undo").click()
    expect(page.locator("#check")).to_be_enabled()
    page.locator("#reset").click()
    expect(page.locator("#progress")).to_have_text(f"0 / {count}")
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
        expect(page.get_by_role("heading",name="Phares en veille")).to_be_visible()
        theme(page,color);layout(page,width)
        other="dark" if color=="light" else "light"
        page.evaluate("(t)=>document.documentElement.dataset.theme=t",other)
        theme(page,other);layout(page,width)
        page.evaluate("delete document.documentElement.dataset.theme")
        theme(page,color)
        for i in (range(6) if width==320 and color=="dark" else (0,5)):
            solve_level(page,width,i)
        page.get_by_text("Règles et commandes",exact=True).click()
        expect(page.get_by_text("Un phare éclaire toutes les cases",exact=False)).to_be_visible()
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

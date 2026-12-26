"""Actual quarantined entrypoint, Chromium sandbox explicitly enabled, local HTTP only."""
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
import os,re
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
from sandboxed_chromium import launch
GAME=Path(__file__).resolve().parents[1]/"studio/games/syllabes-en-file"
WORDS=[["sor","bet"],["tam","bour"],["a","bri","cot"],["co","li","bri"],["é","lé","phant"],["ba","na","nier"],["sous-","ma","rin"],["ca","mé","lé","on"]]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*_): pass
    def do_GET(self):
        if self.path=="/favicon.ico":self.send_response(204);self.end_headers();return
        super().do_GET()
def check(browser,origin,width,height):
    touch=width<700
    page=browser.new_page(viewport={"width":width,"height":height},is_mobile=touch,has_touch=touch,
                          reduced_motion="reduce" if width==320 else "no-preference")
    errors=[];blocked=[]
    page.on("pageerror",lambda e: errors.append(str(e)))
    page.on("console",lambda msg:errors.append(msg.text) if msg.type=="error" else None)
    def guard(route):
        if urlsplit(route.request.url).netloc==urlsplit(origin).netloc:route.continue_()
        else:blocked.append(route.request.url);route.abort()
    page.route("**/*",guard);page.goto(origin)
    expect(page.get_by_role("heading",name="Syllabes en file")).to_be_visible()
    def press(a):
        b=page.locator("#"+a);expect(b).to_be_enabled()
        if touch:b.tap()
        else:b.focus();page.keyboard.press("Enter")
    def tile(text):
        b=page.get_by_role("button",name=re.compile("^Syllabe "+re.escape(text)+"[.,]"));expect(b).to_be_enabled()
        if touch:b.tap()
        else:
            b.focus();page.keyboard.press(str(int(b.get_attribute("data-tile"))+1))
    def check_layout():
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        for b in page.locator("button:visible").all():
            z=b.bounding_box();assert z["width"]>=44 and z["height"]>=44,(width,b.inner_text(),z)
    check_layout();expect(page.locator("#mode")).to_have_value("defi")
    press("hint");expect(page.locator("#info")).to_contain_text("sor")
    expect(page.locator("#hint")).to_be_disabled()
    tile("sor");expect(page.locator(".word-block.filled")).to_have_count(1)
    check_layout();press("undo");expect(page.locator(".word-block.filled")).to_have_count(0)
    expect(page.locator("#hint")).to_be_disabled()  # no hint reimbursement
    tile("sa");expect(page.locator("#left")).to_have_text("2")
    expect(page.locator("#undo")).to_be_disabled()
    page.keyboard.press("Control+z");expect(page.locator("#left")).to_have_text("2")
    tile("sa");tile("sa")
    expect(page.locator("#result")).to_have_attribute("data-state","lost")
    expect(page.locator("#info")).to_contain_text("Défaite")
    expect(page.locator("#reset")).to_be_focused()
    expect(page.locator(".tile:enabled")).to_have_count(0)
    expect(page.locator("#undo")).to_be_disabled()
    press("reset")
    for i,parts in enumerate(WORDS):
        expect(page.locator("#level")).to_have_value(str(i))
        for part in parts:tile(part);check_layout()
        expect(page.locator("#result")).to_have_attribute("data-state","won")
        expect(page.locator("#info")).to_contain_text("".join(parts))
        expect(page.locator("#info")).to_contain_text("Victoire")
        expect(page.locator(".tile:enabled")).to_have_count(0)
        if i<7:press("next");expect(page.locator(".tile:enabled").first).to_be_focused()
    expect(page.locator("#next")).to_be_hidden()
    if width==320:
        assert page.locator("#result").evaluate("(e)=>getComputedStyle(e).animationName")=="none"
        page.screenshot(path="/tmp/syllabes-320.png",full_page=True)
    # Training explicitly allows unlimited hints and undo after terminal.
    page.locator("#mode").select_option("entrainement")
    page.locator("#level").select_option("0")
    press("hint");press("hint");expect(page.locator("#hint")).to_be_enabled()
    for _ in range(3):tile("sa")
    expect(page.locator("#result")).to_have_attribute("data-state","lost")
    press("undo");expect(page.locator("#left")).to_have_text("1")
    expect(page.locator("#result")).to_have_attribute("data-state","playing")
    tile("sor");tile("bet");expect(page.locator("#result")).to_have_attribute("data-state","won")
    page.keyboard.press("Control+z");expect(page.locator("#result")).to_have_attribute("data-state","playing")
    press("reset");expect(page.locator("#left")).to_have_text("3")
    assert not errors,errors
    assert not blocked,blocked
    page.close();print(f"{width}x{height}: huit victoires, défaite terminale, indices, annulations, modes, focus et cibles actives, CSP OK",flush=True)
if __name__=="__main__":
    server=ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=str(GAME)))
    Thread(target=server.serve_forever,daemon=True).start()
    try:
        with sync_playwright() as p:
            b=launch(p)
            for width,height in [(320,680),(390,844),(430,932),(1280,900)]:check(b,f"http://127.0.0.1:{server.server_port}/",width,height)
            b.close()
    finally:server.shutdown()

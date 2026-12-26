"""Actual game route, isolated HTTP fixture and no external network."""
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
import os
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
GAME=Path(__file__).resolve().parents[1]/"studio/games/marche-aux-epices"
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*_): pass
    def do_GET(self):
        if self.path=="/favicon.ico":self.send_response(204);self.end_headers();return
        super().do_GET()
def test(browser,origin,width,height):
    touch=width<700
    page=browser.new_page(viewport={"width":width,"height":height},is_mobile=touch,has_touch=touch,
                          reduced_motion="reduce" if width==320 else "no-preference")
    errors=[];blocked=[]
    page.on("pageerror",lambda e: errors.append(str(e)))
    page.on("console",lambda msg:errors.append(msg.text) if msg.type=="error" else None)
    def guard(route):
        if urlsplit(route.request.url).netloc==urlsplit(origin).netloc:route.continue_()
        else:blocked.append(route.request.url);route.abort()
    page.route("**/*",guard)
    page.goto(origin)
    expect(page.get_by_role("heading",name="Le marché aux épices")).to_be_visible()
    def press(selector):
        b=page.locator(selector)
        if touch:b.tap()
        else:b.focus();page.keyboard.press("Enter")
    def check_layout():
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        for b in page.locator("button:visible").all():
            z=b.bounding_box();assert z["width"]>=44 and z["height"]>=44,(width,b.inner_text(),z)
    check_layout()
    expect(page.locator('[data-control=sell0]')).to_be_disabled()
    press('[data-control=buy0]')
    expect(page.locator('#cash')).to_have_text('55 pièces')
    expect(page.locator('[data-control=buy0]')).to_be_focused()
    expect(page.locator('.meter')).to_have_attribute("aria-valuetext","60 pièces sur 132")
    page.keyboard.press('Control+z')
    expect(page.locator('#cash')).to_have_text('60 pièces')
    for _ in range(6):press("#next-day")
    expect(page.locator("#result")).to_have_attribute("data-state","lost")
    expect(page.locator("#info")).to_contain_text("Défaite")
    expect(page.locator('[data-control=buy0]')).to_be_disabled()
    press("#undo")
    expect(page.locator("#goal")).to_contain_text("Jour 6/6")
    press("#reset")
    # Independently supplied legal decisions per day, via real buttons.
    prices=[[5,8,12],[7,6,11],[9,7,14],[6,10,12],[11,9,10],[13,12,15]]
    for day in range(6):
        if day<5:
            p,q=prices[day],prices[day+1]
            for j in range(3):
                if q[j]<p[j]:
                    while page.locator(f'[data-control=sell{j}]').is_enabled():press(f'[data-control=sell{j}]')
            for j in sorted([j for j in range(3) if q[j]>p[j]],key=lambda j:q[j]/p[j],reverse=True):
                while page.locator(f'[data-control=buy{j}]').is_enabled():press(f'[data-control=buy{j}]')
        press("#next-day")
    expect(page.locator("#result")).to_have_attribute("data-state","won")
    expect(page.locator("#info")).to_contain_text("Victoire")
    expect(page.locator("#cash")).to_have_text("152 pièces")
    check_layout()
    if width==320:
        assert page.locator("#result").evaluate("(e)=>getComputedStyle(e).animationName")=="none"
        page.screenshot(path="/tmp/epices-320.png",full_page=True)
    press("#next")
    expect(page.locator("#level")).to_have_value("1")
    expect(page.locator("#goal")).to_contain_text("Jour 1/6")
    page.locator("#level").select_option("5")
    expect(page.locator("#goal")).to_contain_text("objectif 208")
    check_layout()
    assert not errors,errors
    assert not blocked,blocked
    page.close();print(f"{width}x{height}: actions, focus, victoire, défaite, annulation, marché suivant, taille et CSP OK",flush=True)
if __name__=="__main__":
    server=ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=str(GAME)))
    Thread(target=server.serve_forever,daemon=True).start()
    try:
        with sync_playwright() as p:
            executable=os.getenv("PLAYBED_CHROMIUM") or os.getenv("CHROMIUM_PATH")
            b=p.chromium.launch(**({"executable_path":executable} if executable else {}),args=["--no-sandbox"])
            for width,height in [(320,680),(390,844),(430,932),(1280,900)]:test(b,f"http://127.0.0.1:{server.server_port}/",width,height)
            b.close()
    finally:server.shutdown()

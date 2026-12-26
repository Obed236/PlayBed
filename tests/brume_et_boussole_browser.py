"""Browser integration for audited original, with no external traffic."""
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
import os
import re
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
GAME=Path(__file__).resolve().parents[1]/"studio/games/brume-et-boussole"
WINS=["0000100010","0000000001","0001001101"]
LOSS_LOW="0001"
LOSS_HIGH="0011"
DOOMED="11001"

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*_):pass
    def do_GET(self):
        if self.path=="/favicon.ico":self.send_response(204);self.end_headers();return
        super().do_GET()

def choose(page,choice,touch):
    button=page.locator("#choice"+choice)
    if touch:button.tap()
    else:page.keyboard.press(str(int(choice)+1))

def check(browser,origin,width,height,reduced=False):
    touch=width<700
    page=browser.new_page(viewport={"width":width,"height":height},is_mobile=touch,has_touch=touch,
                          reduced_motion="reduce" if reduced else "no-preference")
    errors=[];blocked=[]
    page.on("pageerror",lambda e: errors.append(str(e)))
    page.on("console",lambda msg:errors.append(msg.text) if msg.type=="error" else None)
    def guard(route):
        if urlsplit(route.request.url).netloc==urlsplit(origin).netloc:route.continue_()
        else:blocked.append(route.request.url);route.abort()
    page.route("**/*",guard);page.goto(origin)
    expect(page.get_by_role("heading",name="Brume et boussole")).to_be_visible()
    expect(page.get_by_role("meter")).to_have_count(3)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    for ident in ("#choice0","#choice1","#reset"):
        box=page.locator(ident).bounding_box();assert box["width"]>=44 and box["height"]>=44
    assert page.locator(".fill").first.evaluate("(e)=>getComputedStyle(e).transitionDuration")==("0s" if reduced else "0.2s")
    for index,solution in enumerate(WINS):
        expect(page.locator("#level")).to_have_value(str(index))
        expect(page.locator("#night")).to_have_text("1 / 10")
        expect(page.locator("#result")).to_have_attribute("data-state","playing")
        expect(page.locator("#undo")).to_be_disabled()
        expect(page.locator(".progress [data-step=done]")).to_have_count(0)
        page.locator("#reset").focus()
        # Browser keyboard modifiers and repeat cannot consume decisions.
        page.keyboard.press("Control+1")
        page.keyboard.press("Alt+2")
        page.locator("#reset").dispatch_event("keydown",{"key":"1","repeat":True,"bubbles":True})
        expect(page.locator("#night")).to_have_text("1 / 10")
        for choice in solution:choose(page,choice,touch)
        expect(page.locator("#result")).to_have_attribute("data-state","won")
        expect(page.locator("#info")).to_contain_text("réussie")
        expect(page.locator(".progress [data-step=done]")).to_have_count(10)
        expect(page.locator("#choices")).not_to_be_visible()
        expect(page.locator("#choice0")).to_be_disabled()
        page.keyboard.press("1")
        expect(page.locator("#result")).to_have_attribute("data-state","won")
        page.keyboard.press("Control+z")
        expect(page.locator("#result")).to_have_attribute("data-state","playing")
        expect(page.locator(".progress [data-step=done]")).to_have_count(9)
        choose(page,solution[-1],touch)
        expect(page.locator("#result")).to_have_attribute("data-state","won")
        if index<len(WINS)-1:page.locator("#next").click()
        else:expect(page.locator("#next")).not_to_be_visible()
    # Both low and high failures, true accessible meters clamped to range
    # while the exact out-of-range value is still announced and displayed.
    for path in (LOSS_LOW,LOSS_HIGH):
        page.locator("#level").select_option("0");page.locator("#reset").focus()
        for choice in path[:-1]:choose(page,choice,touch)
        expect(page.locator("#choice"+path[-1])).to_contain_text("Hors limites")
        choose(page,path[-1],touch)
        expect(page.locator("#result")).to_have_attribute("data-state","lost")
        expect(page.locator("#info")).to_contain_text("Naufrage")
        assert page.locator(".gauge.broken").count()>=1
        for meter in page.get_by_role("meter").all():
            assert 0<=int(meter.get_attribute("aria-valuenow"))<=10
        expect(page.locator(".gauge.broken .track").first).to_have_attribute("aria-valuetext",re.compile("hors limites"))
        page.locator("#undo").click()
        expect(page.locator("#result")).to_have_attribute("data-state","playing")
        assert page.locator(".gauge.broken").count()==0
    # A doomed route gives a truthful warning before an invalid choice, but
    # does not invent a loss. Undo restores a route with a valid continuation.
    page.locator("#reset").click();page.locator("#reset").focus()
    for choice in DOOMED:choose(page,choice,touch)
    expect(page.locator("#result")).to_have_attribute("data-state","playing")
    expect(page.locator("#info")).to_contain_text("ne peut plus atteindre le port")
    page.locator("#undo").click()
    expect(page.locator("#info")).not_to_contain_text("ne peut plus atteindre le port")
    page.locator("#reset").click()
    expect(page.locator("#night")).to_have_text("1 / 10")
    expect(page.locator(".gauge-value")).to_have_text(["5","5","5"])
    for fill in page.locator(".fill").all():
        assert fill.get_attribute("data-fill")=="5"
        assert fill.evaluate("(e)=>Math.abs(e.getBoundingClientRect().width/e.parentElement.clientWidth-.5)<.015")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert not errors,errors;assert not blocked,blocked
    if os.getenv("BOUSSOLE_SCREENSHOT"):page.screenshot(path=f"/tmp/boussole-{width}.png",full_page=True)
    page.close()
    print(f"Brume et boussole {width}x{height}: 3 victoires, 2 naufrages, impasse/annulation, clavier/tactile, {'mouvement réduit' if reduced else 'jauges animées'} OK",flush=True)

def main():
    server=ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=GAME));Thread(target=server.serve_forever,daemon=True).start()
    try:
        origin=f"http://127.0.0.1:{server.server_port}/"
        with sync_playwright() as pw:
            executable=os.getenv("PLAYBED_CHROMIUM") or os.getenv("CHROMIUM_PATH")
            browser=pw.chromium.launch(**({"executable_path":executable} if executable else {}),args=["--no-sandbox"])
            try:
                for width,height in [(320,680),(390,844),(430,932),(1280,900)]:check(browser,origin,width,height,width==430)
            finally:browser.close()
    finally:server.shutdown();server.server_close()
if __name__=="__main__":main()

"""Browser integration for audited original, with no external traffic."""
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
import os
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
GAME=Path(__file__).resolve().parents[1]/"studio/games/coffre-des-archivistes"
ANSWERS=[(2,0),(4,1),(0,3),(3,3),(1,4),(4,2)]
NAMES=["Alba","Bruno","Célia","Dorian","Émile"]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*_):pass
    def do_GET(self):
        if self.path=="/favicon.ico":self.send_response(204);self.end_headers();return
        super().do_GET()

def press(page,selector,touch):
    button=page.locator(selector)
    if touch:button.tap()
    else:button.focus();page.keyboard.press("Enter")

def select(page,field,index,touch):
    button=page.locator(field+" button").nth(index)
    if touch:button.tap()
    else:
        button.focus();page.keyboard.press("Enter")
        expect(button).to_be_focused()
    expect(button).to_have_attribute("aria-pressed","true")

def check(browser,origin,width,height,reduced):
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
    expect(page.get_by_role("heading",name="Le coffre des archivistes")).to_be_visible()
    expect(page.locator("#claims li")).to_have_count(5)
    expect(page.locator("#accuse")).to_be_disabled()
    for ident in ("#culprits button","#liars button"):
        for button in page.locator(ident).all():
            box=button.bounding_box();assert box["width"]>=44 and box["height"]>=44
            assert button.evaluate("(e)=>e.scrollWidth<=e.clientWidth+1")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    # Keyboard focus survives selection, and a held Enter cannot submit another action.
    button=page.locator("#culprits button").first
    button.focus();page.keyboard.press("Enter");expect(button).to_be_focused()
    expect(button).to_have_attribute("aria-pressed","true")
    page.keyboard.press("Control+z")
    expect(button).to_have_attribute("aria-pressed","false")
    expect(page.locator("#left")).to_have_text("3")
    # A held Enter is cancelled at the keydown handler; no second choice.
    cancelled=button.evaluate("(b)=>!b.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',repeat:true,bubbles:true,cancelable:true}))")
    assert cancelled
    for i,(culprit,liar) in enumerate(ANSWERS):
        expect(page.locator("#level")).to_have_value(str(i))
        expect(page.locator("#left")).to_have_text("3")
        expect(page.locator("#accuse")).to_be_disabled()
        select(page,"#culprits",culprit,touch);select(page,"#liars",liar,touch)
        expect(page.locator("#accuse")).to_be_enabled()
        press(page,"#accuse",touch)
        expect(page.locator("#result")).to_have_attribute("data-state","won")
        expect(page.locator("#info")).to_contain_text("Affaire résolue")
        expect(page.locator("#claims [data-verdict=false]")).to_have_count(1)
        expect(page.locator("#claims [data-verdict=false] strong")).to_have_text(NAMES[liar])
        expect(page.locator("#claims [data-verdict=true]")).to_have_count(4)
        expect(page.locator("#undo")).to_be_disabled()
        page.keyboard.press("Control+z")
        expect(page.locator("#result")).to_have_attribute("data-state","won")
        assert page.locator("#result").evaluate("(e)=>getComputedStyle(e).animationName")==("none" if reduced else "win-glow")
        if i<len(ANSWERS)-1:press(page,"#next",touch)
        else:expect(page.locator("#next")).not_to_be_visible()
    # False accusations, duplicate protection and undo without refund.
    page.locator("#level").select_option("0")
    select(page,"#culprits",0,touch);select(page,"#liars",1,touch);press(page,"#accuse",touch)
    expect(page.locator("#left")).to_have_text("2")
    expect(page.locator("#rejected li")).to_have_count(1)
    expect(page.locator("#info")).to_contain_text("Accusation incorrecte")
    expect(page.locator("#accuse")).to_be_disabled()
    page.locator("#accuse").evaluate("(b)=>b.click()")
    expect(page.locator("#left")).to_have_text("2")
    page.keyboard.press("Control+z")
    expect(page.locator("#left")).to_have_text("2")
    expect(page.locator("#liars button[aria-pressed=true]")).to_have_count(0)
    select(page,"#liars",1,touch)
    expect(page.locator("#info")).to_contain_text("déjà été écartée")
    expect(page.locator("#accuse")).to_be_disabled()
    select(page,"#liars",2,touch);press(page,"#accuse",touch)
    expect(page.locator("#left")).to_have_text("1")
    select(page,"#liars",3,touch);press(page,"#accuse",touch)
    expect(page.locator("#result")).to_have_attribute("data-state","lost")
    expect(page.locator("#left")).to_have_text("0")
    expect(page.locator("#rejected li")).to_have_count(3)
    expect(page.locator("#undo")).to_be_disabled()
    page.keyboard.press("Control+z")
    expect(page.locator("#result")).to_have_attribute("data-state","lost")
    expect(page.locator("#left")).to_have_text("0")
    expect(page.locator(".person:enabled")).to_have_count(0)
    press(page,"#reset",touch)
    expect(page.locator("#left")).to_have_text("3")
    expect(page.locator("#result")).to_have_attribute("data-state","playing")
    expect(page.locator("#rejected-panel")).not_to_be_visible()
    expect(page.locator(".person[aria-pressed=true]")).to_have_count(0)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert not errors,errors;assert not blocked,blocked
    if os.getenv("COFFRE_SCREENSHOT"):page.screenshot(path=f"/tmp/coffre-{width}.png",full_page=True)
    page.close()
    print(f"Coffre {width}x{height}: six solutions, verdicts, trois essais, doublons, terminal verrouillé, clavier/tactile {'et mouvement réduit' if reduced else 'et animation'} OK",flush=True)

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

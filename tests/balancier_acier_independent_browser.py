"""Additional independent actual-game UI tests and screenshots."""
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
import os
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
GAME=Path(__file__).resolve().parents[1]/"studio/games/balancier-acier"
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*_):pass
    def do_GET(self):
        if self.path=="/favicon.ico":self.send_response(204);self.end_headers();return
        super().do_GET()

def move(page,char,touch):
    button=page.locator({"1":"#left","2":"#hold","3":"#right"}[char])
    if touch:button.tap()
    else:button.click()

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
    expect(page.get_by_role("heading",name="Balancier d'acier")).to_be_visible()
    expect(page.locator("#velocity")).to_have_text("Rotation 0°")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    expect(page.locator("#visualDesc")).to_contain_text("Inclinaison 0")
    for mode,path in [("La poutre a basculé.","233"),("Le contrôle exige une poutre stable.","111232"),("Les charges ont subi trop de secousses.","1113331331")]:
        page.locator("#reset").click()
        for char in path[:-1]:move(page,char,touch)
        expect(page.locator({"1":"#left","2":"#hold","3":"#right"}[path[-1]])).to_contain_text("Échec")
        move(page,path[-1],touch)
        expect(page.locator("#resultTitle")).to_have_text("Mission perdue")
        expect(page.locator("#resultText")).to_contain_text(mode)
        expect(page.locator("#loadLabel")).to_have_text("Dernière charge")
        expect(page.locator("nav button:enabled")).to_have_count(0)
        expect(page.locator("#next")).not_to_be_visible()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.locator("#reset").click()
    for char in "23":move(page,char,touch)
    expect(page.locator("#result")).not_to_be_visible()
    expect(page.locator("#cue")).to_contain_text("ne permet plus de finir")
    expect(page.locator("#status")).to_contain_text("Trajectoire impossible")
    page.locator("#reset").click()
    expect(page.locator("#progress")).to_have_text("0 / 12")
    expect(page.locator("#angle")).to_have_text("0°")
    expect(page.locator("#velocity")).to_have_text("Rotation 0°")
    # Reset is immediate, not a lingering representation of the old beam.
    assert page.locator("#beam").evaluate("(e)=>getComputedStyle(e).transform") in ("matrix(1, 0, 0, 1, 0, 0)","none")
    page.locator("#reset").focus();page.keyboard.press("Control+ArrowLeft")
    page.keyboard.press("Shift+ArrowRight")
    expect(page.locator("#progress")).to_have_text("0 / 12")
    page.locator("body").click(position={"x":1,"y":1});page.keyboard.press("Enter")
    expect(page.locator("#progress")).to_have_text("1 / 12")
    page.locator("#reset").click()
    if reduced:assert page.locator("#beam").evaluate("(e)=>getComputedStyle(e).transitionDuration")=="0s"
    else:assert page.locator("#beam").evaluate("(e)=>getComputedStyle(e).transitionDuration")!="0s"
    assert not errors,errors;assert not blocked,blocked
    if os.getenv("BALANCIER_SCREENSHOT"):page.screenshot(path=f"/tmp/balancier-{width}.png",full_page=True)
    page.close()
    print(f"Balancier {width}x{height}: 3 motifs de perte, trajectoire impossible, prévisions, reset visuel, CSP et commandes OK",flush=True)

def main():
    server=ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=GAME));Thread(target=server.serve_forever,daemon=True).start()
    try:
        origin=f"http://127.0.0.1:{server.server_port}/"
        with sync_playwright() as pw:
            executable=os.getenv("PLAYBED_CHROMIUM") or os.getenv("CHROMIUM_PATH")
            browser=pw.chromium.launch(**({"executable_path":executable} if executable else {}),args=["--no-sandbox"])
            try:
                for width,height in [(320,568),(390,844),(430,932),(1280,900)]:check(browser,origin,width,height,width==430)
            finally:browser.close()
    finally:server.shutdown();server.server_close()
if __name__=="__main__":main()

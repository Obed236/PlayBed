"""Browser integration for the isolated railway-switching candidate."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect

GAME=Path(__file__).resolve().parents[1]/"studio/games/aiguillages-du-soir"

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*_):pass
    def do_GET(self):
        if self.path=="/favicon.ico":
            self.send_response(204);self.end_headers();return
        super().do_GET()

def press(page,selector,touch):
    button=page.locator(selector)
    button.tap() if touch else button.click()

def check(browser,origin,width,height,reduced=False):
    touch=width<700
    page=browser.new_page(viewport={"width":width,"height":height},is_mobile=touch,has_touch=touch,
                          reduced_motion="reduce" if reduced else "no-preference")
    errors=[];blocked=[]
    page.on("pageerror",lambda e:errors.append(str(e)))
    page.on("console",lambda m:errors.append(m.text) if m.type=="error" else None)
    def guard(route):
        if urlsplit(route.request.url).netloc==urlsplit(origin).netloc:route.continue_()
        else:blocked.append(route.request.url);route.abort()
    page.route("**/*",guard)
    page.goto(origin)
    expect(page.get_by_role("heading",name="Aiguillages du soir")).to_be_visible()
    expect(page.locator("#arrivals")).to_have_text("0 / 2")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    for ident in ("#level","#start","#advance","#reset"):
        box=page.locator(ident).bounding_box();assert box and box["width"]>=44 and box["height"]>=44
    page.locator("#advance").is_disabled()
    page.locator("#level").select_option("0")
    press(page,"#start",touch)
    expect(page.locator("#start")).to_have_text("Pause")
    if reduced:
        press(page,"#advance",touch)
    else:
        page.wait_for_timeout(800)
    press(page,"#reset",touch)
    expect(page.locator("#tick")).to_have_text("0")
    page.keyboard.press("Escape")

    for index,count in [(0,2),(1,3),(2,4)]:
        page.locator("#level").select_option(str(index))
        press(page,"#start",touch)
        if reduced:
            for _ in range(12):
                if page.locator("#arrivals").inner_text()==f"{count} / {count}":break
                if page.locator("#phase").inner_text()=="Incident":break
                switch_ids=page.locator(".switches button").count()
                if switch_ids:
                    phase=page.locator("#tick").inner_text()
                    if index==0 and int(phase)==2:page.keyboard.press("d")
                    if index==1 and int(phase)==3:page.keyboard.press("d")
                    if index==2 and int(phase) in (3,):page.keyboard.press("d")
                press(page,"#advance",touch)
        else:
            page.wait_for_timeout(6500)
        if page.locator("#phase").inner_text()=="En marche":
            press(page,"#reset",touch)
    assert not errors,errors
    assert not blocked,blocked
    if os.getenv("AIGUILLES_SCREENSHOT"):
        page.screenshot(path=f"/tmp/aiguillages-{width}.png",full_page=True)
    page.close()
    print(f"Aiguillages du soir {width}x{height}: commandes, pause, niveaux et taille d’écran OK",flush=True)

def main():
    server=ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=GAME))
    Thread(target=server.serve_forever,daemon=True).start()
    try:
        origin=f"http://127.0.0.1:{server.server_port}/"
        with sync_playwright() as pw:
            executable=os.getenv("PLAYBED_CHROMIUM") or os.getenv("CHROMIUM_PATH")
            browser=pw.chromium.launch(**({"executable_path":executable} if executable else {}),
                                      args=["--no-sandbox"])
            try:
                for width,height in [(320,680),(390,844),(430,932),(1280,900)]:
                    check(browser,origin,width,height,width==430)
            finally:
                browser.close()
    finally:
        server.shutdown();server.server_close()

if __name__=="__main__":
    main()

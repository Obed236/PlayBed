"""Exercise the candidate in a real sandboxed Chromium, loopback HTTP only."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect
from sandboxed_chromium import launch

ROOT = Path(__file__).resolve().parents[1]
GAME = ROOT / "studio/games/duel-des-derives"
FIXTURES = json.loads((ROOT / "tests/duel_des_derives_fixtures.json").read_text())

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass
    def do_GET(self):
        if self.path == "/favicon.ico":
            self.send_response(204)
            self.end_headers()
            return
        super().do_GET()

def check(browser, origin, width, height):
    touch = width < 700
    page = browser.new_page(viewport={"width": width, "height": height}, is_mobile=touch,
                            has_touch=touch, reduced_motion="reduce" if width == 320 else "no-preference")
    errors, external = [], []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    def guard(route):
        if urlsplit(route.request.url).netloc == urlsplit(origin).netloc:
            route.continue_()
        else:
            external.append(route.request.url)
            route.abort()
    page.route("**/*", guard)
    def press(selector):
        locator=page.locator(selector)
        expect(locator).to_be_enabled()
        if touch:
            locator.tap()
        else:
            locator.focus()
            page.keyboard.press("Enter")
    def positions():
        return page.evaluate("""() => Object.fromEntries(['wind-N','wind-E','wind-S','wind-O','reset','mode','board'].map(id=>{
            const r=document.getElementById(id).getBoundingClientRect();return [id,[r.x+scrollX,r.y+scrollY,r.width,r.height]];
        }))""")
    def wind_geometry():
        # Every wind reserves four lines even for a short gain label. At 320
        # px the longer prohibited-wind reason previously wrapped and grew
        # one row by 4.46875 px; verify equal rows and a fully readable label.
        heights = page.evaluate("""() => [...document.querySelectorAll('.winds button')].map(button=>{
            const small=button.querySelector('small'),style=getComputedStyle(small),r=small.getBoundingClientRect();
            return {button:button.getBoundingClientRect().height,small:r.height,line:parseFloat(style.lineHeight),
                    scroll:small.scrollHeight,client:small.clientHeight,reason:button.dataset.reason};
        })""")
        assert len(heights)==4
        assert all(abs(h['button']-heights[0]['button'])<.25 for h in heights), (width,heights)
        assert all(h['button']>=90-.01 and h['small']>=4*h['line']-.1 and h['scroll']<=h['client']+1 for h in heights), (width,heights)
    def stable(before):
        after=positions()
        for name, rect in before.items():
            assert all(abs(a-b)<.25 for a,b in zip(rect,after[name])), (width,name,rect,after[name])
        wind_geometry()
    def layout():
        wind_geometry()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), width
        for locator in page.locator("button:visible,select:visible,summary:visible").all():
            box=locator.bounding_box()
            assert box and min(box["width"],box["height"])>=44-.01,(width,locator.inner_text(),box)
        assert page.locator('.cell').count()==25
        assert page.locator('.cell[data-reef=yes]').count()==3
    def setup(mode, starter=0):
        page.goto(origin)
        expect(page.get_by_role("heading",name="Duel des dérives")).to_be_visible()
        page.locator("#mode").select_option(mode)
        if starter:press("#reset")
        layout()
    def play(d,solo=False):
        if solo:
            expect(page.locator("#turn")).to_contain_text("À toi (A)",timeout=10000)
        press("#wind-"+d)
    def terminal(fixture,before):
        expect(page.locator("#result")).to_have_attribute("data-state",fixture["status"],timeout=10000)
        expect(page.locator("#round")).to_have_text(f'{fixture["round"]} / 8')
        for p,value in enumerate(fixture["scores"]):
            expect(page.locator(f"#score{p}")).to_have_text(f"{value} / 4")
        expect(page.locator("#reset")).to_be_focused()
        for d in "NESO":expect(page.locator("#wind-"+d)).to_be_disabled()
        stable(before);layout()
        record=page.locator("#record").inner_text()
        page.keyboard.press("ArrowUp")
        expect(page.locator("#record")).to_have_text(record)
        press("#reset")
        expect(page.locator("#round")).to_have_text("1 / 8")
        expect(page.locator("#result")).to_have_attribute("data-state","playing")
        expect(page.locator("#record")).to_have_text(record)
        stable(before)
    setup("local")
    before=positions()
    expect(page.locator("#wind-N")).to_have_attribute("aria-label","Nord, 3 restants, A +1 / B +0")
    page.locator("#wind-N").focus();page.keyboard.press("ArrowUp")
    expect(page.locator("#score0")).to_have_text("1 / 4")
    expect(page.locator("#reserve0")).to_have_text("N 2 · E 3 · S 3 · O 3")
    expect(page.locator("#wind-S")).to_be_disabled()
    expect(page.locator("#wind-S")).to_have_attribute("aria-label","Sud, 3 restants, Vent opposé interdit")
    stable(before)
    reserve=page.locator("#reserve1").inner_text()
    page.keyboard.press("ArrowDown")
    expect(page.locator("#info")).to_contain_text("vent opposé")
    expect(page.locator("#reserve1")).to_have_text(reserve)
    expect(page.locator("#round")).to_have_text("1 / 8")
    stable(before)
    press("#wind-E")
    expect(page.locator("#round")).to_have_text("2 / 8")
    expect(page.locator("#turn")).to_contain_text("joueur B")
    expect(page.locator("#wind-E")).to_be_focused()
    stable(before)
    # Cover all three local results and the early equal-turn 4-4 on real UI.
    f=FIXTURES["local"][{320:3,390:0,430:2,1280:1}[width]]
    setup("local");before=positions()
    for i,d in enumerate(f["path"]):
        play(d)
        stable(before)
        if f["round"]<8 and i==len(f["path"])-2:
            expect(page.locator("#result")).to_have_attribute("data-state","playing")
            expect(page.locator("#guidance")).to_contain_text("Dernier vent pour égaliser")
    terminal(f,before)
    expect(page.locator("#turn")).to_contain_text("joueur B")
    if width in (320,390,1280):
        # Move focus during the pending robot callback. The listener runs
        # after the actual human wind click, even with reduced-motion delay 0;
        # no state or timer is injected into the game.
        setup("solo")
        page.evaluate("""() => document.getElementById('wind-N').addEventListener('click',()=>document.getElementById('mode').focus(),{once:true})""")
        press("#wind-N")
        expect(page.locator("#turn")).to_contain_text("À toi (A)",timeout=10000)
        expect(page.locator("#mode")).to_be_focused()
        f=FIXTURES["solo"][{320:0,390:2,1280:1}[width]]
        setup("solo",f["starter"]);before=positions()
        for d in f["path"]:
            play(d,solo=True)
            stable(before)
        terminal(f,before)
    assert not errors,errors
    assert not external,external
    assert page.evaluate("localStorage.length===0 && sessionStorage.length===0")
    assert not page.context.cookies()
    page.close()
    print(f"Duel des dérives {width}px : vents, résultats, clavier/tactile et cibles stables vérifiés")

def main():
    server=ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=str(GAME)))
    thread=Thread(target=server.serve_forever,daemon=True);thread.start()
    try:
        origin=f"http://127.0.0.1:{server.server_port}/"
        with sync_playwright() as pw:
            browser=launch(pw)
            try:
                for width,height in ((320,720),(390,844),(430,932),(1280,900)):
                    check(browser,origin,width,height)
            finally:browser.close()
    finally:
        server.shutdown();server.server_close();thread.join()

if __name__=="__main__":main()

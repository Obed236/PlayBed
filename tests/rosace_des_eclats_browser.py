"""Exercise the candidate on a real sandboxed Chromium and loopback HTTP only."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect
from sandboxed_chromium import launch

GAME = Path(__file__).resolve().parents[1] / "studio/games/rosace-des-eclats"
BUTTON = {-1: "#left", 0: "#stay", 1: "#right"}
ARROW = {-1: "ArrowLeft", 0: "ArrowDown", 1: "ArrowRight"}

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
    # Deterministic random seed only; no injection of game state, moves or time.
    page.add_init_script("Math.random=()=>45/4294967296")
    def press(selector):
        locator = page.locator(selector)
        expect(locator).to_be_enabled()
        if touch:
            locator.tap()
        else:
            locator.focus()
            page.keyboard.press("Enter")
    def layout():
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), width
        for locator in page.locator("button:visible,select:visible,summary:visible").all():
            box = locator.bounding_box()
            assert box and min(box["width"], box["height"]) >= 44-.01, (width, locator.inner_text(), box)
        assert page.locator(".socket").count() == 4
        assert page.locator(".actions button[aria-pressed=true]").count() == 1
    def positions():
        # Document-space rectangles avoid treating Playwright's own scrolling
        # as a game layout shift. A hidden clock still has a reserved slot.
        return page.evaluate("""() => Object.fromEntries(['left','stay','right','toggle','step','reset','clock-slot'].flatMap(id=>{
            const el=document.getElementById(id),s=getComputedStyle(el),r=el.getBoundingClientRect();
            return s.display==='none'?[]:[[id,[r.x+scrollX,r.y+scrollY,r.width,r.height]]];
        }))""")
    def stable(before):
        after=positions()
        assert set(after)==set(before), (width,before,after)
        for name, rect in before.items():
            assert all(abs(a-b)<.25 for a,b in zip(rect,after[name])), (width,name,rect,after[name])
    def setup(mode, level):
        page.goto(origin)
        expect(page.get_by_role("heading", name="Rosace des éclats")).to_be_visible()
        page.locator("#level").select_option(str(level))
        page.locator("#mode").select_option(mode)
        expect(page.locator("#result")).to_have_attribute("data-state", "idle")
        layout()
        before=positions()
        press("#toggle")
        expect(page.locator("#result")).to_have_attribute("data-state", "running")
        expect(page.locator("#stay")).to_be_focused()
        stable(before)
    def visible_solution():
        # Solve only from the visible receiver shapes and arriving symbols.
        receivers = [page.locator(f"#shape{i}").get_attribute("data-symbol") for i in range(4)]
        names = {"cercle": "circle", "triangle": "triangle", "carré": "square", "losange": "diamond"}
        tokens = [(i, names[t.split(":")[1].strip()]) for i in range(4)
                  if (t := page.locator(f"#incoming{i}").inner_text()).strip()]
        choices = [a for a in (-1, 0, 1) if all(receivers[(d-a)%4] == symbol for d, symbol in tokens)]
        assert len(choices) == 1, (receivers, tokens, choices)
        return choices[0], 3 if len(tokens) == 2 else 1
    # Full step-by-step traversal on each viewport, with one intentional miss
    # on selected widths to prove realignment, continuation and no time limit.
    level = {320: 0, 390: 1, 430: 2, 1280: 0}[width]
    total = [12,16,20][level]
    setup("step", level)
    expect(page.locator("#clock")).to_be_hidden()
    expect(page.locator("#score-label")).to_have_text("Points indicatifs")
    expect(page.locator("#maximum")).to_have_text("Entraînement")
    score, lives = 0, 3
    step_rects=positions()
    for i in range(total):
        expect(page.locator("#wave")).to_have_text(f"{i+1} / {total}")
        expect(page.locator("#arrival")).to_contain_text(f"Vague {i+1}")
        if i+1 < total:
            expect(page.locator("#next1")).to_contain_text(f"Vague {i+2}")
        correct, gain = visible_solution()
        miss = i == 1 and width in (390, 430)
        choice = next(a for a in (-1,0,1) if a != correct) if miss else correct
        if i == 0:
            # Native arrow selection, never a click injected into the game.
            if choice != 0:
                page.keyboard.press(ARROW[choice])
            else:
                page.keyboard.press("ArrowDown")
        else:
            press(BUTTON[choice])
        expect(page.locator(BUTTON[choice])).to_have_attribute("aria-pressed", "true")
        stable(step_rects)
        if i == 0:
            page.wait_for_timeout(1600)
            expect(page.locator("#wave")).to_have_text(f"1 / {total}")
        if i == 0:
            page.locator("#step").focus()
            page.keyboard.press("Enter")
        else:
            press("#step")
        if width == 320 and i == 0:
            assert page.locator('.hub').evaluate("el=>getComputedStyle(el).animationName==='none'")
        if miss:
            lives -= 1
            expect(page.locator("#feedback")).to_contain_text("Rosace réalignée")
        else:
            score += gain
        expect(page.locator("#score")).to_have_text(str(score))
        expect(page.locator("#lives")).to_have_text(f"{lives} / 3")
        stable(step_rects)
        if i+1 < total and (i == 0 or not touch):
            expect(page.locator("#step")).to_be_focused()
    expect(page.locator("#result")).to_have_attribute("data-state", "won")
    expect(page.locator("#reset")).to_be_focused()
    expect(page.locator("#step")).to_be_disabled()
    expect(page.locator("#left")).to_be_disabled()
    layout()
    press("#reset")
    expect(page.locator("#result")).to_have_attribute("data-state", "idle")
    expect(page.locator("#score")).to_have_text("0")
    stable(step_rects)

    if width in (320,1280):
        setup("timed", 0)
        timed_rects=positions()
        # Explicit pause, a hidden page, and foreground return: no auto resume.
        page.wait_for_timeout(150)
        press("#toggle")
        expect(page.locator("#result")).to_have_attribute("data-state", "paused")
        stable(timed_rects)
        page.wait_for_timeout(1500)
        expect(page.locator("#wave")).to_have_text("1 / 12")
        press("#toggle")
        page.evaluate("""() => {Object.defineProperty(document,'hidden',{configurable:true,get:()=>true});document.dispatchEvent(new Event('visibilitychange'));}""")
        expect(page.locator("#result")).to_have_attribute("data-state", "paused")
        page.evaluate("""() => {delete document.hidden;document.dispatchEvent(new Event('visibilitychange'));}""")
        page.wait_for_timeout(1500)
        expect(page.locator("#wave")).to_have_text("1 / 12")
        expect(page.locator("#toggle")).to_have_text("Reprendre")
        stable(timed_rects)
        correct, gain = visible_solution()
        press("#toggle")
        press(BUTTON[correct])
        expect(page.locator("#wave")).to_have_text("2 / 12", timeout=4000)
        expect(page.locator("#score")).to_have_text(str(gain))
        stable(timed_rects)
        # Reset must cancel the pending next beat, even after its full delay.
        press("#reset")
        page.wait_for_timeout(1600)
        expect(page.locator("#wave")).to_have_text("1 / 12")
        expect(page.locator("#result")).to_have_attribute("data-state", "idle")
        expect(page.locator("#score")).to_have_text("0")
        stable(timed_rects)
    if width == 1280:
        setup("timed", 0)
        timed_rects=positions()
        for i in range(3):
            correct, _ = visible_solution()
            press(BUTTON[next(a for a in (-1,0,1) if a != correct)])
            stable(timed_rects)
            if i < 2:
                expect(page.locator("#wave")).to_have_text(f"{i+2} / 12", timeout=4000)
                stable(timed_rects)
        expect(page.locator("#result")).to_have_attribute("data-state", "lost", timeout=4000)
        expect(page.locator("#lives")).to_have_text("0 / 3")
        expect(page.locator("#score")).to_have_text("0")
        expect(page.locator("#reset")).to_be_focused()
        page.wait_for_timeout(1600)
        expect(page.locator("#wave")).to_have_text("3 / 12")
        expect(page.locator("#toggle")).to_be_disabled()
        expect(page.locator("#clock")).to_be_hidden()
        stable(timed_rects)
        layout()
    assert not errors, errors
    assert not external, external
    assert page.evaluate("localStorage.length === 0 && sessionStorage.length === 0")
    assert not page.context.cookies()
    page.close()
    print(f"Rosace {width}px : formes, parcours, cibles et clavier/tactile vérifiés")

def main():
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=str(GAME)))
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        origin = f"http://127.0.0.1:{server.server_port}/"
        with sync_playwright() as pw:
            browser = launch(pw)
            try:
                for width, height in ((320,720),(390,844),(430,932),(1280,900)):
                    check(browser, origin, width, height)
            finally:
                browser.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join()

if __name__ == "__main__":
    main()

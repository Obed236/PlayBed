"""Browser regressions for the reviewed Muse lot; sandbox and local HTTP only."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect
from sandboxed_chromium import launch

GAMES = Path(__file__).resolve().parents[1] / "studio/games"
SOLVED_TOURS = [[3,4,2,1],[2,3,1,4],[1,2,4,3],[4,1,3,2]]
CUTOFF_PATH = [(2,1),(4,2),(2,3),(0,2),(1,0)]

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass
    def do_GET(self):
        if self.path.endswith("/favicon.ico"):
            self.send_response(204)
            self.end_headers()
            return
        super().do_GET()

def focused(page, locator):
    expect(locator).to_be_focused()

def layout(page, width):
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    for locator in page.locator("button:enabled:visible,select:visible,summary:visible").all():
        bounds = locator.bounding_box()
        assert bounds and bounds["width"] >= 44 and bounds["height"] >= 44, (width, bounds)
    for locator in page.locator("#grid > *").all():
        bounds = locator.bounding_box()
        assert bounds and bounds["x"] >= -0.5 and bounds["x"] + bounds["width"] <= width + 0.5, (width, bounds)

def cell(page, r, c):
    return page.locator(f'button[data-r="{r}"][data-c="{c}"]')

def enter(page, locator):
    locator.focus()
    page.keyboard.press("Enter")

def tours(page, width):
    page.locator("#level").select_option("5")
    expect(page.locator("#grid button")).to_have_count(25)
    layout(page, width)
    page.locator("#level").select_option("0")
    first = cell(page,0,0)
    first.focus()
    page.keyboard.press("Enter")
    focused(page, first)
    expect(first.locator(".num")).to_have_text("1")
    page.keyboard.press("Enter")
    focused(page, first)
    expect(first.locator(".num")).to_have_text("2")
    page.keyboard.press("ArrowRight")
    second = cell(page,0,1)
    focused(page, second)
    page.keyboard.press("4")
    focused(page, second)
    expect(second.locator(".num")).to_have_text("4")
    page.keyboard.press("Control+z")
    focused(page, second)
    expect(second.locator(".num")).to_have_text("·")
    hint = page.locator("#hint")
    enter(page,hint)
    focused(page,hint)
    expect(page.locator("#info")).to_contain_text("Indice")
    check = page.locator("#check")
    enter(page,check)
    focused(page,check)
    page.keyboard.press("Enter")
    focused(page,check)
    page.keyboard.press("Enter")
    expect(page.locator("#result")).to_have_attribute("data-state","lost")
    focused(page,page.locator("#undo"))
    page.keyboard.press("Enter")
    expect(page.locator("#result")).to_have_attribute("data-state","playing")
    focused(page,page.locator("#undo"))
    layout(page,width)
    # Exact winning grid, entered through the actual keyboard interface.
    if width == 390:
        enter(page,page.locator("#reset"))
        for r,row in enumerate(SOLVED_TOURS):
            for c,value in enumerate(row):
                cell(page,r,c).focus()
                page.keyboard.press(str(value))
        expect(page.locator("#result")).to_have_attribute("data-state","won")
        focused(page,page.locator("#next"))
        page.keyboard.press("Control+z")
        expect(page.locator("#result")).to_have_attribute("data-state","playing")
        focused(page,first)
        layout(page,width)

def cavalier(page,width):
    page.locator("#level").select_option("5")
    expect(page.locator("#grid button")).to_have_count(36)
    layout(page,width)
    page.locator("#level").select_option("0")
    first = page.locator("#grid button:enabled").first
    first.focus()
    page.keyboard.press("Enter")
    expect(page.locator("#left")).to_have_text("2 / 20")
    assert page.evaluate("document.activeElement.matches('#grid button:enabled')")
    page.keyboard.press("Enter")
    expect(page.locator("#left")).to_have_text("3 / 20")
    assert page.evaluate("document.activeElement.matches('#grid button:enabled')")
    page.keyboard.press("Control+z")
    expect(page.locator("#left")).to_have_text("2 / 20")
    assert page.evaluate("document.activeElement.matches('#grid button:enabled')")
    hint=page.locator("#hint")
    enter(page,hint)
    focused(page,hint)
    layout(page,width)
    if width == 390:
        # A genuine default-budget cutoff, not a fake test-only result.
        page.locator("#level").select_option("5")
        for r,c in CUTOFF_PATH:
            enter(page,cell(page,r,c))
        enter(page,hint)
        focused(page,hint)
        expect(page.locator("#info")).to_contain_text("Aucune tournée complète n'a été trouvée dans la limite de recherche.")
        layout(page,width)

def expressions(page,width):
    choices=page.locator("#grid button")
    wrong=choices.nth(0)
    wrong.focus()
    page.keyboard.press("Enter")
    expect(wrong).to_be_disabled()
    focused(page,choices.nth(1))
    page.keyboard.press("Control+z")
    focused(page,choices.nth(1))
    expect(wrong).to_be_enabled()
    hint=page.locator("#hint")
    enter(page,hint)
    focused(page,hint)
    expect(page.locator("#info")).to_contain_text("Indice")
    wrong.focus()
    page.keyboard.press("Enter")
    focused(page,choices.nth(1))
    page.keyboard.press("Enter")
    expect(page.locator("#result")).to_have_attribute("data-state","won")
    focused(page,page.locator("#next"))
    page.keyboard.press("Control+z")
    expect(page.locator("#result")).to_have_attribute("data-state","playing")
    assert page.evaluate("document.activeElement.matches('#grid button:enabled')")
    page.keyboard.press("Enter")
    # Either the next choice is wrong, or the correct one is selected. Explicitly
    # win the round with keyboard if necessary, then verify the next-round focus.
    if page.locator("#result").get_attribute("data-state") != "won":
        enter(page, page.get_by_role("button", name="Compléter avec « pâte »"))
    focused(page,page.locator("#next"))
    page.keyboard.press("Enter")
    focused(page, choices.first)
    expect(page.locator("#level")).to_have_value("1")
    layout(page,width)

def main():
    server=ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=str(GAMES)))
    thread=Thread(target=server.serve_forever,daemon=True);thread.start()
    try:
        origin=f"http://127.0.0.1:{server.server_port}/"
        with sync_playwright() as pw:
            browser=launch(pw)
            try:
                for width in (320,390):
                    for slug,test in (("tours-de-la-ville",tours),("tournee-du-cavalier",cavalier),("expressions-en-scene",expressions)):
                        page=browser.new_page(viewport={"width":width,"height":820},is_mobile=True,has_touch=True,
                                              reduced_motion="reduce" if width==320 else "no-preference")
                        errors=[];blocked=[]
                        page.on("pageerror",lambda e: errors.append(str(e)))
                        page.on("console",lambda m: errors.append(m.text) if m.type=="error" else None)
                        def guard(route):
                            if urlsplit(route.request.url).netloc==urlsplit(origin).netloc:
                                route.continue_()
                            else:
                                blocked.append(route.request.url);route.abort()
                        page.route("**/*",guard)
                        page.goto(origin+slug+"/")
                        test(page,width)
                        assert not errors,errors
                        assert not blocked,blocked
                        page.close()
                        print(f"{slug} {width}px : clavier, focus et cibles mesurés")
            finally: browser.close()
    finally:
        server.shutdown();server.server_close();thread.join()

if __name__=="__main__":
    main()

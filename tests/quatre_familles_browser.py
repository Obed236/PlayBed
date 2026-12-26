"""Browser QA for Quatre familles, using the sealed candidate on localhost."""
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
import os
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright,expect

GAME=Path(__file__).resolve().parents[1]/"studio/games/quatre-familles"


class QuietHandler(SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path=="/favicon.ico":
            self.send_response(204)
            self.end_headers()
        else: super().do_GET()
    def log_message(self,*_): pass


def tile(page,word):
    return page.locator(f'button[data-word="{word}"]')


def select(page,word,width,step):
    button=tile(page,word)
    expect(button).to_be_enabled()
    if step%2==0:
        button.focus()
        page.keyboard.press("Enter")
        expect(button).to_be_focused()
    elif width<700: button.tap()
    else: button.click()
    expect(button).to_have_attribute("aria-pressed","true")


def check_page(browser,origin,width,height,reduced):
    page=browser.new_page(viewport={"width":width,"height":height},is_mobile=width<700,
                          has_touch=width<700,reduced_motion="reduce" if reduced else "no-preference")
    errors,requests=[],[]
    page.on("pageerror",lambda e: errors.append(str(e)))
    page.on("console",lambda msg:errors.append(msg.text) if msg.type=="error" else None)
    page.on("request",lambda req:requests.append(req.url))
    page.route("**/*",lambda route:route.continue_() if route.request.url.startswith(origin) else route.abort())
    # Fixed randomness in the test only; production layout is reshuffled.
    page.add_init_script("let qaSeed=123; Math.random=()=>((qaSeed=(Math.imul(qaSeed,1664525)+1013904223)>>>0)/2**32)")
    page.goto(origin)
    expect(page.get_by_role("heading",name="Quatre familles")).to_be_visible()
    assert page.evaluate("innerWidth")==width
    expect(page.locator("#left")).to_have_text("4")
    expect(page.locator("#grid button:visible")).to_have_count(16)
    assert all(button.bounding_box()["height"]>=44 and button.bounding_box()["width"]>=44 for button in page.locator("#grid button").all())
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert page.locator("#grid").evaluate("e => getComputedStyle(e).gridTemplateColumns.split(' ').length") == 4
    if os.getenv("FAMILLES_SCREENSHOT"):
        page.screenshot(path=f"/tmp/quatre-familles-{width}.png",full_page=True)

    if width==320:
        # Incomplete and fifth selection are refused without spending attempts.
        page.locator("#submit").click()
        expect(page.locator("#left")).to_have_text("4")
        expect(page.locator("#info")).to_contain_text("exactement quatre")
        words=["violon","flûte","trompette","chêne"]
        for i,word in enumerate(words):select(page,word,width,i)
        tile(page,"harpe").click()
        expect(page.locator("#grid button[aria-pressed=true]")).to_have_count(4)
        expect(page.locator("#left")).to_have_text("4")
        expect(page.locator("#info")).to_contain_text("Quatre mots déjà sélectionnés")
        tile(page,"flûte").click()
        expect(page.locator("#grid button[aria-pressed=true]")).to_have_count(3)
        page.keyboard.press("Control+z")
        expect(page.locator("#grid button[aria-pressed=true]")).to_have_count(4)
        expect(tile(page,"flûte")).to_have_attribute("aria-pressed","true")
        page.locator("#submit").click()
        expect(page.locator("#left")).to_have_text("3")
        expect(page.locator("#info")).to_contain_text("À un mot près")
        for i,word in enumerate(reversed(words)):select(page,word,width,i)
        page.locator("#submit").click()
        expect(page.locator("#left")).to_have_text("3")
        expect(page.locator("#info")).to_contain_text("déjà été essayés")
        for word in words:tile(page,word).click()
        for wrong in [
            ["violon","chêne","brie","Mars"],
            ["flûte","érable","comté","Vénus"],
            ["harpe","saule","roquefort","Jupiter"]
        ]:
            for i,word in enumerate(wrong):select(page,word,width,i)
            page.locator("#submit").click()
        expect(page.locator("#left")).to_have_text("0")
        expect(page.locator("#result")).to_have_attribute("data-state","lost")
        expect(page.locator("#grid button:disabled")).to_have_count(16)
        expect(page.locator("#undo")).to_be_disabled()
        page.keyboard.press("Control+z")
        expect(page.locator("#result")).to_have_attribute("data-state","lost")
        expect(page.locator("#left")).to_have_text("0")
        # Solutions are optional, not silently counted as found.
        expect(page.locator("#solutions")).to_be_hidden()
        page.locator("#reveal").click()
        expect(page.locator("#solutions .solution")).to_have_count(4)
        expect(page.locator("#families-count")).to_have_text("0 / 4")
        expect(page.locator("#grid")).to_be_hidden()
        page.locator("#reset").click()
        expect(page.locator("#solutions")).to_be_hidden()
        expect(page.locator("#grid button:visible")).to_have_count(16)
        expect(page.locator("#left")).to_have_text("4")

    puzzles=page.evaluate("QuatreFamilles.puzzles")
    for index,puzzle in enumerate(puzzles):
        expect(page.locator("#level")).to_have_value(str(index))
        expect(page.locator("#grid button:visible")).to_have_count(16)
        assert page.locator("#grid button").evaluate_all("els=>els.every(e=>e.scrollWidth<=e.clientWidth)"),(width,index)
        for group_index,group in enumerate(puzzle["groups"]):
            for step,word in enumerate(group["words"]):
                select(page,word,width,step)
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"),(width,index,word)
                assert tile(page,word).evaluate("e=>e.scrollWidth<=e.clientWidth && e.scrollHeight<=e.clientHeight+1"),(width,index,word)
            expect(page.locator("#selection-count")).to_have_text("4 / 4")
            page.locator("#submit").click()
            expect(page.locator("#found .family")).to_have_count(group_index+1)
            expect(page.locator(f'#found [data-family="{group_index}"] strong')).to_have_text(group["theme"])
            for word in group["words"]:expect(tile(page,word)).to_be_hidden()
            animation=page.locator(f'#found [data-family="{group_index}"]').evaluate("e=>getComputedStyle(e).animationName")
            assert animation==("none" if reduced else "family-in")
            expect(page.locator("#families-count")).to_have_text(f"{group_index+1} / 4")
            expect(page.locator("#selection-count")).to_have_text("0 / 4")
        expect(page.locator("#result")).to_have_attribute("data-state","won")
        expect(page.locator("#left")).to_have_text("4")
        expect(page.locator("#grid")).to_be_hidden()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        if index < len(puzzles)-1:
            expect(page.locator("#next")).to_be_focused()
            page.keyboard.press("Enter")
        else: expect(page.locator("#next")).to_be_hidden()
    page.locator("#level").select_option("0")
    expect(page.locator("#grid button:visible")).to_have_count(16)
    expect(page.locator("#found .family")).to_have_count(0)
    assert not errors,errors
    assert requests and all(url.startswith(origin) for url in requests),requests
    page.close()


def main():
    server=ThreadingHTTPServer(("127.0.0.1",0),partial(QuietHandler,directory=GAME))
    worker=Thread(target=server.serve_forever,daemon=True);worker.start()
    origin=f"http://127.0.0.1:{server.server_port}/"
    try:
        with sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"),args=["--no-sandbox"])
            for width,height,reduced in ((320,620,True),(390,844,False),(430,932,False),(1280,900,False)):
                check_page(browser,origin,width,height,reduced)
            browser.close()
    finally:
        server.shutdown();worker.join(timeout=3)
    print("Quatre familles: six grilles, 24 familles, clavier/tactile, indice, erreurs distinctes, animation et 320/390/430/1280px sans débordement.")


if __name__=="__main__":main()

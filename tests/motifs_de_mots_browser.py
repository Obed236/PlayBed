"""Browser QA for the exact first-party word game, only on localhost."""
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
import os
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright,expect
from sandboxed_chromium import launch

GAME=Path(__file__).resolve().parents[1]/"studio/games/motifs-de-mots"
TARGETS=["pomme","papaye","kayak","maman","aurore","église","tatou","citron"]
PATTERNS=["12334","121234","12321","12123","123435","123451","12134","123456"]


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
    if step%3==0:
        slot=button.evaluate("e=>Array.from(e.parentElement.children).indexOf(e)+1")
        page.keyboard.press(str(slot))
    elif width<700:
        button.tap()
    else:
        button.focus()
        page.keyboard.press("Enter")
        expect(button).to_be_focused()
    expect(button).to_have_attribute("aria-pressed","true")
    expect(page.locator("#info")).to_contain_text(word)


def check_page(browser,origin,width,height,reduced):
    page=browser.new_page(viewport={"width":width,"height":height},is_mobile=width<700,
                          has_touch=width<700,reduced_motion="reduce" if reduced else "no-preference")
    errors,requests=[],[]
    page.on("pageerror",lambda e: errors.append(str(e)))
    page.on("console",lambda msg:errors.append(msg.text) if msg.type=="error" else None)
    page.on("request",lambda req:requests.append(req.url))
    page.route("**/*",lambda route:route.continue_() if route.request.url.startswith(origin) else route.abort())
    # Deterministic random source for QA; production uses Math.random.
    page.add_init_script("let qaSeed=123; Math.random=()=>((qaSeed=(Math.imul(qaSeed,1664525)+1013904223)>>>0)/2**32)")
    page.goto(origin)
    expect(page.get_by_role("heading",name="Motifs de mots")).to_be_visible()
    assert page.evaluate("innerWidth")==width
    expect(page.locator("#left")).to_have_text("3")
    expect(page.locator("#score")).to_have_text("0 / 8")
    expect(page.locator("#options button")).to_have_count(6)
    assert all(button.bounding_box()["height"]>=44 and button.bounding_box()["width"]>=44 for button in page.locator("#options button").all())
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    if os.getenv("MOTIFS_SCREENSHOT"):
        page.screenshot(path=f"/tmp/motifs-de-mots-{width}.png",full_page=True)

    if width==320:
        page.locator("#validate").click()
        expect(page.locator("#left")).to_have_text("3")
        expect(page.locator("#info")).to_contain_text("Choisis un mot")
        select(page,"pomme",width,0)
        expect(page.locator("#left")).to_have_text("3")
        select(page,"balle",width,1)
        page.keyboard.press("Control+z")
        expect(tile(page,"pomme")).to_have_attribute("aria-pressed","true")
        page.locator("#undo").click()
        expect(page.locator("#options button[aria-pressed=true]")).to_have_count(0)
        # Hint cannot spend a try, nor can a rejected word be resubmitted.
        page.locator("#hint").click()
        expect(page.locator("#hint-text")).to_contain_text("« P »")
        expect(page.locator("#left")).to_have_text("3")
        expect(page.locator("#hint")).to_be_disabled()
        select(page,"balle",width,0)
        page.locator("#validate").click()
        expect(page.locator("#left")).to_have_text("2")
        expect(page.locator("#info")).to_contain_text("suit le motif, mais pas la définition")
        expect(tile(page,"balle")).to_be_disabled()
        expect(tile(page,"balle")).to_have_attribute("aria-label","balle, Autre définition")
        page.keyboard.press("Control+z")
        expect(page.locator("#left")).to_have_text("2")
        select(page,"poire",width,1)
        page.locator("#validate").click()
        expect(page.locator("#left")).to_have_text("1")
        expect(page.locator("#info")).to_contain_text("ne suit pas le motif")
        select(page,"prune",width,2)
        page.locator("#validate").click()
        expect(page.locator("#left")).to_have_text("0")
        expect(page.locator("#result")).to_have_attribute("data-state","lost")
        expect(page.locator("#options button:disabled")).to_have_count(6)
        expect(tile(page,"pomme")).to_have_attribute("aria-label","pomme, Solution")
        expect(page.locator("#undo")).to_be_disabled()
        page.keyboard.press("Control+z")
        expect(page.locator("#result")).to_have_attribute("data-state","lost")
        expect(page.locator("#score")).to_have_text("0 / 8")
        page.locator("#reset").click()
        expect(page.locator("#left")).to_have_text("3")
        expect(page.locator("#hint-text")).to_be_hidden()
        expect(page.locator("#result")).to_have_attribute("data-state","playing")

    for index,(word,pattern) in enumerate(zip(TARGETS,PATTERNS)):
        expect(page.locator("#level")).to_have_value(str(index))
        expect(page.locator("#left")).to_have_text("3")
        expect(page.locator("#score")).to_have_text(f"{index} / 8")
        assert "".join(page.locator(".pattern-tile").all_text_contents())==pattern
        assert page.locator(".pattern-tile").count()==len(pattern)
        assert page.locator(".pattern-tile").evaluate_all("els=>els.every(e=>e.scrollWidth<=e.clientWidth)")
        assert page.locator("#options button").evaluate_all("els=>els.every(e=>e.scrollWidth<=e.clientWidth)")
        if index==5:
            page.locator("#hint").click()
            expect(page.locator("#hint-text")).to_contain_text("« É »")
            expect(page.locator("#left")).to_have_text("3")
        select(page,word,width,index)
        expect(page.locator("#left")).to_have_text("3")
        if width<700: page.locator("#validate").tap()
        else: page.locator("#validate").press("Enter")
        expect(page.locator("#result")).to_have_attribute("data-state","won")
        expect(page.locator("#score")).to_have_text(f"{index+1} / 8")
        expect(page.locator("#left")).to_have_text("3")
        expect(tile(page,word)).to_have_attribute("aria-label",word+", Solution")
        expect(page.locator("#undo")).to_be_disabled()
        animation=page.locator(".pattern-tile").first.evaluate("e=>getComputedStyle(e).animationName")
        assert animation==("none" if reduced else "reveal")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"),(width,word)
        if index<7:
            expect(page.locator("#next")).to_be_focused()
            page.keyboard.press("Enter")
        else:
            expect(page.locator("#next")).to_be_hidden()
            expect(page.locator("#new-series")).to_be_focused()
    # Replaying a completed round cannot inflate local progress; only the
    # explicit new series action clears it.
    page.locator("#level").select_option("0")
    expect(page.locator("#score")).to_have_text("8 / 8")
    select(page,"pomme",width,1)
    page.locator("#validate").click()
    expect(page.locator("#score")).to_have_text("8 / 8")
    page.locator("#new-series").click()
    expect(page.locator("#score")).to_have_text("0 / 8")
    expect(page.locator("#left")).to_have_text("3")
    expect(page.locator("#result")).to_have_attribute("data-state","playing")
    assert not errors,errors
    assert requests and all(url.startswith(origin) for url in requests),requests
    page.close()


def main():
    server=ThreadingHTTPServer(("127.0.0.1",0),partial(QuietHandler,directory=GAME))
    worker=Thread(target=server.serve_forever,daemon=True);worker.start()
    origin=f"http://127.0.0.1:{server.server_port}/"
    try:
        with sync_playwright() as pw:
            browser=launch(pw)
            for width,height,reduced in ((320,620,True),(390,844,False),(430,932,False),(1280,900,False)):
                check_page(browser,origin,width,height,reduced)
            browser.close()
    finally:
        server.shutdown();worker.join(timeout=3)
    print("Motifs de mots: huit manches, leurres, clavier/tactile, indice, essais, score unique et mouvement réduit, 320/390/430/1280px sans débordement.")


if __name__=="__main__":main()

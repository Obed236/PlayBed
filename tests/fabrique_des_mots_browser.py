"""Browser QA for the exact first-party word game, only on localhost."""
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
import os
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright,expect

GAME=Path(__file__).resolve().parents[1]/"studio/games/fabrique-des-mots"
TARGETS=[
    ("invisiblement",["in","visible","ment"]),("incroyable",["in","croy","able"]),
    ("surveillance",["sur","veill","ance"]),("recommencer",["re","commenc","er"]),
    ("débranchement",["dé","branch","ement"]),("préchauffage",["pré","chauff","age"]),
    ("international",["inter","nation","al"]),("multicolore",["multi","color","e"])
]


class QuietHandler(SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path=="/favicon.ico":
            self.send_response(204)
            self.end_headers()
        else: super().do_GET()

    def log_message(self,*_): pass


def option(page,slot,part):
    return page.locator(f'button[data-slot="{slot}"][data-part="{part}"]')


def choose(page,slot,part,width):
    button=option(page,slot,part)
    expect(button).to_be_enabled()
    if slot%2==0:
        button.focus()
        page.keyboard.press("Enter")
        expect(button).to_be_focused()
    elif width<700:
        button.tap()
    else:
        button.click()
    expect(button).to_have_attribute("aria-pressed","true")
    expect(page.locator(f'.part[data-slot="{slot}"] strong')).to_have_text(part)


def check_page(browser,origin,width,height,reduced):
    page=browser.new_page(viewport={"width":width,"height":height},is_mobile=width<700,
                          has_touch=width<700,reduced_motion="reduce" if reduced else "no-preference")
    errors,requests=[],[]
    page.on("pageerror",lambda e: errors.append(str(e)))
    page.on("console",lambda msg:errors.append(msg.text) if msg.type=="error" else None)
    page.on("request",lambda req:requests.append(req.url))
    page.route("**/*",lambda route:route.continue_() if route.request.url.startswith(origin) else route.abort())
    # Deterministic test only; the production engine uses Math.random.
    page.add_init_script("let qaSeed=123; Math.random=()=>((qaSeed=(Math.imul(qaSeed,1664525)+1013904223)>>>0)/2**32)")
    page.goto(origin)
    expect(page.get_by_role("heading",name="Fabrique des mots")).to_be_visible()
    assert page.evaluate("innerWidth")==width
    expect(page.locator("#left")).to_have_text("3")
    assert page.locator("#slots button").count()==12
    assert all(button.bounding_box()["height"]>=44 for button in page.locator("#slots button").all())
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    if os.getenv("FABRIQUE_SCREENSHOT"):
        page.screenshot(path=f"/tmp/fabrique-{width}.png",full_page=True)

    if width==320:
        page.locator("#validate").click()
        expect(page.locator("#left")).to_have_text("3")
        expect(page.locator("#info")).to_contain_text("Il manque")
        choose(page,0,"re",width)
        expect(page.locator(".part[data-slot='0']")).to_have_class("part filled inserted")
        page.locator("#hint").click()
        expect(page.locator(".part[data-slot='0'] strong")).to_have_text("in")
        expect(page.locator(".part[data-slot='0'] .part-note")).to_have_text("Indice")
        page.keyboard.press("Control+z")
        expect(page.locator(".part[data-slot='0'] strong")).to_have_text("re")
        expect(page.locator(".part[data-slot='0'] .part-note")).to_have_text("Choisi")
        page.locator("#undo").click()
        expect(page.locator(".part[data-slot='0'] strong")).to_have_text("···")
        # A first wrong validation spends one attempt; repeat does not.
        for slot,part in enumerate(["re","visible","age"]): choose(page,slot,part,width)
        page.locator("#validate").click()
        expect(page.locator("#left")).to_have_text("2")
        page.locator("#validate").click()
        expect(page.locator("#left")).to_have_text("2")
        expect(page.locator("#info")).to_contain_text("déjà été essayé")
        # Undo a selection without restoring spent attempts.
        page.locator("#undo").click()
        expect(page.locator("#left")).to_have_text("2")
        choose(page,2,"al",width)
        page.locator("#validate").click()
        expect(page.locator("#left")).to_have_text("1")
        choose(page,0,"dé",width)
        page.locator("#validate").click()
        expect(page.locator("#left")).to_have_text("0")
        expect(page.locator("#result")).to_have_attribute("data-state","lost")
        expect(page.locator("#slots button:disabled")).to_have_count(12)
        expect(page.locator("#undo")).to_be_disabled()
        expect(page.locator("#hint")).to_be_disabled()
        expect(page.locator("#validate")).to_be_disabled()
        expect(page.locator("#explanation")).to_contain_text("invisiblement")
        page.keyboard.press("Control+z")
        expect(page.locator("#result")).to_have_attribute("data-state","lost")
        expect(page.locator("#left")).to_have_text("0")
        page.locator("#reset").click()
        expect(page.locator("#left")).to_have_text("3")
        expect(page.locator("#result")).to_have_attribute("data-state","playing")
        expect(page.locator(".part.filled")).to_have_count(0)

    for index,(word,parts) in enumerate(TARGETS):
        expect(page.locator("#level")).to_have_value(str(index))
        expect(page.locator("#left")).to_have_text("3")
        expect(page.locator(".part.filled")).to_have_count(0)
        for slot,part in enumerate(parts):
            choose(page,slot,part,width)
            animation=page.locator(f'.part[data-slot="{slot}"]').evaluate("e => getComputedStyle(e).animationName")
            assert animation == ("none" if reduced else "insert"),(animation,width)
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"),(width,word)
            assert page.locator(".option,.part").evaluate_all("els=>els.every(e=>e.scrollWidth<=e.clientWidth)"),(width,word)
        expect(page.locator("#word-preview")).to_have_text(word)
        page.locator("#validate").click()
        expect(page.locator("#result")).to_have_attribute("data-state","won")
        expect(page.locator("#info")).to_contain_text(word)
        expect(page.locator("#explanation")).to_contain_text(word)
        expect(page.locator("#left")).to_have_text("3")
        expect(page.locator("#undo")).to_be_disabled()
        if index < len(TARGETS)-1:
            expect(page.locator("#next")).to_be_focused()
            page.keyboard.press("Enter")
        else: expect(page.locator("#next")).to_be_hidden()
    page.locator("#level").select_option("0")
    expect(page.locator(".part.filled")).to_have_count(0)
    expect(page.locator("#left")).to_have_text("3")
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
    print("Fabrique des mots: huit mots, clavier/tactile, indice, trois échecs distincts, animation, 320/390/430/1280px sans débordement.")


if __name__=="__main__":main()

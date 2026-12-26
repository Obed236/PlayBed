"""Browser QA for the exact first-party candidate; only local requests."""
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
import os
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright,expect

GAME=Path(__file__).resolve().parents[1]/"studio/games/passerelle-des-lettres"
PATHS=[
    ["PONT","PORT","PART"],
    ["ROBE","LOBE","LOGE"],
    ["VERT","VERS","MERS","MURS"],
    ["VITRE","VIVRE"],
    ["POSTE","PISTE","LISTE"],
    ["VERRE","VERTE","PERTE","PORTE"],
]
LIMITS=[4,4,5,3,4,5]


class QuietHandler(SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path=="/favicon.ico":
            self.send_response(204)
            self.end_headers()
        else: super().do_GET()

    def log_message(self,*_): pass


def choose(page,word,width,step):
    button=page.locator(f'[data-word="{word}"]')
    expect(button).to_be_enabled()
    if step%3==0:
        slot=button.evaluate("e=>Array.from(e.parentElement.children).indexOf(e)+1")
        page.keyboard.press(str(slot))
    elif width<700:
        button.tap()
    else:
        button.focus()
        page.keyboard.press("Enter")


def check_page(browser,origin,width,height,reduced):
    page=browser.new_page(viewport={"width":width,"height":height},is_mobile=width<700,
                          has_touch=width<700,reduced_motion="reduce" if reduced else "no-preference")
    errors,requests=[],[]
    page.on("pageerror",lambda e: errors.append(str(e)))
    page.on("console",lambda msg:errors.append(msg.text) if msg.type=="error" else None)
    page.on("request",lambda req:requests.append(req.url))
    page.route("**/*",lambda route:route.continue_() if route.request.url.startswith(origin) else route.abort())
    page.goto(origin)
    expect(page.get_by_role("heading",name="Passerelle des lettres")).to_be_visible()
    assert page.evaluate("innerWidth")==width
    expect(page.locator("#left")).to_have_text("4")
    expect(page.locator("#chain li")).to_have_count(1)
    assert all(button.bounding_box()["height"]>=44 for button in page.locator("#bank button").all())
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    if os.getenv("PASSERELLE_SCREENSHOT"):
        page.screenshot(path=f"/tmp/passerelle-{width}.png",full_page=True)

    if width==320:
        # Illegal two-letter jump is accessible but refused and not charged.
        page.locator('[data-word="PART"]').click()
        expect(page.locator("#left")).to_have_text("4")
        expect(page.locator("#chain li")).to_have_count(1)
        expect(page.locator("#info")).to_contain_text("ne diffère pas")
        # A previous bug offered a path with too few remaining steps.
        for word in ("MORT","PORT","PORE"): page.locator(f'[data-word="{word}"]').click()
        expect(page.locator("#left")).to_have_text("1")
        page.locator("#hint").click()
        expect(page.locator("#info")).to_contain_text("Aucun chemin")
        expect(page.locator(".hinted")).to_have_count(0)
        page.locator('[data-word="PARE"]').click()
        expect(page.locator("#result")).to_have_attribute("data-state","lost")
        expect(page.locator("#left")).to_have_text("0")
        expect(page.locator("#bank button:disabled")).to_have_count(6)
        page.keyboard.press("1")
        expect(page.locator("#chain li")).to_have_count(5)
        page.keyboard.press("Control+z")
        expect(page.locator("#result")).to_have_attribute("data-state","playing")
        expect(page.locator("#left")).to_have_text("1")
        page.locator("#reset").click()
        expect(page.locator("#chain li")).to_have_count(1)
        # A dead end is terminal even with budget left, and undo is effective.
        page.locator("#level").select_option("1")
        page.locator('[data-word="RASE"]').click()
        expect(page.locator("#result")).to_have_attribute("data-state","lost")
        expect(page.locator("#info")).to_contain_text("Impasse")
        expect(page.locator("#left")).to_have_text("3")
        page.locator("#undo").click()
        expect(page.locator("#result")).to_have_attribute("data-state","playing")
        page.locator("#level").select_option("0")

    for index,path in enumerate(PATHS):
        expect(page.locator("#level")).to_have_value(str(index))
        expect(page.locator("#left")).to_have_text(str(LIMITS[index]))
        expect(page.locator("#chain li")).to_have_count(1)
        page.locator("#hint").click()
        expect(page.locator(".bank-word.hinted")).to_have_count(1)
        for step,word in enumerate(path):
            choose(page,word,width,step)
            expect(page.locator("#left")).to_have_text(str(LIMITS[index]-step-1))
            expect(page.locator("#chain li")).to_have_count(step+2)
            expect(page.locator("#chain li[aria-current=step]")).to_contain_text(word)
            expect(page.locator("#chain li.current")).to_have_attribute("aria-label",__import__("re").compile(f"{word}.*devient"))
            assert page.locator("#chain .current .word").evaluate("e => getComputedStyle(e).animationName") == ("none" if reduced else "land")
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"),(width,index,word)
            assert page.locator(".word").evaluate_all("els=>els.every(e=>e.scrollWidth<=e.clientWidth)"),(width,index,word)
            expect(page.locator(f'[data-word="{word}"]')).to_be_disabled()
        expect(page.locator("#result")).to_have_attribute("data-state","won")
        expect(page.locator("#info")).to_contain_text(f"en {len(path)} pas")
        page.locator("#undo").click()
        expect(page.locator("#result")).to_have_attribute("data-state","playing")
        expect(page.locator("#left")).to_have_text(str(LIMITS[index]-len(path)+1))
        choose(page,path[-1],width,1)
        expect(page.locator("#result")).to_have_attribute("data-state","won")
        if index < len(PATHS)-1:
            expect(page.locator("#next")).to_be_focused()
            page.keyboard.press("Enter")
        else: expect(page.locator("#next")).to_be_hidden()
    page.locator("#level").select_option("0")
    expect(page.locator("#chain li")).to_have_count(1)
    expect(page.locator("#left")).to_have_text("4")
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
    print("Passerelle des lettres: six routes, impasse, budget, indice, tactile/clavier, 320/390/430/1280px sans débordement.")


if __name__=="__main__":main()

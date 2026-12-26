"""Browser checks for the exact submitted first-party word game, on localhost."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright, expect

GAME = Path(__file__).resolve().parents[1] / "studio/games/mots-en-cascade"


class QuietHandler(SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/favicon.ico":
            self.send_response(204)
            self.end_headers()
        else:
            super().do_GET()

    def log_message(self, *_):
        pass


def target(page):
    return page.evaluate("CascadeRules.current(session).puzzle")


def press_answer(page, width, index):
    answer=target(page)[1]
    button=page.locator(f'[data-fragment="{answer}"]')
    expect(button).to_be_enabled()
    if index%3==0:
        slot=page.locator("#options button").evaluate_all("(buttons,answer)=>buttons.findIndex(b=>b.dataset.fragment===answer)+1",answer)
        page.keyboard.press(str(slot))
    elif width<700:
        button.tap()
    else:
        button.focus()
        page.keyboard.press("Enter")


def check_page(browser, origin, width, height, reduced, seen, seed):
    page=browser.new_page(viewport={"width":width,"height":height},is_mobile=width<700,
                          has_touch=width<700,reduced_motion="reduce" if reduced else "no-preference")
    errors,requests=[],[]
    page.on("pageerror",lambda error:errors.append(str(error)))
    page.on("console",lambda msg:errors.append(msg.text) if msg.type=="error" else None)
    page.on("request",lambda req:requests.append(req.url))
    page.route("**/*",lambda route:route.continue_() if route.request.url.startswith(origin) else route.abort())
    # Deterministic random source provided by the test only; production uses Math.random.
    page.add_init_script(f"let randomSeed={seed}; Math.random=()=>((randomSeed=(Math.imul(randomSeed,1664525)+1013904223)>>>0)/2**32)")
    page.goto(origin)
    expect(page.get_by_role("heading",name="Mots en cascade")).to_be_visible()
    assert page.evaluate("innerWidth")==width
    expect(page.locator("#progress")).to_have_text("1 / 10")
    expect(page.locator("#lives")).to_have_text("4 / 4")
    expect(page.locator("#score")).to_have_text("0 pts")
    assert page.locator("#options button").count()==4
    assert all(button["height"]>=44 for button in [b.bounding_box() for b in page.locator("#options button").all()])
    if os.getenv("CASCADE_SCREENSHOT"):
        page.screenshot(path=f"/tmp/mots-en-cascade-{width}.png",full_page=True)

    # Real hint and wrong answer handling, scoring, loss and restart.
    if width==320:
        answer=target(page)[1]
        page.locator("#hint").click()
        expect(page.locator("#left")).to_have_text(answer[0]+"·"*(len(answer)-1))
        expect(page.locator("#right")).to_have_text(answer[0]+"·"*(len(answer)-1))
        expect(page.locator("#hint")).to_be_disabled()
        expect(page.locator("#options button[data-state=excluded]")).to_have_count(1)
        expect(page.locator("#lives")).to_have_text("4 / 4")
        # Disabled key must not spend any additional lives.
        excluded=page.locator("#options button[data-state=excluded]").evaluate("e=>Array.from(e.parentElement.children).indexOf(e)+1")
        page.keyboard.press(str(excluded))
        expect(page.locator("#lives")).to_have_text("4 / 4")
        press_answer(page,width,0)
        expect(page.locator("#score")).to_have_text("5 pts")
        expect(page.locator("#next")).to_be_focused()
        page.locator("#next").click()
        answer=target(page)[1]
        wrong=page.locator(f'#options button:not([data-fragment="{answer}"])').first
        wrong.click()
        expect(wrong).to_have_attribute("data-state","wrong")
        expect(page.locator("#lives")).to_have_text("3 / 4")
        expect(page.locator("#streak")).to_have_text("0")
        press_answer(page,width,1)
        expect(page.locator("#score")).to_have_text("15 pts")
        page.locator("#next").click()
        answer=target(page)[1]
        for wrong in page.locator(f'#options button:not([data-fragment="{answer}"])').all():
            wrong.click()
        expect(page.locator("#info")).to_have_attribute("data-outcome","lost")
        expect(page.locator("#lives")).to_have_text("0 / 4")
        expect(page.locator("#score")).to_have_text("15 pts")
        expect(page.locator("#options button:disabled")).to_have_count(4)
        expect(page.locator("#hint")).to_be_disabled()
        page.keyboard.press("1")
        expect(page.locator("#score")).to_have_text("15 pts")
        expect(page.locator("#next")).to_have_text("Rejouer")
        page.locator("#next").click()
        expect(page.locator("#progress")).to_have_text("1 / 10")
        expect(page.locator("#score")).to_have_text("0 pts")
        expect(page.locator("#lives")).to_have_text("4 / 4")
    # Win entire games through real controls. Ensure all puzzle presentations
    # are exercised across the test's deterministic random sequences.
    for i in range(10):
        a,c,b,first,second=target(page)
        seen.add((a+c,c+b))
        expect(page.locator("#prefix")).to_have_text(a)
        expect(page.locator("#suffix")).to_have_text(b)
        expect(page.locator("#first")).to_have_text(first)
        expect(page.locator("#second")).to_have_text(second)
        expect(page.locator("#left")).to_have_text("·"*len(c))
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"),(width,a+c)
        # Cards themselves cannot clip their words even on a narrow phone.
        assert page.locator(".word").evaluate_all("els=>els.every(e=>e.scrollWidth<=e.clientWidth)")
        press_answer(page,width,i)
        expect(page.locator("#left")).to_have_text(c)
        expect(page.locator("#right")).to_have_text(c)
        expect(page.locator("#leftWord")).to_have_attribute("aria-label",a+c)
        expect(page.locator("#rightWord")).to_have_attribute("aria-label",c+b)
        expect(page.locator("#options button[data-state=solution]")).to_have_count(1)
        assert page.locator("#left").evaluate("e=>getComputedStyle(e).animationName") == ("none" if reduced else "reveal")
        expect(page.locator("#info")).to_have_attribute("data-outcome","won" if i==9 else "correct")
        expect(page.locator("#next")).to_be_focused()
        if i<9: page.keyboard.press("Enter")
    expect(page.locator("#score")).to_have_text("160 pts")
    expect(page.locator("#runProgress")).to_have_attribute("value","10")
    expect(page.locator("#lives")).to_have_text("4 / 4")
    expect(page.locator("#streak")).to_have_text("10")
    page.locator("#reset").click()
    expect(page.locator("#progress")).to_have_text("1 / 10")
    expect(page.locator("#score")).to_have_text("0 pts")
    expect(page.locator("#streak")).to_have_text("0")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert not errors, errors
    assert requests and all(url.startswith(origin) for url in requests),requests
    page.close()


def main():
    server=ThreadingHTTPServer(("127.0.0.1",0),partial(QuietHandler,directory=GAME))
    worker=Thread(target=server.serve_forever,daemon=True);worker.start()
    origin=f"http://127.0.0.1:{server.server_port}/"
    try:
        with sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"),args=["--no-sandbox"])
            seen=set()
            widths=((320,620,True,10),(390,844,False,21),(430,932,False,32),(1440,900,False,43))
            for width,height,reduced,seed in widths:
                check_page(browser,origin,width,height,reduced,seen,seed)
            # If four seeds did not reach all 23, exercise more full games.
            for seed in range(50,60):
                if len(seen)==23: break
                check_page(browser,origin,390,844,False,seen,seed)
            assert len(seen)==23,seen
            browser.close()
    finally:
        server.shutdown();worker.join(timeout=3)
    print("Mots en cascade: 23 duos parcourus, tactile et clavier, indice, victoire/défaite et animation, 320/390/430/1440px.")


if __name__=="__main__":
    main()

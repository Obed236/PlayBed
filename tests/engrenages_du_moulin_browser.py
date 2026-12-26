"""Actual standalone first-party game, served locally with no external requests."""
import functools
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
import os
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright,expect
GAME=Path(__file__).resolve().parents[1]/"studio/games/engrenages-du-moulin"

class Handler(SimpleHTTPRequestHandler):
    def log_message(self,*_):pass

def main():
    server=ThreadingHTTPServer(("127.0.0.1",0),functools.partial(Handler,directory=GAME))
    t=Thread(target=server.serve_forever,daemon=True);t.start();base=f"http://127.0.0.1:{server.server_port}/"
    try:
        with sync_playwright() as p:
            b=p.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH") or None,args=["--no-sandbox"])
            errors=[]
            wins=[[12,8,24],[24,8,16],[12,16,8,24],[8,16,12,24],[24,8,12,16,12],[12,24,8,16,16]]
            for width,height in ((320,568),(390,844),(430,932),(1280,900)):
                page=b.new_page(viewport={"width":width,"height":height},has_touch=width<500,reduced_motion="reduce")
                page.route("**/*",lambda route:route.continue_() if route.request.url.startswith(base) else route.abort())
                page.on("pageerror",lambda e:errors.append(str(e)))
                page.on("console",lambda m:errors.append(m.text) if m.type=="error" else None)
                assert page.goto(base).status==200
                expect(page.locator("#left")).to_have_text("3")
                expect(page.locator("#undo")).to_be_disabled()
                page.locator("#launch").click()
                expect(page.locator("#info")).to_contain_text("axes libres")
                expect(page.locator("#left")).to_have_text("3")
                expect(page.locator('[data-peg="0"]')).to_be_focused()
                def place(i,size,touch=False,keyboard=False):
                    gear=page.locator(f'[data-size="{size}"]')
                    peg=page.locator(f'[data-peg="{i}"]')
                    if gear.get_attribute("aria-pressed")!="true":
                        if keyboard:gear.focus();page.keyboard.press("Enter")
                        elif touch:gear.tap()
                        else:gear.click()
                    expect(gear).to_have_attribute("aria-pressed","true")
                    if keyboard:peg.focus();page.keyboard.press("Space")
                    elif touch:peg.tap()
                    else:peg.click()
                place(1,8,touch=width<500,keyboard=width>=500)
                expect(page.locator('[data-peg="1"]')).to_contain_text("Non relié")
                expect(page.locator('[data-size="8"]')).to_be_disabled()
                page.locator('[data-size="8"]').dispatch_event("click")
                expect(page.locator('[data-size="8"]')).to_have_attribute("aria-pressed","false")
                page.keyboard.press("Control+z")
                expect(page.locator('[data-peg="1"]')).to_contain_text("Libre")
                expect(page.locator('[data-size="8"]')).to_have_attribute("aria-pressed","true")
                expect(page.locator('[data-peg="1"]')).to_be_focused()
                page.locator('[data-peg="1"]').click()
                page.locator('[data-peg="1"]').click()
                expect(page.locator('[data-peg="1"]')).to_contain_text("Libre")
                page.locator("#reset").click()
                # 3 failed launches consume exactly 3 attempts; no undo resurrection.
                for i,size in enumerate([24,12,8]):place(i,size)
                for remaining in (2,1,0):
                    page.locator("#launch").click();expect(page.locator("#left")).to_have_text(str(remaining))
                    assert page.locator(".peg.fault").count()>0
                expect(page.locator("#result")).to_have_attribute("data-state","lost")
                expect(page.locator("#undo")).to_be_disabled()
                page.keyboard.press("Control+z")
                expect(page.locator("#result")).to_have_attribute("data-state","lost")
                expect(page.locator("#left")).to_have_text("0")
                page.locator("#launch").dispatch_event("click")
                expect(page.locator("#left")).to_have_text("0")
                page.locator("#reset").click()
                for ix,solution in enumerate(wins):
                    expect(page.locator("#level")).to_have_value(str(ix))
                    expect(page.locator("#progress-label")).to_have_text(f"0 / {len(solution)} roues posées")
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                    for el in page.locator(".peg,.gear-choice").all():
                        rect=el.bounding_box();assert rect["width"]>=44 and rect["height"]>=44
                        assert el.get_attribute("aria-label")
                    for i,size in enumerate(solution):place(i,size)
                    expect(page.locator("#progress-label")).to_have_text(f"{len(solution)} / {len(solution)} roues posées")
                    page.locator("#launch").click()
                    expect(page.locator("#result")).to_have_attribute("data-state","won")
                    expect(page.locator("#info")).to_contain_text("+18" if len(solution)%2 else "-18")
                    expect(page.locator("#undo")).to_be_disabled()
                    expect(page.locator(".peg:disabled")).to_have_count(len(solution))
                    assert page.locator(".gear-wheel[data-spin]").first.evaluate("(e)=>getComputedStyle(e).animationName")=="none"
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                    if ix<5:page.locator("#next").click()
                    else:expect(page.locator("#next")).to_be_hidden()
                page.locator("#level").select_option("0")
                expect(page.locator("#left")).to_have_text("3")
                page.close()
            # Verify actual animation and reduced-motion preference change.
            page=b.new_page(viewport={"width":390,"height":844},reduced_motion="no-preference")
            page.goto(base)
            for i,size in enumerate(wins[0]):page.locator(f'[data-size="{size}"]').click();page.locator(f'[data-peg="{i}"]').click()
            page.locator("#launch").click()
            assert page.locator(".gear-wheel[data-spin]").count()==5
            assert page.locator(".gear-wheel[data-spin=reverse]").first.evaluate("(e)=>getComputedStyle(e).animationDirection")=="reverse"
            page.emulate_media(reduced_motion="reduce")
            assert page.locator(".gear-wheel[data-spin]").first.evaluate("(e)=>getComputedStyle(e).animationName")=="none"
            assert not errors,errors
            b.close()
    finally:server.shutdown();t.join()
    print("Engrenages du moulin : 6 niveaux, refus, trois échecs terminaux, stock, annulation/rejeu, clavier/tactile, animation/mouvement réduit ; 320/390/430/1280px.")

if __name__=="__main__":main()

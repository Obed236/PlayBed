"""Standalone browser checks: actual scheduling, deadlines, pause and three services."""
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
import os
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright,expect
from sandboxed_chromium import launch
GAME=Path(__file__).resolve().parents[1]/"studio/games/cuisine-en-cadence"
PLANS=(
 ((0,None,None),(None,0,None),(None,None,None),(1,2,None),(None,None,0),(2,None,1),(None,None,2)),
 ((0,None,None),(None,0,None),(None,2,None),(1,None,0),(2,1,None),(4,None,2),(None,4,1),(3,None,4),(None,None,None),(None,None,3)),
 ((None,0,None),(1,None,None),(0,1,None),(2,None,0),(3,2,1),(None,4,2),(5,None,None),(4,None,3),(None,5,4),(None,None,5),(None,None,None)))
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*_):pass
    def do_GET(self):
        if self.path=="/favicon.ico":self.send_response(204);self.end_headers();return
        super().do_GET()
def main():
    server=ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=GAME))
    t=Thread(target=server.serve_forever,daemon=True);t.start();base=f"http://127.0.0.1:{server.server_port}/"
    try:
        with sync_playwright() as pw:
            b=launch(pw, inspect_command_line=True)
            cdp=b.new_browser_cdp_session()
            flags=cdp.send("Browser.getBrowserCommandLine")["arguments"]
            assert not any(arg in flags for arg in ("--no-sandbox","--disable-setuid-sandbox","--disable-seccomp-filter-sandbox")),flags
            cdp.detach()
            errors=[];blocked=[]
            for w,h in ((320,568),(390,844),(430,932),(1280,900)):
                touch=w<500
                page=b.new_page(viewport={"width":w,"height":h},is_mobile=touch,has_touch=touch,
                                reduced_motion="reduce" if w==430 else "no-preference")
                def guard(r):
                    if r.request.url.startswith(base):r.continue_()
                    else:blocked.append(r.request.url);r.abort()
                page.route("**/*",guard);page.on("pageerror",lambda e:errors.append(str(e)))
                page.on("console",lambda msg:errors.append(msg.text) if msg.type=="error" else None)
                assert page.goto(base).status==200
                csp=page.locator('meta[http-equiv="Content-Security-Policy"]').get_attribute("content")
                assert "default-src 'none'" in csp and "unsafe-inline" not in csp
                expect(page.locator("#tick")).to_have_text("0 / 8")
                expect(page.locator("#served")).to_have_text("0 / 3")
                expect(page.locator("#stations article")).to_have_count(3)
                expect(page.locator('[data-order="2"]')).to_be_disabled()
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                for el in page.locator("button:visible,select").all():
                    box=el.bounding_box();assert box["width"]>=44 and box["height"]>=44,(w,box)
                    assert el.evaluate("(el)=>el.scrollWidth <= el.clientWidth+1")
                # Replacement, cancel, pause, running-station protection.
                page.locator('[data-order="0"]').focus();page.keyboard.press("1")
                expect(page.locator('[data-order="0"]')).to_be_focused()
                expect(page.locator('[data-order="0"]')).to_have_attribute("aria-pressed","true")
                page.keyboard.press("2")
                expect(page.locator("#status")).to_contain_text("à la place de la commande 1")
                expect(page.locator('[data-order="1"]')).to_have_attribute("aria-pressed","true")
                expect(page.locator('[data-order="0"]')).to_have_attribute("aria-pressed","false")
                page.keyboard.press("3") # future order, no time or plan spent
                expect(page.locator("#status")).to_contain_text("indisponible")
                expect(page.locator("#tick")).to_have_text("0 / 8")
                expect(page.locator('[data-order="1"]')).to_have_attribute("aria-pressed","true")
                page.locator('[data-station="0"] button').click()
                expect(page.locator('[data-order="1"]')).to_have_attribute("aria-pressed","false")
                expect(page.locator('[data-order="1"]')).to_be_focused()
                page.locator('[data-order="1"]').click()
                page.keyboard.press("Escape");expect(page.locator("#pause")).to_have_text("Reprendre");expect(page.locator("#pause")).to_have_attribute("aria-pressed","true");expect(page.locator("#pause")).to_be_focused();expect(page.locator("#advance")).to_be_disabled()
                page.keyboard.press("1");expect(page.locator('[data-order="1"]')).to_have_attribute("aria-pressed","true")
                page.locator("#pause").click()
                expect(page.locator('[data-order="1"]')).to_be_focused()
                expect(page.locator("#pause")).to_have_attribute("aria-pressed","false")
                page.evaluate("Object.defineProperty(document,'hidden',{value:true,configurable:true});document.dispatchEvent(new Event('visibilitychange'));delete document.hidden")
                expect(page.locator("#pause")).to_have_text("Reprendre");page.locator("#pause").click()
                page.locator("#advance").click()
                expect(page.locator('[data-station="0"]')).to_have_attribute("data-state","running")
                expect(page.locator('[data-order="0"]')).to_be_disabled()
                expect(page.locator("#tick")).to_have_text("1 / 8")
                page.locator("#reset").click();expect(page.locator("#tick")).to_have_text("0 / 8")
                for _ in range(5):page.locator("#advance").click()
                expect(page.locator("#resultTitle")).to_have_text("Service perdu")
                expect(page.locator("#resultText")).to_contain_text("1")
                expect(page.locator("#advance")).to_be_disabled()
                page.keyboard.press("1");expect(page.locator("#tick")).to_have_text("5 / 8")
                page.locator("#retry").click()
                saw_parallel=False
                for ix,plans in enumerate(PLANS):
                    page.locator("#mission").select_option(str(ix))
                    expect(page.locator("#orders article")).to_have_count((3,5,6)[ix])
                    for turn,plan in enumerate(plans):
                        for station,order in enumerate(plan):
                            if order is None:continue
                            button=page.locator(f'[data-order="{order}"]')
                            expect(button).to_be_enabled()
                            if touch:button.tap()
                            else:button.focus();page.keyboard.press(str(order+1))
                            expect(button).to_have_attribute("aria-pressed","true")
                            expect(page.locator(f'[data-station="{station}"]')).to_have_attribute("data-state","planned")
                        occupied=page.locator('#stations article[data-state="planned"], #stations article[data-state="running"]').count()
                        expect(page.locator("#busy")).to_have_text(f"{occupied} / 3")
                        saw_parallel=saw_parallel or occupied==3
                        if touch:page.locator("#advanceBottom").tap()
                        else:page.locator("#advance").press("Enter")
                        expect(page.locator("#tick")).to_contain_text(str(turn+1)+" /")
                        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"),(w,ix,turn)
                        # Previously served cards never restart their animation.
                        assert page.locator(".ticket[data-state=served]:not(.just-served)").evaluate_all("els=>els.every(e=>getComputedStyle(e).animationName==='none')")
                    expect(page.locator("#resultTitle")).to_have_text("Victoire !")
                    expect(page.locator("#served")).to_have_text(f"{(3,5,6)[ix]} / {(3,5,6)[ix]}")
                    expect(page.locator("#advance")).to_be_disabled()
                    expect(page.locator("#result")).to_have_attribute("data-state","won")
                    if ix==0:
                        expect(page.locator('[data-ticket="0"]')).to_contain_text("Servie à la pulsation 5 / 5")
                        expect(page.locator('[data-ticket="1"]')).to_contain_text("Servie à la pulsation 6 / 6")
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                    if ix<2:
                        page.locator("#next").click();expect(page.locator("#mission")).to_have_value(str(ix+1))
                    else:expect(page.locator("#next")).to_be_hidden()
                assert saw_parallel
                anim=page.locator(".ticket.just-served").first.evaluate("(e)=>getComputedStyle(e).animationName")
                assert anim==("none" if w==430 else "served")
                page.locator("#retry").click()
                if os.getenv("CUISINE_SCREENSHOT"):page.screenshot(path=f"/tmp/cuisine-{w}.png",full_page=True)
                page.close()
            assert not errors,errors;assert not blocked,blocked;b.close()
    finally:server.shutdown();t.join()
    print("Cuisine : Chromium sandbox activé, trois services gagnés, retard terminal, remplacement/annulation, postes simultanés, pause et tactile/clavier aux quatre dimensions.")
if __name__=="__main__":main()

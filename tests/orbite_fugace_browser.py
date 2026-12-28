"""Review standalone first-party candidate; no production requests or accounts."""
import functools
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright, expect
from sandboxed_chromium import launch

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / "studio/games/orbite-fugace"

class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


def main():
    server = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Handler, directory=FOLDER))
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_port}/"
    try:
        with sync_playwright() as p:
            browser = launch(p)
            errors = []
            for width, height in ((320, 568), (390, 844), (430, 932), (1280, 900)):
                page = browser.new_page(viewport={"width":width,"height":height}, has_touch=width<500, reduced_motion="reduce")
                page.on("pageerror", lambda e: errors.append(str(e)))
                page.on("console", lambda m: errors.append(m.text) if m.type=="error" else None)
                page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(base) else route.abort())
                assert page.goto(base).status == 200
                expect(page.locator("#manual")).to_be_checked()
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                assert page.locator("canvas").bounding_box()["width"] >= min(230,width-35)
                assert page.locator("canvas").get_attribute("aria-label")
                expect(page.locator("#step")).to_be_disabled()
                act=page.locator("#action")
                if width<500: act.tap()
                else: act.focus();act.press("Enter")
                expect(act).to_have_text("Traverser")
                expect(page.locator("#cue")).to_have_text("Passage fermé")
                expect(page.locator("#degrees")).to_have_text("Écart : 90° sur 26° permis")
                for selector in (".flight-stats small", ".radar-top span"):
                    assert page.locator(selector).evaluate_all("els=>els.every(e=>parseFloat(getComputedStyle(e).fontSize)>=12)")
                summary=page.locator("summary");summary.focus();page.keyboard.press("Enter");page.keyboard.press("ArrowRight")
                expect(page.locator("#degrees")).to_have_text("Écart : 90° sur 26° permis");expect(summary).to_be_focused();page.keyboard.press("Enter")
                page.locator("#pause").press("Enter");expect(act).to_have_text("Reprendre");expect(act).to_be_focused();act.press("Enter")
                page.locator("#step").focus()
                page.keyboard.press("ArrowRight")
                expect(page.locator("#degrees")).to_have_text("Écart : 95° sur 26° permis")
                # Actual touch/keyboard path for impact, retries, pause.
                for remaining in (2,1,0):
                    act.click()
                    expect(page.locator("#shield-progress")).to_have_attribute("value",str(remaining))
                expect(act).to_have_text("Réessayer")
                expect(page.locator("#step")).to_be_disabled()
                if width==320:
                    expect(act).to_be_focused()
                    expect(act).to_be_in_viewport(ratio=1)
                    expect(page.locator("#pause")).to_be_disabled()
                act.click();expect(act).to_have_text("Décoller")
                expect(page.locator("#shield-progress")).to_have_attribute("value","3")
                act.click()
                page.keyboard.press("Escape")
                expect(act).to_have_text("Reprendre")
                expect(page.locator("#step")).to_be_disabled()
                act.click()
                page.locator("#reset").click()
                expect(act).to_have_text("Décoller")
                # Exercise all 15 rings via real UI events with independent angle oracle.
                # Fast DOM clicks model manual input without setting any game state.
                moves=page.evaluate("""() => {
                  const action=document.getElementById('action');
                  const step=document.getElementById('step');
                  const cue=document.getElementById('cue');
                  const prog=document.getElementById('ring-progress');
                  const shield=document.getElementById('shield-progress');
                  const wrap=a=>(a%360+360)%360;
                  let moves=[];
                  for(let sector=0;sector<3;sector++){
                    action.click();
                    let elapsed=0;
                    for(let ring=0;ring<5;ring++){
                      const offset=wrap(90+ring*77+sector*51);
                      const speed=(ring%2?-1:1)*(48+ring*12+sector*13);
                      const half=26-ring*2-sector*4;
                      const dist=()=>{const a=wrap(offset+elapsed*speed*.1);return Math.min(a,360-a);};
                      let steps=0;
                      while(cue.textContent!=='Passage ouvert' && steps<100){
                        // No equality floating-point edge in this traversal.
                        if(dist()<half-1e-6) throw Error('Cue mismatch');
                        step.click();elapsed++;steps++;
                      }
                      if(dist()>half+1e-6 || steps>=100) throw Error('Gate inaccessible');
                      action.click();
                      if(prog.value!==ring+1 || shield.value!==3) throw Error('Invalid pass');
                      moves.push(steps);
                    }
                    if(action.textContent!==(sector===2?'Rejouer':'Secteur suivant')) throw Error('Missing end');
                    action.click();
                    if(prog.value!==0 || shield.value!==3) throw Error('Sector reset failed');
                  }
                  return moves;
                }""")
                assert len(moves)==15
                expect(page.locator("#sector")).to_have_text("Aube")
                expect(act).to_have_text("Décoller")
                # Changing mode mid-flight must pause; reducing motion must stop live rotation.
                act.click()
                page.locator("#manual").uncheck()
                expect(act).to_have_text("Reprendre")
                act.click()
                page.evaluate("Object.defineProperty(document,'hidden',{value:true,configurable:true}); document.dispatchEvent(new Event('visibilitychange'))")
                expect(act).to_have_text("Reprendre")
                page.evaluate("delete document.hidden")
                page.close()
            assert not errors,errors
            # Non-manual frame motion and dynamically requested reduced motion.
            page=browser.new_page(viewport={"width":390,"height":844}, reduced_motion="no-preference")
            page.goto(base)
            expect(page.locator("#manual")).not_to_be_checked()
            page.locator("#action").click()
            initial=page.locator("canvas").evaluate("(c)=>c.toDataURL()")
            page.wait_for_timeout(250)
            assert page.locator("canvas").evaluate("(c)=>c.toDataURL()") != initial
            page.emulate_media(reduced_motion="reduce")
            expect(page.locator("#manual")).to_be_checked()
            expect(page.locator("#action")).to_have_text("Reprendre")
            still=page.locator("canvas").evaluate("(c)=>c.toDataURL()")
            page.wait_for_timeout(250)
            assert page.locator("canvas").evaluate("(c)=>c.toDataURL()") == still
            browser.close()
    finally:
        server.shutdown();thread.join()
    print("Orbite fugace: 15 anneaux, 3 secteurs, échec/rejeu, pause, touch/clavier et mouvement réduit; 320/390/430/1280 px.")


if __name__=="__main__":
    main()

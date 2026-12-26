"""Sandboxed local Chromium: all markets, real solo/local outcomes and geometry."""
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
import os
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright,expect
from sandboxed_chromium import launch
GAME=Path(__file__).resolve().parents[1]/"studio/games/duel-des-greniers"
WIN_PATHS=((0,2,3,6,7,10),(0,1,2,3,4,6),(0,1,3,5,8,6),(0,1,3,4,5,11),(0,1,3,4,5,10),(0,2,3,6,7,10))
LOCAL_CASES=(
 ("won",(0,6,1,7,2,8,3,9,4,10,5,11),"30 : 20","Victoire de Joueur 1"),
 ("lost",(0,1,2,6,3,7,4,9,5,10,8,11),"24 : 26","Victoire de Joueur 2"),
 ("draw",(0,2,1,5,3,7,4,9,6,10,8,11),"25 : 25","Égalité"))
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
            b=launch(pw)
            errors=[];blocked=[]
            for w,h in ((320,568),(390,844),(430,932),(1280,900)):
                touch=w<500
                page=b.new_page(viewport={"width":w,"height":h},is_mobile=touch,has_touch=touch,reduced_motion="reduce" if w==430 else "no-preference")
                def guard(r):
                    if r.request.url.startswith(base):r.continue_()
                    else:blocked.append(r.request.url);r.abort()
                page.route("**/*",guard);page.on("pageerror",lambda e:errors.append(str(e)))
                page.on("console",lambda msg:errors.append(msg.text) if msg.type=="error" else None)
                assert page.goto(base).status==200
                expect(page.locator("#grid button")).to_have_count(12)
                expect(page.locator("#left")).to_have_text("0 : 0")
                expect(page.locator("#goal")).to_contain_text("Tour : Toi")
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                for el in page.locator("button:visible,select").all():
                    box=el.bounding_box();assert box["width"]>=44 and box["height"]>=44,(w,box)
                    assert el.evaluate("(el)=>el.scrollWidth <= el.clientWidth+1")
                page.locator('[data-lot="0"]').focus();page.keyboard.press("Enter")
                # Only decorative art may scale. Real enabled controls remain stable
                # at the start, middle and end of all CSS animations.
                geometry=page.evaluate("""() => {
                  const nodes=[...document.querySelectorAll('#grid button:not(:disabled)')];
                  const rects=()=>nodes.map(e=>{const r=e.getBoundingClientRect();return [r.x,r.y,r.width,r.height]});
                  const base=rects(),animations=[...document.querySelectorAll('.lot.recent .lot-art')].flatMap(e=>e.getAnimations());
                  const samples=[];for(const fraction of [0,.5,1]){for(const a of animations){a.pause();a.currentTime=a.effect.getTiming().duration*fraction;}samples.push(rects());}
                  for(const a of animations)a.cancel();return {base,samples,count:animations.length};
                }""")
                assert (geometry["count"]==0) if w==430 else (geometry["count"]>0)
                for sample in geometry["samples"]:
                    for before,after in zip(geometry["base"],sample):
                        assert min(after[2:])>=44 and all(abs(x-y)<.12 for x,y in zip(before,after))
                expect(page.locator("#grid button:disabled")).to_have_count(2)
                expect(page.locator('[data-lot="2"]')).to_be_focused()
                expect(page.locator('[data-lot="4"]')).to_have_attribute("aria-label","Lot 5, Blé, valeur 3, gain 6 avec paire")
                page.keyboard.press("Control+z")
                expect(page.locator("#left")).to_have_text("0 : 0")
                expect(page.locator("#grid button:disabled")).to_have_count(0)
                expect(page.locator('[data-lot="0"]')).to_be_focused()
                def take(lot):
                    btn=page.locator(f'[data-lot="{lot}"]')
                    expect(btn).to_be_enabled()
                    if touch:btn.tap()
                    else:btn.focus();page.keyboard.press("Enter")
                # Actual six deterministic solo victories at every layout.
                for ix,path in enumerate(WIN_PATHS):
                    page.locator("#level").select_option(str(ix));expect(page.locator("#grid button:enabled")).to_have_count(12)
                    for lot in path:take(lot)
                    expect(page.locator("#result")).to_have_attribute("data-state","won")
                    expect(page.locator("#info")).to_contain_text("Victoire !")
                    expect(page.locator("#grid button:enabled")).to_have_count(0)
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                    if ix<5:
                        page.locator("#next").click();expect(page.locator("#level")).to_have_value(str(ix+1))
                    else:expect(page.locator("#next")).to_be_hidden()
                # Losing and tied solo games; undo restores both picks.
                for path,kind in (((0,2,3,6,9,10),"lost"),((0,2,3,8,9,11),"draw")):
                    page.locator("#level").select_option("0")
                    for lot in path:take(lot)
                    expect(page.locator("#result")).to_have_attribute("data-state",kind)
                    page.locator("#undo").click();expect(page.locator("#result")).to_have_attribute("data-state","playing")
                    expect(page.locator("#grid button:enabled")).to_have_count(2)
                page.locator("#mode").select_option("duo")
                for kind,path,score,message in LOCAL_CASES:
                    page.locator("#reset").click()
                    for i,lot in enumerate(path):
                        expect(page.locator("#goal")).to_contain_text("Tour : Joueur "+str(i%2+1))
                        take(lot)
                    expect(page.locator("#result")).to_have_attribute("data-state",kind)
                    expect(page.locator("#left")).to_have_text(score)
                    expect(page.locator("#info")).to_contain_text(message)
                    expect(page.locator("#grid button:enabled")).to_have_count(0)
                    page.locator("#undo").click();expect(page.locator("#grid button:enabled")).to_have_count(1)
                    expect(page.locator("#goal")).to_contain_text("Tour : Joueur 2")
                page.locator("#reset").click()
                if os.getenv("GRENIERS_SCREENSHOT"):page.screenshot(path=f"/tmp/greniers-{w}.png",full_page=True)
                page.close()
            assert not errors,errors;assert not blocked,blocked;b.close()
    finally:server.shutdown();t.join()
    print("Greniers : six victoires solo, défaite/nul/duel, score exact, annulation et focus, géométrie stable 320/390/430/1280px.")
if __name__=="__main__":main()

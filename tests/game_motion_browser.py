"""Motion must describe real game state, not interfere with it or replay on polling."""
import os
import tempfile
from pathlib import Path
from threading import Thread
from urllib.parse import urljoin
from playwright.sync_api import sync_playwright, expect
from werkzeug.serving import make_server

TEMP = tempfile.TemporaryDirectory()
os.environ.update(PLAYBED_SQLITE_PATH=str(Path(TEMP.name) / "motion.db"), SECRET_KEY="motion-test", SESSION_COOKIE_SECURE="0", DATABASE_URL="")
from app import app

INSTRUMENT = """(() => {
  window.motionEvents=[];
  const native=Element.prototype.animate;
  Element.prototype.animate=function(frames,options){
    window.motionEvents.push({cls:this.getAttribute('class')||'',key:this.dataset.motionKey||'',frames});
    return native.call(this,frames,options);
  };
})()"""

def wait_motion(page, cls):
    page.wait_for_function(
        """cls => motionEvents.some(e => e.cls.includes(cls) &&
          Array.isArray(e.frames) && e.frames.some(f => f.translate && f.translate !== '0 0'))""",
        arg=cls,
    )

def main():
    server=make_server("127.0.0.1",0,app,threaded=True)
    thread=Thread(target=server.serve_forever,daemon=True);thread.start()
    base=f"http://127.0.0.1:{server.server_port}"
    try:
        with sync_playwright() as p:
            browser=p.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH") or None,args=["--no-sandbox"])
            def phone(reduced="no-preference",width=390):
                ctx=browser.new_context(viewport={"width":width,"height":844},is_mobile=True,has_touch=True,reduced_motion=reduced)
                page=ctx.new_page()
                page.route("**/*",lambda route:route.continue_() if route.request.url.startswith(base+"/") else route.abort())
                page.add_init_script(INSTRUMENT)
                return page
            page=phone()
            errors=[]
            page.on("pageerror",lambda e:errors.append(str(e)))
            # The entire curated catalogue loads with the shared motion engine.
            page.goto(base+"/jeux")
            entries=page.locator("[data-game-card]").evaluate_all("(els)=>els.map(e=>[e.dataset.gameSlug,e.dataset.gameStartUrl])")
            assert len(entries)==100
            standalone=[(slug,url) for slug,url in entries if not slug.startswith("party-")]
            party=[(slug,url) for slug,url in entries if slug.startswith("party-")]
            assert len(standalone)==74 and len(party)==26
            for slug,url in standalone:
                result=page.goto(urljoin(base,url),wait_until="domcontentloaded")
                assert result.status==200,(slug,result.status)
                assert page.evaluate("Boolean(window.PlayBedMotion)"),slug
                assert not errors,(slug,errors)
            # Verify actual movement (not a decorative animation on page load).
            page.goto(base+"/arcade/classics/echecs")
            page.locator("[data-mode=local]").click()
            expect(page.locator(".classics-board")).to_be_visible()
            page.wait_for_timeout(350)
            page.evaluate("motionEvents=[]")
            page.locator(".classics-square:enabled").first.click()
            page.wait_for_timeout(250)
            assert not page.evaluate("motionEvents.some(e=>e.cls.includes('classics-piece'))"),"Selection moved an unchanged piece"
            page.locator(".classics-square.target").first.click()
            wait_motion(page,"classics-piece")
            page.wait_for_timeout(350)
            assert page.locator(".classics-piece").count()==32
            assert page.locator(".classics-board").bounding_box()["width"]<=390
            # Locally selecting another piece must not replay old motion.
            page.evaluate("motionEvents=[]")
            page.locator(".classics-square:enabled").first.click()
            page.wait_for_timeout(350)
            assert not page.evaluate("motionEvents.some(e=>e.cls.includes('classics-piece'))")
            page.goto(base+"/arcade/brain/sokoban")
            page.wait_for_timeout(100)
            page.evaluate("motionEvents=[]")
            page.keyboard.press("ArrowRight")
            wait_motion(page,"soko-player")
            expect(page.locator("#brain-a")).to_have_text("1")
            # Hanoi disks retain identity when rebuilt.
            page.goto(urljoin(base,dict(standalone)["hanoi"]))
            page.wait_for_timeout(100)
            page.evaluate("motionEvents=[]")
            page.locator("[data-peg='0']").click()
            page.locator("[data-peg='2']").click()
            wait_motion(page,"wl-disk")
            expect(page.locator("#wl-stat-one")).to_have_text("1")
            # 2048 moves from real origin coordinates.
            page.goto(base+"/arcade/2048")
            page.wait_for_timeout(100)
            page.evaluate("motionEvents=[]")
            for direction in ("ArrowLeft","ArrowUp","ArrowRight","ArrowDown"):
                page.keyboard.press(direction)
                page.wait_for_timeout(90)
            wait_motion(page,"puzzle-tile")
            assert page.locator(".puzzle-tile").count()==16
            assert not errors,errors
            page.context.close()
            # The guest receives a real move through online polling, exactly once.
            host,guest=phone(),phone()
            for peer,name in ((host,"MotionHost"),(guest,"MotionGuest")):
                peer.on("pageerror",lambda e:errors.append(str(e)))
                peer.goto(base+"/arcade/classics/echecs")
                peer.locator("#classics-name").fill(name)
            host.locator("[data-mode=online]").click()
            expect(host.locator(".classics-room-code")).to_be_visible()
            guest.locator("#classics-code").fill(host.locator(".classics-room-code").inner_text())
            guest.locator(".classics-join button").click()
            expect(host.locator(".classics-board")).to_be_visible()
            expect(guest.locator(".classics-board")).to_be_visible()
            guest.bring_to_front()
            guest.wait_for_timeout(350)
            guest.evaluate("motionEvents=[]")
            host.locator(".classics-square:enabled").first.click()
            host.locator(".classics-square.target").first.click()
            expect(guest.locator(".classics-status")).to_contain_text("MotionGuest")
            wait_motion(guest,"classics-piece")
            guest.wait_for_timeout(350);guest.evaluate("motionEvents=[]")
            guest.wait_for_timeout(2800)
            assert not guest.evaluate("motionEvents.some(e=>e.cls.includes('classics-piece'))"),"Online polling replayed the same move"
            assert not errors,errors
            host.context.close();guest.context.close()
            # Reduced motion disables the shared WAAPI animations without disabling games.
            page=phone("reduce",320)
            page.goto(base+"/arcade/brain/sokoban")
            page.wait_for_timeout(100)
            page.keyboard.press("ArrowRight")
            expect(page.locator("#brain-a")).to_have_text("1")
            page.wait_for_timeout(250)
            assert page.evaluate("motionEvents.length")==0
            assert page.evaluate("!PlayBedMotion.enabled()")
            assert page.locator("#brain-board").bounding_box()["width"]<=320
            page.context.close();browser.close()
    finally:
        server.shutdown();thread.join()
    print("74 game entrypoints, real board motion, no selection replay, and reduced motion verified")
if __name__=="__main__":main()

"""Motion must describe real game state, not interfere with it or replay on polling."""
import os
import tempfile
from pathlib import Path
from threading import Thread
from urllib.parse import urljoin
from playwright.sync_api import sync_playwright, expect
from werkzeug.serving import make_server
from sandboxed_chromium import launch
from game_motion_targets_browser import check_targets

TEMP = tempfile.TemporaryDirectory()
os.environ.update(PLAYBED_SQLITE_PATH=str(Path(TEMP.name) / "motion.db"), SECRET_KEY="motion-test", SESSION_COOKIE_SECURE="0", DATABASE_URL="")
from app import app
from studio.originals import ORIGINALS
from catalog_routes import PAGE_SIZE
TOTAL=100+len(ORIGINALS)
from legacy_identity_fixture import legacy_game_scenarios
_legacy_fixture = legacy_game_scenarios(app)
_legacy_fixture.__enter__()

INSTRUMENT = """(() => {
  window.motionEvents=[];
  const native=Element.prototype.animate;
  Element.prototype.animate=function(frames,options){
    window.motionEvents.push({cls:this.dataset.motionKind||this.getAttribute('class')||'',key:this.dataset.motionKey||'',frames,options,at:performance.now()});
    const animation=native.call(this,frames,options);
    if(window.motionHold&&this.classList.contains('pb-motion-flight')&&!this.dataset.motionKind.startsWith('capture')){
      animation.pause();animation.currentTime=0;
    }
    return animation;
  };
})()"""

def wait_motion(page, cls):
    page.wait_for_function(
        """cls => motionEvents.some(e => e.cls.includes(cls) &&
          Array.isArray(e.frames) && e.frames.some(f => (f.translate && f.translate !== '0 0') || (f.transform && f.transform.includes('translate3d'))))""",
        arg=cls,
    )

def main():
    server=make_server("127.0.0.1",0,app,threaded=True)
    thread=Thread(target=server.serve_forever,daemon=True);thread.start()
    base=f"http://127.0.0.1:{server.server_port}"
    try:
        with sync_playwright() as p:
            browser=launch(p)
            def phone(reduced="no-preference",width=390):
                ctx=browser.new_context(viewport={"width":width,"height":844},is_mobile=True,has_touch=True,reduced_motion=reduced)
                page=ctx.new_page()
                page.route("**/*",lambda route:route.continue_() if route.request.url.startswith(base+"/") else route.abort())
                page.add_init_script(INSTRUMENT)
                return page
            page=phone()
            errors=[]
            page.on("pageerror",lambda e:errors.append(str(e)))
            # Traverse the whole catalogue with a real disposable account:
            # phase-one guests may play solo/local, not online-only titles.
            page.goto(base+"/compte")
            page.locator("[data-account-view=register]").click()
            register=page.locator("form").filter(has=page.locator('input[value="register"]'))
            register.locator("[name=handle]").fill("motionguesttest")
            register.locator("[name=password]").fill("motion-browser-only-password")
            register.get_by_role("button",name="Créer un compte").click()
            expect(page.locator("#recovery-code")).to_be_visible()
            entries=[]
            for number in range(1,(TOTAL+PAGE_SIZE-1)//PAGE_SIZE+1):
                page.goto(base+"/jeux?page="+str(number))
                entries.extend(page.locator("[data-game-card]").evaluate_all("(els)=>els.map(e=>[e.dataset.gameSlug,e.dataset.gameStartUrl])"))
            assert len({slug for slug,_ in entries})==TOTAL
            assert len(entries)==TOTAL
            standalone=[(slug,url) for slug,url in entries if not slug.startswith("party-")]
            party=[(slug,url) for slug,url in entries if slug.startswith("party-")]
            assert len(standalone)==74+len(ORIGINALS) and len(party)==26
            for slug,url in standalone:
                result=page.goto(urljoin(base,url),wait_until="domcontentloaded")
                assert result.status==200,(slug,result.status)
                assert "need_pseudo" not in page.url,(slug,page.url)
                assert page.evaluate("Boolean(window.PlayBedMotion)"),slug
                if slug == "courrier-des-iles":
                    page.get_by_role("button", name="Dune · 2 jours", exact=True).click()
                    expect(page.locator("#day")).to_have_text("2")
                    expect(page.locator("#cargo-count")).to_have_text("2/2 colis à bord")
                assert not errors,(slug,errors)
            # Verify the actual rendered path, not just animate() being called.
            page.goto(base+"/arcade/classics/echecs")
            page.locator("[data-mode=local]").click()
            expect(page.locator(".classics-board")).to_be_visible()
            page.wait_for_timeout(350)
            page.evaluate("motionEvents=[]")
            origin=page.locator('.classics-square[data-index="52"] .classics-piece').bounding_box()
            page.locator('.classics-square[data-index="52"]').click()
            page.wait_for_timeout(200)
            assert not page.evaluate("motionEvents.some(e=>e.cls.includes('classics-piece'))"),"Selection moved an unchanged piece"
            page.evaluate("window.motionHold=true")
            page.locator('.classics-square[data-index="36"]').click()
            flight=page.locator('.pb-motion-flight[data-motion-kind*="classics-piece"]')
            expect(flight).to_have_count(1)
            wait_motion(page,"classics-piece")
            page.evaluate("window.motionHold=false")
            # Pause the real browser animation briefly at three positions and
            # verify the piece traverses the actual e2/e4 geometry above the grid.
            result=flight.evaluate("""ghost=>{
              const a=ghost.getAnimations()[0];a.pause();const d=a.effect.getTiming().duration;
              const to=document.querySelector('.classics-square[data-index="36"] .classics-piece');
              const r=()=>{const b=ghost.getBoundingClientRect();return [b.x,b.y]};
              a.currentTime=0;const start=r();a.currentTime=d/2;const mid=r();a.currentTime=d-1;const end=r();
              const dst=to.getBoundingClientRect();
              const data={start,mid,end,dst:[dst.x,dst.y],visible:getComputedStyle(ghost).visibility,
                hidden:getComputedStyle(to).opacity,above:ghost.parentElement.parentElement===document.body,
                inert:ghost.parentElement.hasAttribute('inert'),
                pathPaint:getComputedStyle(ghost.querySelector('path')).fill,
                sourcePaint:getComputedStyle(to.querySelector('path')).fill};
              a.currentTime=d/3;return data;
            }""")
            assert abs(result["start"][0]-origin["x"])<2 and abs(result["start"][1]-origin["y"])<2,result
            assert result["dst"][1]<result["mid"][1]<result["start"][1],result
            assert abs(result["end"][1]-result["dst"][1])<2,result
            assert result["above"] and result["inert"] and result["visible"]=="visible" and result["hidden"]=="0"
            assert result["pathPaint"]==result["sourcePaint"]
            # Selection rebuilds SVG pieces. The current flight must survive
            # the rebuild with no duplicate and must reveal the new final node.
            page.evaluate("motionEvents=[]")
            page.locator('.classics-square:enabled').first.click()
            page.wait_for_timeout(60)
            expect(flight).to_have_count(1)
            expect(page.locator('.classics-square[data-index="36"] .classics-piece')).to_have_attribute("data-motion-in-transit","")
            assert not page.evaluate("motionEvents.some(e=>e.cls.includes('classics-piece'))")
            flight.evaluate("g=>g.getAnimations()[0].play()")
            expect(flight).to_have_count(0,timeout=2000)
            assert page.locator(".classics-board .classics-piece").count()==32
            assert page.locator(".classics-board").bounding_box()["width"]<=390
            # Actual solo moves arrive as two sequential public snapshots.
            for game,klass in (("echecs","classics-piece"),("dames","classics-disc")):
                page.goto(base+"/arcade/classics/"+game)
                page.locator("[data-mode=solo]").click()
                expect(page.locator(".classics-board")).to_be_visible()
                page.wait_for_timeout(250)
                page.evaluate("motionEvents=[]")
                page.locator(".classics-square:enabled").first.click()
                page.locator(".classics-square.target").first.click()
                page.wait_for_function("""cls=>motionEvents.filter(e=>e.cls.includes(cls)&&e.frames.some(f=>f.transform?.includes('translate3d'))).length>=2""",arg=klass,timeout=10000)
                moves=page.evaluate("""cls=>motionEvents.filter(e=>e.cls.includes(cls)&&e.frames.some(f=>f.transform?.includes('translate3d'))).map(e=>[e.key,e.at])""",klass)
                assert moves[1][1]-moves[0][1]>150,moves
                assert moves[0][0]!=moves[1][0],moves
                expect(page.locator('.pb-motion-flight')).to_have_count(0,timeout=2000)
            # Connect Four drops from the actual entry, even for the bottom row.
            page.goto(urljoin(base,dict(standalone)["puissance4"]))
            page.locator("[data-mode=local]").click()
            expect(page.locator(".strategy-board")).to_be_visible()
            page.wait_for_timeout(150);page.evaluate("motionEvents=[]")
            page.evaluate("window.motionHold=true")
            page.locator('.strategy-cell[data-index="0"]').click()
            flight=page.locator('.pb-motion-flight[data-motion-kind*="strategy-disc"]')
            expect(flight).to_have_count(1)
            page.evaluate("window.motionHold=false")
            delta=flight.evaluate("""g=>{const a=g.getAnimations()[0];a.pause();a.currentTime=0;
              const start=g.getBoundingClientRect().y;a.currentTime=a.effect.getTiming().duration-1;
              const end=g.getBoundingClientRect().y;a.play();return end-start}""")
            assert delta>page.locator(".strategy-cell").first.bounding_box()["height"]*4,delta
            expect(flight).to_have_count(0,timeout=2000)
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
            page.locator("#puzzle-grid").focus()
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
            expect(guest.locator(".pb-motion-flight")).to_have_count(0,timeout=2000);guest.evaluate("motionEvents=[]")
            guest.wait_for_timeout(2800)
            assert not guest.evaluate("motionEvents.some(e=>e.cls.includes('classics-piece'))"),"Online polling replayed the same move"
            assert not errors,errors
            host.context.close();guest.context.close()
            # The remote viewer must see an actual forced two-jump sequence
            # through the intermediate landing, rather than a diagonal shortcut.
            import json
            import classics_draughts as draughts
            from database import db_connection
            host,guest=phone(),phone(width=320)
            for peer,name in ((host,"JumpHost"),(guest,"JumpGuest")):
                peer.on("pageerror",lambda e:errors.append(str(e)))
                peer.goto(base+"/arcade/classics/dames")
                peer.locator("#classics-name").fill(name)
            host.locator("[data-mode=online]").click()
            expect(host.locator(".classics-room-code")).to_be_visible()
            code=host.locator(".classics-room-code").inner_text()
            guest.locator("#classics-code").fill(code)
            guest.locator(".classics-join button").click()
            expect(host.locator(".classics-board")).to_be_visible()
            forced=draughts.new();forced["board"]=[0]*100
            for i,v in {61:1,52:-1,34:-1,65:1,56:-1}.items():forced["board"][i]=v
            forced["history"]={draughts.key(forced):1}
            assert draughts.legal(forced)==[[61,43,25]]
            with db_connection() as conn:
                row=conn.execute("SELECT state FROM classics_rooms WHERE code=?",(code,)).fetchone()
                room=json.loads(row["state"]);room["state"]=forced;room["revision"]+=1
                conn.execute("UPDATE classics_rooms SET state=? WHERE code=?",(json.dumps(room),code))
            host.goto(base+"/arcade/classics/dames?resume=1")
            guest.goto(base+"/arcade/classics/dames?resume=1")
            expect(host.locator('.classics-square[data-index="61"]')).to_be_enabled()
            expect(guest.locator('.classics-square[data-index="61"] .classics-disc')).to_be_visible()
            guest.evaluate("motionEvents=[];window.motionHold=true")
            host.locator('.classics-square[data-index="61"]').click()
            host.locator('.classics-square[data-index="43"]').click()
            expect(host.locator('.classics-square[data-index="43"] .classics-disc')).to_be_attached()
            host.locator('.classics-square[data-index="25"]').click()
            guest.bring_to_front()
            flight=guest.locator('.pb-motion-flight[data-motion-kind*="classics-disc"]:not([data-motion-kind^="capture"])')
            expect(flight).to_have_count(1,timeout=5000)
            guest.evaluate("window.motionHold=false")
            path=flight.evaluate("""g=>{
              const a=g.getAnimations()[0];a.pause();const frames=a.effect.getKeyframes();
              const d=a.effect.getTiming().duration;
              a.currentTime=frames[1].offset*d;
              const p=g.getBoundingClientRect(),c=document.querySelector('.classics-square[data-index="43"]').getBoundingClientRect();
              const out=[frames.length,Math.hypot((p.x+p.width/2)-(c.x+c.width/2),(p.y+p.height/2)-(c.y+c.height/2))];
              a.play();return out;
            }""")
            assert path[0]==3 and path[1]<3,path
            expect(guest.locator('.classics-square[data-index="25"] .classics-disc')).to_be_attached()
            expect(guest.locator('.classics-square[data-index="52"] .classics-disc')).to_have_count(0)
            expect(guest.locator('.classics-square[data-index="34"] .classics-disc')).to_have_count(0)
            expect(guest.locator('.pb-motion-flight')).to_have_count(0,timeout=2000)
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
            page.context.close();check_targets(browser,base);browser.close()
    finally:
        server.shutdown();thread.join()
    print(f"{74+len(ORIGINALS)} game entrypoints, real board motion, no selection replay, and reduced motion verified")
if __name__=="__main__":main()

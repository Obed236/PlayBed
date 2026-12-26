"""Actual authenticated main application and catalogue, not a standalone copy."""
import os
import re
from pathlib import Path
import tempfile
from threading import Thread
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET

from playwright.sync_api import sync_playwright,expect
from sandboxed_chromium import launch
from werkzeug.serving import make_server

from grand_plongeon_browser import jump, press
from safari_des_cimes_qa_browser import ALBUM, birds

NEW={"grand-plongeon": "Grand Plongeon", "safari-des-cimes": "Safari des cimes"}

def main():
    with tempfile.TemporaryDirectory() as folder:
        os.environ.update(PLAYBED_SQLITE_PATH=str(Path(folder)/"plongeon-safari.db"),DATABASE_URL="",
                          SECRET_KEY="plongeon-safari-browser-test",SESSION_COOKIE_SECURE="0")
        from app import app
        from catalog_routes import PAGE_SIZE
        from studio.originals import APPROVED
        server=make_server("127.0.0.1",0,app,threaded=True)
        worker=Thread(target=server.serve_forever,daemon=True);worker.start()
        base=f"http://127.0.0.1:{server.server_port}"
        try:
            with sync_playwright() as p:
                browser=launch(p)
                page=browser.new_page(viewport={"width":320,"height":844},has_touch=True,reduced_motion="reduce")
                errors=[]
                page.on("pageerror",lambda e:errors.append(str(e)))
                page.on("console",lambda msg:errors.append(msg.text) if msg.type=="error" else None)
                page.route("**/*",lambda route:route.continue_() if route.request.url.startswith(base+"/") else route.abort())
                expected=100+len(APPROVED)
                assert expected>=134
                cards=[]
                for n in range(1,(expected+PAGE_SIZE-1)//PAGE_SIZE+1):
                    page.goto(base+f"/jeux?page={n}")
                    cards.extend(page.locator("[data-game-card]").evaluate_all("(els)=>els.map(e=>e.dataset.gameSlug)"))
                assert len(cards)==len(set(cards))==expected
                assert set(NEW)<=set(cards)
                tree=ET.fromstring(page.request.get(base+"/sitemap.xml").body())
                listed={e.text for e in tree.findall(".//{*}loc")}
                assert "https://playbed.fr/" in listed and "https://playbed.fr/jeux" in listed
                assert all("https://playbed.fr/jeux/"+s in listed for s in NEW)
                assert not any("/arcade/originals/" in u for u in listed)
                for slug,title in NEW.items():
                    detail=page.goto(base+"/jeux/"+slug)
                    assert detail.status==200
                    assert title in page.title()
                    assert page.locator('link[rel="canonical"]').get_attribute("href")=="https://playbed.fr/jeux/"+slug
                    for tail in ("game.js","rules.js","style.css"):
                        r=page.request.get(base+"/arcade/originals/"+slug+"/"+tail,max_redirects=0)
                        assert r.status==302 and r.headers["location"].startswith("/compte"),(slug,tail,r.status)
                    # A real page GET now creates a verified guest, unlike asset requests.
                    guest_context=browser.new_context()
                    try:
                        guest_page=guest_context.request.get(base+"/arcade/originals/"+slug+"/",max_redirects=0)
                        assert guest_page.status==200 and "no-store" in guest_page.headers["cache-control"]
                        assert guest_context.request.get(base+"/arcade/originals/"+slug+"/"+"game.js",max_redirects=0).status==200
                    finally:
                        guest_context.close()
                # Reuse a real authenticated player session, no test bypass.
                page.goto(base+"/jeux?q=plongeon")
                # Choose account explicitly; the same catalogue link is now guest-playable.
                destination=page.locator('[data-game-slug="grand-plongeon"] .tile-cover').get_attribute("href")
                assert destination=="/start/grand-plongeon"
                page.goto(base+"/compte?next="+destination)
                page.wait_for_url(lambda url: "/compte?next=" in url)
                register=page.locator("form").filter(has=page.locator('input[value="register"]'))
                register.locator("[name=handle]").fill("next17browserqa")
                register.locator("[name=password]").fill("test-only-password-123")
                register.get_by_role("button",name="Créer un compte").click()
                expect(page.locator("#recovery-code")).to_be_visible()
                page.get_by_role("link",name="Continuer vers mon jeu").click()
                page.wait_for_url("**/arcade/originals/grand-plongeon/")
                expect(page.locator("#step")).to_be_checked()
                for r in range(1,4):jump(page,r,True,True)
                expect(page.locator("#score")).to_have_text("Total 300 / 300")
                expect(page.locator("#etat")).to_contain_text("Défi réussi")
                press(page,"#go",True)
                for r in range(1,4):jump(page,r,False,True)
                expect(page.locator("#etat")).to_contain_text("Objectif manqué")
                press(page,"#reset",True)
                page.locator("#duo").check()
                for good1,good2,result in ((True,False,"Victoire du joueur 1"),(False,True,"Victoire du joueur 2"),(True,True,"Égalité")):
                    for r in range(1,4):
                        jump(page,r,good1,True);jump(page,r,good2,True)
                    expect(page.locator("#etat")).to_contain_text(result)
                    press(page,"#reset",True)
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                # The photo game is entirely virtual. Fail if it asks for a real
                # camera, microphone, or device enumeration.
                page.add_init_script("""window.cameraCalls=0;
                    if(navigator.mediaDevices){
                      for(const name of ["getUserMedia","getDisplayMedia","enumerateDevices"])
                        navigator.mediaDevices[name]=()=>{window.cameraCalls++;return Promise.reject(new Error("Device access forbidden"))};
                    }
                    navigator.getUserMedia=()=>{window.cameraCalls++;throw new Error("Device access forbidden")};
                """)
                page.goto(base+"/start/safari-des-cimes")
                assert urlsplit(page.url).path=="/arcade/originals/safari-des-cimes/"
                page.locator("#step").check()
                page.locator("#go").tap()
                def aim(x,y):
                    canvas=page.locator("#view")
                    box=canvas.bounding_box()
                    canvas.tap(position={"x":box["width"]*x/840,"y":box["height"]*y/360})
                t=0
                for idx,n in enumerate(ALBUM):
                    while True:
                        p=birds(t)[n-1]
                        if not any(j!=n-1 and abs(o[0]-p[0])<=80 and abs(o[1]-p[1])<=56 for j,o in enumerate(birds(t))):break
                        page.locator("#b1").tap();t+=1
                    aim(*p)
                    expect(page.locator("#legende")).to_contain_text("Cadrage prêt")
                    page.locator("#b0").tap()
                    expect(page.locator("#val0")).to_have_text(f"{idx+1} / 6")
                    t+=10
                expect(page.locator("#etat")).to_contain_text("Victoire")
                expect(page.locator("#etat")).to_contain_text("Album complet")
                expect(page.locator("#val1")).to_have_text("3 / 9")
                expect(page.locator("#b0")).to_be_disabled()
                page.locator("#reset").tap()
                page.locator("#mode").select_option("balade")
                page.locator("#go").tap()
                for _ in range(6):
                    aim(80,304);page.locator("#b0").tap()
                expect(page.locator("#etat")).to_contain_text("Défaite")
                expect(page.locator("#b0")).to_be_disabled()
                # An actual moving route, with real touch and a human-scale
                # delay between aiming and the shutter (no clock mocking).
                page.emulate_media(reduced_motion="no-preference")
                page.locator("#reset").tap()
                page.locator("#mode").select_option("expedition")
                page.locator("#step").uncheck()
                page.locator("#go").tap()
                cursor=[420,180]
                shots=0
                while not page.locator("#b0").is_disabled():
                    for _ in range(80):
                        m=re.search(r"(-?\d+) horizontal, (-?\d+) vertical",page.locator("#legende").inner_text())
                        assert m
                        cursor=[max(80,min(760,cursor[0]+int(m[1]))),max(56,min(304,cursor[1]+int(m[2])))]
                        aim(*cursor)
                        if "Cadrage prêt" in page.locator("#legende").inner_text():break
                        page.wait_for_timeout(30)
                    else:raise AssertionError("Moving target could not be framed")
                    page.wait_for_timeout(325)
                    page.locator("#b0").tap()
                    shots+=1
                    assert shots<=9
                expect(page.locator("#etat")).to_contain_text("Victoire")
                assert int(page.locator("#val0").inner_text().split()[0])>=4
                assert page.evaluate("window.cameraCalls===0")
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                # Originals must not turn client-local game outcomes into leaderboard records.
                from app import GAMES
                from database import db_connection
                assert all(not GAMES[slug].get("score_enabled") for slug in NEW)
                assert set(GAMES["grand-plongeon"]["modes"])=={"solo","local","groupe"}
                assert GAMES["safari-des-cimes"]["modes"]==["solo"]
                with db_connection() as conn:
                    assert conn.execute("SELECT COUNT(*) AS n FROM scores WHERE pseudo IN (?,?)",("@next17browserqa","next17browserqa")).fetchone()["n"]==0
                    assert conn.execute("SELECT COUNT(*) AS n FROM scores WHERE game IN (?,?)",tuple(NEW)).fetchone()["n"]==0
                for slug in NEW:
                    route=base+"/arcade/originals/"+slug+"/"
                    response=page.goto(route)
                    assert response.status==200 and "private, no-store" in response.headers["cache-control"]
                    assert "nonce-" in response.headers["content-security-policy"]
                    assert page.evaluate("Boolean(window.PlayBedMotion)")
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                    for tail in ("game.js","rules.js","style.css"):
                        assert page.request.get(route+tail).status==200
                assert not errors,errors
                assert page.request.get(base+"/arcade/originals/grand-plongeon/manifest.json").status==404
                assert page.request.get(base+"/arcade/originals/not-approved/").status==404
                browser.close()
        finally:server.shutdown();worker.join()
    print(f"{expected} catalogue titles, canonical sitemap, Grand Plongeon and Safari, real authenticated wins, losses and local duel and CSP assets verified.")

if __name__=="__main__":main()

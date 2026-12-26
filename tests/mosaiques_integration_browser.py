"""Actual authenticated main application and catalogue, not a standalone copy."""
import os
from pathlib import Path
import tempfile
from threading import Thread
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET

from playwright.sync_api import sync_playwright,expect
from sandboxed_chromium import launch
from werkzeug.serving import make_server

from mosaiques_rivales_browser import LOCAL_WIN, LOCAL_LOSS, LOCAL_DRAW, SOLO_WIN, SOLO_LOSS, SOLO_DRAW

NEW={"mosaiques-rivales": "Mosaïques rivales"}

def main():
    with tempfile.TemporaryDirectory() as folder:
        os.environ.update(PLAYBED_SQLITE_PATH=str(Path(folder)/"mosaiques.db"),DATABASE_URL="",
                          SECRET_KEY="mosaiques-browser-test",SESSION_COOKIE_SECURE="0")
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
                assert expected>=132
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
                page.goto(base+"/jeux?q=mosaiques")
                # Choose account explicitly; the same catalogue link is now guest-playable.
                destination=page.locator('[data-game-slug="mosaiques-rivales"] .tile-cover').get_attribute("href")
                assert destination=="/start/mosaiques-rivales"
                page.goto(base+"/compte?next="+destination)
                page.wait_for_url(lambda url: "/compte?next=" in url)
                register=page.locator("form").filter(has=page.locator('input[value="register"]'))
                register.locator("[name=handle]").fill("next15browserqa")
                register.locator("[name=password]").fill("test-only-password-123")
                register.get_by_role("button",name="Créer un compte").click()
                expect(page.locator("#recovery-code")).to_be_visible()
                page.add_init_script("window.testSeed=319158;Math.random=()=>window.testSeed/4294967296")
                page.get_by_role("link",name="Continuer vers mon jeu").click()
                page.wait_for_url("**/arcade/originals/mosaiques-rivales/")
                def move(m,solo=False):
                    slot,r,c,rotation=m
                    if solo:expect(page.locator("#active")).to_have_text("Tour : Toi",timeout=10000)
                    page.locator(f'[data-piece="{slot}"]').tap()
                    for _ in range(rotation):page.locator("#rotate").tap()
                    page.locator(f'[data-index="{r*6+c}"]').tap()
                    expect(page.locator("#preview")).to_contain_text("Pose valide")
                    page.locator("#place").tap()
                page.locator("#mode").select_option("local")
                for route,scenario,result,scores in [(LOCAL_WIN,0,"won",(19,17)),(LOCAL_LOSS,1,"lost",(0,5)),(LOCAL_DRAW,0,"draw",(3,3))]:
                    page.locator("#scenario").select_option(str(scenario))
                    page.locator("#reset").tap()
                    for m in route:move(m)
                    expect(page.locator("#result")).to_have_attribute("data-state",result)
                    expect(page.locator("#score0")).to_have_text(str(scores[0]))
                    expect(page.locator("#score1")).to_have_text(str(scores[1]))
                    expect(page.locator("#place")).to_be_disabled()
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                page.evaluate("window.testSeed=319158")
                page.locator("#mode").select_option("solo")
                page.locator("#scenario").select_option("1")
                for m in SOLO_WIN:move(m,True)
                expect(page.locator("#result")).to_have_attribute("data-state","won")
                expect(page.locator("#score0")).to_have_text("8")
                expect(page.locator("#score1")).to_have_text("6")
                page.evaluate("window.testSeed=525672")
                page.locator("#scenario").select_option("2")
                for m in SOLO_DRAW:move(m,True)
                expect(page.locator("#result")).to_have_attribute("data-state","draw")
                expect(page.locator("#score0")).to_have_text("14")
                expect(page.locator("#score1")).to_have_text("14")
                page.evaluate("window.testSeed=281610")
                page.locator("#scenario").select_option("0")
                for m in SOLO_LOSS:move(m,True)
                expect(page.locator("#result")).to_have_attribute("data-state","lost")
                expect(page.locator("#score0")).to_have_text("9")
                expect(page.locator("#score1")).to_have_text("17")
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                # Originals must not turn client-local game outcomes into leaderboard records.
                from app import GAMES
                from database import db_connection
                assert all(not GAMES[slug].get("score_enabled") for slug in NEW)
                assert set(GAMES["mosaiques-rivales"]["modes"])=={"solo","local","groupe"}
                with db_connection() as conn:
                    assert conn.execute("SELECT COUNT(*) AS n FROM scores WHERE pseudo IN (?,?)",("@next15browserqa","next15browserqa")).fetchone()["n"]==0
                    assert conn.execute("SELECT COUNT(*) AS n FROM scores WHERE game IN (?)",tuple(NEW)).fetchone()["n"]==0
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
                assert page.request.get(base+"/arcade/originals/mosaiques-rivales/manifest.json").status==404
                assert page.request.get(base+"/arcade/originals/not-approved/").status==404
                browser.close()
        finally:server.shutdown();worker.join()
    print(f"{expected} catalogue titles, canonical sitemap, Mosaïques, actual auth wins, losses and draws in both modes and CSP assets verified.")

if __name__=="__main__":main()

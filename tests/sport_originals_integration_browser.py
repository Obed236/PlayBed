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

from tempo_du_fleuret_browser import WIN, LOST, DRAW

NEW={"curling-des-glaces": "Curling des glaces", "tempo-du-fleuret": "Tempo du fleuret"}

def main():
    with tempfile.TemporaryDirectory() as folder:
        os.environ.update(PLAYBED_SQLITE_PATH=str(Path(folder)/"sports.db"),DATABASE_URL="",
                          SECRET_KEY="sports-browser-test",SESSION_COOKIE_SECURE="0")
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
                assert expected>=126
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
                page.goto(base+"/jeux?q=curling")
                # Choose account explicitly; the same catalogue link is now guest-playable.
                destination=page.locator('[data-game-slug="curling-des-glaces"] .tile-cover').get_attribute("href")
                assert destination=="/start/curling-des-glaces"
                page.goto(base+"/compte?next="+destination)
                page.wait_for_url(lambda url: "/compte?next=" in url)
                register=page.locator("form").filter(has=page.locator('input[value="register"]'))
                register.locator("[name=handle]").fill("next11browserqa")
                register.locator("[name=password]").fill("test-only-password-123")
                register.get_by_role("button",name="Créer un compte").click()
                expect(page.locator("#recovery-code")).to_be_visible()
                page.get_by_role("link",name="Continuer vers mon jeu").click()
                page.wait_for_url("**/arcade/originals/curling-des-glaces/")
                # Authenticated game begins with the robot. A local duel is also available.
                expect(page.locator("#turn")).to_have_text("Tour : Toi")
                page.locator("#shoot").tap()
                expect(page.locator("#redShots")).to_have_text("3 pierres")
                expect(page.locator("#yellowShots")).to_have_text("3 pierres",timeout=12000)
                expect(page.locator("#turn")).to_have_text("Tour : Toi",timeout=12000)
                page.locator("#mode").select_option("local")
                for e in range(3):
                    expect(page.locator("#end")).to_have_text(f"{e+1} / 3")
                    for n in range(8):
                        expect(page.locator("#turn")).to_have_text("Tour : "+("Rouge" if n%2==0 else "Jaune"))
                        power=page.locator("#power")
                        power.press("Home")
                        if n%2==0:
                            for _ in range(6):power.press("ArrowRight")
                        page.locator("#shoot").tap()
                    expect(page.locator("#result")).to_be_visible()
                    expect(page.locator("#redScore")).to_have_text(str(4*(e+1)))
                    expect(page.locator("#yellowScore")).to_have_text("0")
                    expect(page.locator("#shoot")).to_be_disabled()
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                    if e<2:
                        expect(page.locator("#resultTitle")).to_have_text("Manche terminée")
                        page.locator("#next").tap()
                expect(page.locator("#resultTitle")).to_have_text("Victoire : Rouge")
                # Reuse the same account. Fixture controls only randomness, not game state.
                page.add_init_script("window.testSeed=4938268;Math.random=()=>window.testSeed/4294967296")
                page.goto(base+"/start/tempo-du-fleuret")
                assert urlsplit(page.url).path=="/arcade/originals/tempo-du-fleuret/"
                def sequence(actions):
                    for action in actions:
                        button=page.locator("#"+action)
                        expect(button).to_be_enabled()
                        button.tap()
                sequence(WIN)
                expect(page.locator("#result")).to_have_attribute("data-state","won")
                expect(page.locator("#score0")).to_have_text("5")
                expect(page.locator("#score1")).to_have_text("0")
                expect(page.locator(".commands button:enabled")).to_have_count(0)
                page.evaluate("window.testSeed=0")
                page.locator("#restart").tap()
                sequence(LOST)
                expect(page.locator("#result")).to_have_attribute("data-state","lost")
                page.evaluate("window.testSeed=3703701")
                page.locator("#restart").tap()
                sequence(DRAW)
                expect(page.locator("#result")).to_have_attribute("data-state","draw")
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                # Originals must not turn client-local game outcomes into leaderboard records.
                from app import GAMES
                from database import db_connection
                assert all(not GAMES[slug].get("score_enabled") for slug in NEW)
                assert set(GAMES["curling-des-glaces"]["modes"])=={"solo","local","groupe"}
                assert GAMES["tempo-du-fleuret"]["modes"]==["solo"]
                with db_connection() as conn:
                    assert conn.execute("SELECT COUNT(*) AS n FROM scores WHERE pseudo IN (?,?)",("@next11browserqa","next11browserqa")).fetchone()["n"]==0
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
                assert page.request.get(base+"/arcade/originals/curling-des-glaces/manifest.json").status==404
                assert page.request.get(base+"/arcade/originals/not-approved/").status==404
                browser.close()
        finally:server.shutdown();worker.join()
    print(f"{expected} catalogue titles, canonical sitemap, two sports, actual authenticated wins, losses, draw and CSP assets verified.")

if __name__=="__main__":main()

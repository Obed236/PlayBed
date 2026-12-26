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

import re
from signaux_du_port_browser import SOLUTIONS
from duel_des_greniers_browser import WIN_PATHS, LOCAL_CASES
from syllabes_en_file_qa_browser import WORDS

NEW={"signaux-du-port": "Signaux du port", "duel-des-greniers": "Duel des greniers", "syllabes-en-file": "Syllabes en file"}

def main():
    with tempfile.TemporaryDirectory() as folder:
        os.environ.update(PLAYBED_SQLITE_PATH=str(Path(folder)/"muse5.db"),DATABASE_URL="",
                          SECRET_KEY="muse5-browser-test",SESSION_COOKIE_SECURE="0")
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
                assert expected>=137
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
                page.goto(base+"/jeux?q=signaux")
                # Choose account explicitly; the same catalogue link is now guest-playable.
                destination=page.locator('[data-game-slug="signaux-du-port"] .tile-cover').get_attribute("href")
                assert destination=="/start/signaux-du-port"
                page.goto(base+"/compte?next="+destination)
                page.wait_for_url(lambda url: "/compte?next=" in url)
                register=page.locator("form").filter(has=page.locator('input[value="register"]'))
                register.locator("[name=handle]").fill("next18browserqa")
                register.locator("[name=password]").fill("test-only-password-123")
                register.get_by_role("button",name="Créer un compte").click()
                expect(page.locator("#recovery-code")).to_be_visible()
                page.get_by_role("link",name="Continuer vers mon jeu").click()
                page.wait_for_url("**/arcade/originals/signaux-du-port/")
                for _ in range(5):page.locator(".lamp").nth(0).tap()
                expect(page.locator("#result")).to_have_attribute("data-state","lost")
                page.locator("#undo").tap()
                expect(page.locator("#result")).to_have_attribute("data-state","playing")
                page.locator("#reset").tap()
                for idx,route in enumerate(SOLUTIONS):
                    expect(page.locator("#level")).to_have_value(str(idx))
                    for lamp in route:page.locator(".lamp").nth(lamp).tap()
                    expect(page.locator("#result")).to_have_attribute("data-state","won")
                    expect(page.locator(".lamp.on")).to_have_count(16)
                    expect(page.locator("#left")).to_have_text("2")
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                    if idx<5:page.locator("#next").tap()
                page.goto(base+"/start/duel-des-greniers")
                assert urlsplit(page.url).path=="/arcade/originals/duel-des-greniers/"
                def take(lot):
                    button=page.locator(f'[data-lot="{lot}"]')
                    expect(button).to_be_enabled()
                    button.tap()
                for idx,route in enumerate(WIN_PATHS):
                    page.locator("#level").select_option(str(idx))
                    for lot in route:take(lot)
                    expect(page.locator("#result")).to_have_attribute("data-state","won")
                    if idx<5:page.locator("#next").tap()
                page.locator("#level").select_option("0")
                for lot in (0,2,3,6,9,10):take(lot)
                expect(page.locator("#result")).to_have_attribute("data-state","lost")
                page.locator("#undo").tap()
                expect(page.locator("#result")).to_have_attribute("data-state","playing")
                page.locator("#reset").tap()
                for lot in (0,2,3,8,9,11):take(lot)
                expect(page.locator("#result")).to_have_attribute("data-state","draw")
                page.locator("#mode").select_option("duo")
                for kind,route,score,message in LOCAL_CASES:
                    page.locator("#reset").tap()
                    for lot in route:take(lot)
                    expect(page.locator("#result")).to_have_attribute("data-state",kind)
                    expect(page.locator("#left")).to_have_text(score)
                    expect(page.locator("#info")).to_contain_text(message)
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                page.goto(base+"/start/syllabes-en-file")
                assert urlsplit(page.url).path=="/arcade/originals/syllabes-en-file/"
                def tile(word):
                    button=page.get_by_role("button",name=re.compile("^Syllabe "+re.escape(word)+"[.,]"))
                    expect(button).to_be_enabled()
                    button.tap()
                for _ in range(3):tile("sa")
                expect(page.locator("#result")).to_have_attribute("data-state","lost")
                expect(page.locator("#undo")).to_be_disabled()
                page.locator("#reset").tap()
                for idx,parts in enumerate(WORDS):
                    expect(page.locator("#level")).to_have_value(str(idx))
                    for part in parts:tile(part)
                    expect(page.locator("#result")).to_have_attribute("data-state","won")
                    expect(page.locator("#info")).to_contain_text("".join(parts))
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                    if idx<7:page.locator("#next").tap()
                # Originals must not turn client-local game outcomes into leaderboard records.
                from app import GAMES
                from database import db_connection
                assert all(not GAMES[slug].get("score_enabled") for slug in NEW)
                assert set(GAMES["duel-des-greniers"]["modes"])=={"solo","local","groupe"}
                assert GAMES["signaux-du-port"]["modes"]==GAMES["syllabes-en-file"]["modes"]==["solo"]
                with db_connection() as conn:
                    assert conn.execute("SELECT COUNT(*) AS n FROM scores WHERE pseudo IN (?,?)",("@next18browserqa","next18browserqa")).fetchone()["n"]==0
                    assert conn.execute("SELECT COUNT(*) AS n FROM scores WHERE game IN (?,?,?)",tuple(NEW)).fetchone()["n"]==0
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
                assert page.request.get(base+"/arcade/originals/signaux-du-port/manifest.json").status==404
                assert page.request.get(base+"/arcade/originals/not-approved/").status==404
                browser.close()
        finally:server.shutdown();worker.join()
    print(f"{expected} catalogue titles, canonical sitemap, three Muse games, twenty actual solo wins and local duel win/loss/draw and CSP assets verified.")

if __name__=="__main__":main()

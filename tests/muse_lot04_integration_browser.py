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

from ordre_du_defile_browser import SOLUTIONS
from perles_des_abysses_qa_browser import WIN
from motifs_de_mots_browser import TARGETS

NEW={"ordre-du-defile": "Ordre du défilé", "perles-des-abysses": "Perles des abysses", "motifs-de-mots": "Motifs de mots"}

def main():
    with tempfile.TemporaryDirectory() as folder:
        os.environ.update(PLAYBED_SQLITE_PATH=str(Path(folder)/"muse4.db"),DATABASE_URL="",
                          SECRET_KEY="muse4-browser-test",SESSION_COOKIE_SECURE="0")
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
                assert expected>=129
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
                page.goto(base+"/jeux?q=ordre")
                # Choose account explicitly; the same catalogue link is now guest-playable.
                destination=page.locator('[data-game-slug="ordre-du-defile"] .tile-cover').get_attribute("href")
                assert destination=="/start/ordre-du-defile"
                page.goto(base+"/compte?next="+destination)
                page.wait_for_url(lambda url: "/compte?next=" in url)
                register=page.locator("form").filter(has=page.locator('input[value="register"]'))
                register.locator("[name=handle]").fill("next12browserqa")
                register.locator("[name=password]").fill("test-only-password-123")
                register.get_by_role("button",name="Créer un compte").click()
                expect(page.locator("#recovery-code")).to_be_visible()
                page.get_by_role("link",name="Continuer vers mon jeu").click()
                page.wait_for_url("**/arcade/originals/ordre-du-defile/")
                for idx,solution in enumerate(SOLUTIONS):
                    page.locator("#level").select_option(str(idx))
                    for name in solution:page.locator(f'#bank [data-person="{name}"]').tap()
                    page.locator("#validate").tap()
                    expect(page.locator("#result")).to_have_attribute("data-state","won")
                    expect(page.locator("#undo")).to_be_disabled()
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                    if idx<5:page.locator("#next").tap()
                page.goto(base+"/start/perles-des-abysses")
                assert urlsplit(page.url).path=="/arcade/originals/perles-des-abysses/"
                page.locator('.cell[data-col="1"]:enabled').tap()
                page.locator("#surface").tap()
                expect(page.locator("#result")).to_have_attribute("data-state","lost")
                page.locator("#reset").tap()
                for idx,route in enumerate(WIN):
                    expect(page.locator("#level")).to_have_value(str(idx))
                    for col in route:page.locator(f'.cell[data-col="{col}"]:enabled').tap()
                    page.locator("#surface").tap()
                    expect(page.locator("#result")).to_have_attribute("data-state","won")
                    expect(page.locator(".surface-cell.here")).to_have_count(1)
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                    if idx<5:page.locator("#next").tap()
                page.goto(base+"/start/motifs-de-mots")
                assert urlsplit(page.url).path=="/arcade/originals/motifs-de-mots/"
                for idx,word in enumerate(TARGETS):
                    expect(page.locator("#level")).to_have_value(str(idx))
                    page.locator(f'button[data-word="{word}"]').tap()
                    page.locator("#validate").tap()
                    expect(page.locator("#result")).to_have_attribute("data-state","won")
                    expect(page.locator("#score")).to_have_text(f"{idx+1} / 8")
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                    if idx<7:page.locator("#next").tap()
                # Originals must not turn client-local game outcomes into leaderboard records.
                from app import GAMES
                from database import db_connection
                assert all(not GAMES[slug].get("score_enabled") for slug in NEW)
                with db_connection() as conn:
                    assert conn.execute("SELECT COUNT(*) AS n FROM scores WHERE pseudo IN (?,?)",("@next12browserqa","next12browserqa")).fetchone()["n"]==0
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
                assert page.request.get(base+"/arcade/originals/ordre-du-defile/manifest.json").status==404
                assert page.request.get(base+"/arcade/originals/not-approved/").status==404
                browser.close()
        finally:server.shutdown();worker.join()
    print(f"{expected} catalogue titles, canonical sitemap, three Muse games, twenty actual authenticated wins and CSP assets verified.")

if __name__=="__main__":main()

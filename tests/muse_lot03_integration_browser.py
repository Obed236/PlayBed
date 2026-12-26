"""Actual authenticated main application and catalogue, not a standalone copy."""
import os
from pathlib import Path
import tempfile
from threading import Thread
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET

from playwright.sync_api import sync_playwright,expect
from werkzeug.serving import make_server
from sandboxed_chromium import launch

NEW={
 "provinces-en-couleurs": "Provinces en couleurs",
 "marche-aux-epices": "Le marché aux épices",
 "quatre-familles": "Quatre familles",
}

def main():
    with tempfile.TemporaryDirectory() as folder:
        os.environ.update(PLAYBED_SQLITE_PATH=str(Path(folder)/"muse.db"),DATABASE_URL="",
                          SECRET_KEY="muse-browser-test",SESSION_COOKIE_SECURE="0")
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
                assert expected>=123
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
                page.goto(base+"/jeux?q=provinces")
                # Choose account explicitly; the same catalogue link is now guest-playable.
                destination=page.locator('[data-game-slug="provinces-en-couleurs"] .tile-cover').get_attribute("href")
                assert destination=="/start/provinces-en-couleurs"
                page.goto(base+"/compte?next="+destination)
                page.wait_for_url(lambda url: "/compte?next=" in url)
                register=page.locator("form").filter(has=page.locator('input[value="register"]'))
                register.locator("[name=handle]").fill("next09browserqa")
                register.locator("[name=password]").fill("test-only-password-123")
                register.get_by_role("button",name="Créer un compte").click()
                expect(page.locator("#recovery-code")).to_be_visible()
                page.get_by_role("link",name="Continuer vers mon jeu").click()
                page.wait_for_url("**/arcade/originals/provinces-en-couleurs/")
                expect(page.locator("#regions button")).to_have_count(4)
                page.locator('[data-focus-key="color-3"]').tap();page.locator('[data-province="D"]').tap()
                page.locator("#validate").tap()
                expect(page.locator("#result")).to_have_attribute("data-state","won")
                expect(page.locator("#info")).to_contain_text("Victoire !")
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                page.goto(base+"/start/marche-aux-epices")
                assert urlsplit(page.url).path=="/arcade/originals/marche-aux-epices/"
                expect(page.locator("#cash")).to_have_text("60 pièces")
                prices=[[5,8,12],[7,6,11],[9,7,14],[6,10,12],[11,9,10],[13,12,15]]
                for day in range(6):
                    if day<5:
                        current,following=prices[day],prices[day+1]
                        for index in range(3):
                            if following[index]<current[index]:
                                button=page.locator(f'[data-control=sell{index}]')
                                while button.is_enabled():button.tap()
                        for index in sorted((i for i in range(3) if following[i]>current[i]),
                                            key=lambda i:following[i]/current[i],reverse=True):
                            button=page.locator(f'[data-control=buy{index}]')
                            while button.is_enabled():button.tap()
                    page.locator("#next-day").tap()
                expect(page.locator("#result")).to_have_attribute("data-state","won")
                expect(page.locator("#cash")).to_have_text("152 pièces")
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                page.goto(base+"/start/quatre-familles")
                assert urlsplit(page.url).path=="/arcade/originals/quatre-familles/"
                families=[["violon","flûte","trompette","harpe"],["chêne","érable","saule","bouleau"],
                          ["brie","comté","roquefort","munster"],["Mars","Vénus","Jupiter","Saturne"]]
                for group in families:
                    for word in group:page.locator(f'button[data-word="{word}"]').tap()
                    page.locator("#submit").tap()
                expect(page.locator("#result")).to_have_attribute("data-state","won")
                expect(page.locator("#families-count")).to_have_text("4 / 4")
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                # Originals must not turn client-local game outcomes into leaderboard records.
                from app import GAMES
                from database import db_connection
                assert all(not GAMES[slug].get("score_enabled") for slug in NEW)
                with db_connection() as conn:
                    assert conn.execute("SELECT COUNT(*) AS n FROM scores WHERE pseudo IN (?,?)",("@next09browserqa","next09browserqa")).fetchone()["n"]==0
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
                assert page.request.get(base+"/arcade/originals/provinces-en-couleurs/manifest.json").status==404
                assert page.request.get(base+"/arcade/originals/not-approved/").status==404
                browser.close()
        finally:server.shutdown();worker.join()
    print(f"{expected} catalogue titles, canonical sitemap, 3 real authenticated Originals and CSP assets verified.")

if __name__=="__main__":main()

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
from guest_browser_onboarding import enter_original_as_guest

NEW={
 "jardins-en-terrasses": "Jardins en terrasses",
 "brume-et-boussole": "Brume et boussole",
 "passerelle-des-lettres": "Passerelle des lettres",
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
                page=browser.new_page(viewport={"width":390,"height":844},has_touch=True,reduced_motion="reduce")
                errors=[]
                page.on("pageerror",lambda e:errors.append(str(e)))
                page.on("console",lambda msg:errors.append(msg.text) if msg.type=="error" else None)
                page.route("**/*",lambda route:route.continue_() if route.request.url.startswith(base+"/") else route.abort())
                expected=100+len(APPROVED)
                assert expected>=112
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
                    # A real game entry requires an explicit guest alias; assets do not bootstrap it.
                    guest_context=browser.new_context()
                    try:
                        enter_original_as_guest(guest_context, base, base+"/arcade/originals/"+slug+"/")
                    finally:
                        guest_context.close()
                # Reuse a real authenticated player session, no test bypass.
                page.goto(base+"/jeux?q=jardins")
                # Choose account explicitly; the same catalogue link is now guest-playable.
                destination=page.locator('[data-game-slug="jardins-en-terrasses"] .tile-cover').get_attribute("href")
                assert destination=="/start/jardins-en-terrasses"
                page.goto(base+"/compte?next="+destination)
                page.wait_for_url(lambda url: "/compte?next=" in url)
                page.locator("[data-account-view=register]").click()
                register=page.locator("form").filter(has=page.locator('input[value="register"]'))
                register.locator("[name=handle]").fill("musebrowserqa")
                register.locator("[name=password]").fill("test-only-password-123")
                register.get_by_role("button",name="Créer un compte").click()
                expect(page.locator("#recovery-code")).to_be_visible()
                page.get_by_role("link",name="Continuer vers mon jeu").click()
                page.wait_for_url("**/arcade/originals/jardins-en-terrasses/")
                assert page.evaluate("Boolean(window.Jardins)")
                page.locator("#rotate").tap();page.locator("#grid button").nth(4).tap()
                expect(page.locator("#progress")).to_have_attribute("value","1")
                expect(page.locator("#score")).to_have_text("10")
                page.goto(base+"/start/brume-et-boussole")
                assert urlsplit(page.url).path=="/arcade/originals/brume-et-boussole/"
                expect(page.get_by_role("meter")).to_have_count(3)
                page.locator("#choice0").tap()
                expect(page.locator("#night")).to_have_text("2 / 10")
                page.goto(base+"/start/passerelle-des-lettres")
                assert urlsplit(page.url).path=="/arcade/originals/passerelle-des-lettres/"
                page.locator('[data-word="PONT"]').tap()
                expect(page.locator("#chain li")).to_have_count(2)
                for slug in NEW:
                    route=base+"/arcade/originals/"+slug+"/"
                    response=page.goto(route)
                    assert response.status==200 and "private, no-store" in response.headers["cache-control"]
                    assert "nonce-" in response.headers["content-security-policy"]
                    assert page.evaluate("Boolean(window.PlayBedMotion)")
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                    for tail in ("game.js","rules.js","style.css"):
                        assert page.request.get(route+tail).status==200
                # Attribution is text, never a link or an interactive control.
                # Test the real account game on a phone and on desktop.
                for width,height in ((390,844),(1280,844)):
                    page.set_viewport_size({"width":width,"height":height})
                    credit=page.locator(".studio-game-credit")
                    expect(credit).to_have_count(1)
                    expect(credit).to_have_text("Développé par PlayBed Studio")
                    credit.scroll_into_view_if_needed()
                    expect(credit).to_be_in_viewport()
                    assert credit.evaluate("""el => !el.closest('a,button,[role="link"],[role="button"],[tabindex]') &&
                        !el.querySelector('a,button,[role="link"],[role="button"],[tabindex]')""")
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                assert not errors,errors
                # A classical game and Ludo are not Studio Originals.
                for path in ("/start/2048","/ludo"):
                    response=page.goto(base+path)
                    assert response.status==200
                    expect(page.get_by_text("Développé par PlayBed Studio",exact=True)).to_have_count(0)
                assert not errors,errors
                assert page.request.get(base+"/arcade/originals/jardins-en-terrasses/manifest.json").status==404
                assert page.request.get(base+"/arcade/originals/not-approved/").status==404
                browser.close()
        finally:server.shutdown();worker.join()
    print(f"{expected} catalogue titles, canonical sitemap, 3 real authenticated Originals and CSP assets verified.")

if __name__=="__main__":main()

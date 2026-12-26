"""Verify Balancier d'acier through the real catalogue, account and CSP routes."""
import os
from pathlib import Path
import tempfile
from threading import Thread
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET
from playwright.sync_api import sync_playwright, expect
from werkzeug.serving import make_server
from sandboxed_chromium import launch

def main():
    with tempfile.TemporaryDirectory() as folder:
        os.environ.update(PLAYBED_SQLITE_PATH=str(Path(folder)/"balancier.db"),DATABASE_URL="",
                          SECRET_KEY="balancier-browser-test",SESSION_COOKIE_SECURE="0")
        from app import app
        from catalog_routes import PAGE_SIZE
        from studio.originals import APPROVED
        server=make_server("127.0.0.1",0,app,threaded=True)
        worker=Thread(target=server.serve_forever,daemon=True);worker.start()
        base=f"http://127.0.0.1:{server.server_port}"
        slug="balancier-acier";route=base+"/arcade/originals/"+slug+"/"
        try:
            with sync_playwright() as p:
                browser=launch(p)
                page=browser.new_page(viewport={"width":390,"height":844},has_touch=True,reduced_motion="reduce")
                errors=[]
                page.on("pageerror",lambda e:errors.append(str(e)))
                page.on("console",lambda msg:errors.append(msg.text) if msg.type=="error" else None)
                page.route("**/*",lambda r:r.continue_() if r.request.url.startswith(base+"/") else r.abort())
                expected=100+len(APPROVED);assert expected>=113
                cards=[]
                for n in range(1,(expected+PAGE_SIZE-1)//PAGE_SIZE+1):
                    page.goto(base+f"/jeux?page={n}")
                    cards.extend(page.locator("[data-game-card]").evaluate_all("(els)=>els.map(e=>e.dataset.gameSlug)"))
                assert len(cards)==len(set(cards))==expected and slug in cards
                tree=ET.fromstring(page.request.get(base+"/sitemap.xml").body())
                listed={e.text for e in tree.findall(".//{*}loc")}
                assert "https://playbed.fr/jeux/"+slug in listed
                assert not any("/arcade/originals/" in u for u in listed)
                detail=page.goto(base+"/jeux/"+slug)
                assert detail.status==200 and "Balancier d'acier" in page.title()
                assert page.locator('link[rel="canonical"]').get_attribute("href")=="https://playbed.fr/jeux/"+slug
                for tail in ("game.js","rules.js","style.css"):
                    r=page.request.get(route+tail,max_redirects=0)
                    assert r.status==302 and r.headers["location"].startswith("/compte")
                # A real page GET now creates a verified guest, unlike asset requests.
                guest_context=browser.new_context()
                try:
                    guest_page=guest_context.request.get(route,max_redirects=0)
                    assert guest_page.status==200 and "no-store" in guest_page.headers["cache-control"]
                    assert guest_context.request.get(route+"game.js",max_redirects=0).status==200
                finally:
                    guest_context.close()
                page.goto(base+"/jeux?q=balancier")
                card=page.locator('[data-game-slug="'+slug+'"]')
                expect(card).to_have_count(1)
                expect(card.locator(".game-cover-art #balancier-cover-steel")).to_have_count(1)
                # Choose account explicitly; the same catalogue link is now guest-playable.
                destination=card.locator(".tile-cover").get_attribute("href")
                assert destination=="/start/"+slug
                page.goto(base+"/compte?next="+destination)
                page.wait_for_url(lambda url: "/compte?next=" in url)
                register=page.locator("form").filter(has=page.locator('input[value="register"]'))
                register.locator("[name=handle]").fill("balancierbrowserqa")
                register.locator("[name=password]").fill("test-only-password-123")
                register.get_by_role("button",name="Créer un compte").click()
                expect(page.locator("#recovery-code")).to_be_visible()
                page.get_by_role("link",name="Continuer vers mon jeu").click()
                page.wait_for_url("**/arcade/originals/"+slug+"/")
                expect(page.locator("#progress")).to_have_text("0 / 12")
                for ch in "221133332112":
                    page.locator({"1":"#left","2":"#hold","3":"#right"}[ch]).tap()
                expect(page.locator("#resultTitle")).to_have_text("Victoire !")
                response=page.goto(route)
                assert response.status==200 and "private, no-store" in response.headers["cache-control"]
                assert "nonce-" in response.headers["content-security-policy"]
                assert page.evaluate("Boolean(window.PlayBedMotion) && Boolean(window.BalancierRules)")
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                for tail in ("game.js","rules.js","style.css"):
                    assert page.request.get(route+tail).status==200
                for tail in ("manifest.json","unreviewed.js","index.html"):
                    assert page.request.get(route+tail).status==404
                assert page.request.get(base+"/arcade/originals/not-approved/").status==404
                assert not errors,errors
                browser.close()
        finally:server.shutdown();worker.join()
    print(f"{expected} catalogue titles, canonical sitemap, Balancier cover and real authenticated victory/CSP verified.")
if __name__=="__main__":main()

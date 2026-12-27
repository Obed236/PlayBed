"""Guest and authenticated routes, recent marker and release isolation for the two Originals."""
import os
from pathlib import Path
import tempfile
from threading import Thread
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect
from sandboxed_chromium import launch
from guest_browser_onboarding import choose_guest_on_page
from werkzeug.serving import make_server

NEW = ("imprimerie-des-mots", "ricochets-du-quai")


def geometry(page):
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    for button in page.locator("button:visible,select:visible,summary:visible").all():
        box = button.bounding_box()
        assert box and min(box["width"], box["height"]) >= 44, (button.inner_text(), box)


def main():
    with tempfile.TemporaryDirectory() as folder:
        os.environ.update(PLAYBED_SQLITE_PATH=str(Path(folder)/"imprico.db"), DATABASE_URL="",
                          SECRET_KEY="imprico-browser-test", SESSION_COOKIE_SECURE="0")
        from app import app, GAMES
        from database import db_connection
        server = make_server("127.0.0.1", 0, app, threaded=True)
        worker = Thread(target=server.serve_forever, daemon=True); worker.start()
        base = f"http://127.0.0.1:{server.server_port}"
        try:
            with sync_playwright() as pw:
                browser = launch(pw)
                try:
                    page = browser.new_page(viewport={"width":320,"height":844}, is_mobile=True,
                                            has_touch=True, reduced_motion="reduce")
                    errors = []
                    page.on("pageerror", lambda e: errors.append(str(e)))
                    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
                    page.route("**/*", lambda r: r.continue_() if r.request.url.startswith(base+"/") else r.abort())
                    guest=browser.new_page(viewport={"width":320,"height":844}, is_mobile=True,has_touch=True,reduced_motion="reduce")
                    guest.route("**/*",lambda r:r.continue_() if r.request.url.startswith(base+"/") else r.abort())
                    guest.on("pageerror",lambda e:errors.append(str(e)))
                    try:
                        for slug in NEW:
                            response=guest.request.get(base+f"/arcade/originals/{slug}/game.js",max_redirects=0)
                            assert response.status==302 and response.headers["location"].startswith("/compte")
                        for index, slug in enumerate(NEW):
                            guest.goto(base+"/jeux?q="+slug.replace("-"," "))
                            tile=guest.locator(f'[data-game-slug="{slug}"] .tile-cover')
                            assert tile.get_attribute("href")=="/start/"+slug
                            tile.tap()
                            if index==0:
                                guest.wait_for_url(lambda url: urlsplit(url).path == '/compte/invite')
                                assert not guest.evaluate("slug => JSON.parse(localStorage.getItem('playbed-recent-v1')||'[]').includes(slug)",arg=slug)
                                choose_guest_on_page(guest,base,"/start/"+slug,"impricoguestqa")
                            guest.wait_for_url(f"**/arcade/originals/{slug}/")
                            guest.wait_for_function("slug => JSON.parse(localStorage.getItem('playbed-recent-v1')||'[]')[0] === slug",arg=slug)
                            geometry(guest)
                            assert guest.request.get(base+f"/arcade/originals/{slug}/manifest.json").status==404
                        assert guest.request.get(base+"/profil").status==200
                        hub=guest.request.get(base+"/salles",max_redirects=0)
                        assert hub.status==200
                        assert 'class="hub-identity"' in hub.text() and 'impricoguestqa' in hub.text()
                    finally:
                        guest.close()
                    page.goto(base+"/jeux?q=imprimerie")
                    # Choose account explicitly; the same catalogue link is now guest-playable.
                    destination=page.locator('[data-game-slug="imprimerie-des-mots"] .tile-cover').get_attribute("href")
                    assert destination=="/start/imprimerie-des-mots"
                    page.goto(base+"/compte?next="+destination)
                    page.wait_for_url(lambda url: "/compte?next=" in url)
                    assert page.evaluate("!JSON.parse(localStorage.getItem('playbed-recent-v1')||'[]').includes('imprimerie-des-mots')")
                    page.locator("[data-account-view=register]").click()
                    form = page.locator("form").filter(has=page.locator('input[value="register"]'))
                    form.locator("[name=handle]").fill("impricobrowserqa")
                    form.locator("[name=password]").fill("test-only-password-456")
                    form.get_by_role("button", name="Créer un compte").click()
                    expect(page.locator("#recovery-code")).to_be_visible()
                    page.get_by_role("link", name="Continuer vers mon jeu").click()
                    page.wait_for_url("**/arcade/originals/imprimerie-des-mots/")
                    for slug in NEW:
                        response = page.goto(base+"/start/"+slug)
                        assert urlsplit(page.url).path == f"/arcade/originals/{slug}/"
                        assert response.status == 200 and "no-store" in response.headers["cache-control"]
                        assert "nonce-" in response.headers["content-security-policy"]
                        assert page.evaluate("Boolean(window.PlayBedMotion)")
                        expect(page.locator(f'script[data-recent-game="{slug}"]')).to_have_count(1)
                        page.wait_for_function("slug => JSON.parse(localStorage.getItem('playbed-recent-v1')||'[]')[0] === slug", arg=slug)
                        geometry(page)
                        page.set_viewport_size({"width":390,"height":844}); geometry(page)
                        assert not GAMES[slug].get("score_enabled")
                        assert GAMES[slug]["modes"] == (["solo"] if slug == NEW[0] else ["solo","local","groupe"])
                        assert page.request.get(base+f"/arcade/originals/{slug}/manifest.json").status == 404
                        page.set_viewport_size({"width":320,"height":844})
                    with db_connection() as conn:
                        assert conn.execute("SELECT COUNT(*) AS n FROM scores WHERE game IN (?,?)",NEW).fetchone()["n"]==0
                        assert conn.execute("SELECT COUNT(*) AS n FROM guest_scores WHERE game IN (?,?)",NEW).fetchone()["n"]==0
                    assert not errors,errors
                finally: browser.close()
        finally: server.shutdown();worker.join()
    print("Imprimerie et Ricochets : accès authentifié, récents, cibles et absence de score global.")

if __name__ == "__main__":
    main()

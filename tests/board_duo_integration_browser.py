"""Actual authenticated routes, keyboard/touch play and release isolation."""
import os
from pathlib import Path
import tempfile
from threading import Thread
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect
from sandboxed_chromium import launch
from werkzeug.serving import make_server
from solitaire_de_billes_browser import PATHS
from duel_des_passages_browser import LOCAL_WIN

NEW = ("solitaire-de-billes", "duel-des-passages")


def geometry(page):
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    for button in page.locator("button:visible,select:visible").all():
        box = button.bounding_box()
        assert box and min(box["width"], box["height"]) >= 44, (button.inner_text(), box)


def main():
    with tempfile.TemporaryDirectory() as folder:
        os.environ.update(PLAYBED_SQLITE_PATH=str(Path(folder)/"boardduo.db"), DATABASE_URL="",
                          SECRET_KEY="boardduo-browser-test", SESSION_COOKIE_SECURE="0")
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
                    page.goto(base+"/jeux?q=billes")
                    # Choose account explicitly; the same catalogue link is now guest-playable.
                    destination=page.locator('[data-game-slug="solitaire-de-billes"] .tile-cover').get_attribute("href")
                    assert destination=="/start/solitaire-de-billes"
                    page.goto(base+"/compte?next="+destination)
                    page.wait_for_url(lambda url: "/compte?next=" in url)
                    page.locator("[data-account-view=register]").click()
                    form = page.locator("form").filter(has=page.locator('input[value="register"]'))
                    form.locator("[name=handle]").fill("boardduobrowserqa")
                    form.locator("[name=password]").fill("test-only-password-456")
                    form.get_by_role("button", name="Créer un compte").click()
                    expect(page.locator("#recovery-code")).to_be_visible()
                    page.get_by_role("link", name="Continuer vers mon jeu").click()
                    page.wait_for_url("**/arcade/originals/solitaire-de-billes/")
                    for slug in NEW:
                        response = page.goto(base+"/start/"+slug)
                        assert urlsplit(page.url).path == f"/arcade/originals/{slug}/"
                        assert response.status == 200 and "no-store" in response.headers["cache-control"]
                        assert "nonce-" in response.headers["content-security-policy"]
                        assert page.evaluate("Boolean(window.PlayBedMotion)")
                        geometry(page)
                        if slug == "solitaire-de-billes":
                            for a,b in PATHS[0]:
                                page.locator(f'button[data-index="{a}"]').tap()
                                page.locator(f'button[data-index="{b}"]').tap()
                            expect(page.locator("#result")).to_have_attribute("data-state","won")
                            page.locator("#undo").tap()
                            expect(page.locator("#result")).to_have_attribute("data-state","playing")
                            page.locator("#scenario").select_option("2")
                            geometry(page)
                        else:
                            page.locator("#mode").select_option("local")
                            for to in LOCAL_WIN:
                                page.locator(f'.cell[data-index="{to}"]').tap()
                            expect(page.locator("#result")).to_have_attribute("data-state","won")
                            expect(page.locator("#barrier")).to_be_disabled()
                            page.locator("#reset").tap()
                            expect(page.locator("#result")).to_have_attribute("data-state","playing")
                        page.set_viewport_size({"width":390,"height":844})
                        geometry(page)
                        assert not GAMES[slug].get("score_enabled")
                        assert GAMES[slug]["modes"] == (["solo","local", "groupe"] if slug == "duel-des-passages" else ["solo"])
                        assert page.request.get(base+f"/arcade/originals/{slug}/manifest.json").status == 404
                        page.set_viewport_size({"width":320,"height":844})
                    with db_connection() as conn:
                        assert conn.execute("SELECT COUNT(*) AS n FROM scores WHERE game IN (?,?)",NEW).fetchone()["n"]==0
                    assert not errors,errors
                finally: browser.close()
        finally: server.shutdown();worker.join()
    print("Deux Originals : compte réel, victoires, reprise, cibles et absence de score global.")

if __name__ == "__main__":
    main()

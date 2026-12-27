"""Real account, original-game entrypoints and integrated keyboard continuity."""
import os
from pathlib import Path
import tempfile
from threading import Thread
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect
from sandboxed_chromium import launch
from werkzeug.serving import make_server
from muse6_a11y_browser import tours, cavalier, expressions

NEW = {"tours-de-la-ville": tours, "tournee-du-cavalier": cavalier,
       "expressions-en-scene": expressions}

def main():
    with tempfile.TemporaryDirectory() as folder:
        os.environ.update(PLAYBED_SQLITE_PATH=str(Path(folder)/"muse6.db"), DATABASE_URL="",
                          SECRET_KEY="muse6-browser-test", SESSION_COOKIE_SECURE="0")
        from app import app, GAMES
        from database import db_connection
        server = make_server("127.0.0.1", 0, app, threaded=True)
        worker = Thread(target=server.serve_forever, daemon=True); worker.start()
        base = f"http://127.0.0.1:{server.server_port}"
        try:
            with sync_playwright() as p:
                browser = launch(p)
                try:
                    page = browser.new_page(viewport={"width":320,"height":844}, is_mobile=True,
                                            has_touch=True, reduced_motion="reduce")
                    errors = []
                    page.on("pageerror", lambda e: errors.append(str(e)))
                    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
                    page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(base+"/") else route.abort())
                    # Start from actual catalogue link and choose a real account; no identity bypass.
                    page.goto(base+"/jeux?q=tours")
                    # Choose account explicitly; the same catalogue link is now guest-playable.
                    destination=page.locator('[data-game-slug="tours-de-la-ville"] .tile-cover').get_attribute("href")
                    assert destination=="/start/tours-de-la-ville"
                    page.goto(base+"/compte?next="+destination)
                    page.wait_for_url(lambda url: "/compte?next=" in url)
                    page.locator("[data-account-view=register]").click()
                    register = page.locator("form").filter(has=page.locator('input[value="register"]'))
                    register.locator("[name=handle]").fill("muse6browserqa")
                    register.locator("[name=password]").fill("test-only-password-456")
                    register.get_by_role("button", name="Créer un compte").click()
                    expect(page.locator("#recovery-code")).to_be_visible()
                    page.get_by_role("link", name="Continuer vers mon jeu").click()
                    page.wait_for_url("**/arcade/originals/tours-de-la-ville/")
                    for slug, test in NEW.items():
                        response = page.goto(base+"/start/"+slug)
                        assert urlsplit(page.url).path == f"/arcade/originals/{slug}/"
                        assert response.status == 200 and "no-store" in response.headers["cache-control"]
                        assert "nonce-" in response.headers["content-security-policy"]
                        assert page.evaluate("Boolean(window.PlayBedMotion)")
                        test(page,320)
                        assert not GAMES[slug].get("score_enabled")
                        assert GAMES[slug]["modes"] == ["solo"]
                        assert page.request.get(base+f"/arcade/originals/{slug}/manifest.json").status == 404
                    with db_connection() as conn:
                        assert conn.execute("SELECT COUNT(*) AS n FROM scores WHERE game IN (?,?,?)",tuple(NEW)).fetchone()["n"]==0
                        assert conn.execute("SELECT COUNT(*) AS n FROM scores WHERE pseudo IN (?,?)",("@muse6browserqa","muse6browserqa")).fetchone()["n"]==0
                    assert not errors,errors
                finally: browser.close()
        finally: server.shutdown();worker.join()
    print("Trois Originals Muse : compte réel, contrôles clavier en contexte production local et absence de score global.")

if __name__=="__main__":
    main()

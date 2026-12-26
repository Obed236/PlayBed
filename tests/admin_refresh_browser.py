"""Browser walkthrough for the administrative pages on small and large screens."""
import os
from pathlib import Path
import tempfile
from threading import Thread

from playwright.sync_api import sync_playwright, expect
from werkzeug.serving import make_server


def check_admin(browser, base):
    context = browser.new_context(viewport={"width": 390, "height": 844}, reduced_motion="reduce")
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(base + "/") else route.abort())
    assert page.goto(base + "/admin/login").status == 200
    assert page.locator("h1").inner_text() == "PlayBed Admin"
    page.fill("#username", "adminbrowser")
    page.fill("#password", "private-test-admin-password")
    toggle=page.locator('button[data-toggle-password="password"]')
    expect(page.locator("#password")).to_have_attribute("type","password")
    toggle.click()
    expect(page.locator("#password")).to_have_attribute("type","text")
    expect(page.locator("#password")).to_have_value("private-test-admin-password")
    toggle.click()
    expect(page.locator("#password")).to_have_attribute("type","password")
    page.get_by_role("button", name="Se connecter").click()
    page.wait_for_url(base + "/admin")
    assert page.locator("h1").inner_text() == "Tableau de bord"
    assert not page.locator("#admin-menu").evaluate("(el) => el.open")
    page.locator("#admin-menu summary").click()
    page.get_by_role("link", name="Joueurs et comptes", exact=True).first.click()
    assert page.locator("h1").inner_text() == "Joueurs et comptes"
    assert not page.locator("#admin-menu").evaluate("(el) => el.open")
    page.fill("#q", "nonexistent")
    page.select_option("#user-kind", "account")
    page.get_by_role("button", name="Rechercher").click()
    assert "Aucun pseudo trouvé" in page.locator("main").inner_text()
    for width in (320,390,430,1440):
        page.set_viewport_size({"width":width, "height": 844})
        for path in ("/admin", "/admin/utilisateurs", "/admin/jeux", "/admin/scores",
                     "/admin/questions", "/admin/action-verite-contenu", "/admin/signalements",
                     "/admin/annonces", "/admin/journal", "/admin/parametres", "/admin/administrateurs"):
            assert page.goto(base+path).status == 200, (width,path)
            assert page.locator("main h1").count() == 1, (width,path)
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (width,path,
                page.evaluate("document.documentElement.scrollWidth"))
            current=page.locator('.nav [aria-current="page"]')
            assert current.count()==1, (width,path)
            assert page.locator("#admin-menu").evaluate("(el)=>el.open") == (width>900), (width,path)
    page.goto(base+"/admin/administrateurs")
    add_field=page.locator("#new-admin-password")
    add_toggle=page.locator('button[data-toggle-password="new-admin-password"]')
    expect(add_field).to_have_value("")
    add_field.fill("local-create-only")
    add_toggle.click()
    expect(add_field).to_have_attribute("type","text")
    add_toggle.click()
    expect(add_field).to_have_attribute("type","password")
    page.goto(base+"/admin/jeux")
    page.fill("#game-search", "Ludo")
    page.get_by_role("button", name="Filtrer").click()
    assert page.locator(".admin-game-list article").count() == 1
    page.locator(".admin-game-list details summary").click()
    assert page.locator("#name-ludo").is_visible()
    page.goto(base+"/admin/questions")
    page.fill("#question-search", "zzzinexistant")
    page.select_option("#question-game", "quiz")
    page.get_by_role("button", name="Rechercher").click()
    assert "Aucune question d’origine correspondant à tes filtres" in page.locator("main").inner_text()
    page.goto(base+"/admin/action-verite-contenu")
    page.fill("#prompt-search", "zzzinexistant")
    page.get_by_role("button", name="Filtrer").click()
    assert "Aucune proposition d’origine correspondant à tes filtres" in page.locator("main").inner_text()
    page.goto(base+"/admin/signalements")
    page.select_option("#report-type", "privacy")
    page.select_option("#report-status", "open")
    page.get_by_role("button", name="Filtrer").click()
    assert "Aucune demande correspondant à tes filtres" in page.locator("main").inner_text()
    page.get_by_role("button", name="Se déconnecter").click()
    page.wait_for_url(base+"/admin/login")
    assert page.locator("h1").inner_text() == "PlayBed Admin"
    assert not errors, errors
    context.close()
    print("Admin : connexion, menu mobile, recherche, filtres, 44 pages responsives, déconnexion OK")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as temp, sync_playwright() as pw:
        os.environ.update(PLAYBED_SQLITE_PATH=str(Path(temp) / "browser.db"), DATABASE_URL="",
                          SESSION_COOKIE_SECURE="0", SECRET_KEY="browser-tests-only",
                          PLAYBED_ADMIN_USERNAME="adminbrowser",
                          PLAYBED_ADMIN_PASSWORD="private-test-admin-password",
                          PLAYBED_ADMIN_PASSWORD_HASH="")
        from wsgi import app
        # The startup migration has completed; all subsequent login and
        # admin actions must work without the legacy environment secret.
        os.environ.pop("PLAYBED_ADMIN_PASSWORD")
        server = make_server("127.0.0.1", 0, app, threaded=True)
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
            check_admin(browser, f"http://127.0.0.1:{server.server_port}")
        finally:
            server.shutdown()
            thread.join()
            server.server_close()

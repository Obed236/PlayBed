"""Actual responsive password-confirmed account erasure, isolated dummy users."""
import os
from pathlib import Path
import tempfile
from threading import Thread

from playwright.sync_api import sync_playwright, expect
from werkzeug.serving import make_server


def check(browser, base):
    password = "browser-only-erasure-password"
    name = "erasebrowserdummy"
    pages = []
    def device(width):
        page = browser.new_page(viewport={"width":width,"height":844}, reduced_motion="reduce")
        page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(base+"/") else route.abort())
        page.set_default_timeout(10000)
        pages.append(page)
        return page
    def auth(page, mode):
        page.goto(base+"/compte")
        form = page.locator("form").filter(has=page.locator(f'input[value="{mode}"]'))
        form.locator("[name=handle]").fill(name)
        form.locator("[name=password]").fill(password)
        form.get_by_role("button", name="Créer un compte" if mode=="register" else "Se connecter", exact=True).click()

    try:
        mobile=device(320)
        auth(mobile,"register")
        expect(mobile.locator("#recovery-code")).to_be_visible()
        mobile.get_by_role("link",name="Ouvrir mon profil").click()
        mobile.get_by_role("link",name="Supprimer mon compte").click()
        assert mobile.url.endswith("/compte/supprimer")
        expect(mobile.get_by_role("heading",name="Supprimer mon compte")).to_be_visible()
        assert mobile.evaluate("document.documentElement.scrollWidth <= innerWidth")
        second=device(390)
        auth(second,"login")
        expect(second.locator("h1")).to_have_text("@"+name)
        mobile.get_by_label("Mot de passe actuel",exact=True).fill("wrong-password")
        mobile.locator("[name=confirm_delete]").check()
        mobile.get_by_role("button",name="Supprimer définitivement mon compte").click()
        expect(mobile.get_by_role("alert")).to_have_text("Mot de passe incorrect ou session expirée.")
        mobile.get_by_label("Mot de passe actuel",exact=True).fill(password)
        mobile.locator("[name=confirm_delete]").check()
        mobile.get_by_role("button",name="Supprimer définitivement mon compte").click()
        expect(mobile.get_by_role("heading",name="Ton compte a été supprimé")).to_be_visible()
        assert mobile.url.endswith("/compte/supprime")
        assert mobile.evaluate("document.documentElement.scrollWidth <= innerWidth")
        second.goto(base+"/profil")
        assert "/compte" in second.url
        auth(second,"login")
        expect(second.get_by_role("alert")).to_contain_text("Identifiant ou mot de passe incorrect")
        mobile.get_by_role("link",name="Retour à PlayBed").click()
        assert mobile.url==base+"/"
        expect(mobile.get_by_role("link",name="Se connecter ou créer un compte").first).to_be_visible()
        print("Actual account erasure : mobile 320px, wrong password, irreversible confirmation, second-device revocation, no re-login OK")
    finally:
        for page in pages:
            page.context.close()


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as temp, sync_playwright() as pw:
        os.environ.update(PLAYBED_SQLITE_PATH=str(Path(temp)/"deletion-browser.db"),DATABASE_URL="",
                          SESSION_COOKIE_SECURE="0",SECRET_KEY="browser-deletion-test-only")
        from wsgi import app
        server=make_server("127.0.0.1",0,app,threaded=True)
        thread=Thread(target=server.serve_forever,daemon=True);thread.start()
        try:
            browser=pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH") or None)
            check(browser, f"http://127.0.0.1:{server.server_port}")
            browser.close()
        finally:
            server.shutdown();thread.join();server.server_close()

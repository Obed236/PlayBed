from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright, expect
from sandboxed_chromium import launch


def verifier(browser, origine, largeur):
    page = browser.new_page(viewport={"width": largeur, "height": 780}, has_touch=True)
    erreurs = []
    page.on("pageerror", lambda e: erreurs.append(str(e)))

    def filtrer(route):
        if route.request.url.startswith(origine):
            route.continue_()
        else:
            erreurs.append(route.request.url)
            route.abort()

    page.route("**/*", filtrer)
    page.goto(origine + "le-de-des-cimes/")
    page.keyboard.press("ArrowLeft")
    expect(page.locator("#compteur")).to_have_text("Coups : 0")
    for direction in ["Est", "Est", "Sud", "Sud", "Sud", "Est"]:
        page.get_by_role("button", name=direction, exact=True).tap()
    expect(page.locator("#suite")).to_be_visible()
    page.click("#retour")
    expect(page.locator("#suite")).to_be_hidden()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.goto(origine + "fils-de-minuit/")
    etoiles = page.locator("#zone button")
    expect(etoiles.first).to_be_disabled()
    etoiles.nth(1).tap()
    etoiles.nth(2).press("Enter")
    expect(page.locator("#suite")).to_be_visible()
    page.click("#suite")
    page.select_option("#niveau", "5")
    expect(etoiles).to_have_count(10)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert etoiles.evaluate_all("els => els.every(e => e.offsetWidth >= 44 && e.offsetHeight >= 44)")
    assert not erreurs, erreurs
    page.context.close()


if __name__ == "__main__":
    dossier = Path(__file__).resolve().parents[1] / "studio/games"
    handler = partial(SimpleHTTPRequestHandler, directory=str(dossier))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as serveur:
        thread = Thread(target=serveur.serve_forever, daemon=True)
        thread.start()
        try:
            with sync_playwright() as pw:
                navigateur = launch(pw)
                try:
                    for largeur in (320, 390, 1280):
                        verifier(navigateur, f"http://127.0.0.1:{serveur.server_port}/", largeur)
                finally:
                    navigateur.close()
        finally:
            serveur.shutdown()
            thread.join()

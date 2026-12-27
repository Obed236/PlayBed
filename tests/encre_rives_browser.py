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
    def taille():
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert page.locator("button:visible").evaluate_all(
            "els => els.every(e => e.offsetWidth >= 44 && e.offsetHeight >= 44)")

    page.goto(origine + "encre-vagabonde/")
    taille()
    page.tap("#point5")
    expect(page.locator("#point1")).to_be_disabled()
    page.click("#retour")
    page.click("#aide")
    expect(page.locator(".indice")).to_have_count(1)
    for point in "584012":
        page.locator("#point" + point).press("Enter")
    expect(page.locator("#suite")).to_be_focused()
    page.click("#suite")
    page.locator("#suite").dispatch_event("click")
    expect(page.locator("#dessin")).to_have_value("1")
    page.select_option("#dessin", index=7)
    taille()
    for _ in range(21):
        page.click("#aide")
        page.locator(".indice").tap()
    expect(page.locator("#etat")).to_contain_text("terminé")
    expect(page.locator("#reset")).to_be_focused()
    page.goto(origine + "duel-des-deux-rives/")
    taille()
    page.tap("#g")
    expect(page.locator("#journal li")).to_have_count(2)
    page.select_option("#mode", label="Duo local")
    page.tap("#inverse")
    expect(page.locator("#inverse")).to_have_attribute("aria-pressed", "true")
    page.tap("#d")
    page.locator("#g").press("Enter")
    expect(page.locator("#inverse")).to_be_disabled()
    for _ in range(10):
        page.tap("#g")
    expect(page.locator("#journal li")).to_have_count(12)
    expect(page.locator("#actions")).to_be_hidden()
    expect(page.locator("#reset")).to_be_focused()
    page.click("#reset")
    expect(page.locator("#etat")).to_contain_text("Joueur 2")
    taille()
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

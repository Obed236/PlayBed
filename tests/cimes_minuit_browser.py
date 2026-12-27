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
    niveau = page.locator("#niveau")
    suite = page.locator("#suite")
    reset = page.locator("#reset")

    def positions():
        return page.locator("#etat, #retour, #reset, #suite").evaluate_all(
            "els => els.map(e => [e.offsetLeft, e.offsetTop, e.offsetWidth, e.offsetHeight])")

    def clic_tardif(valeur):
        suite.dispatch_event("click")
        expect(niveau).to_have_value(valeur)

    def dernier_niveau():
        page.select_option("#niveau", label="6")
        expect(niveau).to_have_value("5")

    def fin(commandes):
        expect(suite).to_be_hidden()
        expect(reset).to_be_focused()
        expect(reset).to_have_text("Rejouer")
        assert commandes.evaluate_all("els => els.every(e => e.disabled)")
        clic_tardif("5")
        reset.click()
        expect(page.locator("#compteur")).to_have_text("Coups : 0")

    page.goto(origine + "le-de-des-cimes/")
    initial = positions()
    clic_tardif("0")
    page.keyboard.press("ArrowLeft")
    expect(page.locator("#compteur")).to_have_text("Coups : 0")
    expect(page.locator("#etat")).to_contain_text("Dessus 1 · Nord 2 · Est 3")
    expect(page.locator("#etat")).to_contain_text("Passage fermé")
    assert positions() == initial, (largeur, initial, positions())
    directions = page.locator("#touches button")
    for direction in ["Est", "Est", "Sud", "Sud", "Sud", "Est"]:
        page.get_by_role("button", name=direction, exact=True).tap()
    expect(suite).to_be_visible()
    expect(suite).to_be_focused()
    assert directions.evaluate_all("els => els.length === 4 && els.every(e => e.disabled)")
    assert positions() == initial, (largeur, initial, positions())
    page.click("#retour")
    expect(suite).to_be_hidden()
    clic_tardif("0")
    expect(directions.first).to_be_enabled()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    dernier_niveau()
    for d in "SSEESSOSONEESEEE":
        directions.nth("NOSE".index(d)).press("Enter")
    fin(directions)

    page.goto(origine + "fils-de-minuit/")
    initial = positions()
    etoiles = page.locator("#zone button")
    expect(etoiles.first).to_be_disabled()
    etoiles.nth(1).tap()
    assert positions() == initial, (largeur, initial, positions())
    etoiles.nth(2).press("Enter")
    expect(suite).to_be_visible()
    expect(suite).to_be_focused()
    assert etoiles.evaluate_all("els => els.every(e => e.disabled)")
    assert positions() == initial, (largeur, initial, positions())
    suite.click()
    clic_tardif("1")
    dernier_niveau()
    expect(etoiles).to_have_count(10)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert etoiles.evaluate_all("els => els.every(e => e.offsetWidth >= 44 && e.offsetHeight >= 44)")
    ordre = [0, 7, 2, 9, 4, 1, 8, 3, 6, 5]
    for i in range(1, 10):
        j = ordre.index(i)
        if i != j:
            etoiles.nth(i).tap()
            etoiles.nth(j).tap()
            ordre[i], ordre[j] = ordre[j], ordre[i]
    fin(etoiles)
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

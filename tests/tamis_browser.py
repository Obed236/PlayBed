from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import expect, sync_playwright
from sandboxed_chromium import launch


def verifier(browser, url, largeur):
    page = browser.new_page(viewport={"width": largeur, "height": 800}, has_touch=True)
    erreurs = []
    page.on("pageerror", lambda erreur: erreurs.append(str(erreur)))
    page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(url) else route.abort())
    page.goto(url)
    suite = page.locator("#suite")
    reset = page.locator("#reset")
    etat = page.locator("#etat")

    def mesurer():
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert page.locator("button, #bacs span").evaluate_all(
            "els => els.every(e => e.scrollWidth <= e.clientWidth && e.scrollHeight <= e.clientHeight)")
        return page.locator("select,button,summary").evaluate_all("""els => els.map(e => {
            const r = e.getBoundingClientRect();
            if (r.width < 44 || r.height < 44) throw Error(e.id);
            return [r.x + scrollX, r.y + scrollY, r.width, r.height];
        })""")

    def activer(selecteur):
        controle = page.locator(selecteur)
        expect(controle).to_be_enabled()
        if largeur <= 390:
            controle.tap()
        else:
            controle.press("Enter" if selecteur.startswith("#filtre") else "Space")

    def envoyer(f, bac):
        avant = mesurer()
        activer("#filtre" + str(f))
        assert mesurer() == avant
        activer("#" + bac)
        assert mesurer() == avant

    def verifier_libelles(n):
        formes = ("Rond", "Carré", "Tri.", "Los.")
        complets = ("Rond", "Carré", "Triangle", "Losange")
        couleurs = ("Or", "Bleu", "Rose", "Vert")
        for i in range(n):
            ligne = page.locator("#filtre" + str(i))
            colonne = page.locator("#filtre" + str(n+i))
            expect(ligne).to_have_text(formes[i])
            expect(ligne).to_have_attribute("aria-label", "Ligne " + complets[i])
            expect(colonne).to_have_text(couleurs[i])
            expect(colonne).to_have_attribute("aria-label", "Colonne " + couleurs[i])

    initial = mesurer()
    verifier_libelles(3)
    cible = page.locator("#filtre0")
    cible.scroll_into_view_if_needed()
    r = cible.bounding_box()
    page.mouse.move(r["x"]+r["width"]/2, r["y"]+r["height"]/2)
    page.mouse.down()
    assert mesurer() == initial
    page.mouse.up()
    assert mesurer() == initial
    activer("#a")
    expect(etat).to_contain_text("dépassé")
    expect(reset).to_be_focused()
    suite.dispatch_event("click")
    assert mesurer() == initial
    activer("#reset")
    envoyer(0, "b")
    envoyer(1, "a")
    expect(etat).to_contain_text("Plus de passage")
    expect(reset).to_be_focused()
    assert mesurer() == initial
    activer("#reset")
    for i, chemin in enumerate(("1a4b", "3a2b", "1b5a2b", "4a3b5a", "4a0b6a3b", "4b1a6b2a5b")):
        expect(page.locator("#niveau")).to_have_value(str(i))
        verifier_libelles(3 if i < 3 else 4)
        depart = mesurer()
        for f, bac in zip(chemin[::2], chemin[1::2]):
            envoyer(f, bac)
            assert mesurer() == depart
        expect(page.locator("#tamis button:enabled, #bacs button:enabled")).to_have_count(0)
        if i < 5:
            expect(suite).to_be_focused()
            activer("#suite")
        else:
            expect(suite).to_be_disabled()
            expect(reset).to_be_focused()
            expect(etat).to_contain_text("réussi")
            activer("#reset")
            expect(page.locator("#budget")).to_have_text("5 passages")
            assert mesurer() == depart
    assert not erreurs, erreurs
    page.context.close()


if __name__ == "__main__":
    dossier = Path(__file__).resolve().parents[1] / "studio/games/atelier-des-tamis"
    service = partial(SimpleHTTPRequestHandler, directory=str(dossier))
    with ThreadingHTTPServer(("127.0.0.1", 0), service) as serveur:
        thread = Thread(target=serveur.serve_forever, daemon=True)
        thread.start()
        try:
            with sync_playwright() as pw:
                navigateur = launch(pw)
                try:
                    for largeur in (320, 390, 430, 1280):
                        verifier(navigateur, f"http://127.0.0.1:{serveur.server_port}/", largeur)
                finally:
                    navigateur.close()
        finally:
            serveur.shutdown()
            thread.join()

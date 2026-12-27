from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import expect, sync_playwright
from sandboxed_chromium import launch


def geometrie(page):
    return page.locator("#chaud, #froid, #grille .case, #reset, #suite").evaluate_all(
        """elements => elements.map(el => {
            const r = el.getBoundingClientRect();
            return [r.x + scrollX, r.y + scrollY, r.width, r.height];
        })""")


def stable(page, avant):
    apres = geometrie(page)
    assert len(avant) == len(apres), (avant, apres)
    for a, b in zip(avant, apres):
        assert max(abs(x-y) for x, y in zip(a, b)) <= .5, (avant, apres)
    assert page.locator("button:enabled, select, summary").evaluate_all(
        "els => els.every(e => {const r=e.getBoundingClientRect();return r.width >= 44 && r.height >= 44})")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")


def verifier(browser, url, largeur):
    page = browser.new_page(viewport={"width": largeur, "height": 780}, has_touch=True)
    erreurs = []
    page.on("pageerror", lambda erreur: erreurs.append(str(erreur)))
    page.goto(url)
    suite = page.locator("#suite")
    reset = page.locator("#reset")
    etat = page.locator("#etat")
    niveau = page.locator("#niveau")
    expect(suite).to_be_disabled()
    avant = geometrie(page)
    page.tap("#froid")
    stable(page, avant)
    cible = page.locator("#grille button:first-child")
    cible.scroll_into_view_if_needed()
    r = cible.bounding_box()
    page.mouse.move(r["x"] + r["width"] / 2, r["y"] + r["height"] / 2)
    page.mouse.down()
    stable(page, avant)
    page.mouse.up()
    stable(page, avant)
    expect(reset).to_be_focused()
    expect(etat).to_contain_text("épuisées")
    page.locator("#grille button").first.dispatch_event("click")
    expect(etat).to_contain_text("épuisées")
    reset.press("Enter")
    stable(page, avant)
    expect(page.locator("#chaud")).to_have_attribute("aria-pressed", "true")
    chemins = [[1], [1,-3], [2,-4,6], [-1,1,9,-5], [3,3,-4,-6,7], [-1,-1,3,3,-8,5]]
    for indice, chemin in enumerate(chemins):
        expect(niveau).to_have_value(str(indice))
        expect(suite).to_be_disabled()
        avant = geometrie(page)
        stable(page, avant)
        for coup in chemin:
            commande = page.locator("#chaud" if coup > 0 else "#froid")
            case = page.locator(f"#grille button:nth-child({abs(coup)})")
            if largeur <= 390:
                commande.tap()
                case.tap()
            else:
                commande.press("Enter")
                case.press("Space")
            stable(page, avant)
            assert page.locator(".case").evaluate_all(
                "els => els.every(e => e.scrollWidth <= e.clientWidth && e.scrollHeight <= e.clientHeight)")
        expect(etat).to_contain_text("équilibrée")
        expect(page.locator("#grille button:enabled")).to_have_count(0)
        if indice != 5:
            expect(suite).to_be_focused()
            suite.press("Enter")
        else:
            expect(suite).to_be_disabled()
            expect(reset).to_be_focused()
            reset.tap()
            stable(page, avant)
            expect(page.locator("#budget")).to_have_text("6 impulsions")
    assert not erreurs, erreurs
    page.context.close()


if __name__ == "__main__":
    dossier = Path(__file__).resolve().parents[1] / "studio/games/atelier-des-temperatures"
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

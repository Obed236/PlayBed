from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import expect, sync_playwright
from sandboxed_chromium import launch


SOLUTIONS = [
    [3, 6, 14, 20], [4, 6, 13, 15, 22], [1, 10, 14, 24, 29, 33],
    [3, 6, 11, 14, 22, 25, 35], [0, 2, 10, 13, 22, 25, 33, 35],
    [1, 9, 11, 12, 21, 23, 30, 32, 34],
]


def geometry(page):
    return page.locator("#plateau button, .actions button, #niveau").evaluate_all("""els => els.map(e => {
        const r = e.getBoundingClientRect();
        return [r.x + scrollX, r.y + scrollY, r.width, r.height];
    })""")


def stable(before, after):
    assert len(before) == len(after)
    assert all(abs(a-b) <= .25 for row1,row2 in zip(before, after)
               for a,b in zip(row1,row2)), (before, after)


def verifier(browser, url, largeur):
    page = browser.new_page(viewport={"width": largeur, "height": 800}, has_touch=True)
    erreurs = []

    def locale(route):
        if route.request.url.startswith(url):
            route.continue_()
        else:
            erreurs.append(route.request.url)
            route.abort()

    page.route("**/*", locale)
    page.on("pageerror", lambda erreur: erreurs.append(str(erreur)))
    page.goto(url)
    cases = page.locator("#plateau button")
    suite = page.locator("#suite")
    reset = page.locator("#reset")
    for k, solution in enumerate(SOLUTIONS):
        expect(cases).to_have_count(25 if k < 2 else 36)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert page.locator("select,button").evaluate_all("""els => els.every(e => {
            const r = e.getBoundingClientRect();
            return r.width >= 44 && r.height >= 44 && e.scrollWidth <= e.clientWidth;
        })""")
        reference = geometry(page)
        if k == 0:
            cases.nth(0).tap()
            expect(page.locator("#etat")).to_contain_text("arbre")
            stable(reference, geometry(page))
            reset.tap()
            expect(page.locator("#compte")).to_have_text("0 / 4")
            stable(reference, geometry(page))
        cible = cases.nth(solution[0])
        cible.scroll_into_view_if_needed()
        box = cible.bounding_box()
        page.mouse.move(box["x"] + box["width"]/2, box["y"] + box["height"]/2)
        page.mouse.down()
        stable(reference, geometry(page))
        page.mouse.up()
        expect(cible).to_have_class("tente")
        page.locator("#annuler").tap()
        expect(cible).to_have_class("vide")
        stable(reference, geometry(page))
        cible.tap()
        cible.tap()
        expect(cible).to_have_class("herbe")
        stable(reference, geometry(page))
        page.locator("#indice").tap()
        expect(cible).to_be_focused()
        stable(reference, geometry(page))
        page.locator("#annuler").tap()
        expect(cible).to_have_class("tente")
        cible.press("Delete")
        expect(cible).to_have_class("vide")
        stable(reference, geometry(page))
        for i in solution:
            case = cases.nth(i)
            if largeur < 500:
                case.tap()
            else:
                case.press("t")
            stable(reference, geometry(page))
        expect(page.locator("#etat")).to_contain_text("réussi")
        stable(reference, geometry(page))
        expect(cible).to_be_disabled()
        if k < 5:
            expect(suite).to_be_focused()
            suite.tap()
        else:
            expect(suite).to_be_disabled()
            reset.tap()
            expect(page.locator("#compte")).to_have_text("0 / 9")
            stable(reference, geometry(page))
    assert not erreurs, erreurs
    page.context.close()


if __name__ == "__main__":
    dossier = Path(__file__).resolve().parents[1] / "studio/games/tentes-et-arbres"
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

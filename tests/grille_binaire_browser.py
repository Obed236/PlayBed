from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import expect, sync_playwright
from sandboxed_chromium import launch


SOLUTIONS = [
    "0101101000111100", "0110101001011001",
    "110010001101011001100110010011101100",
    "100101010101011010100110011001101010",
    "101100110010011001001101100110010011",
    "010101001011101100110100010011101010",
]


def verifier(browser, url, largeur):
    page = browser.new_page(viewport={"width": largeur, "height": 800}, has_touch=True)
    erreurs = []
    externes = []
    def route_locale(route):
        if route.request.url.startswith(url):
            route.continue_()
        else:
            externes.append(route.request.url)
            route.abort()
    page.route("**/*", route_locale)
    page.on("pageerror", lambda erreur: erreurs.append(str(erreur)))
    page.goto(url)
    suite = page.locator("#suite")
    reset = page.locator("#reset")
    etat = page.locator("#etat")
    cases = page.locator("#plateau button")

    def mesurer():
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        return page.locator("select,button").evaluate_all("""els => els.map(e => {
            const r = e.getBoundingClientRect();
            if (r.width < 44 || r.height < 44 || e.scrollWidth > e.clientWidth) throw Error(e.outerHTML);
            return [r.x + scrollX, r.y + scrollY, r.width, r.height];
        })""")

    def stable(avant):
        apres = mesurer()
        assert len(avant) == len(apres)
        assert all(abs(a-b) <= .25 for x,y in zip(avant,apres) for a,b in zip(x,y))

    initial = mesurer()
    page.locator("#niveau").press("Tab")
    expect(cases.nth(1)).to_be_focused()
    page.keyboard.press("ArrowLeft")
    expect(cases.first).to_be_focused()
    page.keyboard.press("1")
    expect(cases.first).to_have_text("0")
    page.keyboard.press("ArrowRight")
    page.keyboard.press("Space")
    expect(etat).to_contain_text("trois")
    page.tap("#indice")
    expect(cases.nth(1)).to_be_focused()
    expect(cases.nth(1)).to_have_text("0")
    stable(initial)
    page.tap("#annuler")
    expect(cases.nth(1)).to_have_text("")
    cases.nth(1).press("1")
    cases.nth(1).press("Backspace")
    expect(cases.nth(1)).to_have_text("")
    reset.tap()

    for i, solution in enumerate(SOLUTIONS):
        expect(page.locator("#niveau")).to_have_value(str(i))
        expect(cases).to_have_count(len(solution))
        avant = mesurer()
        for j, v in enumerate(solution):
            case = cases.nth(j)
            if case.get_attribute("aria-disabled") == "true":
                expect(case).to_have_text(v)
                continue
            if largeur <= 390:
                case.tap()
                if v == "1":
                    case.tap()
            else:
                case.press(v)
            expect(case).to_have_text(v)
        stable(avant)
        expect(page.locator("#plateau button:enabled")).to_have_count(0)
        expect(page.locator("#annuler")).to_be_disabled()
        expect(page.locator("#indice")).to_be_disabled()
        if i < 5:
            expect(suite).to_be_focused()
            suite.press("Enter")
        else:
            expect(suite).to_be_disabled()
            expect(reset).to_be_focused()
            reset.tap()
            expect(page.locator("#compte")).to_have_text("9 / 36")
    assert not erreurs, erreurs
    assert not externes, externes
    page.context.close()


if __name__ == "__main__":
    dossier = Path(__file__).resolve().parents[1] / "studio/games/grille-binaire"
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

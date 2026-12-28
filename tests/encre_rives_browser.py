from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect
from sandboxed_chromium import launch


def verifier(browser, origine, largeur):
    page = browser.new_page(viewport={"width": largeur, "height": 780}, has_touch=True, is_mobile=largeur < 700)
    erreurs = []
    page.on("pageerror", lambda e: erreurs.append(str(e)))

    def filtrer(route):
        if (urlsplit(route.request.url).scheme,urlsplit(route.request.url).netloc)==(urlsplit(origine).scheme,urlsplit(origine).netloc):
            route.continue_()
        else:
            erreurs.append(route.request.url)
            route.abort()

    page.route("**/*", filtrer)
    def taille():
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert page.locator("button:visible,select:visible,summary:visible").evaluate_all(
            "els => els.every(e => e.offsetWidth >= 44 && e.offsetHeight >= 44)")

    def rectangles(selector):
        return page.locator(selector).evaluate_all("""els => els.map(el => {
          const r=el.getBoundingClientRect();return [r.x+scrollX,r.y+scrollY,r.width,r.height];
        })""")

    def stable(selector, initial):
        actual=rectangles(selector)
        assert len(actual)==len(initial) and all(abs(x-y)<=.25 for a,b in zip(actual,initial) for x,y in zip(a,b)), (largeur,initial,actual)
        taille()

    page.goto(origine + "encre-vagabonde/")
    taille()
    guide=page.locator("#trait-guide")
    guide.locator("summary").focus();page.keyboard.press("Enter")
    assert guide.evaluate("e=>e.open")
    expect(page.locator("#trait-position")).to_contain_text("Départ : B. Arrivée : C.")
    expect(page.locator("#trait-list li")).to_have_count(6)
    expect(page.locator("#trait-list li").first).to_have_text("A vers B")
    taille()
    page.keyboard.press("Enter")
    assert not guide.evaluate("e=>e.open")
    encre="#papier,#points button,#etat,#retour,#aide,#reset,#suite"
    before=rectangles(encre)
    page.locator("#point2").press("Enter")
    expect(page.locator("#etat")).to_contain_text("Impasse")
    expect(page.locator("#trait-list li")).to_have_count(5)
    expect(page.locator("#retour")).to_be_focused();page.keyboard.press("Enter")
    expect(page.locator("#trait-list li")).to_have_count(6)
    stable(encre,before)
    page.tap("#point5")
    expect(page.locator("#trait-list li")).to_have_count(5)
    stable(encre,before)
    expect(page.locator("#point1")).to_be_disabled()
    page.locator("#retour").focus()
    page.keyboard.press("Enter")
    expect(page.locator("#retour")).to_be_disabled()
    expect(page.locator("#trait-list li")).to_have_count(6)
    expect(page.locator("#points button:enabled").first).to_be_focused()
    stable(encre,before)
    page.click("#aide")
    expect(page.locator(".indice")).to_have_count(1)
    for point in "584012":
        page.locator("#point" + point).press("Enter")
        stable(encre,before)
    expect(page.locator("#suite")).to_be_focused()
    expect(page.locator("#trait-list li")).to_have_count(0)
    terminal=page.inner_text("#etat")
    page.locator("#aide").dispatch_event("click")
    assert page.inner_text("#etat")==terminal
    page.click("#suite")
    page.locator("#suite").dispatch_event("click")
    expect(page.locator("#dessin")).to_have_value("1")
    page.select_option("#dessin", index=7)
    taille()
    before=rectangles(encre)
    for _ in range(21):
        page.click("#aide")
        page.locator(".indice").tap()
        stable(encre,before)
    expect(page.locator("#etat")).to_contain_text("terminé")
    expect(page.locator("#reset")).to_be_focused()
    page.add_init_script("Math.random = () => .999999")
    page.goto(origine + "duel-des-deux-rives/")
    taille()
    duel="#mode,#reset,#nouveau,#scores,#file,#etat,#actions,#inverse,#g,#d"
    before=rectangles(duel)
    page.locator("#g").focus()
    page.keyboard.press("Enter")
    expect(page.locator("#g")).to_be_disabled()
    expect(page.locator("#journal li")).to_have_count(2)
    expect(page.locator("#g")).to_be_focused()
    stable(duel,before)
    for t in range(1,6):
        page.locator("#g").focus()
        page.keyboard.press("Enter")
        if t==1:page.locator("#mode").focus()
        if t==5:page.locator("summary").focus()
        expect(page.locator("#journal li")).to_have_count(2*(t+1))
        if t==1:expect(page.locator("#mode")).to_be_focused()
        elif t==5:expect(page.locator("summary")).to_be_focused()
        else:expect(page.locator("#g")).to_be_focused()
        stable(duel,before)
    page.select_option("#mode", label="Duo local")
    file_initiale=page.locator("#file span").all_text_contents()
    before=rectangles(duel)
    page.tap("#inverse")
    stable(duel,before)
    expect(page.locator("#inverse")).to_have_attribute("aria-pressed", "true")
    page.tap("#d")
    stable(duel,before)
    page.locator("#g").press("Enter")
    stable(duel,before)
    expect(page.locator("#inverse")).to_be_disabled()
    for _ in range(10):
        page.tap("#g")
        stable(duel,before)
    expect(page.locator("#journal li")).to_have_count(12)
    expect(page.locator("#actions")).to_be_hidden()
    expect(page.locator("#reset")).to_be_focused()
    page.click("#reset")
    expect(page.locator("#etat")).to_contain_text("Joueur 2")
    assert page.locator("#file span").all_text_contents()==file_initiale
    stable(duel,before)
    for _ in range(12):
        page.tap("#g")
        stable(duel,before)
    expect(page.locator("#etat")).to_contain_text("Égalité !")
    page.click("#reset")
    expect(page.locator("#etat")).to_contain_text("Joueur 1")
    assert page.locator("#file span").all_text_contents()==file_initiale
    expect(page.locator("#reset")).to_be_disabled()
    page.locator("#reset").dispatch_event("click")
    assert page.locator("#file span").all_text_contents()==file_initiale
    page.click("#nouveau")
    expect(page.locator("#journal li")).to_have_count(0)
    expect(page.locator("#etat")).to_contain_text("Joueur 1")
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
                    for largeur in (320, 390, 430, 1280):
                        verifier(navigateur, f"http://127.0.0.1:{serveur.server_port}/", largeur)
                finally:
                    navigateur.close()
        finally:
            serveur.shutdown()
            thread.join()

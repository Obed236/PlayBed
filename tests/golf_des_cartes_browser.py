"""Test navigateur isolé Golf des cartes, sans dépendance réseau.

Sert uniquement le paquet studio/games/golf-des-cartes sur
localhost, bloque toute requête externe, et vérifie au vrai
clavier : dévoilement, pioche, mode interdit après prise à la
défausse, focus dirigé, cibles de 44 px, couverture SVG.
"""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright, expect
from sandboxed_chromium import launch

GAME = Path(__file__).resolve().parents[1] / "studio/games/golf-des-cartes"


class QuietHandler(SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/favicon.ico":
            self.send_response(204)
            self.end_headers()
        else:
            super().do_GET()

    def log_message(self, *_):
        pass


def check_page(browser, origin, width, height):
    page = browser.new_page(
        viewport={"width": width, "height": height},
        is_mobile=width < 700, has_touch=width < 700)
    errors, requests = [], []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("console", lambda msg: errors.append(msg.text)
            if msg.type == "error" else None)
    page.on("request", lambda req: requests.append(req.url))
    page.route("**/*", lambda route: route.continue_()
               if route.request.url.startswith(origin)
               else route.abort())
    page.goto(origin)
    expect(page.get_by_role("heading", name="Golf des cartes")).to_be_visible()
    expect(page.locator("svg.cover")).to_be_visible()
    assert page.locator("svg.cover rect.cover-card").count() == 6
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    # Toutes les cibles tactiles font au moins 44 px.
    boxes = page.evaluate(
        """[...document.querySelectorAll('button, select, summary')]
           .filter(e => e.offsetParent !== null)
           .map(e => [e.id || e.textContent.trim().slice(0, 24),
                      e.getBoundingClientRect().width,
                      e.getBoundingClientRect().height])""")
    for name, w, h in boxes:
        assert w >= 44 and h >= 44, (name, w, h)
    # Rendu initial sans vol de focus.
    page.locator("#mode").focus()
    assert page.evaluate("document.activeElement.id") == "mode"
    # Duel local pour un scénario déterministe sans minuteur robot.
    page.locator("#mode").select_option("duel")
    expect(page.locator("#info")).to_contain_text("Joueur 1 : dévoile 2 cartes")
    # Vrai clavier : focus, Entrée pour dévoiler, flèches dans la grille.
    page.locator("#grid-0 button").first.focus()
    page.keyboard.press("Enter")
    # Après dévoilement, focus dirigé sur la première carte cachée.
    focused = page.evaluate("document.activeElement.dataset.index")
    assert focused == "1", focused
    page.keyboard.press("ArrowRight")
    focused = page.evaluate("document.activeElement.dataset.index")
    assert focused == "2", focused
    page.keyboard.press("ArrowLeft")
    focused = page.evaluate("document.activeElement.dataset.index")
    assert focused == "1", focused
    page.keyboard.press("Enter")
    expect(page.locator("#info")).to_contain_text("Joueur 2 : dévoile 2 cartes")
    page.locator("#grid-1 button").first.focus()
    page.keyboard.press("Enter")
    page.keyboard.press("ArrowDown")
    page.keyboard.press("Enter")
    expect(page.locator("#info")).to_contain_text(
        "Joueur 1 : pioche ou prends la défausse")
    # Pioche au clavier : le focus va sur la grille, mode autorisé.
    page.locator("#deck").focus()
    page.keyboard.press("Enter")
    expect(page.locator("#action-mode")).to_be_enabled()
    assert page.evaluate(
        "document.activeElement.closest('#grid-0') !== null")
    page.locator("#action-mode").click()
    expect(page.locator("#action-mode")).to_contain_text("défausser et dévoiler")
    assert "Carte cachée" in page.evaluate(
        "document.activeElement.getAttribute('aria-label')")
    page.locator("#action-mode").click()
    page.locator("#grid-0 button").first.click()
    expect(page.locator("#info")).to_contain_text(
        "Joueur 2 : pioche ou prends la défausse")
    # Prise à la défausse : mode interdit, bouton désactivé.
    page.locator("#discard").focus()
    page.keyboard.press("Enter")
    expect(page.locator("#action-mode")).to_be_disabled()
    expect(page.locator("#action-mode")).to_contain_text(
        "carte prise à la défausse")
    assert page.evaluate(
        "document.activeElement.closest('#grid-1') !== null")
    page.locator("#grid-1 button").first.click()
    expect(page.locator("#info")).to_contain_text(
        "Joueur 1 : pioche ou prends la défausse")
    # Nouvelle manche : premier joueur alterné.
    page.locator("#new-round").click()
    expect(page.locator("#info")).to_contain_text(
        "Manche 2. Joueur 2 : dévoile 2 cartes")
    # Le milieu dévoilé est réellement désactivé : la flèche saute
    # de la carte 2 à la carte 0 dans la même rangée.
    second = page.locator("#grid-1 button")
    second.nth(1).click()
    expect(second.nth(1)).to_be_disabled()
    second.nth(2).focus()
    page.keyboard.press("ArrowLeft")
    expect(second.nth(0)).to_be_focused()
    assert not errors, errors
    assert requests and all(url.startswith(origin) for url in requests), requests
    if os.getenv("GOLF_SCREENSHOT"):
        page.screenshot(path=f"/tmp/golf-des-cartes-{width}.png",
                        full_page=True)
    page.close()


def main():
    server = ThreadingHTTPServer(
        ("127.0.0.1", 0), partial(QuietHandler, directory=GAME))
    worker = Thread(target=server.serve_forever, daemon=True)
    worker.start()
    origin = f"http://127.0.0.1:{server.server_port}/"
    try:
        with sync_playwright() as playwright:
            browser = launch(playwright)
            check_page(browser, origin, 320, 720)
            check_page(browser, origin, 390, 844)
            check_page(browser, origin, 430, 932)
            check_page(browser, origin, 1280, 900)
            browser.close()
    finally:
        server.shutdown()
    print("golf_des_cartes_browser OK")


if __name__ == "__main__":
    main()

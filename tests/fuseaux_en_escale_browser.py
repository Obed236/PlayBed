"""Test navigateur isolé Fuseaux en escale, sans dépendance réseau.

Sert uniquement le paquet studio/games/fuseaux-en-escale sur
localhost, bloque toute requête externe, et vérifie au vrai
clavier : réglage du départ, focus préservé, validation, indice,
cibles de 44 px, couverture SVG.
"""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright, expect
from sandboxed_chromium import launch

GAME = Path(__file__).resolve().parents[1] / "studio/games/fuseaux-en-escale"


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
    expect(page.get_by_role("heading",
                            name="Fuseaux en escale")).to_be_visible()
    expect(page.locator("svg.cover")).to_be_visible()
    assert page.locator("svg.cover path.cover-arc").count() == 2
    assert page.evaluate(
        "document.documentElement.scrollWidth <= innerWidth")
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
    page.locator("#level").focus()
    assert page.evaluate("document.activeElement.id") == "level"
    # Vrai clavier : avancer le départ, focus préservé sur le bouton.
    plus = page.locator('[data-focus-id="departure-plus"]')
    plus.focus()
    page.keyboard.press("Enter")
    expect(page.locator("#info")).to_contain_text("Départ avancé")
    assert page.evaluate(
        "document.activeElement.dataset.focusId") == "departure-plus"
    # Ctrl+Z annule le réglage.
    page.keyboard.press("Control+z")
    expect(page.locator("#info")).to_contain_text("annulé")
    # Validation ratée motivée, focus sur le message.
    page.locator("#validate").click()
    expect(page.locator("#info")).to_contain_text("Pas encore")
    assert page.evaluate("document.activeElement.id") == "info"
    # Indices jusqu'à la solution puis victoire.
    for _ in range(8):
        page.locator("#hint").click()
        if "déjà réglé" in page.locator("#info").inner_text():
            break
    page.locator("#validate").click()
    expect(page.locator("#info")).to_contain_text("Voyage validé")
    expect(page.locator("#next")).to_be_visible()
    page.locator("#next").click()
    expect(page.locator("#info")).to_contain_text("Niveau 2")
    assert not errors, errors
    assert requests and all(
        url.startswith(origin) for url in requests), requests
    if os.getenv("FUSEAUX_SCREENSHOT"):
        page.screenshot(path=f"/tmp/fuseaux-en-escale-{width}.png",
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
            check_page(browser, origin, 1280, 900)
            browser.close()
    finally:
        server.shutdown()
    print("fuseaux_en_escale_browser OK")


if __name__ == "__main__":
    main()

"""Test navigateur isolé Chemin des nombres, sans réseau.

Sert uniquement le paquet studio/games/chemin-des-nombres sur
localhost, bloque toute requête externe, et vérifie au vrai
clavier : placement du nombre suggéré, conflit signalé puis
retrait, flèches dans la grille, Ctrl+Z, validation libre
incomplète, indice, victoire, plateau stable, cibles de
44 px (grille 6x7 défilante dans son cadre à 320 px),
couverture SVG. Parcours rejoué aux largeurs 320, 390, 430
et 1280 px, plus thème explicite clair/sombre aux cinq
tailles dont paysage, système opposé, bascule en partie.
"""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright, expect
from sandboxed_chromium import launch

GAME = (Path(__file__).resolve().parents[1]
        / "studio/games/chemin-des-nombres")


class QuietHandler(SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/favicon.ico":
            self.send_response(204)
            self.end_headers()
        else:
            super().do_GET()

    def log_message(self, *_):
        pass


def board_top(page):
    return page.evaluate(
        "document.getElementById('board')"
        ".getBoundingClientRect().top + scrollY")


def check_targets(page, width):
    geometry = page.evaluate("""() => [innerWidth, document.documentElement.clientWidth,
      document.documentElement.scrollWidth, document.body.scrollWidth]""")
    assert geometry[0] == geometry[1] == width and max(geometry[2:]) <= width, (width, geometry)
    boxes = page.evaluate(
        """[...document.querySelectorAll('button, select, summary')]
           .filter(e => e.offsetParent !== null)
           .map(e => [e.id || e.textContent.trim().slice(0, 24),
                      e.getBoundingClientRect().width,
                      e.getBoundingClientRect().height])""")
    for name, w, h in boxes:
        assert w >= 44 and h >= 44, (width, name, w, h)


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
    expect(page.get_by_role(
        "heading", name="Chemin des nombres")).to_be_visible()
    expect(page.locator("svg.cover")).to_be_visible()
    assert page.locator("svg.cover polyline.cover-path").count() == 1
    check_targets(page, width)
    page.locator("#level").focus()
    assert page.evaluate("document.activeElement.id") == "level"
    expect(page.locator("#progress")).to_contain_text("7/16")
    expect(page.locator("#info")).to_contain_text(
        "Nombre suggéré : 2")
    def stable_board(state):
        current = board_top(page)
        metrics = page.evaluate("""() => ({info:document.getElementById('info').getBoundingClientRect().height,
          controls:document.querySelector('.controls').getBoundingClientRect().height,
          progress:document.querySelector('.gamebar').getBoundingClientRect().height})""")
        assert abs(current - top) <= 1, (width, state, top, current, metrics)
    top = board_top(page)
    # Vrai clavier : placer le 2 suggéré en ligne 4, colonne 3.
    cell = page.locator('[data-focus-id="cell-14"]')
    cell.focus()
    page.keyboard.press("Enter")
    expect(page.locator("#info")).to_contain_text("2 placé")
    assert page.evaluate(
        "document.activeElement.dataset.focusId") == "cell-14"
    stable_board("placed")
    # Flèches dans la grille.
    page.keyboard.press("ArrowUp")
    assert page.evaluate(
        "document.activeElement.dataset.focusId") == "cell-10"
    page.keyboard.press("ArrowDown")
    assert page.evaluate(
        "document.activeElement.dataset.focusId") == "cell-14"
    # Ctrl+Z annule et préserve le focus.
    page.keyboard.press("Control+z")
    expect(page.locator("#info")).to_contain_text("annulé")
    assert page.evaluate(
        "document.activeElement.dataset.focusId") == "cell-14"
    # Conflit signalé en direct, puis retrait au toucher.
    page.locator('[data-focus-id="cell-0"]').click()
    expect(page.locator("#info")).to_contain_text(
        "1 et 2 ne sont pas voisins")
    expect(page.locator("#progress")).to_contain_text("1 conflit")
    page.locator('[data-focus-id="cell-0"]').click()
    expect(page.locator("#info")).to_contain_text("2 retiré")
    stable_board("removed")
    # Validation libre incomplète : aucun essai consommé.
    page.locator("#validate").click()
    expect(page.locator("#info")).to_contain_text(
        "Chemin incomplet")
    expect(page.locator("#info")).to_contain_text(
        "aucun essai consommé")
    stable_board("incomplete")
    # Indices jusqu'à la solution puis victoire.
    for _ in range(20):
        page.locator("#hint").click()
        if "déjà placé" in page.locator("#info").inner_text():
            break
    page.locator("#validate").click()
    expect(page.locator("#info")).to_contain_text("Chemin validé")
    expect(page.locator("#next")).to_be_visible()
    stable_board("won")
    expect(page.locator("#validate")).to_be_hidden()
    assert page.locator("#next").evaluate("e=>getComputedStyle(e).backgroundColor") == "rgb(255, 207, 57)"
    page.locator("#next").focus()
    page.keyboard.press("Enter")
    expect(page.locator("#info")).to_contain_text("Niveau 2")
    assert page.evaluate("document.activeElement.id") == "info"
    # Niveau 6 (6x7) : cibles de 44 px préservées, la grille
    # défile dans son cadre sans déborder la page.
    page.locator("#level").select_option("5")
    expect(page.locator("#info")).to_contain_text("Niveau 6")
    assert page.locator("#board .cell").count() == 42
    check_targets(page, width)
    assert not errors, errors
    assert requests and all(
        url.startswith(origin) for url in requests), requests
    if os.getenv("CHEMIN_SCREENSHOT"):
        page.screenshot(path=f"/tmp/chemin-des-nombres-{width}.png",
                        full_page=True)
    page.close()


def check_theme(browser, origin):
    """Thème explicite contre système opposé, bascule en partie.

    Cinq tailles dont paysage 844x390 : data-theme gagne sur
    prefers-color-scheme, le retrait de l'attribut rend le
    repli système, et placements, sélection, focus, validation
    et annulation survivent à la bascule.
    """
    for width, height in ((320, 720), (390, 844), (430, 932),
                          (844, 390), (1280, 900)):
        page = browser.new_page(
            viewport={"width": width, "height": height},
            color_scheme="dark")
        page.route("**/*", lambda route: route.continue_()
                   if route.request.url.startswith(origin)
                   else route.abort())
        page.goto(origin)
        scheme = ("getComputedStyle(document.documentElement)"
                  ".colorScheme")
        # Système sombre, thème PlayBed clair explicite.
        page.evaluate(
            "document.documentElement.dataset.theme = 'light'")
        assert page.evaluate(scheme) == "light"
        light = page.evaluate(
            "getComputedStyle(document.body).color")
        # Un nombre placé, un nombre sélectionné, focus sur case.
        page.locator('[data-focus-id="cell-14"]').click()
        page.locator('[data-focus-id="chip-4"]').click()
        page.locator('[data-focus-id="cell-14"]').focus()
        # Bascule sombre en pleine partie.
        page.evaluate(
            "document.documentElement.dataset.theme = 'dark'")
        assert page.evaluate(scheme) == "dark"
        assert page.evaluate(
            "getComputedStyle(document.body).color") != light
        expect(page.locator('[data-focus-id="cell-14"]')
               ).to_contain_text("2")
        assert page.locator(
            '[data-focus-id="chip-4"]').get_attribute(
                "aria-pressed") == "true"
        assert page.evaluate(
            "document.activeElement.dataset.focusId") == "cell-14"
        # Validation libre et annulation toujours actives.
        page.locator("#validate").click()
        expect(page.locator("#info")).to_contain_text(
            "Chemin incomplet")
        page.keyboard.press("Control+z")
        expect(page.locator("#info")).to_contain_text("annulé")
        # Retrait de l'attribut : repli système sombre, puis
        # système clair sans attribut donne le thème clair.
        page.evaluate(
            "delete document.documentElement.dataset.theme")
        assert page.evaluate(scheme) == "dark"
        page.emulate_media(color_scheme="light")
        assert page.evaluate(scheme) == "light"
        # Sombre explicite sur système clair : l'attribut gagne,
        # état et géométrie invariants.
        rect = page.evaluate(
            "JSON.stringify(document.getElementById('board')"
            ".getBoundingClientRect())")
        page.evaluate(
            "document.documentElement.dataset.theme = 'dark'")
        assert page.evaluate(scheme) == "dark"
        assert page.evaluate(
            "JSON.stringify(document.getElementById('board')"
            ".getBoundingClientRect())") == rect
        # Ctrl+Z a effacé la sélection : resélectionner chip-4
        # avant toute mesure, sinon on mesurerait un chip au
        # repos (retour Vega sur Rimes croisées).
        page.locator('[data-focus-id="chip-4"]').click()
        # Focus et bords calculés : contraste au moins 3 dans
        # les deux thèmes, chip sélectionné et select inclus.
        # Le contour du chip sélectionné se compare à la
        # surface extérieure (dégradé du body, --bg-1/--bg-2),
        # pas à son fond : en sombre, contour et fond sont
        # tous deux dorés.
        for theme in ("light", "dark"):
            page.evaluate(
                "document.documentElement.dataset.theme = '%s'"
                % theme)
            assert page.locator(
                '[data-focus-id="chip-4"]').get_attribute(
                    "aria-pressed") == "true", (width, theme)
            expected_bg = "rgb(244, 244, 241)" if theme == "light" else "rgb(21, 22, 25)"
            assert page.evaluate("getComputedStyle(document.documentElement).backgroundColor") == expected_bg
            assert page.evaluate("getComputedStyle(document.body).backgroundImage") == "none"
            assert page.locator("#validate").evaluate("e=>getComputedStyle(e).backgroundColor") == "rgb(255, 207, 57)"
            ratios = page.evaluate(
                r"""() => {
                  const lum = c => {
                    const v = c.match(/\d+(\.\d+)?/g)
                      .slice(0, 3).map(x => x / 255)
                      .map(x => x <= .04045 ? x / 12.92
                        : ((x + .055) / 1.055) ** 2.4);
                    return .2126 * v[0] + .7152 * v[1]
                      + .0722 * v[2]; };
                  const ratio = (a, b) => {
                    const [x, y] = [lum(a), lum(b)]
                      .sort((p, q) => q - p);
                    return (x + .05) / (y + .05); };
                  const chip = document.querySelector(
                    '[data-focus-id="chip-4"]');
                  const cs = getComputedStyle(chip);
                  const sel = getComputedStyle(
                    document.getElementById('level'));
                  const root = getComputedStyle(
                    document.documentElement);
                  const bg = root.getPropertyValue('--bg-2');
                  const hex = h => 'rgb(' + [1, 3, 5].map(
                    i => parseInt(h.slice(i, i + 2), 16))
                    .join(',') + ')';
                  return [
                    ratio(cs.borderColor,
                      hex(root.getPropertyValue('--bg-1').trim())),
                    ratio(cs.borderColor, hex(bg.trim())),
                    ratio(sel.borderColor, sel.backgroundColor),
                    ratio(hex(root.getPropertyValue('--focus')
                      .trim()), hex(bg.trim())),
                    ratio(hex(root.getPropertyValue('--border')
                      .trim()), hex(bg.trim()))]; }""")
            for value in ratios:
                assert value >= 3, (width, theme, ratios)
        check_targets(page, width)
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
            for width, height in ((320, 720), (390, 844),
                                  (430, 932), (1280, 900)):
                check_page(browser, origin, width, height)
            check_theme(browser, origin)
            browser.close()
    finally:
        server.shutdown()
    print("chemin_des_nombres_browser OK")


if __name__ == "__main__":
    main()

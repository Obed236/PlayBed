"""Test navigateur isolé Fuseaux en escale, sans dépendance réseau.

Sert uniquement le paquet studio/games/fuseaux-en-escale sur
localhost, bloque toute requête externe, et vérifie au vrai
clavier : réglage du départ, focus préservé aux bornes min/max
et après Ctrl+Z, plateau stable quand le statut ou le bouton
Suivant apparaît, escale maximale explicitée, validation,
indice, cibles de 44 px, couverture SVG. Niveaux 4 et 5 :
budget dépassé, défaite après trois validations et reset,
avec rectangles du plateau, de chaque carte et de chaque
étape mesurés avant/après chaque état. Parcours complet
rejoué aux largeurs 320, 390, 430 et 1280 px.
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


def rects(page):
    """Rectangles absolus du plateau, cartes, étapes et contrôles."""
    return page.evaluate(
        """() => {
          const grab = (el) => {
            const r = el.getBoundingClientRect();
            return [r.left + scrollX, r.top + scrollY,
                    r.width, r.height];
          };
          return {
            board: grab(document.getElementById('board')),
            stops: [...document.querySelectorAll('#board .stop')]
              .map(grab),
            legs: [...document.querySelectorAll('#board .leg')]
              .map(grab),
            steppers: [...document.querySelectorAll('#board .stepper')]
              .map(grab),
            stepButtons: [...document.querySelectorAll('#board [data-focus-id]')]
              .map(grab),
            controls: [...document.querySelectorAll('.controls button')]
              .map(grab),
          };
        }""")


def assert_rects_stable(before, after, label):
    assert len(before["stops"]) == len(after["stops"]), label
    assert len(before["legs"]) == len(after["legs"]), label
    pairs = [("plateau", before["board"], after["board"])]
    pairs += [("carte %d" % (i + 1), b, a) for i, (b, a) in
              enumerate(zip(before["stops"], after["stops"]))]
    pairs += [("étape %d" % (i + 1), b, a) for i, (b, a) in
              enumerate(zip(before["legs"], after["legs"]))]
    for key in ("steppers", "stepButtons", "controls"):
        assert len(before[key]) == len(after[key]), (label, key)
        pairs += [(f"{key} {i + 1}", b, a) for i, (b, a) in
                  enumerate(zip(before[key], after[key]))]
    for name, old, new in pairs:
        for x, y in zip(old, new):
            assert abs(x - y) <= .25, (label, name, old, new)


def check_budget_defeat_reset(page, level_index, layovers,
                              max_layover, total, budget):
    """Budget dépassé, défaite et reset sans saut du plateau."""
    label = "niveau %d" % (level_index + 1)
    page.locator("#level").select_option(str(level_index))
    expect(page.locator("#info")).to_contain_text(
        "Niveau %d" % (level_index + 1))
    before = rects(page)
    assert len(before["stops"]) == layovers + 2, label
    # Toutes les escales au maximum : budget dépassé.
    for i in range(layovers):
        plus = page.locator('[data-focus-id="layover-%d-plus"]' % i)
        for _ in range(max_layover - 1):
            plus.click()
            assert_rects_stable(before, rects(page), label + " escale +")
        expect(plus).to_be_disabled()
    expect(page.locator("#budget")).to_contain_text(
        "Durée %d h / budget %d h (dépassé)" % (total, budget))
    assert_rects_stable(before, rects(page),
                        label + " budget dépassé")
    # Trois validations ratées : défaite, commandes fermées.
    for attempt in range(3):
        page.locator("#validate").click()
        expect(page.locator("#budget")).to_contain_text(
            "validations %d/3" % (attempt + 1))
        assert_rects_stable(before, rects(page),
                            label + " validation %d" % (attempt + 1))
    expect(page.locator("#info")).to_contain_text(
        "Trois validations épuisées : niveau perdu")
    expect(page.locator("#info")).to_contain_text(
        "budget dépassé (%d h sur %d h)" % (total, budget))
    expect(page.locator("#validate")).to_be_disabled()
    expect(page.locator("#hint")).to_be_disabled()
    assert_rects_stable(before, rects(page), label + " défaite")
    # Reset : niveau rejouable, plateau revenu à l'identique.
    page.locator("#reset").click()
    expect(page.locator("#info")).to_contain_text(
        "Niveau %d" % (level_index + 1))
    expect(page.locator("#budget")).to_contain_text("validations 0/3")
    expect(page.locator("#validate")).to_be_enabled()
    expect(page.locator("#hint")).to_be_enabled()
    assert_rects_stable(before, rects(page), label + " reset")
    assert page.evaluate(
        "document.documentElement.scrollWidth <= innerWidth")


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
    # Escale maximale explicitée (niveau 1 : 3 h).
    expect(page.locator("#budget")).to_contain_text("escale max 3 h")
    expect(page.locator("#board")).to_contain_text("Escale (1 à 3 h)")
    # Position du plateau : elle ne doit pas bouger ensuite.
    board_top = page.evaluate(
        "document.getElementById('board')"
        ".getBoundingClientRect().top + scrollY")
    initial_rects = rects(page)
    # Vrai clavier : avancer le départ, focus préservé sur le bouton.
    plus = page.locator('[data-focus-id="departure-plus"]')
    plus.focus()
    page.keyboard.press("Enter")
    expect(page.locator("#info")).to_contain_text("Départ avancé")
    assert page.evaluate(
        "document.activeElement.dataset.focusId") == "departure-plus"
    assert_rects_stable(initial_rects, rects(page), "départ avancé")
    # Ctrl+Z annule le réglage et préserve le focus.
    page.keyboard.press("Control+z")
    expect(page.locator("#info")).to_contain_text("annulé")
    assert page.evaluate(
        "document.activeElement.dataset.focusId") == "departure-plus"
    assert_rects_stable(initial_rects, rects(page), "annulation clavier")
    # Bornes d'escale au clavier : au maximum, + se désactive et
    # le focus passe au bouton opposé ; idem au minimum.
    page.locator('[data-focus-id="layover-0-plus"]').focus()
    page.keyboard.press("Enter")
    assert_rects_stable(initial_rects, rects(page), "escale intermédiaire")
    page.keyboard.press("Enter")
    expect(page.locator("#info")).to_contain_text(
        "maximum du niveau (3 h)")
    assert page.evaluate(
        "document.activeElement.dataset.focusId") == "layover-0-minus"
    page.keyboard.press("Enter")
    assert_rects_stable(initial_rects, rects(page), "escale intermédiaire")
    page.keyboard.press("Enter")
    expect(page.locator("#info")).to_contain_text("minimum du niveau")
    assert page.evaluate(
        "document.activeElement.dataset.focusId") == "layover-0-plus"
    assert abs(page.evaluate(
        "document.getElementById('board')"
        ".getBoundingClientRect().top + scrollY") - board_top) <= .25
    assert_rects_stable(initial_rects, rects(page), "bornes d'escale")
    # Validation ratée motivée, focus sur le message.
    page.locator("#validate").click()
    expect(page.locator("#info")).to_contain_text("Pas encore")
    assert page.evaluate("document.activeElement.id") == "info"
    # Le statut long ne pousse pas le plateau.
    assert abs(page.evaluate(
        "document.getElementById('board')"
        ".getBoundingClientRect().top + scrollY") - board_top) <= .25
    assert_rects_stable(initial_rects, rects(page), "validation ratée")
    # Indices jusqu'à la solution puis victoire.
    for _ in range(8):
        page.locator("#hint").click()
        assert_rects_stable(initial_rects, rects(page), "indice")
        if "déjà réglé" in page.locator("#info").inner_text():
            break
    page.locator("#validate").click()
    expect(page.locator("#info")).to_contain_text("Voyage validé")
    expect(page.locator("#next")).to_be_visible()
    # L'apparition de Suivant ne pousse pas le plateau.
    assert abs(page.evaluate(
        "document.getElementById('board')"
        ".getBoundingClientRect().top + scrollY") - board_top) <= .25
    assert_rects_stable(initial_rects, rects(page), "victoire")
    page.locator("#next").focus()
    page.keyboard.press("Enter")
    expect(page.locator("#info")).to_contain_text("Niveau 2")
    # Suivant masqué : focus rendu au message.
    assert page.evaluate("document.activeElement.id") == "info"
    # Niveaux 4 (30 h sur 28) et 5 (42 h sur 41) : budget
    # dépassé, défaite et reset, rectangles inchangés.
    check_budget_defeat_reset(page, 3, layovers=3, max_layover=3,
                              total=30, budget=28)
    check_budget_defeat_reset(page, 4, layovers=3, max_layover=4,
                              total=42, budget=41)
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
            for width, height in ((320, 720), (390, 844),
                                  (430, 932), (1280, 900)):
                check_page(browser, origin, width, height)
            browser.close()
    finally:
        server.shutdown()
    print("fuseaux_en_escale_browser OK")


if __name__ == "__main__":
    main()

"""Browser checks for the original pilot, served only on a local test socket."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright
from sandboxed_chromium import launch

GAME = Path(__file__).resolve().parents[1] / "studio" / "games" / "courrier-des-iles"


class QuietHandler(SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/favicon.ico":
            self.send_response(204)
            self.end_headers()
            return
        super().do_GET()

    def log_message(self, *_):
        pass


def check_page(browser, origin, width, height):
    page = browser.new_page(viewport={"width": width, "height": height}, is_mobile=width < 700, has_touch=width < 700, reduced_motion="reduce" if width == 320 else "no-preference")
    errors = []
    requests = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
    page.on("request", lambda req: requests.append(req.url))
    page.goto(origin)
    page.get_by_role("heading", name="Courrier des îles").wait_for()
    assert page.locator("#day").inner_text() == "0"
    assert page.locator("#cargo-count").inner_text() == "1/2 colis à bord"
    assert page.locator("#summary-aboard").inner_text() == "1/2"
    assert page.locator("#summary-waiting").inner_text() == "2"
    assert page.locator("#summary-deadline").inner_text() == "À livrer : Courrier à Grand Phare (J8 au plus tard)"
    assert page.locator(".cargo-summary").bounding_box()["y"] < page.locator("#moves").bounding_box()["y"]
    assert page.locator("#cargo li").count() == 3
    assert page.locator(".cargo-summary").evaluate("e => e.scrollWidth <= e.clientWidth")
    assert page.locator(".island").first.evaluate("e => parseFloat(getComputedStyle(e).fontSize)") >= 12
    assert page.locator(".route-cost").first.evaluate("e => parseFloat(getComputedStyle(e).fontSize)") >= 12
    assert page.evaluate("""() => {
      const markerBoxes = [...document.querySelectorAll('.island')].map(e=>e.getBoundingClientRect());
      const costBoxes = [...document.querySelectorAll('.route-cost')].map(e=>e.getBoundingClientRect());
      const overlaps = (a,b) => Math.min(a.right,b.right)-Math.max(a.left,b.left) > .25 &&
        Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top) > .25;
      return markerBoxes.length===6 && costBoxes.length===8 &&
        !markerBoxes.some(a=>costBoxes.some(b=>overlaps(a,b)));
    }""")
    assert page.locator("#moves button").count() == 2
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert page.evaluate("innerWidth") == width
    assert page.locator("#moves button").first.bounding_box()["height"] >= 44
    assert page.locator(".island.current").count() == 1
    assert page.locator(".island.current").evaluate("(e) => getComputedStyle(e).left") != "auto"

    assert page.locator(".route-cost").count() == 8
    page.get_by_text("Trajets et durées (8)", exact=True).click()
    assert page.locator("#route-list li").all_text_contents() == page.evaluate("""() => Courrier.edges.map(([a,b,c]) => Courrier.islands.find(i=>i.id===a).name+' et '+Courrier.islands.find(i=>i.id===b).name+c+' jours')""")
    page.get_by_text("Trajets et durées (8)", exact=True).click()
    if width == 320:
        assert page.locator(".island.current").evaluate("e => getComputedStyle(e).animationName") == "none"

    # Keyboard can make a move; use the same validated itinerary on each viewport.
    button = page.get_by_role("button", name="Dune · 2 jours", exact=True)
    button.focus()
    page.keyboard.press("Enter")
    assert page.locator("#day").inner_text() == "2"
    assert page.locator("#cargo-count").inner_text() == "2/2 colis à bord"
    assert page.locator("#summary-aboard").inner_text() == "2/2"
    assert page.locator("#summary-waiting").inner_text() == "1"
    assert page.locator("#summary-deadline").inner_text() == "À livrer : Courrier à Grand Phare (J8 au plus tard)"
    for label in ["Grand Phare · 3 jours", "Corail · 2 jours", "Brume · 2 jours",
                  "Jade · 2 jours", "Port Azur · 3 jours"]:
        page.get_by_role("button", name=label, exact=True).click()
    assert page.locator("#deliveries").inner_text() == "3/3"
    assert page.locator("#summary-aboard").inner_text() == "0/2"
    assert page.locator("#summary-waiting").inner_text() == "0"
    assert page.locator("#summary-deadline").inner_text() == "Tous les colis livrés."
    assert page.locator("#feedback").get_attribute("data-status") == "won"
    assert page.locator("#day").inner_text() == "14"
    assert page.locator("#feedback-title").inner_text() == "Mission réussie !"
    assert page.locator("#feedback").evaluate("e => e === document.activeElement")
    assert page.locator("#moves button:not(:disabled)").count() == 0
    page.get_by_role("button", name="Mission suivante").click()
    assert page.locator("#mission").input_value() == "1"
    assert page.locator("#day").inner_text() == "0"
    page.locator("#mission").select_option("0")
    for label in ["Jade · 3 jours", "Port Azur · 3 jours", "Jade · 3 jours"]:
        page.get_by_role("button", name=label, exact=True).click()
    assert page.locator("#feedback").get_attribute("data-status") == "lost"
    assert page.locator("#feedback").get_attribute("data-loss-reason") == "deadline"
    assert page.locator("#feedback-title").inner_text() == "Échéance manquée"
    assert page.locator("#summary-deadline").inner_text() == "À livrer : Courrier à Grand Phare (J8 au plus tard)"
    page.get_by_role("button", name="Rejouer cette mission").click()
    for label in ["Dune · 2 jours", "Grand Phare · 3 jours", "Corail · 2 jours",
                  "Brume · 2 jours", "Grand Phare · 3 jours", "Corail · 2 jours"]:
        page.get_by_role("button", name=label, exact=True).click()
    assert page.locator("#feedback").get_attribute("data-loss-reason") == "budget"
    assert page.locator("#feedback-title").inner_text() == "Temps insuffisant"
    assert page.locator("#summary-deadline").inner_text() == "À récupérer : Carte à Jade (livraison J15 au plus tard)"
    assert page.locator("#remaining").inner_text() == "1"
    assert page.locator("#moves button:not(:disabled)").count() == 0
    page.get_by_role("button", name="Rejouer cette mission").click()
    assert page.locator("#day").inner_text() == "0"
    assert page.locator("#deliveries").inner_text() == "0/3"
    assert page.locator("#feedback").get_attribute("data-status") == "playing"
    assert page.locator("#summary-aboard").inner_text() == "1/2"
    assert page.locator("#summary-waiting").inner_text() == "2"
    assert page.locator("#summary-deadline").inner_text() == "À livrer : Courrier à Grand Phare (J8 au plus tard)"
    assert page.locator("#moves button:not(:disabled)").first.evaluate("e => document.activeElement === e")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert all(urlsplit(url).netloc == urlsplit(origin).netloc for url in requests), requests
    assert not errors, errors
    page.close()
    print(f"Courrier des îles : {width} x {height}, victoire, défaite, clavier et relance OK")


def main():
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=GAME))
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        origin = f"http://127.0.0.1:{server.server_port}/"
        with sync_playwright() as playwright:
            browser = launch(playwright)
            try:
                for width, height in [(320, 680), (390, 844), (430, 932), (1280, 900)]:
                    check_page(browser, origin, width, height)
            finally:
                browser.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


if __name__ == "__main__":
    main()

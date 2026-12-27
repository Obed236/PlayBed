"""Optional actual browser smoke tests for the classic puzzle games."""
import os
import threading
from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server
from sandboxed_chromium import launch
from game_chrome_browser_assertions import assert_header, assert_keypad
from app import app
from legacy_identity_fixture import legacy_game_scenarios
_legacy_fixture = legacy_game_scenarios(app)
_legacy_fixture.__enter__()
from classic_puzzles import register_classic_puzzles


def main():
    if "classic_puzzle_game" not in app.view_functions:
        register_classic_puzzles(app)
    server = make_server("127.0.0.1", 0, app, threaded=True)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_port}"
    try:
        with sync_playwright() as p:
            browser = launch(p)
            for width in (320, 390, 800):
                page = browser.new_page(viewport={"width": width, "height": 844}, has_touch=True, is_mobile=width < 500)
                errors = []
                page.add_init_script("let seed=9; Math.random=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296);")
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.goto(base + "/arcade/classic-puzzle/sudoku")
                page.wait_for_selector(".sudoku-cell")
                assert_header(page,".classic-header","#classic-new");assert_keypad(page,"#classic-keypad")
                assert page.locator(".sudoku-cell").count() == 81
                assert page.locator(".sudoku-cell.is-given").count() == 42
                cell = page.locator(".sudoku-cell:not(.is-given)").first
                cell.click()
                page.locator("#classic-notes").click()
                page.locator('[data-number="3"]').click()
                assert cell.locator(".sudoku-notegrid").inner_text() == "3"
                page.locator("#classic-undo").click()
                assert cell.inner_text() == ""
                page.locator("#classic-notes").click()
                page.locator('[data-number="4"]').click()
                assert cell.inner_text() == "4"
                page.locator("#classic-erase").click()
                assert cell.inner_text() == ""
                page.locator("#classic-hint").click()
                assert cell.inner_text().isdigit()
                assert page.locator("#classic-board").bounding_box()["width"] <= width
                page.locator("#classic-level").select_option("hard")
                assert page.locator(".sudoku-cell.is-given").count() <= 34
                # Every hint follows the unique solution; finish through real controls.
                for _ in range(81):
                    if page.locator("#classic-overlay").is_visible():
                        break
                    page.locator("#classic-hint").click()
                assert page.locator("#classic-overlay").is_visible()
                assert "Grille résolue" in page.locator("#classic-result").inner_text()
                assert page.locator("#classic-best").inner_text() == "--"
                page.locator("#classic-restart").click()
                assert not page.locator("#classic-overlay").is_visible()
                page.screenshot(path=f"/tmp/classic-sudoku-{width}.png")
                page.goto(base + "/arcade/classic-puzzle/solitaire")
                assert_header(page,".classic-header","#classic-new")
                assert page.locator("#sol-columns .sol-card").count() == 28
                assert page.locator("#sol-columns .sol-card.is-facedown").count() == 21
                assert page.locator("#classic-count").inner_text() == "0"
                assert page.locator("#classic-board").bounding_box()["width"] <= width
                stock=page.locator('[data-focus="stock"]')
                stock.click()
                assert page.locator('[data-focus="waste"]').count() == 1
                assert page.locator("#classic-count").inner_text() == "1"
                page.locator("#classic-undo").click()
                assert page.locator("#classic-count").inner_text() == "0"
                assert page.locator('[data-focus="waste"]').count() == 0
                # Draw until an exposed ace exists, then use actual tap selection and destination.
                for _ in range(25):
                    aces=page.locator('button.sol-card[aria-label^="A de "]:not(.is-facedown)')
                    if aces.count(): break
                    stock.click()
                assert aces.count()
                ace=aces.first
                label=ace.get_attribute("aria-label")
                col={"pique":0,"cœur":1,"trèfle":2,"carreau":3}[label.removeprefix("A de ")]
                ace.click()
                assert page.locator(".sol-card.is-selected").count() > 0
                page.locator(f'[data-focus="f{col}"]').click()
                assert page.locator(f'[data-focus="f{col}"]').get_attribute("aria-label") == label
                assert page.locator("#classic-progress").inner_text() == "1 / 52"
                page.locator("#classic-undo").click()
                assert page.locator("#classic-progress").inner_text() == "0 / 52"
                page.screenshot(path=f"/tmp/classic-solitaire-{width}.png")
                assert not errors, errors
                page.close()
            browser.close()
    finally:
        server.shutdown()
        thread.join()
    print("Classic puzzle browser checks passed at 320, 390 and 800 pixels.")


if __name__ == "__main__":
    main()

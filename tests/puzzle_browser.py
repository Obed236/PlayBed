"""Optional mobile/desktop browser smoke test for the puzzle games."""
import os
import threading
import tempfile
from pathlib import Path
TEMP = tempfile.TemporaryDirectory()
os.environ.update(PLAYBED_SQLITE_PATH=str(Path(TEMP.name) / "puzzle.db"), SECRET_KEY="puzzle-test-only", SESSION_COOKIE_SECURE="0", DATABASE_URL="")
from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server
from sandboxed_chromium import launch
from game_chrome_browser_assertions import assert_header, assert_target
from app import app
from legacy_identity_fixture import legacy_game_scenarios
_legacy_fixture = legacy_game_scenarios(app)
_legacy_fixture.__enter__()


def main():
    server = make_server("127.0.0.1", 0, app, threaded=True)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_port}"
    try:
        with sync_playwright() as p:
            browser = launch(p)
            for width in (320, 390, 800):
                page = browser.new_page(viewport={"width": width, "height": 844})
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(base + "/") else route.abort())
                page.goto(base + "/arcade/2048")
                page.wait_for_selector(".puzzle-tile")
                assert_header(page,".puzzle-header","#puzzle-new")
                for control in page.locator(".puzzle-controls button").all():assert_target(control)
                assert page.locator(".puzzle-tile").count() == 16
                assert page.locator('.puzzle-tile:not([data-value="0"])').count() == 2
                tiles=page.locator('.puzzle-tile')
                before=tiles.evaluate_all("els=>els.map(e=>e.dataset.value)")
                page.locator('.pb-brand').focus()
                page.evaluate("document.addEventListener('keydown',e=>window.puzzleArrowPrevented=e.defaultPrevented,{once:true})")
                page.keyboard.press('ArrowDown')
                assert page.evaluate('window.puzzleArrowPrevented') is False
                assert tiles.evaluate_all("els=>els.map(e=>e.dataset.value)")==before
                page.locator('#puzzle-grid').focus()
                page.evaluate("document.addEventListener('keydown',e=>window.puzzleArrowPrevented=e.defaultPrevented,{once:true})")
                page.keyboard.press('ArrowDown')
                assert page.evaluate('window.puzzleArrowPrevented') is True
                for direction in ("ArrowLeft", "ArrowUp", "ArrowDown", "ArrowRight"):
                    page.keyboard.press(direction)
                assert page.locator('.puzzle-tile:not([data-value="0"])').count() >= 2
                assert page.locator("#puzzle-grid").bounding_box()["width"] <= width
                assert tiles.evaluate_all("els=>els.map(e=>e.dataset.value)")!=before
                page.locator("#puzzle-new").click()
                assert page.locator("#puzzle-score").inner_text() == "0"
                assert page.evaluate("document.activeElement.id")=='puzzle-grid'
                page.goto(base + "/arcade/demineur")
                assert_header(page,".puzzle-header","#puzzle-new")
                assert_target(page.locator("#puzzle-level"));assert_target(page.locator("#puzzle-flag"))
                assert page.locator(".puzzle-mine").count() == 64
                page.locator(".puzzle-mine").nth(0).click()
                assert page.locator(".puzzle-mine.is-revealed").count() >= 4
                page.locator("#puzzle-flag").click()
                cell = page.locator(".puzzle-mine:not(.is-revealed)").first
                cell.click()
                assert page.locator("#puzzle-score").inner_text() == "9"
                cell.click()
                assert page.locator("#puzzle-score").inner_text() == "10"
                page.locator("#puzzle-level").select_option("hard")
                assert page.locator(".puzzle-mine").count() == 144
                assert page.locator("#puzzle-grid").bounding_box()["width"] <= width
                assert not errors, errors
                page.close()
            browser.close()
    finally:
        server.shutdown()
        thread.join()
    print("Puzzle browser checks passed at 320, 390 and 800 pixels.")


if __name__ == "__main__":
    main()

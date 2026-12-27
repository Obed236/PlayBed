"""Optional actual browser smoke tests for the three new logic games."""
import os
import threading
from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server
from sandboxed_chromium import launch
from game_chrome_browser_assertions import assert_header
from app import app
from legacy_identity_fixture import legacy_game_scenarios
_legacy_fixture = legacy_game_scenarios(app)
_legacy_fixture.__enter__()
from brain_games import register_brain_games


def main():
    if "brain_game" not in app.view_functions:
        register_brain_games(app)
    server = make_server("127.0.0.1", 0, app, threaded=True)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_port}"
    try:
        with sync_playwright() as p:
            browser = launch(p)
            for width in (320, 390, 800):
                page = browser.new_page(viewport={"width": width, "height": 844}, has_touch=True, is_mobile=width < 500)
                errors=[]
                page.on("pageerror", lambda e: errors.append(str(e)))
                page.goto(base + "/arcade/brain/sokoban")
                assert_header(page,".brain-header","#brain-reset")
                assert page.locator(".soko-tile.is-box").count() == 1
                page.keyboard.press("ArrowRight")
                assert page.locator("#brain-a").inner_text() == "1"
                page.locator("#brain-undo").click()
                assert page.locator("#brain-a").inner_text() == "0"
                # Optimal route is up, right, down: get above the crate and push it.
                page.keyboard.press("ArrowUp")
                page.keyboard.press("ArrowRight")
                page.keyboard.press("ArrowDown")
                assert page.locator("#brain-overlay").is_visible()
                assert page.locator("#brain-a").inner_text() == "3"
                page.locator("#brain-next").click()
                assert page.locator(".soko-tile.is-box").count() == 2
                assert page.locator("#brain-board").bounding_box()["width"] <= width
                page.screenshot(path=f"/tmp/brain-sokoban-{width}.png")
                page.goto(base + "/arcade/brain/nonogramme")
                assert_header(page,".brain-header","#brain-reset")
                assert page.locator(".nono-cell").count() == 25
                cell=page.locator(".nono-cell").nth(0)
                page.locator("#brain-mark").click();cell.click()
                assert "is-cross" in cell.get_attribute("class")
                page.locator("#brain-undo").click()
                assert "is-cross" not in cell.get_attribute("class")
                page.locator("#brain-mark").click()
                for y,row in enumerate(["00100","01110","11111","00100","00100"]):
                    for x,n in enumerate(row):
                        if n=="1":page.locator(".nono-cell").nth(y*5+x).click()
                assert page.locator("#brain-overlay").is_visible()
                page.locator("#brain-next").click()
                page.locator("#brain-level").select_option("7")
                assert page.locator(".nono-cell").count()==100
                assert page.locator("#brain-board").bounding_box()["width"] <= width
                page.screenshot(path=f"/tmp/brain-nonogram-{width}.png")
                page.goto(base + "/arcade/brain/mahjong")
                assert_header(page,".brain-header","#brain-reset")
                assert page.locator(".mah-tile").count()==62
                assert page.locator(".mah-tile.is-blocked").count()>0
                page.locator("#brain-hint").click()
                hints=page.locator(".mah-tile.is-hinted")
                ids=hints.evaluate_all("(els)=>els.map(e=>e.dataset.tile)")
                assert len(ids)==2
                page.locator(f'[data-tile="{ids[0]}"]').click()
                page.locator(f'[data-tile="{ids[1]}"]').click()
                assert page.locator(".mah-tile").count()==60
                page.locator("#brain-undo").click()
                assert page.locator(".mah-tile").count()==62
                page.locator("#brain-shuffle").click()
                assert page.locator(".mah-tile").count()==62
                assert page.locator("#brain-board").bounding_box()["width"] <= width
                page.screenshot(path=f"/tmp/brain-mahjong-{width}.png")
                assert not errors,errors
                page.close()
            browser.close()
    finally:
        server.shutdown()
        thread.join()
    print("Sokoban, Nonogramme and Mahjong browser checks passed 320, 390, 800 pixels.")


if __name__ == "__main__":
    main()

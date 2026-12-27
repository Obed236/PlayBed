from pathlib import Path
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1] / "studio/games"
with sync_playwright() as pw:
    browser = pw.chromium.launch()
    for width in (320, 390, 1280):
        page = browser.new_page(viewport={"width": width, "height": 780}, has_touch=True)
        page.set_default_timeout(8000)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.add_init_script("Math.random = () => 0.94")
        page.goto((root/"le-poids-du-doute/index.html").as_uri())
        assert page.is_disabled("#peser")
        for group in ([1,2,3,4,4,5,5,6,6],[7,8,8]):
            for n in group:
                page.tap(f"#pieces button:nth-child({n})")
            page.press("#peser","Space")
        page.press("#pieces button:last-child","Enter")
        assert "Bravo" in page.inner_text("#etat")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.click("#nouveau")
        assert page.locator("#journal li").count() == 0
        page.goto((root/"les-encheres-du-phare/index.html").as_uri())
        for duo in (False, True):
            if duo:
                page.click("#duo")
            for t in range(9):
                page.select_option("#mise","2")
                page.tap("#valider")
                if duo:
                    assert page.locator("#mise option").count() == 0
                    assert page.is_hidden("#offre")
                    page.click("#passer")
                    page.select_option("#mise","1")
                    page.press("#valider","Enter")
                    if t < 8:
                        page.tap("#passer")
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            assert page.locator("#journal li").count() == 9
            assert page.is_hidden("#offre")
        assert "Joueur 1 · 33 pts" in page.inner_text("#joueurs")
        assert not errors, errors
        print(width, "OK")
        page.close()
    browser.close()

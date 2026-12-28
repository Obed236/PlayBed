"""Run directly with Python and Playwright, using only local files."""
from pathlib import Path
from playwright.sync_api import sync_playwright

GAME = Path(__file__).resolve().parents[1] / "studio/games/sillage-de-slalom"
PATHS = ("DGDGGGGGGDDDGGGGGGG", "GDGDDDDGDDDGDDGGGGGGGGGD",
         "GDDDDDDDGGGGGGGGDGGGGGGDDDDGDGGGGGG")


def check(browser, width, height, theme):
    page = browser.new_page(viewport=dict(width=width, height=height),
                            has_touch=True, color_scheme=theme)
    errors = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.route("**/*", lambda route: route.fulfill(path=GAME / route.request.url.split("/")[-1])
               if route.request.url in ["https://kayak.test/" + f for f in
                                        ("index.html", "style.css", "game.js", "rules.js")]
               else route.abort())
    page.goto("https://kayak.test/index.html")
    def layout():
        assert page.evaluate("""() => document.documentElement.scrollWidth <= innerWidth &&
        [...document.querySelectorAll('button,select,summary')].every(e=>e.offsetHeight>=44) &&
        document.querySelector('canvas').getBoundingClientRect().bottom <=
        document.querySelector('#left').getBoundingClientRect().top + 1""")
    layout()
    for i, path in enumerate(PATHS):
        page.select_option("#level", str(i))
        page.locator("#reset").tap()
        for j, key in enumerate(path):
            if j == 0:
                page.locator("#right" if key == "D" else "#left").tap()
                layout()
            else:
                page.keyboard.press("ArrowRight" if key == "D" else "ArrowLeft")
        assert page.inner_text("#info") == "Victoire"
        assert page.is_disabled("#left") and page.is_disabled("#right")
        layout()
        page.click("#reset")
        assert page.is_enabled("#right")
    for _ in range(50):
        page.keyboard.press("ArrowLeft")
    assert "Budget" in page.inner_text("#info")
    layout()
    page.click("#reset")
    page.click("summary")
    assert page.is_visible("details p") and page.is_enabled("#left")
    assert not errors, errors
    page.close()
    print(width, height, theme, "OK")


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for size in [(320,568), (390,844), (430,932), (1280,800), (844,390)]:
            for theme in ("light", "dark"):
                check(browser, *size, theme)
        browser.close()

"""Run directly with Python and Playwright, using only local files."""
from pathlib import Path
from sandboxed_chromium import launch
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
        assert page.evaluate("""() => {
          const board = document.querySelector('canvas').getBoundingClientRect();
          const landscape = matchMedia('(max-height:500px) and (orientation:landscape)').matches;
          const rect = selector => document.querySelector(selector).getBoundingClientRect();
          return document.documentElement.scrollWidth <= innerWidth &&
            board.width > 0 && board.height > 0 && board.left >= 0 && board.right <= innerWidth &&
            [...document.querySelectorAll('button,select,summary')].every(e=>{
              const r=e.getBoundingClientRect();
              return r.height>=44 && r.width>=44 && r.left>=0 && r.right<=innerWidth;
            }) && rect('#left').right <= rect('#right').left &&
            ['#left','#right'].every(id=>landscape ? board.right<=rect(id).left :
              board.bottom<=rect(id).top);
        }""")
    def assert_theme(expected):
        colors = page.evaluate("""() => {
          const css = selector => getComputedStyle(document.querySelector(selector));
          return [css('body').backgroundColor, css('body').color,
                  css('html').colorScheme, css('#left').backgroundColor,
                  css('#left').color, css('#reset').borderTopColor];
        }""")
        expected_colors = {
            "light": ["rgb(244, 244, 241)", "rgb(34, 35, 38)", "light",
                      "rgb(255, 207, 57)", "rgb(23, 23, 25)", "rgb(98, 104, 114)"],
            "dark": ["rgb(21, 22, 25)", "rgb(247, 245, 239)", "dark",
                     "rgb(255, 207, 57)", "rgb(23, 23, 25)", "rgb(160, 164, 173)"],
        }
        assert colors == expected_colors[expected], (expected, colors)

    def toggle_theme(value):
        # The host sets this attribute on the document root.
        page.evaluate("""value => {
          if (value === null) delete document.documentElement.dataset.theme;
          else document.documentElement.dataset.theme = value;
        }""", value)
        assert_theme(value or theme)

    assert_theme(theme)
    opposite = "light" if theme == "dark" else "dark"
    toggle_theme(opposite)
    toggle_theme(None)
    toggle_theme(opposite)
    initial = page.inner_text("#score")
    for selector in ("summary", "#reset"):
        page.focus(selector)
        page.keyboard.press("ArrowRight")
        assert page.inner_text("#score") == initial
    assert "cap sud. Porte 1" in page.get_attribute("canvas", "aria-label")
    layout()
    for i, path in enumerate(PATHS):
        page.select_option("#level", str(i))
        page.locator("#reset").tap()
        for j, key in enumerate(path):
            if j == 0:
                page.locator("#right" if key == "D" else "#left").tap()
                page.focus("#left")
                layout()
                # A live theme change must not reset a partly played course or
                # steal keyboard focus. Canvas artwork stays exactly the same.
                score = page.inner_text("#score")
                board = page.get_attribute("canvas", "aria-label")
                pixels = page.evaluate("document.querySelector('canvas').toDataURL()")
                for target in (theme, opposite, None, opposite):
                    toggle_theme(target)
                    assert page.inner_text("#score") == score
                    assert page.get_attribute("canvas", "aria-label") == board
                    assert page.evaluate("document.querySelector('canvas').toDataURL()") == pixels
                    assert page.evaluate("document.activeElement.id") == "left"
                    layout()
            else:
                page.keyboard.press("ArrowRight" if key == "D" else "ArrowLeft")
        assert page.inner_text("#info") == "Victoire"
        assert page.evaluate("document.activeElement.id") == "reset"
        assert "Victoire" in page.get_attribute("canvas", "aria-label")
        assert page.is_disabled("#left") and page.is_disabled("#right")
        layout()
        page.click("#reset")
        assert page.is_enabled("#right")
    page.focus("#left")
    for _ in range(50):
        page.keyboard.press("ArrowLeft")
    assert page.evaluate("document.activeElement.id") == "reset"
    assert "Budget" in page.get_attribute("canvas", "aria-label")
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
        browser = launch(pw)
        for size in [(320,568), (390,844), (430,932), (1280,800), (844,390)]:
            for theme in ("light", "dark"):
                check(browser, *size, theme)
        browser.close()

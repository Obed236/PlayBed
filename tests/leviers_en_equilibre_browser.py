"""Sandboxed browser QA for the original candidate, local server only."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import expect, sync_playwright
from sandboxed_chromium import launch

GAME = Path(__file__).resolve().parents[1] / "studio/games/leviers-en-equilibre"
SOLUTIONS = [
    [[5,7,6,8],[3,1,2,4]], [[4,6,8,5],[2,3,7,1]],
    [[1,6,5,2],[3,7,8,4]], [[7,2,11,6],[5,10,1,12],[3,8,9,4]],
    [[3,8,5,6],[10,4,12,11],[2,9,1,7]], [[3,8,7,5],[2,12,10,4],[9,1,6,11]],
]


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def do_GET(self):
        if self.path == "/favicon.ico":
            self.send_response(204)
            self.end_headers()
        else:
            super().do_GET()


def outline_contrast(page):
    # Check resolved colors on actual controls and lever geometry in each
    # resolved theme, including an explicit PlayBed theme opposite the OS.
    colors=page.evaluate("""() => {
      const css=(s,p=null)=>getComputedStyle(document.querySelector(s),p);
      return {
        outline:css('#reset').borderTopColor,
        card:css('.lever').backgroundColor,
        surface:css('html').backgroundColor,
        bar:css('.beam-slots','::after').backgroundColor,
        pivot:css('.pivot','::after').borderBottomColor
      };
    }""")
    def luminance(rgb):
        values=[int(v.strip())/255 for v in rgb.removeprefix("rgb(").removesuffix(")").split(",")]
        linear=[v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in values]
        return sum(v*c for v,c in zip(linear,(.2126,.7152,.0722)))
    assert colors["bar"]==colors["outline"]==colors["pivot"],colors
    for background in ("card","surface"):
        low,high=sorted((luminance(colors["outline"]),luminance(colors[background])))
        assert (high+.05)/(low+.05)>=3,colors


def layout(page, width):
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert page.evaluate("innerWidth") == width
    for control in page.locator("button:visible,select:visible,summary:visible").all():
        bounds = control.bounding_box()
        assert bounds and bounds["height"] >= 44, bounds
        assert bounds["width"] >= 44, bounds
    assert page.locator("#check").evaluate("e => getComputedStyle(e).backgroundColor") == "rgb(255, 207, 57)"


def resolved_theme(page, theme, width):
    expected = {
        "dark": ["rgb(21, 22, 25)", "rgb(32, 33, 38)", "rgb(113, 118, 129)", "rgb(255, 255, 255)"],
        "light": ["rgb(244, 244, 241)", "rgb(255, 255, 255)", "rgb(133, 137, 143)", "rgb(38, 62, 140)"],
    }[theme]
    actual=page.evaluate("""() => {
      const root=getComputedStyle(document.documentElement);
      const reset=getComputedStyle(document.querySelector('#reset'));
      return [root.backgroundColor, reset.backgroundColor, reset.borderTopColor,
              getComputedStyle(document.querySelector('#level')).outlineColor,root.colorScheme];
    }""")
    # Use a focused native select to read actual keyboard focus, not a CSS token.
    assert actual==expected+[theme],actual
    assert page.locator("#level").evaluate("e=>e.matches(':focus-visible') && getComputedStyle(e).outlineStyle !== 'none'")
    layout(page,width)
    outline_contrast(page)


def theme_switch_in_game(page, width, os_theme):
    page.locator("#level").select_option("5")
    before=page.locator("#progress").inner_text()
    target=page.locator('.slot[data-fixed="false"]').first
    mass=page.locator('#stock button:enabled').first
    value=mass.get_attribute("data-mass")
    # The enabled-first locator is live and would select the next mass
    # after placement. Pin the selected mass identity for all assertions.
    mass=page.locator(f'[data-mass="{value}"]')
    mass.click()
    target.click()
    expect(target.locator(".mass-value")).to_have_text(value)
    expect(mass).to_be_disabled()
    other_mass=page.locator('#stock button:enabled').first
    other_mass.click()
    expect(other_mass).to_have_attribute("aria-pressed","true")
    page.keyboard.press("Tab")
    page.locator("#level").focus()
    expect(page.locator("#level")).to_be_focused()
    def state():
        return page.evaluate("""() => ({
          level: document.querySelector('#level').value,
          progress: document.querySelector('#progress').textContent,
          selected: [...document.querySelectorAll('#stock button')].map(e=>[e.dataset.mass,e.disabled,e.getAttribute('aria-pressed')]),
          grid: [...document.querySelectorAll('.slot')].map(e=>[e.textContent,e.disabled]),
          status:document.querySelector('#info').textContent,
          undo:document.querySelector('#undo').disabled,
          active:document.activeElement.id
        })""")
    snapshot=state()
    inverse="light" if os_theme=="dark" else "dark"
    resolved_theme(page,os_theme,width)
    for desired in (inverse,os_theme,inverse):
        page.evaluate("(t)=>document.documentElement.dataset.theme=t",desired)
        resolved_theme(page,desired,width)
        assert state()==snapshot
    # OS changes while explicit theme is set must not override it.
    page.emulate_media(color_scheme=inverse)
    resolved_theme(page,inverse,width)
    page.emulate_media(color_scheme=os_theme)
    resolved_theme(page,inverse,width)
    assert state()==snapshot
    page.evaluate("delete document.documentElement.dataset.theme")
    resolved_theme(page,os_theme,width)
    assert state()==snapshot
    page.locator("#undo").click()
    expect(page.locator("#progress")).to_have_text(before)
    expect(target.locator(".mass-value")).to_have_text("Vide")


def focus_by_tab(page, target, key):
    """Use actual sequential keyboard navigation, not programmatic focus.

    The currently focused element may have been clicked with a pointer.
    A real Tab establishes keyboard modality and must show the focus ring.
    """
    assert key in ("Tab", "Shift+Tab")
    for _ in range(64):
        page.keyboard.press(key)
        if target.evaluate("e => e === document.activeElement"):
            expect(target).to_be_focused()
            focus=target.evaluate("""e=>{const s=getComputedStyle(e);return {
                visible:e.matches(':focus-visible'),outline:s.outlineStyle,width:parseFloat(s.outlineWidth)
            }}""")
            assert focus["visible"] and focus["outline"]!="none" and focus["width"]>=3,focus
            return
    raise AssertionError("Target not reachable by sequential keyboard navigation")


def play_level(page, index, width, keyboard):
    page.locator("#level").select_option(str(index))
    before = page.locator("#progress").inner_text()
    expect(page.locator('.slot[data-fixed="false"] .mass-value').first).to_have_text("Vide")
    expect(page.locator("#info")).to_have_attribute("data-outcome", "playing")
    page.locator("#hint").click()
    expect(page.locator("#progress")).to_have_text(before)
    assert "Indice" in page.locator("#info").inner_text()
    page.locator("#check").click()
    expect(page.locator("#info")).to_have_attribute("data-outcome", "invalid")
    for row, solution in enumerate(SOLUTIONS[index]):
        for slot, value in enumerate(solution):
            target = page.locator(f'[data-row="{row}"][data-slot="{slot}"]')
            if target.get_attribute("data-fixed") == "true":
                expect(target).to_be_disabled()
                continue
            mass = page.locator(f'[data-mass="{value}"]')
            expect(mass).to_be_enabled()
            if keyboard:
                focus_by_tab(page,mass,"Shift+Tab")
                page.keyboard.press("Enter")
                expect(mass).to_have_attribute("aria-pressed", "true")
                focus_by_tab(page,target,"Tab")
                page.keyboard.press("Space")
                keyboard = False
            elif width < 700:
                mass.tap()
                target.tap()
            else:
                mass.click()
                target.click()
            expect(target.locator(".mass-value")).to_have_text(str(value))
            expect(mass).to_be_disabled()
    layout(page, width)
    page.locator("#check").click()
    expect(page.locator("#info")).to_have_attribute("data-outcome", "won")
    expect(page.locator(".lever[data-state=balanced]")).to_have_count(len(SOLUTIONS[index]))
    expect(page.locator("#next" if index < 5 else "#reset")).to_be_focused()
    expect(page.locator("#check")).to_be_disabled()
    if index < 5:
        # Suite has focus. Ctrl+Z hides it, so focus must land on Vérifier.
        page.keyboard.press("Control+z")
        expect(page.locator("#check")).to_be_focused()
        # Fixture-only link simulates the common navigation: no keyboard shortcut
        # while focus is on a link. The package itself adds no duplicate navigation.
        placed = page.locator("#progress").inner_text()
        page.evaluate("""() => {
            const a=document.createElement('a');a.id='test-link';a.href='#rules';
            a.textContent='Retour fictif';document.body.append(a);a.focus();
        }""")
        page.keyboard.press("Control+z")
        expect(page.locator("#progress")).to_have_text(placed)
        page.evaluate("document.getElementById('test-link').remove()")
    else:
        page.locator("#undo").click()
    expect(page.locator("#check")).to_be_enabled()
    expect(page.locator("#next")).to_be_hidden()
    page.locator("#reset").click()
    expect(page.locator("#progress")).to_have_text(before)
    layout(page, width)


def case(browser, base, width, height, theme):
    page = browser.new_page(viewport={"width": width, "height": height},
                            color_scheme=theme, has_touch=width < 700,
                            is_mobile=width < 700, reduced_motion="reduce")
    errors, requests = [], []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
    page.on("request", lambda request: requests.append(request.url))
    page.route("**/*", lambda route: route.continue_()
               if route.request.url.startswith(base + "/") else route.abort())
    try:
        page.goto(base + "/")
        expect(page.get_by_role("heading", name="Leviers en équilibre")).to_be_visible()
        assert page.evaluate("matchMedia('(prefers-color-scheme: light)').matches") == (theme == "light")
        layout(page, width)
        outline_contrast(page)
        theme_switch_in_game(page,width,theme)
        # Full six levels on the smallest phone. First and hardest on each
        # other viewport/theme verify representative complete journeys.
        for index in (range(6) if width == 320 and theme == "dark" else (0, 5)):
            play_level(page, index, width, True)
        page.locator("summary").click()
        expect(page.get_by_text("Les moments à gauche", exact=False)).to_be_visible()
        assert not errors, errors
        assert requests and all(url.startswith(base + "/") for url in requests)
        print(width, height, theme, "OK")
    finally:
        page.context.close()


if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Handler, directory=GAME))
    worker = Thread(target=server.serve_forever, daemon=True)
    worker.start()
    try:
        with sync_playwright() as pw:
            browser = launch(pw)
            try:
                base = f"http://127.0.0.1:{server.server_port}"
                for width, height in ((320,700),(390,844),(430,932),(844,390),(1280,900)):
                    for theme in ("light", "dark"):
                        case(browser, base, width, height, theme)
            finally:
                browser.close()
    finally:
        server.shutdown()
        worker.join()
        server.server_close()

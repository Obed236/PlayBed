"""Actual integrated guest proof for Chemin des nombres; local synthetic data."""
import json
import os
from pathlib import Path
import subprocess
import hashlib
import struct
import tempfile
from threading import Thread

from playwright.sync_api import expect, sync_playwright
from werkzeug.serving import make_server

from sandboxed_chromium import launch
from studio_game_navigation_browser import enter_guest
from studio_four_integrated_browser import set_theme

SLUG = "chemin-des-nombres"
TITLE = "Chemin des nombres"
PATH = f"/arcade/originals/{SLUG}/"
SIZES = ((320, 720), (390, 844), (430, 932), (844, 390), (1280, 900))
OUTPUT = Path("/tmp/playbed-chemin-proof")


def assert_layout(page, theme, width):
    expect(page.locator("html")).to_have_attribute("data-theme", theme)
    assert page.evaluate("getComputedStyle(document.documentElement).colorScheme") == theme
    viewport = page.evaluate("""() => ({
      inner:innerWidth, client:document.documentElement.clientWidth,
      scroll:document.documentElement.scrollWidth, body:document.body.scrollWidth,
      visual:visualViewport.width, scale:devicePixelRatio,
      outside:[...document.querySelectorAll('body *')].filter(e=>{
        if(e.closest('.board-wrap') || e.closest('svg') || !e.getClientRects().length)return false;
        const b=e.getBoundingClientRect();return b.right>innerWidth+.5 || b.left<-.5;
      }).map(e=>[e.id || e.className || e.tagName, Math.round(e.getBoundingClientRect().right)]).slice(0,12)
    })""")
    print(f"Chemin geometry {theme} {width}: {viewport}", flush=True)
    assert viewport["inner"] == viewport["client"] == width, (width, viewport)
    assert viewport["scroll"] <= width and viewport["body"] <= width, (width, viewport)
    assert abs(viewport["visual"]-width) <= .5 and viewport["scale"] == 1, (width, viewport)
    nav = page.get_by_role("navigation", name="Navigation PlayBed")
    expect(nav).to_have_count(1)
    back = nav.get_by_role("link", name="Retour aux jeux", exact=True)
    expect(back).to_have_count(1)
    assert nav.evaluate("n=>n.getBoundingClientRect().bottom <= document.querySelector('main').getBoundingClientRect().top + .5")
    for item in page.locator("main button:visible, main select:visible, main summary:visible").all() + [back]:
        box = item.bounding_box()
        assert box and min(box["width"], box["height"]) >= 43.99, (width, theme, box)
    # The approved palette is neutral, with a yellow primary action. Board
    # contents are not restricted. Validate the effective canvas (body or root).
    bg = page.evaluate("""() => {
      const r=getComputedStyle(document.documentElement), b=getComputedStyle(document.body);
      const isTransparent=c=>c==='rgba(0, 0, 0, 0)' || c==='transparent';
      return {color:isTransparent(b.backgroundColor)?r.backgroundColor:b.backgroundColor,
        bodyImage:b.backgroundImage, rootImage:r.backgroundImage};
    }""")
    # Use the approved existing Studio reference colors; reject a full-page
    # colored backdrop rather than mistaking a correctly set theme attribute for GO.
    print(f"Chemin theme {theme} {width}: {bg}", flush=True)
    expected = "rgb(244, 244, 241)" if theme == "light" else "rgb(21, 22, 25)"
    assert bg["color"] == expected and bg["bodyImage"] == bg["rootImage"] == "none", (theme, width, bg)
    primary = page.locator("#next") if page.locator("#next").is_visible() else page.locator("#validate")
    expect(primary).to_be_visible()
    assert primary.evaluate("e=>getComputedStyle(e).backgroundColor") == "rgb(255, 207, 57)"


def screenshot(page, name, rows, width, height, theme, slug, state):
    page.bring_to_front()
    target = OUTPUT / (name + ".png")
    assert not target.exists()
    data = page.screenshot(path=str(target), full_page=True, animations="disabled", scale="css")
    assert data.startswith(b"\x89PNG\r\n\x1a\n")
    actual_width, actual_height = struct.unpack(">II", data[16:24])
    print(f"Chemin PNG {name}: {actual_width}x{actual_height}", flush=True)
    assert actual_width == width and actual_height >= height, (name, width, height, actual_width, actual_height)
    rows.append(dict(file=target.name, slug=slug, state=state, theme=theme,
        viewport=[width,height], pixels=[actual_width,actual_height], sha256=hashlib.sha256(data).hexdigest()))


def run_case(ctx, base, width, height, theme, rows, index):
    errors = []
    page, other = ctx.new_page(), ctx.new_page()
    for tab in (page, other):
        tab.on("pageerror", lambda e: errors.append(str(e)))
        tab.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    other.goto(base + "/jeux")
    set_theme(other, theme)
    enter_guest(page, base, SLUG, f"cheminqa{index}")
    expect(page.get_by_role("heading", name=TITLE, exact=True)).to_be_visible()
    expect(page.locator('script[src^="/static/js/studio-theme.js?"]')).to_have_count(1)
    assert_layout(page, theme, width)
    top = page.evaluate("document.getElementById('board').getBoundingClientRect().top + scrollY")
    def stable():
        current = page.evaluate("document.getElementById('board').getBoundingClientRect().top + scrollY")
        assert abs(current-top)<=1, (width, theme, top, current)
    prefix = f"{SLUG}-{width}x{height}-{theme}"
    screenshot(page, prefix + "-entry", rows, width, height, theme, SLUG, "entry")
    expect(page.locator("#progress")).to_contain_text("7/16")
    cell = page.locator('[data-focus-id="cell-14"]')
    page.keyboard.press("Tab")
    cell.focus()
    expect(cell).to_be_focused()
    assert cell.evaluate("e=>e.matches(':focus-visible') && getComputedStyle(e).outlineStyle !== 'none'")
    page.keyboard.press("Enter")
    expect(page.locator("#info")).to_contain_text("2 placé")
    set_theme(other, "dark" if theme == "light" else "light")
    assert_layout(page, "dark" if theme == "light" else "light", width)
    expect(cell).to_contain_text("2")
    set_theme(other, theme)
    assert_layout(page, theme, width)
    expect(cell).to_contain_text("2")
    stable()
    screenshot(page, prefix + "-playing", rows, width, height, theme, SLUG, "playing")
    for _ in range(20):
        if width < 700:
            page.locator("#hint").tap()
        else:
            page.locator("#hint").click()
        if "déjà placé" in page.locator("#info").inner_text():
            break
    page.locator("#validate").click()
    expect(page.locator("#info")).to_contain_text("Chemin validé")
    expect(page.locator("#next")).to_be_visible()
    assert_layout(page, theme, width)
    stable()
    screenshot(page, prefix + "-won", rows, width, height, theme, SLUG, "won")
    page.locator("#reset").click()
    expect(page.locator("#progress")).to_contain_text("7/16")
    expect(page.locator("#next")).to_be_hidden()
    # This game intentionally does not persist its puzzle after reload.
    page.reload()
    expect(page.locator("#progress")).to_contain_text("7/16")
    assert_layout(page, theme, width)
    page.get_by_role("link", name="Retour aux jeux", exact=True).click()
    page.wait_for_url(base + "/jeux")
    assert not errors, errors
    print(f"Chemin real guest flow OK {width}x{height} {theme}", flush=True)


def main():
    OUTPUT.mkdir(mode=0o700, exist_ok=False)
    rows = []
    sha = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    tree = subprocess.check_output(["git", "rev-parse", "HEAD^{tree}"], text=True).strip()
    event_path = os.getenv("GITHUB_EVENT_PATH")
    event = json.loads(Path(event_path).read_text()) if event_path else {}
    candidate = event.get("pull_request", {}).get("head", {}).get("sha", sha)
    with tempfile.TemporaryDirectory() as folder, sync_playwright() as pw:
        os.environ.update(PLAYBED_SQLITE_PATH=str(Path(folder) / "chemin.db"), DATABASE_URL="",
                          SECRET_KEY="chemin-local-visual-fixture-only", SESSION_COOKIE_SECURE="0")
        from wsgi import app
        server = make_server("127.0.0.1", 0, app, threaded=True)
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        base = f"http://127.0.0.1:{server.server_port}"
        try:
            browser = launch(pw)
            try:
                for index, (width, height) in enumerate(SIZES):
                    for theme in ("light", "dark"):
                        ctx = browser.new_context(viewport={"width": width, "height": height},
                            color_scheme="dark" if theme == "light" else "light",
                            has_touch=width < 700, is_mobile=width < 700, device_scale_factor=1,
                            reduced_motion="reduce", service_workers="block")
                        ctx.route("**/*", lambda r: r.continue_() if r.request.url.startswith(base+"/") else r.abort())
                        try:
                            run_case(ctx, base, width, height, theme, rows, f"{index}{theme[0]}")
                        finally:
                            ctx.close()
            finally:
                browser.close()
        finally:
            server.shutdown()
            worker.join(timeout=3)
            server.server_close()
    assert len(rows) == 30
    (OUTPUT / "manifest.json").write_text(json.dumps(dict(checkout_commit=sha,
        candidate_commit=candidate, tree=tree, count=len(rows), images=rows), ensure_ascii=False, indent=2)+"\n")
    print("Chemin des nombres: 10 configurations, 30 real screenshots, manifest and tree", tree)


if __name__ == "__main__":
    main()

"""Local-browser theme bridge: platform preference, not OS preference or recolor."""
import os
from pathlib import Path
import tempfile
from threading import Thread

from playwright.sync_api import expect, sync_playwright
from sandboxed_chromium import launch
from werkzeug.serving import make_server


def check(browser, base):
    errors = []
    game = '/arcade/originals/courrier-des-iles/'
    for os_theme, stored, alias in (('dark', 'light', 'themelightqa'), ('light', 'dark', 'themedarkqa')):
        context = browser.new_context(viewport={'width': 390, 'height': 844},
                                      color_scheme=os_theme, reduced_motion='reduce',
                                      service_workers='block')
        context.route('**/*', lambda route: route.continue_()
                      if route.request.url.startswith(base + '/') else route.abort())
        page, other = context.new_page(), context.new_page()
        for tab in (page, other):
            tab.on('pageerror', lambda error: errors.append(str(error)))
        try:
            page.goto(base + '/jeux')
            expect(page.locator('html')).to_have_attribute('data-theme', 'dark')
            if stored == 'light':
                page.locator('#themeToggle').click()
            expect(page.locator('html')).to_have_attribute('data-theme', stored)
            # In the default dark case, explicitly store a dark choice via the
            # actual toggle instead of relying on only the missing-key fallback.
            if stored == 'dark':
                page.locator('#themeToggle').click()
                page.locator('#themeToggle').click()
            assert page.evaluate('localStorage.getItem("playbed-theme")') == stored
            page.goto(base + game)
            form = page.locator('form[action="/compte/invite"][method="post"]')
            form.locator('input[name="pseudo"]').fill(alias)
            form.get_by_role('button', name='Jouer en invité').click()
            page.wait_for_url(base + game)
            expect(page.locator('html')).to_have_attribute('data-theme', stored)
            expect(page.locator('script[src^="/static/js/studio-theme.js?"]')).to_have_count(1)
            assert page.evaluate('localStorage.getItem("playbed-theme")') == stored
            assert page.evaluate('document.documentElement.style.colorScheme') == ''
            colors = page.locator('body').evaluate('el => [getComputedStyle(el).color,getComputedStyle(el).backgroundColor]')
            other.goto(base + '/jeux')
            expect(other.locator('html')).to_have_attribute('data-theme', stored)
            other.locator('#themeToggle').click()
            new_theme = 'dark' if stored == 'light' else 'light'
            expect(page.locator('html')).to_have_attribute('data-theme', new_theme)
            assert page.locator('body').evaluate('el => [getComputedStyle(el).color,getComputedStyle(el).backgroundColor]') == colors
            # A legacy fixed palette is deliberately not recolored globally.
            page.reload()
            expect(page.locator('html')).to_have_attribute('data-theme', new_theme)
            assert page.evaluate('localStorage.getItem("playbed-theme")') == new_theme
            other.evaluate('localStorage.setItem("playbed-theme", "auto")')
            expect(page.locator('html')).to_have_attribute('data-theme', 'dark')
            assert page.evaluate('localStorage.getItem("playbed-theme")') == 'auto'
        finally:
            context.close()
    assert not errors, errors


def main():
    with tempfile.TemporaryDirectory() as folder, sync_playwright() as pw:
        os.environ.update(PLAYBED_SQLITE_PATH=str(Path(folder) / 'studio-theme.db'),
                          DATABASE_URL='', SECRET_KEY='studio-theme-browser-test-only', SESSION_COOKIE_SECURE='0')
        from wsgi import app
        server = make_server('127.0.0.1', 0, app, threaded=True)
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            browser = launch(pw)
            try:
                check(browser, f'http://127.0.0.1:{server.server_port}')
            finally:
                browser.close()
        finally:
            server.shutdown()
            worker.join(timeout=3)
            server.server_close()
    print('Studio theme: opposite OS preference, real PlayBed toggle, guest screen, cross-tab update and reload.')


if __name__ == '__main__':
    main()

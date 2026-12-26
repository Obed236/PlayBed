from playwright.sync_api import sync_playwright
from pathlib import Path
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread

class Quiet(SimpleHTTPRequestHandler):

    def log_message(self, *a):
        pass

def main():
    server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(Path(__file__).resolve().parents[1] / 'studio' / 'games')))
    Thread(target=server.serve_forever, daemon=True).start()
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for width in [320, 390, 1280]:
            p = b.new_page(viewport=dict(width=width, height=760), has_touch=True)
            errors = []
            p.on('pageerror', lambda e: errors.append(str(e)))

            def open_game(slug):
                p.goto(f'http://127.0.0.1:{server.server_port}/{slug}/index.html')
                assert not errors, errors
                assert p.evaluate('document.documentElement.scrollWidth <= innerWidth')
            open_game('col-azur')
            for path in ['332113113313', '311321331133', '213313113133']:
                for key in path:
                    p.keyboard.press(key)
                assert 'Victoire' in p.inner_text('#info'), p.inner_text('#info')
                p.tap('#reset')
            for i in range(12):
                p.keyboard.press('1')
            assert 'perdue' in p.inner_text('#info')
            open_game('ligne-de-brume')
            p.tap('#start')
            p.tap('#b0')
            p.wait_for_timeout(550)
            p.keyboard.press('Escape')
            v = p.inner_text('#s2')
            assert v != '18 m', v
            p.wait_for_timeout(350)
            assert v == p.inner_text('#s2')
            p.tap('#reset')
            p.check('#step')
            for k in ['3', '1']:
                p.tap('#start')
                for _ in range(15):
                    p.keyboard.press(k)
            assert 'perdue.' in p.inner_text('#info'), p.inner_text('#info')
            p.tap('#reset')
            for i in range(3):
                p.tap('#start')
                for j in range(250):
                    if p.is_disabled('#b0'):
                        break
                    tension = int(p.inner_text('#s1'))
                    p.keyboard.press('3' if tension >= 68 else '1')
                print(width, i, j, p.inner_text('#info'))
                assert p.inner_text('#s0') == str(i + 1) + ' / 3'
            assert not errors, errors
            p.close()
        b.close()
    server.shutdown()
    server.server_close()
if __name__ == '__main__':
    main()

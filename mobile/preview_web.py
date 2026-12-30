"""Anonymous screenshots of the bundled web UI at two phone viewport sizes.

These are real Chromium web renders, NOT Android/iOS native screenshots.
No fake status bar, no account, no external requests, no platform simulation.
"""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from threading import Thread

from PIL import Image
from playwright.sync_api import expect, sync_playwright
from sandboxed_chromium import launch

ROOT = Path(__file__).resolve().parent / 'www'


def capture(browser, base, out, label, width, height):
    page = browser.new_page(viewport={'width': width, 'height': height},
                            device_scale_factor=1, is_mobile=True, has_touch=True,
                            reduced_motion='reduce')
    errors, external, failed = [], [], []
    def route_handler(route):
        if route.request.url.startswith(base+'/'):
            route.continue_()
        else:
            external.append(route.request.url)
            route.abort()
    page.route('**/*', route_handler)
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.on('response', lambda response: failed.append(response.url) if response.status >= 400 else None)
    try:
        assert page.goto(base+'/index.html').status == 200
        expect(page.locator('.card')).to_have_count(24)
        expect(page.locator('#results')).to_have_text('170 jeux · 1 à 24')
        expect(page.locator('#local-alias')).to_have_value('')
        expect(page.locator('#catalogue-error')).to_be_hidden()
        page.evaluate("document.fonts.ready")
        assert page.evaluate('innerWidth') == width
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        page.evaluate('scrollTo(0,0)')
        expect(page.locator('#local-alias')).to_be_hidden()
        expect(page.locator('#invite-url')).to_be_hidden()
        page.wait_for_function("""() => [...document.querySelectorAll('.card .cover img')].slice(0,2).every(img=>img.complete&&img.naturalWidth>0)""")
        for view in ('accueil','catalogue'):
            if view == 'catalogue':
                # Render the actual catalogue section, unchanged, at a real
                # scroll position. Wait for its visible decorative covers.
                page.locator('.search-panel').evaluate("e=>e.scrollIntoView({block:'start',behavior:'instant'})")
                page.wait_for_function("""() => [...document.querySelectorAll('.card .cover img')].slice(0,2)
                    .every(img=>img.complete&&img.naturalWidth>0)""")
            path = out / f'playbed-web-{label}-{width}x{height}-{view}.png'
            page.screenshot(path=str(path), full_page=False, animations='disabled')
            with Image.open(path) as image:
                assert image.format == 'PNG' and image.size == (width,height)
        assert not errors and not external and not failed, (errors,external,failed)
    finally:
        page.context.close()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args=parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    assert not list(args.output.iterdir()), 'Use an empty, dedicated preview output directory'
    catalogue=json.loads((ROOT/'catalogue.json').read_text())
    assert catalogue['web_version']=='5.5.59' and len(catalogue['games'])==170 and len(catalogue['offline'])==51
    assert (ROOT/'native.js').stat().st_size>0, 'Run the full npm build first'
    with ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=str(ROOT))) as server:
        worker=Thread(target=server.serve_forever,daemon=True);worker.start()
        try:
            with sync_playwright() as pw:
                browser=launch(pw)
                try:
                    for label,width,height in (('iphone-viewport',390,844),('android-viewport',412,846)):
                        capture(browser,f'http://127.0.0.1:{server.server_port}',args.output,label,width,height)
                finally:browser.close()
        finally:server.shutdown();worker.join()
    assert len(list(args.output.glob('*.png')))==4 and len(list(args.output.iterdir()))==4
    print('Four anonymous web screenshots on real sandboxed Chromium; not native OS screenshots.')


if __name__=='__main__':main()

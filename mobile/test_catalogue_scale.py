"""Synthetic metadata scale exercise; fixtures never enter the shipped www tree."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import shutil
import tempfile
from threading import Thread
from time import perf_counter
from playwright.sync_api import sync_playwright, expect
from catalogue_export import write_chunks

ROOT = Path(__file__).parent / 'www'


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


def main():
    records=[]
    for path in sorted((ROOT/'catalogue').glob('chunk-*.js')):
        records.extend(json.loads(path.read_text().split('.push(',1)[1][:-3]))
    assert len(records) >= 104 and sum(g['offline'] for g in records) == 51
    real_count=len(records)
    shell = (ROOT / 'index.html').read_text()
    with tempfile.TemporaryDirectory() as temp, sync_playwright() as pw:
        out = Path(temp)
        for name in ('app.css', 'native.js', 'static', 'covers', 'games', 'offline-gate.js'):
            (out / name).symlink_to((ROOT / name).resolve())
        server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=out))
        Thread(target=server.serve_forever, daemon=True).start()
        origin = f'http://127.0.0.1:{server.server_port}'
        browser = pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH'), args=['--no-sandbox'])
        try:
            for size in sorted({real_count, *[n for n in (1000,10000,33600) if n>real_count]}):
                # Fixtures explicitly labelled test-only, online-only and never published.
                synthetic = records + [{**records[0], 'slug': f'fixture-{i}', 'name': f'Fixture échelle {i:05d}',
                    'tag': 'Test synthétique', 'short': 'Métadonnée de test non publiée, simulation de catalogue.',
                    'path': f'/start/fixture-{i}', 'offline': False, 'online_mode': True} for i in range(len(records), size)]
                if (out/'catalogue').exists():shutil.rmtree(out/'catalogue')
                start = perf_counter(); chunks = write_chunks(out, synthetic); chunk_ms = (perf_counter()-start)*1000
                html=re.sub(r'<script defer src="catalogue/chunk-\d+\.js"></script>', '', shell)
                html=html.replace('<script defer src="native.js"></script>', ''.join(f'<script defer src="{name}"></script>' for name in chunks)+'<script defer src="native.js"></script>').replace(f'data-count="{real_count}"',f'data-count="{size}"').replace(f'{real_count} jeux,',f'{size} jeux,')
                (out/'index.html').write_text(html)
                metadata_bytes=sum((out/p).stat().st_size for p in chunks)
                for width in (320,390):
                    page=browser.new_page(viewport={'width':width,'height':844},is_mobile=True,has_touch=True)
                    external=[]; errors=[]
                    page.on('pageerror',lambda e: errors.append(str(e)))
                    page.route('**/*',lambda route:route.continue_() if route.request.url.startswith(origin+'/') else (external.append(route.request.url),route.abort()))
                    start=perf_counter(); page.goto(origin+'/index.html'); expect(page.locator('.card')).to_have_count(24)
                    load_ms=(perf_counter()-start)*1000
                    nodes=page.evaluate('document.querySelectorAll("*").length')
                    assert nodes<600 and page.evaluate('innerWidth')==width and page.evaluate('document.documentElement.scrollWidth <= innerWidth')
                    page.locator('#page-next').click(); expect(page.locator('#page-number')).to_contain_text('2 /')
                    assert page.locator('#catalogue-heading').evaluate('e=>e===document.activeElement')
                    page.locator('#page-prev').click(); expect(page.locator('#page-number')).to_contain_text('1 /')
                    target=synthetic[-1] if size>real_count else next(g for g in records if g['slug']=='2048'); query=target['name']; start=perf_counter(); page.locator('#search').fill(query); expect(page.locator(f'.card[data-slug="{target["slug"]}"]')).to_be_visible(); search_ms=(perf_counter()-start)*1000
                    assert page.locator('.card').count()==1
                    button=page.locator('.favorite');button.click();expect(button).to_have_attribute('aria-pressed','true');assert button.evaluate('e=>e===document.activeElement')
                    page.locator('#search').fill(''); page.locator('.filters [data-filter="favorite"]').click(); expect(page.locator('.card')).to_have_count(1)
                    expect(page.locator('.card')).to_have_attribute('data-slug',target['slug'])
                    # Reject online navigation offline; do not make real external requests.
                    if not target['offline']:
                        page.evaluate("dispatchEvent(new Event('offline'))"); page.locator('.card .cover').click();expect(page.locator('#notice')).to_contain_text('nécessite Internet')
                        assert page.locator('.card .cover').get_attribute('href')=='https://playbed.fr'+target['path']
                    page.locator('.filters [data-filter="offline"]').click();expect(page.locator('#results')).to_have_text('51 jeux · 1 à 24')
                    assert not errors and not external,(errors,external)
                    print(json.dumps(dict(records=size,width=width,html_bytes=len(html.encode()),metadata_bytes=metadata_bytes,chunks=len(chunks),export_ms=round(chunk_ms,2),load_ms=round(load_ms,2),search_ms=round(search_ms,2),dom_nodes=nodes),ensure_ascii=False),flush=True)
                    page.close()
        finally:
            browser.close();server.shutdown();server.server_close()


if __name__=='__main__':main()

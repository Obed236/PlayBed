"""Render the actual game-cover SVGs and check raster uniqueness and mobile layout."""
import os
import tempfile
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright,expect
from werkzeug.serving import make_server


def main():
    with tempfile.TemporaryDirectory() as temp:
        os.environ.update(PLAYBED_SQLITE_PATH=str(Path(temp)/'covers.db'),DATABASE_URL='',SECRET_KEY='cover-browser-test',SESSION_COOKIE_SECURE='0')
        from app import app
        from studio.originals import ORIGINALS
        from catalog_routes import PAGE_SIZE
        total=100+len(ORIGINALS)
        server=make_server('127.0.0.1',0,app,threaded=True)
        worker=Thread(target=server.serve_forever,daemon=True);worker.start()
        base=f'http://127.0.0.1:{server.server_port}'
        try:
            with sync_playwright() as pw:
                browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH'),args=['--no-sandbox'])
                page=browser.new_page(viewport={'width':390,'height':844})
                errors=[];page.on('pageerror',lambda e: errors.append(str(e)))
                page.route('**/*',lambda route:route.continue_() if route.request.url.startswith(base+'/') else route.abort())
                values=[]
                for number in range(1,(total+PAGE_SIZE-1)//PAGE_SIZE+1):
                    count=min(PAGE_SIZE,total-(number-1)*PAGE_SIZE)
                    page.goto(base+'/jeux?page='+str(number));expect(page.locator('[data-game-card]')).to_have_count(count)
                    expect(page.locator('.tile-new')).to_have_count(0)
                    values.extend(page.evaluate('''async () => {
                    const records=[];
                    for (const tile of document.querySelectorAll('[data-game-card]')) {
                        const svg=tile.querySelector('.game-cover-art');
                        const blob=new Blob([new XMLSerializer().serializeToString(svg)],{type:'image/svg+xml;charset=utf-8'});
                        const url=URL.createObjectURL(blob), image=new Image();
                        image.src=url;await image.decode();
                        const canvas=document.createElement('canvas');canvas.width=160;canvas.height=90;
                        const ctx=canvas.getContext('2d');ctx.drawImage(image,0,0,160,90);URL.revokeObjectURL(url);
                        const pixels=ctx.getImageData(0,0,160,90).data;
                        let visible=0;for(let i=3;i<pixels.length;i+=4) if(pixels[i]>128) visible++;
                        records.push({slug:tile.dataset.gameSlug,visible,png:canvas.toDataURL()});
                    }
                    return records;
                }'''))
                assert len(values)==total and len({v['slug'] for v in values})==total
                seen={}
                for v in values:
                    assert v['visible']>700,(v['slug'],v['visible'])
                    assert v['png'] not in seen,(v['slug'],seen.get(v['png']))
                    seen[v['png']]=v['slug']
                for width in (320,390,430,1280):
                    page.set_viewport_size({'width':width,'height':844})
                    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'),width
                    for slug in (*ORIGINALS,'mots-mystere','mots-meles','labyrinthe','tangram','tuyaux','rami','president','coeurs','whist','party-village'):
                        page.goto(base+'/jeux?q='+slug.removeprefix('party-').replace('-','%20'))
                        card=page.locator(f'[data-game-slug="{slug}"]').first
                        cover=card.locator('.tile-cover'); art=cover.locator('svg.game-cover-art');
                        assert art.bounding_box()['width']>80,(width,slug)
                        assert cover.get_attribute('href'),slug
                assert not errors,errors
                browser.close()
        finally:
            server.shutdown();worker.join(timeout=3)
    print(f'{total} illustrations SVG rasterisées et différentes ; 320/390/430/1280 px sans débordement.')

if __name__=='__main__':main()

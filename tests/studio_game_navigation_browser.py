"""Real, sandboxed local-browser coverage of the Studio return bar only."""
from hashlib import sha256
import os
from pathlib import Path
import tempfile
from threading import Thread
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright, expect
from sandboxed_chromium import launch
from werkzeug.serving import make_server

SPECIAL = (
    "fils-de-minuit", "le-de-des-cimes", "le-poids-du-doute",
    "encre-vagabonde", "duel-des-deux-rives", "les-encheres-du-phare",
    "mosaiques-rivales", "duel-des-passages",
)


def enter_guest(page, base, slug, alias):
    page.goto(base + "/arcade/originals/" + slug + "/")
    form = page.locator('form[action="/compte/invite"][method="post"]')
    form.locator('input[name="pseudo"]').fill(alias)
    form.get_by_role("button", name="Jouer en invité").click()
    page.wait_for_url(base + "/arcade/originals/" + slug + "/")


def check(page, base, slug, manifest, viewport):
    page.set_viewport_size(viewport)
    path = "/arcade/originals/" + slug + "/"
    responses = {}

    def record(response):
        url = urlsplit(response.url)
        if url.path.startswith(path) and url.path[len(path):] in manifest["files"]:
            responses[url.path[len(path):]] = response

    page.on("response", record)
    try:
        response = page.goto(base + path, wait_until="load")
        assert response.status == 200 and urlsplit(page.url).path == path, (slug, viewport)
        nav = page.get_by_role("navigation", name="Navigation PlayBed")
        expect(nav).to_have_count(1)
        expect(nav).to_be_visible()
        link = nav.get_by_role("link", name="Retour aux jeux", exact=True)
        expect(link).to_have_attribute("href", "/jeux")
        expect(page.get_by_role("link", name="Retour aux jeux", exact=True)).to_have_count(1)
        expect(nav.locator(".pb-studio-game-brand")).to_have_text("PlayBed")
        assert nav.evaluate("n => n.nextElementSibling === document.querySelector('main') && !n.closest('main')")
        assert nav.evaluate("n => getComputedStyle(n).color === getComputedStyle(document.body).color")
        # No blanket claim about existing board overflow. Hide only the newly
        # introduced navigation temporarily, measure horizontal overflow with
        # and without it, then restore it before checking interaction.
        geometry = nav.evaluate("""n => {
          const root=document.documentElement;
          const overflow=()=>Math.max(0,root.scrollWidth-root.clientWidth);
          const rect=n.getBoundingClientRect(), main=document.querySelector('main').getBoundingClientRect();
          const visible={overflow:overflow(),left:rect.left,right:rect.right,
                         bottom:rect.bottom,mainTop:main.top,client:root.clientWidth};
          const previous=n.style.display;
          n.style.display='none';
          visible.baseline=overflow();
          n.style.display=previous;
          return visible;
        }""")
        assert geometry["left"] >= -.5 and geometry["right"] <= geometry["client"] + .5, (slug,viewport,geometry)
        assert geometry["bottom"] <= geometry["mainTop"] + .5, (slug,viewport,geometry)
        assert geometry["overflow"] <= geometry["baseline"] + 1, (slug,viewport,geometry)
        box = link.bounding_box()
        assert box and min(box["width"], box["height"]) >= 44-.01, (slug,viewport,box)
        # Establish keyboard modality; the actual anchor retains a visible
        # focus ring even when a native game auto-focuses its own controls.
        page.keyboard.press("Tab")
        link.focus()
        expect(link).to_be_focused()
        focus = link.evaluate("""n=>{const s=getComputedStyle(n);return {
          visible:n.matches(':focus-visible'),style:s.outlineStyle,width:parseFloat(s.outlineWidth)
        }}""")
        assert focus["visible"] and focus["style"] != "none" and focus["width"] >= 3, (slug,viewport,focus)
        # Confirm actual browser responses for the sealed gameplay assets;
        # the dynamically rendered HTML itself intentionally differs.
        for filename,pin in manifest["files"].items():
            if filename == "index.html":
                continue
            asset = responses.get(filename)
            assert asset and asset.status == 200 and sha256(asset.body()).hexdigest() == pin, (slug,filename,viewport)
    finally:
        page.remove_listener("response", record)


def main():
    with tempfile.TemporaryDirectory() as folder:
        os.environ.update(PLAYBED_SQLITE_PATH=str(Path(folder)/"studionav.db"),
                          DATABASE_URL="",SECRET_KEY="studio-navigation-browser-test",SESSION_COOKIE_SECURE="0")
        from app import app
        from studio.originals import MANIFESTS
        assert len(MANIFESTS) >= 67 and set(SPECIAL) <= set(MANIFESTS)
        server=make_server("127.0.0.1",0,app,threaded=True)
        worker=Thread(target=server.serve_forever,daemon=True);worker.start()
        base=f"http://127.0.0.1:{server.server_port}"
        try:
            with sync_playwright() as pw:
                browser=launch(pw)
                try:
                    for mobile, initial in ((True,{"width":320,"height":844}),(False,{"width":1280,"height":900})):
                        context=browser.new_context(viewport=initial,is_mobile=mobile,has_touch=mobile,reduced_motion="reduce")
                        page=context.new_page()
                        page.route("**/*",lambda route:route.continue_() if route.request.url.startswith(base+"/") else route.abort())
                        try:
                            enter_guest(page,base,next(iter(MANIFESTS)),"navmobileqa" if mobile else "navdesktopqa")
                            for slug,manifest in MANIFESTS.items():
                                check(page,base,slug,manifest,initial)
                            if mobile:
                                for viewport in ({"width":390,"height":844},{"width":430,"height":932},{"width":844,"height":390}):
                                    for slug in SPECIAL:
                                        check(page,base,slug,MANIFESTS[slug],viewport)
                            # Actual activation of the visible anchor, not merely
                            # checking its attribute; keyboard and touch both.
                            link=page.get_by_role("link",name="Retour aux jeux",exact=True)
                            if mobile:
                                link.tap()
                            else:
                                link.focus();page.keyboard.press("Enter")
                            page.wait_for_url(base+"/jeux")
                        finally:
                            context.close()
                    print(f"Studio navigation: {len(MANIFESTS)} games at 320/1280, {len(SPECIAL)} special games at 390/430/landscape, genuine assets, focus and return.")
                finally:
                    browser.close()
        finally:
            server.shutdown();server.server_close();worker.join()


if __name__=="__main__":
    main()

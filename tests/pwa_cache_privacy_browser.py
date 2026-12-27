"""Actual PWA cache and session isolation in sandboxed Chromium."""
import os
from pathlib import Path
import tempfile
from threading import Thread
from playwright.sync_api import sync_playwright, expect
from sandboxed_chromium import launch
from werkzeug.serving import make_server


def check(browser, base):
    page = browser.new_page(viewport={"width":390,"height":844}, is_mobile=True,
                            has_touch=True, reduced_motion="reduce")
    page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(base+"/") else route.abort())
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    def register(handle):
        page.goto(base+"/compte")
        page.locator("[data-account-view=register]").click()
        form = page.locator("form").filter(has=page.locator('input[value="register"]'))
        form.locator("[name=handle]").fill(handle)
        form.locator("[name=password]").fill("pwa-test-only-" + handle)
        form.get_by_role("button", name="Créer un compte").click()
        expect(page.locator("#recovery-code")).to_be_visible()
    def probe(handle, other):
        for path in ("/", "/jeux", "/profil", "/jeux/courrier-des-iles"):
            response = page.goto(base+path)
            assert response.status == 200 and "no-store" in response.headers["cache-control"]
            assert "Cookie" in response.headers["vary"]
            assert handle in page.content() and other not in page.content()
    def cached_keys():
        return page.evaluate("""async () => {
            const names = await caches.keys();
            return (await Promise.all(names.filter(n=>n.startsWith('playbed-static-')).map(async n=>{
                const cache=await caches.open(n);
                return (await cache.keys()).map(req=>new URL(req.url).pathname);
            }))).flat();
        }""")
    register("pwabrowsera")
    probe("pwabrowsera","pwabrowserb")
    page.wait_for_function("navigator.serviceWorker.controller !== null", timeout=15000)
    keys = cached_keys()
    assert "/static/offline.html" in keys and all(key.startswith("/static/") for key in keys), keys
    # The profile was just visited online. It must not be replayed offline.
    page.context.set_offline(True)
    try:
        page.goto(base+"/profil", wait_until="domcontentloaded")
        expect(page.get_by_role("heading",name="Tu es hors connexion")).to_be_visible()
        assert "pwabrowsera" not in page.content()
        assert all(key.startswith("/static/") for key in cached_keys())
    finally:
        page.context.set_offline(False)
    page.goto(base+"/profil")
    logout = page.locator('form[action="/compte/sortir"]').first
    expect(logout).to_be_visible()
    logout.locator("button").click()
    page.wait_for_url(base+"/")
    page.goto(base+"/jeux")
    assert "pwabrowsera" not in page.content()
    register("pwabrowserb")
    probe("pwabrowserb","pwabrowsera")
    assert all(key.startswith("/static/") for key in cached_keys())
    assert not errors,errors
    page.context.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        os.environ.update(PLAYBED_SQLITE_PATH=str(Path(folder)/"pwa.db"),DATABASE_URL="",
                          SECRET_KEY="pwa-browser-test-only",SESSION_COOKIE_SECURE="0")
        from wsgi import app
        server = make_server("127.0.0.1",0,app,threaded=True)
        worker = Thread(target=server.serve_forever,daemon=True);worker.start()
        try:
            with sync_playwright() as pw:
                browser=launch(pw)
                try: check(browser,f"http://127.0.0.1:{server.server_port}")
                finally: browser.close()
        finally: server.shutdown();worker.join()
    print("PWA : compte réel, offline générique, changement d’identité, CacheStorage exclusivement statique.")

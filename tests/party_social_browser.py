"""Real mobile Party flow, with three independent player sessions."""
import os
from pathlib import Path
import tempfile
from threading import Thread
from playwright.sync_api import sync_playwright, expect
from werkzeug.serving import make_server


def check_party_social(browser, base):
    errors=[]
    contexts=[]
    try:
        for i,width in enumerate((1280,320,375,430)):
            ctx=browser.new_context(viewport={"width":width,"height":844})
            contexts.append(ctx)
        pages=[ctx.new_page() for ctx in contexts]
        host,*phones=pages
        for page in pages:
            page.route("**/*",lambda route:route.continue_() if route.request.url.startswith(base+"/") else route.abort())
            page.on("pageerror",lambda e: errors.append(str(e)))
        for game in ("prix","pop","majorite","saboteur","dessin","encheres","duel","indices"):
            host.goto(base+"/party")
            host.locator(f'input[name=game][value={game}]').check()
            host.get_by_role("button",name="Créer le salon").click()
            for i,phone in enumerate(phones):
                phone.goto(host.url)
                phone.locator('[name=name]').fill(f"Test{i}")
                phone.get_by_role("button",name="Rejoindre").click()
                expect(phone.locator("#players li").first).to_be_visible()
            expect(host.locator("#players li")).to_have_count(3)
            host.locator("#next").click()
            if game=="dessin":
                artist=None
                for phone in phones:
                    expect(phone.locator("#party-drawing-canvas")).to_be_visible()
                    if phone.locator("#party-drawing-actions").is_visible(): artist=phone
                assert artist
                canvas=artist.locator("#party-drawing-canvas")
                canvas.scroll_into_view_if_needed()
                rect=canvas.bounding_box()
                artist.mouse.move(rect["x"]+20,rect["y"]+20)
                artist.mouse.down()
                artist.mouse.move(rect["x"]+100,rect["y"]+85,steps=10)
                artist.mouse.up()
                artist.locator("#party-drawing-submit").click()
                expect(host.locator("#party-drawing-canvas polyline")).to_have_count(1)
                for phone in phones:
                    if phone!=artist:
                        phone.locator("#keys button").first.click()
            else:
                for phone in phones: phone.locator("#keys button").first.click()
            expect(host.locator("#next")).to_have_text("Manche suivante")
            for page in pages:
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            print("Party",game,"3 joueurs, manche validée",flush=True)
        assert not errors,errors
    finally:
        for ctx in contexts: ctx.close()


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as temp,sync_playwright() as pw:
        os.environ.update(PLAYBED_SQLITE_PATH=str(Path(temp)/"party.db"),DATABASE_URL="",
                          SESSION_COOKIE_SECURE="0",SECRET_KEY="browser-tests-only")
        from wsgi import app
        from legacy_identity_fixture import legacy_game_scenarios
        _legacy_fixture = legacy_game_scenarios(app)
        _legacy_fixture.__enter__()
        server=make_server("127.0.0.1",0,app,threaded=True)
        Thread(target=server.serve_forever,daemon=True).start()
        browser=pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
        try: check_party_social(browser,f"http://127.0.0.1:{server.server_port}")
        finally: browser.close();server.shutdown()

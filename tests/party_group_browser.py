"""Real 4-session Chromium smoke for Bingo, Petit Bac, Mimes and Mot interdit."""
import os
from pathlib import Path
import tempfile
from threading import Thread
from playwright.sync_api import sync_playwright,expect
from werkzeug.serving import make_server
from sandboxed_chromium import launch


def check_party_group(browser, base):
    errors=[]
    contexts=[browser.new_context(viewport={"width":w,"height":844}) for w in (1280,320,375,430)]
    pages=[c.new_page() for c in contexts]
    host,*phones=pages
    try:
        for page in pages:
            page.route("**/*",lambda route:route.continue_() if route.request.url.startswith(base+"/") else route.abort())
            page.on("pageerror",lambda e:errors.append(str(e)))
        for game in ("bingo","petitbac","mimes","motinterdit"):
            host.goto(base+"/party")
            host.locator(f'input[name=game][value={game}]').check()
            host.get_by_role("button",name="Créer le salon").click()
            for i,phone in enumerate(phones):
                phone.goto(host.url)
                phone.locator('[name=name]').fill(f"Test{i}")
                phone.get_by_role("button",name="Rejoindre").click()
                expect(phone.locator("#players li").first).to_be_visible()
            expect(host.locator("#players li")).to_have_count(3)
            expect(host.locator("#party-code")).to_be_visible()
            expect(host.locator("#invite")).to_be_visible()
            host.locator("#next").click()
            expect(host.locator("#party-code")).to_be_hidden()
            expect(host.locator("#invite")).to_be_hidden()
            if game=="bingo":
                for phone in phones: expect(phone.locator("#bingo-card span")).to_have_count(9)
                expect(host.locator("#bingo-card")).to_be_hidden()
                expect(phones[0].locator("#bingo-claim")).to_be_enabled(timeout=35000)
                phones[0].locator("#bingo-claim").click()
                expect(host.locator("#question")).to_contain_text("Bingo de Test0")
            elif game=="petitbac":
                for i,phone in enumerate(phones):
                    fields=phone.locator("#party-group-fields input")
                    expect(fields).to_have_count(3)
                    letter=phone.locator("#question").inner_text().split(":")[-1].strip()
                    for j in range(3): fields.nth(j).fill(letter+["alpha","beta","gamma"][j]+str(i))
                    phone.locator("#party-group-submit").click()
                expect(host.locator("#party-group-review")).to_be_visible()
                expect(host.locator("#party-group-review section")).to_have_count(3)
                host.locator("#party-group-review button").first.click()
                expect(host.get_by_role("button",name="Rétablir",exact=True)).to_be_visible()
            else:
                actor=None
                for phone in phones:
                    expect(phone.locator("#phase")).to_contain_text("1 / 5")
                    if phone.locator("#mission").is_visible(): actor=phone
                assert actor is not None
                expect(host.locator("#mission")).to_be_hidden()
                listener=next(p for p in phones if p!=actor)
                if game=="motinterdit":
                    secret=actor.locator("#mission").inner_text().split(": ",1)[1].split(". Interdits",1)[0]
                    listener.locator("#party-group-fields input").fill(secret)
                    listener.locator("#party-group-submit").click()
                    expect(host.locator("#party-group-review .approved")).to_have_count(1)
                else:
                    listener.locator("#party-group-fields input").fill("Une proposition à valider")
                    listener.locator("#party-group-submit").click()
                    expect(listener.locator("#party-group-feedback")).to_contain_text("Une proposition à valider")
                    host.locator("#party-finish-group").click()
                    host.get_by_role("button",name="Valider",exact=True).click()
                    expect(host.locator("#party-group-review .approved")).to_have_count(1)
                host.locator("#party-group-disqualify").click()
                expect(host.locator("#party-group-disqualify")).to_have_text("Rétablir les points de la manche")
                host.locator("#party-group-disqualify").click()
            expect(host.locator("#next")).to_have_text("Manche suivante")
            for page in pages:
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                original = page.viewport_size
                # Retain original 375px test, also exercise the iPhone 390px size.
                for width in ([original['width'],390] if original['width']==375 else [original['width']]):
                    page.set_viewport_size({"width":width,"height":original['height']})
                    for theme in ("dark","light"):
                        page.evaluate("theme => document.documentElement.dataset.theme = theme",theme)
                        check=page.evaluate(r"""() => {
                          const root=document.querySelector('main.party[data-role]');
                          const panel=root.querySelector('#console'), players=root.querySelector('#players').closest('.party-box');
                          const visible=el=>el.getClientRects().length>0;
                          const luminance=color=>color.match(/[\d.]+/g).slice(0,3).map(Number).map(v=>{v/=255;return v<=.04045?v/12.92:((v+.055)/1.055)**2.4}).reduce((sum,v,i)=>sum+v*[.2126,.7152,.0722][i],0);
                          const contrast=el=>{const style=getComputedStyle(el),f=luminance(style.color),b=luminance(style.backgroundColor);return (Math.max(f,b)+.05)/(Math.min(f,b)+.05)};
                          const controls=[...root.querySelectorAll('button')].filter(visible);
                          return {fits:document.documentElement.scrollWidth<=innerWidth,
                            balanced:getComputedStyle(panel).backgroundColor===getComputedStyle(players).backgroundColor,
                            order:innerWidth>740||panel.getBoundingClientRect().bottom<=players.getBoundingClientRect().top+.5,
                            targets:controls.every(el=>el.getBoundingClientRect().height>=44),
                            contrast:contrast(panel)>=4.5&&controls.filter(el=>!el.disabled).every(el=>contrast(el)>=4.5)};
                        }""")
                        assert all(check.values()),(width,theme,game,check)
                page.set_viewport_size(original)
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
        browser=launch(pw)
        try: check_party_group(browser,f"http://127.0.0.1:{server.server_port}")
        finally: browser.close();server.shutdown()

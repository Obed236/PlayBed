"""Public Party entrypoint with independent mobile clients."""
import os
from pathlib import Path
import tempfile
from threading import Thread
from playwright.sync_api import sync_playwright,expect
from werkzeug.serving import make_server


def begin_drawing(phone):
    canvas=phone.locator("#party-drawing-canvas")
    expect(canvas).to_be_visible()
    expect(phone.locator("#party-drawing-actions")).to_be_visible()
    expect(canvas).to_have_class("editable")
    canvas.scroll_into_view_if_needed()
    # Use the unobstructed center rather than a top corner that can land
    # beneath the fixed navigation on a small viewport.
    phone.wait_for_function("""() => {
        const c=document.querySelector('#party-drawing-canvas');
        const r=c.getBoundingClientRect();
        return c.contains(document.elementFromPoint(r.left+r.width*.35,r.top+r.height*.4));
    }""")
    rect=canvas.bounding_box()
    x=rect["x"]+rect["width"]*.35
    y=rect["y"]+rect["height"]*.4
    phone.mouse.move(x,y);phone.mouse.down()
    phone.mouse.move(x+rect["width"]*.18,y+rect["height"]*.13,steps=10)
    path=canvas.locator("polyline").last
    expect(path).to_be_visible()
    expect(phone.locator("#party-drawing-submit")).to_be_enabled()
    return path,x+rect["width"]*.18,y+rect["height"]*.13


def finish_drawing(phone):
    path,_,_=begin_drawing(phone)
    phone.mouse.up()
    expect(path).to_be_visible()
    expect(phone.locator("#party-drawing-submit")).to_be_enabled()


def check_party_extra(browser,base):
    contexts=[browser.new_context(viewport={"width":w,"height":844}) for w in (1280,320,375,430,360,390)]
    pages=[c.new_page() for c in contexts]; host,*phones=pages;errors=[]
    try:
        for page in pages:
            page.route("**/*",lambda r:r.continue_() if r.request.url.startswith(base+"/") else r.abort())
            page.on("pageerror",lambda e:errors.append(str(e)))
        for game in ("verites","qui","telephone","motcommun","jamais","village"):
            players=phones if game=="village" else phones[:3]
            host.goto(base+"/party")
            host.locator(f'input[name=game][value={game}]').check()
            host.get_by_role("button",name="Créer le salon").click()
            for i,phone in enumerate(players):
                phone.goto(host.url)
                phone.locator('[name=name]').fill(f"Test{i}")
                phone.get_by_role("button",name="Rejoindre").click()
                expect(phone.locator("#players li").first).to_be_visible()
            expect(host.locator("#players li")).to_have_count(len(players))
            host.locator("#next").click()
            for phone in players: expect(phone.locator("#phase")).to_contain_text("1 /")
            if game=="verites":
                actor=next(p for p in players if p.locator("#party-extra-write").is_visible())
                for i,value in enumerate(["Je cuisine","Je joue du piano","Je fais du ski"]): actor.locator("#party-extra-fields input").nth(i).fill(value)
                actor.locator("#party-extra-lie").select_option("2")
                actor.locator("#party-extra-submit").click()
                for phone in players:
                    if phone!=actor: phone.get_by_role("button",name="Je joue du piano",exact=True).click()
                expect(host.locator("#question")).to_contain_text("Le mensonge : Je joue du piano")
            elif game=="qui":
                actor=next(p for p in players if p.get_by_role("button",name="Poser la question").is_visible())
                other=next(p for p in players if p!=actor)
                expect(host.locator("#mission")).to_be_hidden()
                secret=other.locator("#mission").inner_text().split(": ",1)[1]
                actor.get_by_label("Ta question").fill("Est-ce un personnage fictif ?")
                actor.get_by_role("button",name="Poser la question").click()
                other.get_by_role("button",name="Oui",exact=True).click()
                expect(actor.locator("#party-extra-results")).to_contain_text("Oui")
                actor.get_by_label("Ton personnage").fill(secret)
                actor.get_by_role("button",name="Faire une proposition").click()
                expect(host.locator("#question")).to_contain_text(secret)
            elif game=="telephone":
                for stage in range(4):
                    for phone in players:
                        expect(phone.locator("#question")).to_contain_text(f"étape {stage+1} / 4")
                        if stage%2:
                            expect(phone.locator("#party-drawing-canvas polyline")).to_have_count(1)
                            phone.locator("#party-extra-fields input").fill("Un chat")
                            phone.locator("#party-extra-submit").click()
                        else:
                            if phone==players[0]:
                                # Paint a real draft on player 1, start a
                                # different player's pointer stroke, then submit
                                # the first draft. The second player must receive
                                # that changed readiness poll while drawing.
                                finish_drawing(players[1])
                                path,x,y=begin_drawing(phone)
                                before=path.get_attribute("points")
                                players[1].locator("#party-drawing-submit").click()
                                expect(phone.locator("#party-extra-results")).to_contain_text("1 / 3 contributions")
                                expect(path).to_have_attribute("points",before)
                                phone.mouse.move(x+18,y+10,steps=4);phone.mouse.up()
                                expect(path).not_to_have_attribute("points",before)
                                expect(path).to_be_visible()
                                expect(phone.locator("#party-drawing-submit")).to_be_enabled()
                                phone.locator("#party-drawing-submit").click()
                            elif phone==players[1]:
                                continue  # submitted real draft above
                            else:
                                finish_drawing(phone)
                                phone.locator("#party-drawing-submit").click()
                expect(host.locator("#party-extra-results section")).to_have_count(3)
            elif game=="motcommun":
                for phone in players:
                    phone.locator("#party-extra-fields input").fill("soleil")
                    phone.locator("#party-extra-submit").click()
                expect(host.locator("#players li").first).to_contain_text("2 pts")
            elif game=="jamais":
                for phone,answer in zip(players,("Déjà","Jamais","Je passe")):
                    phone.get_by_role("button",name=answer,exact=True).click()
                expect(host.locator("#party-extra-results")).to_contain_text("Déjà : 1")
                expect(host.locator("#party-extra-results")).to_contain_text("Je passe : 1")
                expect(host.locator("#players li").first).to_contain_text("Réponse privée")
            else:
                role={p:p.locator("#mission").inner_text() for p in players}
                wolf=next(p for p in players if "Ton rôle : Loup." in role[p])
                seer=next(p for p in players if "Ton rôle : Voyante." in role[p])
                guard=next(p for p in players if "Ton rôle : Protecteur." in role[p])
                name=lambda p:f"Test{players.index(p)}"
                wolf.get_by_role("button",name=name(seer),exact=True).click()
                guard.get_by_role("button",name=name(seer),exact=True).click()
                seer.get_by_role("button",name=name(wolf),exact=True).click()
                host.get_by_role("button",name="Lever du jour",exact=True).click()
                for phone in players:
                    expect(phone.locator("#question")).to_contain_text("Jour")
                    target=wolf if phone!=wolf else guard
                    phone.get_by_role("button",name=name(target),exact=True).click()
                host.get_by_role("button",name="Fin du vote",exact=True).click()
                expect(host.locator("#question")).to_contain_text("Victoire : Village")
            expect(host.locator("#next")).to_have_text("Rejouer" if game in ("telephone","village") else "Manche suivante")
            for page in [host,*players]: assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            print("Party",game,"manche complète",flush=True)
        assert not errors,errors
    finally:
        for ctx in contexts:ctx.close()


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
        try: check_party_extra(browser,f"http://127.0.0.1:{server.server_port}")
        finally: browser.close();server.shutdown()

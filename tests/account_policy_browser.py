"""Real guest entry and account-only flows, with no identity compatibility fixture."""
import os
from pathlib import Path
import tempfile
from threading import Thread
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import sync_playwright, expect
from werkzeug.serving import make_server
from sandboxed_chromium import launch


def check(browser, base):
    password = "browser-only-password"
    pages=[]
    def device(width):
        page=browser.new_page(viewport={"width":width,"height":844},reduced_motion="reduce")
        page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(base+"/") else route.abort())
        page.set_default_timeout(10000)
        pages.append(page)
        return page
    def check_toggle(form, password_field, value):
        field=form.locator(password_field)
        button=form.locator('button[data-toggle-password="'+field.get_attribute("id")+'"]')
        expect(field).to_have_attribute("type","password")
        field.fill(value)
        button.click()
        expect(field).to_have_attribute("type","text")
        expect(field).to_have_value(value)
        expect(button).to_have_text("Masquer")
        button.click()
        expect(field).to_have_attribute("type","password")
        expect(field).to_have_value(value)
        expect(button).to_have_text("Afficher")
    def register(page, name):
        expect(page.locator('#connexion')).to_be_visible()
        expect(page.locator('#inscription')).to_have_count(0)
        page.locator('[data-account-view=register]').click()
        expect(page.locator('#connexion')).to_have_count(0)
        expect(page.locator('#inscription')).to_be_visible()
        form=page.locator("form").filter(has=page.locator('input[value="register"]'))
        form.locator("[name=handle]").fill(name)
        check_toggle(form,"[name=password]",password)
        form.get_by_role("button",name="Créer un compte").click()
        expect(page.locator("#recovery-code")).to_be_visible()
    def login(page,name):
        form=page.locator("form").filter(has=page.locator('input[value="login"]'))
        form.locator("[name=handle]").fill(name)
        check_toggle(form,"[name=password]",password)
        form.get_by_role("button",name="Se connecter").click()
    try:
        mobile=device(320)
        mobile.goto(base+"/")
        expect(mobile.get_by_text("Se connecter ou créer un compte").first).to_be_visible()
        assert mobile.locator("#pseudoInput").count()==0
        expect(mobile.get_by_text("Joue sans compte.",exact=True)).to_be_visible()
        # Legacy scores remain visible and ranked without providing a guest profile.
        from datetime import datetime, timezone
        from database import db_connection
        with db_connection() as conn:
            conn.execute("INSERT INTO scores(pseudo,game,points,created_at) VALUES (?,?,?,?)",
                         ("ArchiveMobile","pom",123,datetime.now(timezone.utc).isoformat()))
        mobile.goto(base+"/classement")
        expect(mobile.locator("tbody tr").filter(has_text="ArchiveMobile")).to_contain_text("Historique")
        expect(mobile.locator("tbody tr").filter(has_text="ArchiveMobile").locator("a")).to_have_count(0)
        assert mobile.evaluate("document.documentElement.scrollWidth <= innerWidth")
        mobile.goto(base+"/jeux")
        expect(mobile.locator("[data-game-card]")).to_have_count(36)
        # A fresh abandoned online-only guest choice does not create identity or recents.
        mobile.goto(base+"/jeux?q=bingo")
        mobile.locator('[data-game-card][data-game-slug="party-bingo"] .tile-cover').click()
        assert parse_qs(urlsplit(mobile.url).query)["next"][0].endswith("party_game=bingo")
        assert mobile.evaluate("localStorage.getItem('playbed-recent-v1')") is None
        mobile.goto(base+"/")
        expect(mobile.locator("#recentSection")).to_be_hidden()
        # The catalogue has multiple pages; find Snake through the public search.
        mobile.goto(base+"/jeux?q=snake")
        snake=mobile.locator('[data-game-card][data-game-slug="snake"] .tile-cover')
        destination=snake.get_attribute("href")
        assert destination=="/start/snake"
        snake.click()
        assert urlsplit(mobile.url).path=="/compte/invite"
        assert parse_qs(urlsplit(mobile.url).query)["next"]==[destination]
        choice=mobile.locator('form[action="/compte/invite"]')
        expect(choice.locator('input[name="pseudo"]')).to_be_visible()
        assert choice.locator('input[name="password"]').count()==0
        assert mobile.evaluate("localStorage.getItem('playbed-recent-v1')") is None
        choice.locator('input[name="pseudo"]').fill("mobileguestqa")
        choice.get_by_role("button",name="Jouer en invité").click()
        expect(mobile.locator("#aaCanvas")).to_be_visible()
        mobile.wait_for_function("JSON.parse(localStorage.getItem('playbed-recent-v1')||'[]').includes('snake')")
        # A chosen guest may open the hub without inventing a recent game.
        mobile.goto(base+"/jeux?q=bingo")
        mobile.locator('[data-game-card][data-game-slug="party-bingo"] .tile-cover').click()
        assert urlsplit(mobile.url).path=="/salles"
        expect(mobile.locator('form[data-create="party"] select[name="game"]')).to_have_value("bingo")
        assert mobile.evaluate("JSON.parse(localStorage.getItem('playbed-recent-v1'))")==['snake']
        mobile.goto(base+"/")
        expect(mobile.locator("#recentGames")).to_contain_text("Snake")
        expect(mobile.locator("#recentGames")).not_to_contain_text("Bingo")
        expect(mobile.get_by_role("link",name="Rattacher mes scores",exact=True).first).to_be_visible()
        # Explicit account signup with an exact real game destination.
        mobile.goto(base+"/compte?next="+destination)
        assert parse_qs(urlsplit(mobile.url).query)["next"]==[destination]
        mobile.locator('[data-account-view=recover]').click()
        expect(mobile.locator('#connexion')).to_have_count(0)
        recover=mobile.locator("#oubli form")
        check_toggle(recover,"[name=password]","temporary-recover")
        check_toggle(recover,"[name=confirm]","temporary-confirm")
        mobile.locator('[data-account-view=login]').click()
        expect(mobile.locator('#oubli')).to_have_count(0)
        assert parse_qs(urlsplit(mobile.url).query)["next"]==[destination]
        assert mobile.evaluate("document.documentElement.scrollWidth <= innerWidth")
        register(mobile,"mobileplay")
        assert mobile.evaluate("JSON.parse(localStorage.getItem('playbed-recent-v1'))")==['snake']
        mobile.get_by_role("link",name="Continuer vers mon jeu").click()
        expect(mobile.locator("#aaCanvas")).to_be_visible()
        assert mobile.evaluate("JSON.parse(localStorage.getItem('playbed-recent-v1'))")==['snake']
        mobile.goto(base+"/start/duel-des-passages")
        assert mobile.evaluate("JSON.parse(localStorage.getItem('playbed-recent-v1'))")==['duel-des-passages','snake']
        mobile.goto(base+"/")
        expect(mobile.locator('#recentGames')).to_contain_text('Duel des passages')
        expect(mobile.locator('#recentGames')).to_contain_text('Snake')
        assert mobile.evaluate("document.documentElement.scrollWidth <= innerWidth")
        # A party selection from the public catalog retains game and query.
        visitor=device(390)
        visitor.goto(base+"/jeux?q=bingo")
        visitor.locator('[data-game-card][data-game-slug="party-bingo"] .tile-cover').click()
        assert parse_qs(urlsplit(visitor.url).query)["next"][0].endswith("party_game=bingo")
        visitor.locator('#guest-account-link').click()
        login(visitor,"mobileplay")
        expect(visitor.locator('form[data-create="party"] select[name="game"]')).to_have_value("bingo")
        assert visitor.evaluate("localStorage.getItem('playbed-recent-v1')") is None
        visitor.goto(base+"/profil")
        rotate=visitor.locator('form[action="/compte/nouveau-code"]')
        rotate.locator("..").locator("summary").click()
        check_toggle(rotate,"#rotate-password",password)
        assert visitor.evaluate("document.documentElement.scrollWidth <= innerWidth")
        # A direct invitation retains the exact private room through signup.
        mobile.goto(base+"/ludo")
        mobile.locator('label[for="ludo-choice-online"]').click()
        online=mobile.locator('form').filter(has=mobile.locator('input[name=mode][value="online"]'))
        online.get_by_role("button",name="Créer un salon").click()
        room=mobile.url
        guest=device(390)
        guest.goto(room)
        assert parse_qs(urlsplit(guest.url).query)["next"]==[urlsplit(room).path]
        guest.locator('#guest-account-link').click()
        register(guest,"friendplay")
        guest.get_by_role("link",name="Continuer vers mon jeu").click()
        expect(guest.get_by_text("@friendplay",exact=False).first).to_be_visible()
        assert guest.evaluate("localStorage.getItem('playbed-recent-v1')") is None
        guest.get_by_role("button",name="Rejoindre",exact=False).first.click()
        expect(mobile.locator("strong").filter(has_text="@friendplay").first).to_be_visible(timeout=12000)
        # Reopening an invitation while signed in does not need another login.
        guest.reload()
        assert guest.url==room
        assert guest.evaluate("JSON.parse(localStorage.getItem('playbed-recent-v1'))")==['ludo']
        fresh=device(320)
        fresh.goto(base+"/contact")
        expect(fresh.locator("#support-category")).to_be_visible()
        assert fresh.request.get(base+"/ludo/12345/state").status==401
        assert fresh.request.post(base+"/api/strategy/puissance4",data={"action":"create","name":"@fake"}).status==401
        # Guest Party: open by default from central room chooser, two independent phones.
        mobile.goto(base+"/salles?jeu=party&party_game=solo")
        party_form=mobile.locator('form[data-create="party"]')
        party_form.locator('select[name="game"]').select_option("solo")
        party_form.get_by_role("button",name="Créer la salle").click()
        link=mobile.get_by_role("link",name="Lien d’invitation sans compte")
        expect(link).to_be_visible(); invitation=base+link.get_attribute("href")
        party_room=mobile.url
        phones=[device(320),device(390)]
        for phone in phones:
            phone.goto(invitation)
            expect(phone.get_by_role("button",name="Continuer sans compte")).to_be_visible()
            assert phone.evaluate("document.documentElement.scrollWidth <= innerWidth")
            phone.locator('input[name="pseudo"]').fill("partyguest"+str(phones.index(phone)))
            phone.get_by_role("button",name="Continuer sans compte").click()
            phone.get_by_role("button",name="Rejoindre en invité").click()
            expect(phone.locator('main[data-role="player"]')).to_be_visible()
            assert phone.url==party_room
            assert phone.evaluate("document.documentElement.scrollWidth <= innerWidth")
        expect(mobile.locator("#next")).to_be_enabled(timeout=12000)
        mobile.locator("#next").click()
        expect(link).to_be_hidden()
        for phone in phones:
            expect(phone.locator("#keys button").first).to_be_visible(timeout=12000)
        phones[0].locator("#keys button").first.click()
        phones[1].locator("#keys button").nth(1).click()
        expect(mobile.locator("#next")).to_be_enabled(timeout=12000)
        phones[0].reload();expect(phones[0].locator('main[data-role="player"]')).to_be_visible()
        late=device(320);late.goto(invitation)
        late.locator('input[name="pseudo"]').fill("lateguestqa")
        late.get_by_role("button",name="Continuer sans compte").click()
        late.get_by_role("button",name="Rejoindre en invité").click()
        expect(late.get_by_role("alert").filter(has_text="Salon indisponible")).to_be_visible()
        print("Production account gate : public catalog/support, 320px signup, game return, room selection/invitation, authenticated join, Party guest access and API protection OK")
    finally:
        for page in pages:
            page.context.close()


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as temp, sync_playwright() as pw:
        os.environ.update(PLAYBED_SQLITE_PATH=str(Path(temp)/"account-policy.db"),DATABASE_URL="",
                          SESSION_COOKIE_SECURE="0",SECRET_KEY="browser-policy-test-only")
        from wsgi import app
        server=make_server("127.0.0.1",0,app,threaded=True)
        thread=Thread(target=server.serve_forever,daemon=True);thread.start()
        try:
            browser=launch(pw)
            check(browser, f"http://127.0.0.1:{server.server_port}")
            browser.close()
        finally:
            server.shutdown();thread.join();server.server_close()

"""Real game entry and room starts, Chromium sandboxed, local fictitious data."""
import os
import re
from pathlib import Path
import tempfile
from threading import Thread
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
from werkzeug.serving import make_server
from sandboxed_chromium import launch
from guest_browser_onboarding import choose_guest_on_page

# Observe actual inserted nodes, including a card dismissed by a quick first
# input. No modification of game timers, state, visibility or production code.
OBSERVER = """window.launchRecords=[];
new MutationObserver(records=>{
 for(const record of records)for(const node of record.addedNodes){
  if(node.nodeType!==1||!node.classList.contains('pb-game-launch'))continue;
  const r=node.getBoundingClientRect(),s=getComputedStyle(node);
  launchRecords.push({text:node.textContent,inert:node.hasAttribute('inert'),
   aria:node.getAttribute('aria-hidden'),pointer:s.pointerEvents,
   width:r.width,height:r.height,connected:node.isConnected});
 }
}).observe(document,{childList:true,subtree:true});"""


def screen(browser,base,width,height=844,reduced="no-preference"):
    mobile=width<700
    page=browser.new_page(viewport={"width":width,"height":height},is_mobile=mobile,has_touch=mobile,reduced_motion=reduced)
    page.route("**/*",lambda route:route.continue_() if route.request.url.startswith(base+"/") else route.abort())
    page.add_init_script(OBSERVER)
    errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
    return page,errors


def count(page,n):
    if n:page.wait_for_function("n=>launchRecords.length>=n",arg=n)
    assert page.evaluate("launchRecords.length")==n,(page.url,page.evaluate("launchRecords"))
    if n:
        row=page.evaluate("launchRecords.at(-1)")
        assert row["text"]=="PPLAYBEDSTUDIO" and row["inert"] and row["aria"]=="true",row
        if row["connected"]:
            assert row["pointer"]=="none" and 0<row["width"]<=page.viewport_size["width"]-20 and row["height"]<100,row


def register(page,base,alias):
    page.goto(base+"/compte")
    page.locator("[data-account-view=register]").click()
    form=page.locator('form').filter(has=page.locator('input[value=register]'))
    form.locator('input[name=handle]').fill(alias)
    form.locator('input[name=password]').fill("fictitious-launch-browser-password")
    form.get_by_role("button",name="Créer un compte").click()
    expect(page.locator("#recovery-code")).to_be_visible()


def direct(browser,base,width,height=844,reduced="no-preference"):
    page,errors=screen(browser,base,width,height,reduced)
    expected=0 if reduced=="reduce" else 1
    try:
        # Discovery, rules and gate are never signed.
        for path in ("/","/jeux","/jeux/courrier-des-iles"):
            page.goto(base+path);count(page,0)
        page.goto(base+"/start/pom");count(page,0)
        choose_guest_on_page(page,base,"/start/pom",f"launchqa{width}x{height}"+("r" if not expected else ""))
        page.wait_for_url("**/play/pom");expect(page.locator("#guess")).to_be_visible();count(page,expected)
        page.locator("#guess").fill("50");page.get_by_role("button",name="Valider").click()
        count(page,0) # genuine form POST, not a new game
        page.goto(base+"/restart/pom");expect(page.locator("#guess")).to_be_visible();count(page,expected)
        page.reload();expect(page.locator("#guess")).to_be_visible();count(page,0)
        # Standalone hash-pinned SDK page: preserved controls, new local CSS+JS.
        page.goto(base+"/start/courrier-des-iles")
        expect(page.locator("#moves")).to_be_visible();count(page,expected)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        if expected and page.locator(".pb-game-launch").count():
            card=page.locator(".pb-game-launch")
            assert card.evaluate("e=>getComputedStyle(e).pointerEvents")== "none"
            page.keyboard.press("Tab")
            expect(card).to_have_count(0)
        page.goto(base+"/jeux");count(page,0)
        page.go_back()
        expect(page.locator(".pb-game-launch")).to_have_count(0)
        # Standalone timed SDK introduction appears before the deliberate
        # start, never again when the timer actually begins.
        if width==390:
            page.goto(base+"/start/sablier-de-brume")
            expect(page.locator("#stage")).to_have_attribute("data-state","ready");count(page,expected)
            page.get_by_role("button",name="Lancer la manche",exact=True).click()
            expect(page.locator("#stage")).to_have_attribute("data-state","running")
            count(page,expected);expect(page.locator(".pb-game-launch")).to_have_count(0)
        # Genuine local/solo Ludo: one signature on creation only. A normal
        # navigation to the saved URL (not a browser reload) must stay silent.
        for mode in ("local","solo"):
            page.goto(base+"/ludo");count(page,0)
            page.locator(f'label[for="ludo-choice-{mode}"]').click()
            form=page.locator("form").filter(has=page.locator(f'input[value={mode}]'))
            form.locator('[name=capacity]').fill("2")
            form.locator('button').click()
            page.wait_for_url(re.compile(r"/ludo/[A-HJ-NP-Z2-9]{8}$"))
            room=page.url
            expect(page.locator('main[data-ludo-room]')).to_have_attribute("data-ludo-room",urlsplit(room).path.rsplit("/",1)[1])
            expect(page.locator('main[data-ludo-room]')).to_have_attribute("data-ludo-fresh","true")
            expect(page.locator("#ludo-roll")).to_be_enabled();count(page,expected)
            page.locator("#ludo-roll").click()
            assert page.evaluate("launchRecords.length")==expected
            page.goto(base+"/ludo");count(page,0)
            page.goto(room);expect(page.locator("#ludo-board")).to_be_visible()
            assert page.locator('main[data-ludo-room]').get_attribute("data-ludo-fresh") is None
            count(page,0)
            page.reload();expect(page.locator("#ludo-board")).to_be_visible();count(page,0)
        assert not errors,errors
    finally:page.context.close()


def hybrids(browser,base):
    page,errors=screen(browser,base,390)
    try:
        page.goto(base+"/start/puissance4")
        choose_guest_on_page(page,base,"/start/puissance4","launchhybridqa")
        for slug,play,back in (
            ("puissance4",".strategy-play",".strategy-menu-back"),
            ("reversi",".strategy-play",".strategy-menu-back"),
            ("echecs",".classics-play",".classics-back"),
            ("dames",".classics-play",".classics-back"),
            ("bataille-navale","#nc-game","#nc-game [data-back]"),
            ("huit-americain","#nc-game","#nc-game [data-back]"),
        ):
            page.goto(base+"/start/"+slug)
            expect(page.locator('[data-mode=solo]')).to_be_visible();count(page,0)
            page.locator('[data-mode=solo]').click()
            expect(page.locator(play)).to_be_visible();count(page,1)
            if slug=="bataille-navale":
                expect(page.locator("#nc-game")).to_have_attribute("data-phase","placement")
                page.locator("#nc-ready").click()
                expect(page.locator("#nc-game")).to_have_attribute("data-phase","play")
                count(page,1) # placement and shooting are one launch
            if slug=="echecs":
                page.once("dialog",lambda dialog:dialog.accept())
                page.locator(".classics-resign").click()
                expect(page.locator(".classics-rematch")).to_be_visible()
                page.locator(".classics-rematch").click()
                expect(page.locator(".classics-resign")).to_be_visible();count(page,2)
            else:
                page.locator(back+':visible').first.click()
                expect(page.locator('[data-mode=solo]')).to_be_visible()
                page.locator('[data-mode=solo]').click()
                expect(page.locator(play)).to_be_visible();count(page,2)
            page.locator(back+':visible').first.click()
            resume=page.locator('.strategy-resume:visible,.classics-resume:visible,#nc-resume:visible').first
            expect(resume).to_be_visible();resume.click()
            expect(page.locator(play)).to_be_visible();count(page,2)
        assert not errors,errors
    finally:page.context.close()


def rooms(browser,base):
    host,host_errors=screen(browser,base,390)
    friend,friend_errors=screen(browser,base,320)
    phones=[]
    try:
        register(host,base,"launchhostqa");register(friend,base,"launchfriendqa")
        for slug,code_selector,join_selector,play in (
            ("puissance4",".strategy-code-display",".strategy-join",".strategy-play"),
            ("echecs",".classics-room-code",".classics-join",".classics-play"),
            ("bataille-navale","#nc-lobby-code","#nc-join","#nc-game"),
            ("huit-americain","#nc-lobby-code","#nc-join","#nc-game"),
        ):
            host.goto(base+"/start/"+slug);count(host,0)
            host.locator('[data-mode=online]').click()
            room_code=host.locator(code_selector)
            expect(room_code).to_have_text(re.compile(r"^[0-9]{5}$"));code=room_code.inner_text();count(host,0)
            friend.goto(base+"/start/"+slug);count(friend,0)
            join=friend.locator(join_selector);join.locator('input[pattern="[0-9]{5}"]').fill(code)
            join.locator('button[type=submit],button:not([type])').first.click()
            if slug=="huit-americain":
                expect(host.locator("#nc-start")).to_be_visible(timeout=12000);host.locator("#nc-start").click()
            for who in (host,friend):
                expect(who.locator(play)).to_be_visible(timeout=12000);count(who,1)
            if slug=="bataille-navale":
                expect(host.locator("#nc-game")).to_have_attribute("data-phase","placement")
                expect(friend.locator("#nc-game")).to_have_attribute("data-phase","placement")
        host.goto(base+"/ludo");count(host,0)
        host.locator('label[for="ludo-choice-online"]').click()
        form=host.locator("form").filter(has=host.locator('input[value=online]'))
        form.locator('[name=capacity]').fill("2");form.locator('button').click()
        host.wait_for_url(re.compile(r"/ludo/[0-9]{5}$"))
        room=host.url
        expect(host.locator('main[data-ludo-room]')).to_have_attribute("data-ludo-room",urlsplit(room).path.rsplit("/",1)[1])
        count(host,0)
        friend.goto(room);friend.get_by_role("button",name="Rejoindre",exact=True).click()
        expect(host.locator("#ludo-start")).to_be_enabled()
        expect(host.locator("#ludo-lobby")).to_be_visible();count(host,0);count(friend,0)
        host.locator("#ludo-start").click()
        expect(host.locator("#ludo-board")).to_be_visible(timeout=12000)
        expect(friend.locator("#ludo-board")).to_be_visible(timeout=12000)
        count(host,1);count(friend,1)
        host.reload();expect(host.locator("#ludo-board")).to_be_visible();count(host,0)
        # Party lobby and generic invitation are silent; real first vote starts
        # exactly once for the host and both verified independent guest phones.
        host.goto(base+"/salles?jeu=party&party_game=solo")
        form=host.locator('form[data-create="party"]')
        form.locator('select[name=game]').select_option("solo")
        form.get_by_role("button",name="Créer la salle").click()
        link=host.get_by_role("link",name="Lien d’invitation sans compte")
        expect(link).to_be_visible();invitation=base+link.get_attribute("href");count(host,0)
        for i,width in enumerate((320,390)):
            phone,errors=screen(browser,base,width);phones.append((phone,errors))
            phone.goto(invitation);count(phone,0)
            phone.locator('input[name=pseudo]').fill(f"launchpartyqa{i}")
            phone.get_by_role("button",name="Continuer sans compte").click()
            phone.get_by_role("button",name="Rejoindre en invité").click()
            expect(phone.locator('main[data-role=player]')).to_be_visible();count(phone,0)
        expect(host.locator("#next")).to_be_enabled(timeout=12000);host.locator("#next").click()
        count(host,1)
        for i,(phone,_) in enumerate(phones):
            expect(phone.locator("#keys button").first).to_be_visible(timeout=12000);count(phone,1)
            phone.locator("#keys button").nth(i).click()
        expect(host.locator("#next")).to_be_enabled(timeout=12000);host.locator("#next").click()
        for phone,_ in phones:
            expect(phone.locator("#keys button").first).to_be_visible(timeout=12000);count(phone,1)
        count(host,1)
        phones[0][0].reload();expect(phones[0][0].locator('main[data-role=player]')).to_be_visible();count(phones[0][0],0)
        # Server PRG: actual setup transitions once, a following turn does not.
        friend.goto(base+"/action-verite/local");count(friend,0)
        for i in range(2):
            row=friend.locator(f'[data-player-row="{i}"]')
            row.locator('[name=player_name]').fill(f"QA Joueur {i+1}")
            row.locator('[name=player_age]').fill("20")
        friend.get_by_role("button",name="Commencer").click()
        expect(friend.locator(".av-game-card")).to_be_visible();count(friend,1)
        friend.get_by_role("button",name="Action",exact=True).click()
        expect(friend.locator(".av-prompt")).to_be_visible();count(friend,0)
        assert not host_errors and not friend_errors and not any(errors for _,errors in phones)
    finally:
        for page,_ in phones:page.context.close()
        host.context.close();friend.context.close()


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as temp:
        os.environ.update(PLAYBED_SQLITE_PATH=str(Path(temp)/"launch.db"),DATABASE_URL="",
                          SECRET_KEY="launch-browser-fixture",SESSION_COOKIE_SECURE="0")
        from wsgi import app
        server=make_server("127.0.0.1",0,app,threaded=True)
        worker=Thread(target=server.serve_forever,daemon=True);worker.start()
        base=f"http://127.0.0.1:{server.server_port}"
        try:
            with sync_playwright() as pw:
                browser=launch(pw)
                try:
                    for width,height in ((320,844),(390,844),(430,844),(1280,844),(844,390)):
                        direct(browser,base,width,height)
                    direct(browser,base,390,reduced="reduce")
                    hybrids(browser,base)
                    rooms(browser,base)
                finally:browser.close()
        finally:server.shutdown();worker.join();server.server_close()
    print("Signature jeu: entrées, PRG, 4 tailles + paysage, reduced motion, Ludo et Party réels.")

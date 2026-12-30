"""Contrôles Chromium avec une base locale jetable."""
import os
import re
from pathlib import Path
import tempfile
from threading import Thread

from playwright.sync_api import sync_playwright, expect
from werkzeug.serving import make_server
from sandboxed_chromium import launch


def check(browser, base):
    page = browser.new_page()
    page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(base + "/")
               else route.abort())
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    for width in (320, 390, 1440):
        page.set_viewport_size({"width": width, "height": 844})
        for path in ("/", "/jeux", "/classement", "/imposteur", "/action-verite", "/contact", "/faq"):
            assert page.goto(base + path).status == 200
            assert not re.search(r"[\U0001f000-\U0001faff\u2600-\u27bf\ufe0f\u2013\u2014]",
                                 page.locator("body").inner_text()), (width, path)
            assert page.locator("main h1").count() == 1, (width, path)
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (width, path)
            if path == "/" and width != 1440:
                page.click("#pbMobileMenuButton")
                for key in ("Shift+Tab", "Tab"):
                    page.keyboard.press(key)
                    assert page.evaluate("!!document.activeElement.closest('#pbMobileDrawer')")
                page.keyboard.press("Escape")
                assert page.evaluate("document.activeElement.id === 'pbMobileMenuButton'")
    assert not errors, errors
    page.wait_for_function("navigator.serviceWorker.controller !== null", timeout=10000)
    page.context.set_offline(True)
    page.goto(base + "/jeux")
    assert "hors connexion" in page.locator("h1").inner_text()
    print("21 affichages, navigation clavier et page hors connexion OK")




def check_news_release_570(browser, base):
    """The dated release card must remain readable and navigable on real widths."""
    for width, height in ((320, 720), (390, 844), (430, 932), (1280, 900)):
        for theme in ("light", "dark"):
            page = browser.new_page(viewport={"width": width, "height": height},
                                    reduced_motion="reduce")
            page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(base + "/")
                       else route.abort())
            page.add_init_script(f"localStorage.setItem('playbed-theme', '{theme}')")
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            try:
                assert page.goto(base + "/nouveautes").status == 200
                expect(page.locator("html")).to_have_attribute("data-theme", theme)
                card = page.locator("#release-5-5-70")
                expect(card.locator("h2")).to_have_text("200 jeux à découvrir, dont 100 jeux PlayBed Studio")
                expect(card.locator("time")).to_have_attribute("datetime", "2026-12-29")
                expect(page.locator(".timeline-item")).to_have_count(6)
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (width, theme)
                assert card.evaluate("e => e.scrollWidth <= e.clientWidth"), (width, theme)
                for name, path in (("Découvrir les 200 jeux", "/jeux"), ("Fiche Air hockey", "/jeux/air-hockey")):
                    link = card.get_by_role("link", name=name, exact=True)
                    link.scroll_into_view_if_needed()
                    box = link.bounding_box()
                    assert box and box['height'] >= 44 and box['width'] >= 44, (width, theme, name, box)
                    assert box['x'] >= 0 and box['x'] + box['width'] <= width + 1, (width, theme, name, box)
                    with page.expect_navigation() as nav:
                        link.click()
                    assert nav.value.status == 200 and page.url == base + path, (width, theme, name, page.url)
                    assert page.goto(base + "/nouveautes").status == 200
                assert not errors, (width, theme, errors)
                print(f"Nouveautés 5.5.70 : {width}x{height}, {theme}, aucun débordement, 2 liens publics 44px et HTTP 200")
            finally:
                page.context.close()


def check_mobile_drawer(browser, base):
    for width,height in ((320,620),(390,740),(430,844)):
        page=browser.new_page(viewport={"width":width,"height":height},reduced_motion="reduce")
        page.route("**/*",lambda route:route.continue_() if route.request.url.startswith(base+"/") else route.abort())
        page.goto(base+"/")
        page.wait_for_function("!document.documentElement.classList.contains('pb-entry-open')")
        page.locator("#pbMobileMenuButton").click()
        drawer=page.locator("#pbMobileDrawer")
        expect(drawer).to_have_attribute("aria-hidden","false")
        expect(drawer.locator("h2").first).to_have_text("Jouer")
        dimensions=page.evaluate("""() => {
            const drawer=document.querySelector('#pbMobileDrawer');
            const head=drawer.querySelector('.pb-mobile-drawer-head');
            const nav=drawer.querySelector('.pb-drawer-sections');
            const labels=[...drawer.querySelectorAll('a > span')].map(e=>{
                const r=e.getBoundingClientRect();
                const style=getComputedStyle(e);
                const range=document.createRange();range.selectNodeContents(e);
                return {name:e.textContent,width:r.width,lines:range.getClientRects().length,lineHeight:parseFloat(style.lineHeight)};
            });
            return {headTop:head.getBoundingClientRect().top,drawerWidth:drawer.offsetWidth,drawerHeight:drawer.offsetHeight,labels,
                scrollable:nav.scrollHeight>nav.clientHeight,overflow:nav.scrollWidth-nav.clientWidth};
        }""")
        assert dimensions["overflow"]<=1 and dimensions["scrollable"],dimensions
        assert all(label["width"]>=180 for label in dimensions["labels"]),dimensions
        assert all(label["lines"]==1 for label in dimensions["labels"] if label["name"] in ("Tous les jeux","Affronter un joueur","Action ou Vérité","Comment jouer")),dimensions
        drawer.locator(".pb-drawer-sections").evaluate("(e)=>e.scrollTop=e.scrollHeight")
        expect(drawer.get_by_text("Conditions d’utilisation")).to_be_in_viewport()
        assert drawer.locator(".pb-mobile-drawer-head").bounding_box()["y"]==dimensions["headTop"]
        drawer.locator("#pbMobileDrawerClose").click()
        page.locator("#pbMobileMenuButton").click()
        assert drawer.locator(".pb-drawer-sections").evaluate("(e)=>e.scrollTop")==0
        # Closing by keyboard and backdrop still restores focus.
        page.keyboard.press("Escape")
        expect(page.locator("#pbMobileMenuButton")).to_be_focused()
        page.locator("#pbMobileMenuButton").click()
        page.locator("#pbMobileDrawerBackdrop").click(position={"x":width-3,"y":height//2})
        expect(drawer).to_have_attribute("aria-hidden","true")
        page.close()
    print("Menu mobile : texte lisible, défilement interne, bouton de fermeture fixe, 320/390/430 px OK")


def check_pwa_icons(browser, base):
    page = browser.new_page(viewport={"width": 390, "height": 844})
    page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(base + "/")
               else route.abort())
    page.goto(base + "/")
    decoded = page.evaluate("""async () => {
        const manifestLink = document.querySelector('link[rel=manifest]');
        const manifest = await (await fetch(manifestLink.href)).json();
        const apple = document.querySelector('link[rel=apple-touch-icon]');
        const sources = [...manifest.icons.map(icon => [icon.src, icon.sizes]), [apple.href, apple.sizes.value]];
        return Promise.all(sources.map(async ([src, expected]) => {
            const img = new Image();
            img.src = src;
            await img.decode();
            return [expected, img.naturalWidth + 'x' + img.naturalHeight, new URL(img.src).searchParams.has('v')];
        }));
    }""")
    assert len(decoded) == 4 and all(expected == actual and versioned for expected, actual, versioned in decoded), decoded
    page.context.close()
    print("PWA : quatre PNG décodés, dimensions et URL versionnées OK")

def check_opening(browser, base):
    """The first entrance is branded, short and cannot obstruct gameplay."""
    def fresh(width=390, height=844, **options):
        page = browser.new_page(viewport={"width": width, "height": height}, **options)
        page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(base + "/")
                   else route.abort())
        page.add_init_script("""window.entrySeen = false;
            window.entryStarted = null;
            window.entryFinished = null;
            new MutationObserver(() => {
                if (document.documentElement?.classList.contains('pb-entry-open')) {
                    window.entrySeen = true;
                    if (window.entryStarted === null) window.entryStarted = performance.now();
                } else if (window.entryStarted !== null && window.entryFinished === null) {
                    window.entryFinished = performance.now();
                }
            }).observe(document, {subtree: true, attributes: true, childList: true});""")
        return page

    for width, height in ((320,620), (390,844), (430,932), (844,390), (1440,900)):
        page = fresh(width, height)
        path = "/jeux" if width == 320 else "/"
        page.goto(base + path, wait_until="domcontentloaded")
        assert page.evaluate("window.entrySeen"), (width, height)
        assert page.locator(".pb-entry").get_attribute("aria-hidden") == "true"
        assert page.evaluate("getComputedStyle(document.querySelector('.pb-entry')).pointerEvents === 'none'")
        # Let the emblem and lettering settle, then verify every part fits.
        page.wait_for_timeout(max(0, 1300 - page.evaluate("performance.now() - window.entryStarted")))
        assert page.locator(".pb-entry").is_visible()
        assert page.locator(".pb-entry-wordmark").text_content() == "PLAYBED"
        assert page.locator(".pb-entry-tagline").text_content() == "STUDIO"
        word, studio = [page.locator(selector).bounding_box() for selector in
                        (".pb-entry-wordmark", ".pb-entry-tagline")]
        assert word and studio and studio["y"] >= word["y"] + word["height"], (word, studio)
        assert studio["height"] < word["height"] and studio["width"] < word["width"], (word, studio)
        for selector in (".pb-entry-mark", ".pb-entry-wordmark", ".pb-entry-tagline", ".pb-entry-track"):
            actual = page.locator(selector).bounding_box()
            assert actual and actual["x"] >= 0 and actual["y"] >= 0, (selector, actual)
            assert actual["x"] + actual["width"] <= width + 1 and actual["y"] + actual["height"] <= height + 1, (selector, actual)
        assert page.evaluate("""() => [...document.querySelectorAll('.pb-entry, .pb-entry *')]
            .every(el => el.getAnimations().every(a => a.effect.getTiming().iterations !== Infinity))""")
        expect(page.locator("html")).not_to_have_class(re.compile(r"\bpb-entry-open\b"), timeout=3300)
        expect(page.locator(".pb-entry")).to_be_hidden()
        elapsed = page.evaluate("window.entryFinished - window.entryStarted")
        assert 2200 <= elapsed <= 3100, (width, height, elapsed)
        page.reload(wait_until="domcontentloaded")
        assert not page.evaluate("window.entrySeen"), "replayed on refresh"
        page.goto(base + ("/jeux" if path == "/" else "/"))
        assert not page.evaluate("window.entrySeen"), "replayed within the tab"
        page.go_back(wait_until="domcontentloaded")
        expect(page.locator(".pb-entry")).to_be_hidden()
        page.context.close()

    reduced = fresh(reduced_motion="reduce")
    reduced.goto(base + "/")
    assert not reduced.evaluate("window.entrySeen")
    expect(reduced.locator(".pb-entry")).to_be_hidden()
    reduced.context.close()

    no_js = browser.new_page(java_script_enabled=False)
    no_js.route("**/*", lambda route: route.continue_() if route.request.url.startswith(base + "/")
                else route.abort())
    no_js.goto(base + "/")
    expect(no_js.locator(".pb-entry")).to_be_hidden()
    expect(no_js.locator("main h1")).to_be_visible()
    no_js.context.close()

    direct = fresh()
    direct.goto(base + "/ludo")
    assert direct.locator(".pb-entry").count() == 0
    direct.context.close()

    interrupted = fresh()
    interrupted.goto(base + "/", wait_until="domcontentloaded")
    interrupted.keyboard.press("Tab")
    expect(interrupted.locator(".pb-entry")).to_be_hidden(timeout=500)
    # Force just the visual class to verify the independent CSS fail-safe
    # (as if an error interrupted the initializer after the class was added).
    interrupted.wait_for_timeout(3050)
    interrupted.evaluate("document.documentElement.classList.add('pb-entry-open')")
    # Measure the actual CSS animation deadline independently of Chromium's
    # compositor throttling in headless CI. The normal opening timing above
    # still uses real wall time. Seek the native animation just before and
    # after its own declared duration, with the forced class still present.
    failsafe = interrupted.locator(".pb-entry").evaluate("""el => {
        const a = el.getAnimations().find(x => x.animationName === 'pb-entry-failsafe');
        if (!a) return null;
        const duration = a.effect.getTiming().duration;
        a.pause();
        a.currentTime = duration - 1;
        const before = getComputedStyle(el).visibility;
        a.currentTime = duration + 1;
        const after = getComputedStyle(el).visibility;
        return {duration,before,after,independent:document.documentElement.classList.contains('pb-entry-open')};
    }""")
    assert failsafe and 0 < failsafe["duration"] <= 3400, failsafe
    assert failsafe["before"] == "visible" and failsafe["after"] == "hidden" and failsafe["independent"], failsafe
    expect(interrupted.locator(".pb-entry")).to_be_hidden()
    interrupted.context.close()

    touched = fresh(has_touch=True, is_mobile=True)
    touched.goto(base + "/", wait_until="domcontentloaded")
    touched.touchscreen.tap(190, 350)
    expect(touched.locator(".pb-entry")).to_be_hidden(timeout=500)
    touched.context.close()
    print("Ouverture: 320/390/430 px, paysage et bureau, 2,2 à 3,1 s, retour, clavier, tactile, sans JS et mouvement réduit OK")

def check_party(browser, base):
    errors = []

    def screen(width):
        page = browser.new_page(viewport={"width": width, "height": 844})
        page.set_default_timeout(8000)
        page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(base + "/")
                   else route.abort())
        page.on("pageerror", lambda error: errors.append(str(error)))
        return page

    host = screen(1280)
    host.goto(base + "/party")
    host.get_by_text("Créer le salon").click()
    image = host.locator("#invite img")
    image.wait_for()
    assert image.evaluate("async img => { await img.decode(); return img.naturalWidth > 0; }")
    phones = [screen(320), screen(390)]
    for phone, name in zip(phones, ("Mina", "Paul")):
        phone.goto(host.url)
        phone.fill('input[name="name"]', name)
        phone.get_by_text("Rejoindre").click()
        phone.locator("#players li").first.wait_for()
    host.locator("#next").click()
    for phone, number in zip(phones, ("4", "6")):
        phone.get_by_role("button", name=number, exact=True).click()
        assert phone.evaluate("document.documentElement.scrollWidth <= innerWidth")
    # The moving scoreboard row has an inert visual copy outside the
    # actual list. Verify each player's authoritative row, not decoration.
    paul=host.locator('#players li[data-motion-key="Paul"]')
    mina=host.locator('#players li[data-motion-key="Mina"]')
    expect(paul.locator("b")).to_have_text("6 pts")
    expect(mina.locator("b")).to_have_text("4 pts")
    expect(paul).not_to_have_attribute("data-motion-in-transit","",timeout=3000)
    expect(host.locator("#players li")).to_have_count(2)
    phones[0].reload()
    expect(phones[0].locator('#players li[data-motion-key="Mina"] b')).to_have_text("4 pts")
    assert not errors, errors
    for page in [host, *phones]:
        page.context.close()
    print("Party, votes et reconnexion OK")


def check_accounts(browser, base):
    pages = []
    for name, width in [("Jade", 1280), ("Sami", 320)]:
        page = browser.new_page(viewport={"width": width, "height": 844})
        pages.append(page)
        page.set_default_timeout(6000)
        page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(base + "/")
                   else route.abort())
        # Use the real CSRF-protected guest alias route rather than the
        # historical name-only fixture for this account conversion scenario.
        page.goto(base + "/compte")
        token=page.locator('input[name="token"]').first.input_value()
        guest=page.request.post(base + "/compte/invite", form={"pseudo":name,"token":token})
        assert guest.status == 200
        page.goto(base + "/compte")
        page.locator("[data-account-view=register]").click()
        form = page.locator("form").filter(has=page.locator('input[value="register"]'))
        assert form.locator("[name=handle]").input_value() == name.lower()
        form.locator("[name=handle]").fill(name)
        form.locator("[name=password]").fill("browser-test-only")
        form.get_by_role("button", name="Créer un compte", exact=True).click()
        page.locator('[name=avatar][value="3"]').check()
        page.get_by_role("button", name="Enregistrer", exact=True).click()
        assert page.url.endswith("/profil#compte")
        assert page.get_by_role("heading", name="@" + name.lower(), exact=True).count() == 1
        assert page.locator('[name=avatar][value="3"]').is_checked()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    host, guest = pages
    host.locator("main [name=handle]").fill("@sami")
    host.get_by_text("Envoyer une demande").click()
    guest.reload()
    guest.get_by_text("Accepter", exact=True).click()
    host.goto(base + "/party")
    host.locator('input[value="amis"]').check()
    host.get_by_text("Créer le salon").click()
    host.get_by_text("Inviter mes amis").click()
    host.get_by_text("Inviter dans", exact=False).click()
    guest.reload()
    guest.get_by_text("Rejoindre le salon", exact=False).click()
    guest.get_by_role("button", name="Rejoindre", exact=True).click()
    host.locator("#players svg").wait_for()
    assert "@sami" in host.locator("#players").inner_text()
    for page in pages:
        page.context.close()
    print("Comptes, avatars, amitié et invitation Party OK")


def check_class(browser, base):
    errors = []
    host, guest = [browser.new_page(viewport={"width": w, "height": 844}) for w in (390, 320)]
    for page in [host, guest]:
        page.set_default_timeout(12000)
        page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(base + "/")
                   else route.abort())
        page.on("pageerror", lambda error: errors.append(str(error)))
    prefix = base + "/action-verite/classe/"
    host.goto(prefix + "creer")
    host.fill('[name="name"]', "Maya")
    host.fill('[name="age"]', "18")
    host.locator("form.av-simple-form button").last.click()
    expect(host.get_by_role("button", name="Démarrer Action ou Vérité")).to_be_disabled()
    expect(host.locator("#class-game,.class-choice")).to_have_count(0)
    code = host.url.split("/")[-1]
    guest.goto(prefix + "rejoindre?code=" + code)
    guest.fill('[name="name"]', "Jules")
    guest.fill('[name="age"]', "16")
    guest.locator("form.av-simple-form button").last.click()
    guest.get_by_text("Le créateur lancera la partie.").wait_for()
    host.reload()
    expect(host.get_by_role("button", name="Démarrer Action ou Vérité")).to_be_enabled()
    # The dedicated AV view no longer offers the alternate classroom games.
    # Exercise the unchanged classroom engine through its authenticated POST,
    # using the same real host browser session, not a synthetic Party snapshot.
    data = {"game": "flash"}
    token = host.locator('form[action$="/demarrer"] input[name="party_token"]')
    if token.count():
        data["party_token"] = token.input_value()
    launched=host.request.post(host.url+"/demarrer",form=data,max_redirects=0)
    assert launched.status==302 and launched.headers["location"].endswith("/"+code)
    host.reload()
    guest.locator("#phase").wait_for()
    host.locator("#next").click()
    guest.locator("#visual").wait_for()
    for page in (host, guest):
        page.locator("#keys button").first.click()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    host.get_by_text("Manche suivante", exact=True).wait_for()
    host.get_by_text("Retour en classe", exact=True).click()
    guest.get_by_text("Le créateur lancera la partie.").wait_for()
    expect(host.get_by_role("button", name="Démarrer le jeu Party")).to_be_enabled()
    expect(host.locator("#party-class-game")).to_be_visible()
    host.goto(prefix+code)
    expect(host.get_by_role("button", name="Démarrer Action ou Vérité")).to_be_enabled()
    expect(host.locator("#class-game,.class-choice,#party-class-game")).to_have_count(0)
    assert not errors, errors
    for page in (host, guest):
        page.context.close()
    print("Classe mobile, Flash mémoire et retour à Action ou Vérité OK")



def check_ludo(browser, base):
    errors = []
    def screen(width):
        page = browser.new_page(viewport={"width": width, "height": 844},
                                has_touch=width<=390,is_mobile=width<=390)
        page.set_default_timeout(10000)
        page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(base + "/") else route.abort())
        page.on("pageerror", lambda error: errors.append(str(error)))
        return page
    host = screen(1440)
    host.goto(base + "/ludo")
    assert host.locator("main h1").inner_text() == "Ludo."
    expect(host.locator(".pb-primary-nav,.pb-mobile-nav,.pb-mobile-drawer,.pb-site-footer")).to_have_count(0)
    host.locator('label[for="ludo-choice-online"]').click()
    form = host.locator("form").filter(has=host.locator('input[value="online"]'))
    form.locator('[name="name"]').fill("Camille")
    form.locator('[name="capacity"]').fill("4")
    form.locator("button").click()
    guest = screen(320)
    assert re.fullmatch(r"[0-9]{5}",host.url.rsplit("/",1)[-1])
    guest.goto(host.url)
    guest.locator('[name="name"]').fill("Jules")
    guest.get_by_role("button", name="Rejoindre").click()
    for page in (host, guest):
        expect(page.locator("#ludo-lobby")).to_be_visible()
        expect(page.locator("#ludo-board")).to_be_hidden()
        expect(page.locator("#ludo-code-block")).to_be_visible()
        expect(page.locator("#ludo-chat-lobby #ludo-chat")).to_be_visible()
    host.locator("#ludo-start").click()
    expect(host.locator("#ludo-countdown")).to_be_visible()
    expect(guest.locator("#ludo-countdown")).to_be_visible()
    for page in (host, guest):
        expect(page.locator("#ludo-code-block")).to_be_hidden()
        page.locator("#ludo-pieces button").first.wait_for()
        expect(page.locator(".pb-primary-nav,.pb-mobile-nav,.pb-mobile-drawer,.pb-site-footer")).to_have_count(0)
        expect(page.get_by_role("link",name="Quitter la partie")).to_be_visible()
        assert page.locator(".ludo-exit").bounding_box()["y"] < page.locator("#ludo-board").bounding_box()["y"]
        expect(page.locator("#ludo-chat-anchor #ludo-chat")).to_be_visible()
        expect(page.locator("#ludo-players,.ludo-player-title,.ludo-rules").first).to_be_hidden()
        assert all(not node.is_visible() for node in page.locator("#ludo-players,.ludo-player-title,.ludo-rules").all())
        assert page.locator("#ludo-instruction").evaluate("node=>getComputedStyle(node.parentElement).clipPath") != "none"
        expect(page.locator("#ludo-turn")).to_have_text("Camille")
        assert page.locator("#ludo-pieces button").count() == 8
        expect(page.locator('[data-seat="0"].ludo-seat-label')).to_have_text("Camille")
        expect(page.locator('[data-seat="1"].ludo-seat-label')).to_have_text("Jules")
        expect(page.locator('[data-seat="0"].ludo-seat-label')).to_have_attribute("data-slot","3")
        expect(page.locator('[data-seat="1"].ludo-seat-label')).to_have_attribute("data-slot","1")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert page.locator("#ludo-board").bounding_box()["width"] <= page.viewport_size["width"]
        expect(page.locator("#ludo-code-block")).to_be_hidden()
        if page.viewport_size["width"] <= 780:
            # Measure the final layout, not the deliberate 350 ms board
            # entrance animation whose transform temporarily scales the grid.
            page.wait_for_function("""() => {
                const field = document.querySelector('.ludo-playfield');
                return field && field.getAnimations().every(animation =>
                    animation.playState === 'finished' || animation.playState === 'idle');
            }""")
            control=page.locator("#ludo-controls").bounding_box()
            board=page.locator("#ludo-board").bounding_box()
            assert board["width"] >= page.viewport_size["width"] * .95,board
            assert board["y"]+board["height"] <= control["y"], (control,board)
            assert control["y"]+control["height"] <= page.viewport_size["height"], (control,board)
            assert page.viewport_size["height"]-(control["y"]+control["height"])<=18, (control,board)
            die=page.locator("#ludo-dice").bounding_box()
            turn=page.locator("#ludo-turn").bounding_box()
            assert abs((die["x"]+die["width"]/2)-(board["x"]+board["width"]/2))<2, (die,board)
            assert turn["x"]+turn["width"]<=die["x"]
            for selector in ("#ludo-chat-toggle", "#ludo-voice-toggle"):
                button=page.locator(selector).bounding_box()
                assert button["y"]+button["height"]<=page.viewport_size["height"],button
                assert button["x"]>=die["x"]+die["width"],(button,die)
            assert page.locator("#ludo-controls").evaluate("(e)=>!!e.closest('.ludo-playfield')")
            page.locator("#ludo-fullscreen").click()
            expect(page.locator(".ludo-shell")).to_have_class(re.compile("ludo-focus-mode"))
            assert abs(page.locator(".ludo-shell").bounding_box()["width"]-page.viewport_size["width"])<2
            expect(page.locator("#ludo-fullscreen")).to_have_attribute("aria-pressed","true")
            full_board=page.locator("#ludo-board").bounding_box()
            full_controls=page.locator("#ludo-controls").bounding_box()
            assert full_board["width"]>=page.viewport_size["width"]*.95,full_board
            assert 0<=page.viewport_size["height"]-(full_controls["y"]+full_controls["height"])<=18,full_controls
            page.locator("#ludo-fullscreen").click()
            expect(page.locator("#ludo-fullscreen")).to_have_attribute("aria-pressed","false")

    room_url=guest.url
    assert guest.evaluate('matchMedia("(pointer: coarse)").matches')
    for origin,target in ((260,100),(100,260)):
        guest.evaluate("""([origin,target])=>{
          const board=document.querySelector(".ludo-board");
          board.dispatchEvent(new TouchEvent("touchstart",{bubbles:true,touches:[new Touch({identifier:1,target:board,clientX:origin,clientY:120})]}));
          board.dispatchEvent(new TouchEvent("touchend",{bubbles:true,changedTouches:[new Touch({identifier:1,target:board,clientX:target,clientY:120})]}));
        }""",[origin,target])
        guest.wait_for_timeout(250)
        assert guest.url==room_url
    dialogs=[]
    guest.once("dialog",lambda dialog:(dialogs.append(dialog.message),dialog.dismiss()))
    guest.get_by_role("link",name="Quitter la partie").click()
    assert dialogs and guest.url==room_url
    guest.once("dialog",lambda dialog:dialog.accept())
    guest.get_by_role("link",name="Quitter la partie").click()
    guest.wait_for_url(base+"/ludo")
    guest.get_by_role("link",name="Reprendre ma partie en cours").click()
    guest.wait_for_url(room_url)
    guest.locator("#ludo-pieces button").first.wait_for()
    guest.context.set_offline(True)
    host.locator("#ludo-roll").click()
    expect(host.locator("#ludo-dice")).to_have_attribute("aria-label", re.compile(r"^Dé :"))
    guest.context.set_offline(False)
    expect(guest.locator("#ludo-dice")).to_have_attribute("aria-label", re.compile(r"^Dé :"))
    assert host.locator("#ludo-dice").get_attribute("aria-label") == guest.locator("#ludo-dice").get_attribute("aria-label")
    solo = screen(390)
    solo.goto(base + "/ludo")
    form = solo.locator("form").filter(has=solo.locator('input[value="solo"]'))
    form.locator('[name="capacity"]').fill("4")
    form.locator("button").click()
    solo.locator("#ludo-pieces button").first.wait_for()
    assert solo.locator("#ludo-pieces button").count() == 16
    expect(solo.get_by_role("button", name="Micro indisponible hors ligne")).to_be_visible()
    expect(solo.get_by_role("button", name="Micro indisponible hors ligne")).to_be_disabled()
    expect(solo.get_by_role("button", name="Chat indisponible hors ligne")).to_be_disabled()
    assert solo.locator("#ludo-voice-toggle").count() == 0
    assert solo.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert not errors, errors
    for page in (host, guest, solo):
        page.context.close()
    print("Ludo en ligne : deux navigateurs synchronisés, solo et responsive OK")



def check_ludo_animation(browser, base):
    import json
    from database import db_connection
    page=browser.new_page(viewport={"width":390,"height":844}, reduced_motion="no-preference")
    page.set_default_timeout(10000)
    page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(base + "/") else route.abort())
    errors=[]
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(base+"/ludo")
    page.locator('label[for="ludo-choice-local"]').click()
    form=page.locator("form").filter(has=page.locator('input[value="local"]'))
    form.locator("button").click()
    expect(page.get_by_role("button", name="Micro indisponible hors ligne")).to_be_visible()
    expect(page.get_by_role("button", name="Micro indisponible hors ligne")).to_be_disabled()
    code=page.url.rsplit("/",1)[-1]
    with db_connection() as conn:
        row=conn.execute("SELECT state FROM ludo_rooms WHERE code=?", (code,)).fetchone()
        room=json.loads(row["state"])
        room["palette"] = [0,1,2,3]
        room["game"].update(pieces=[[3,-1,-1,-1],[31,33,-1,-1]],turn=0,die=4,winner=None)
        conn.execute("UPDATE ludo_rooms SET state=? WHERE code=?", (json.dumps(room),code))
    page.reload()
    moving=page.locator('[data-piece="0:0"]')
    victim=page.locator('[data-piece="1:1"]')
    passed=page.locator('[data-piece="1:0"]')
    expect(moving).to_have_attribute("data-progress","3")
    assert page.locator("#ludo-pieces button").all_text_contents() == [""] * 8
    assert all("pion" in (label or "") for label in page.locator("#ludo-pieces button").evaluate_all("(nodes)=>nodes.map(n=>n.getAttribute('aria-label'))"))
    expect(moving).to_have_attribute("data-color","3")
    expect(victim).to_have_attribute("data-color","1")
    assert page.locator("[data-protected-star]").count()==4
    assert page.locator("[data-protected-start]").count()==4
    assert page.locator("[data-home-arrow]").count()==4
    page.evaluate("""() => {
        window.ludoMoveLog=[];
        window.ludoDiceLog=[];
        const diceObserver=new MutationObserver(records=>{
            for(const r of records)if(r.attributeName==="data-face")
              window.ludoDiceLog.push(r.target.dataset.face);
        });
        diceObserver.observe(document.querySelector("#ludo-dice"),{attributes:true,attributeFilter:["data-face"]});
        const observer=new MutationObserver(records=>{
            for(const r of records)if(r.attributeName==="data-progress")
              window.ludoMoveLog.push([r.target.dataset.piece,r.target.dataset.progress]);
        });
        observer.observe(document.querySelector("#ludo-pieces"),{subtree:true,attributes:true,attributeFilter:["data-progress"]});
    }""")
    expect(page.locator("#ludo-moves")).to_have_count(0)
    expect(moving).to_be_enabled()
    assert "pion 1" in moving.get_attribute("aria-label")
    moving.click()
    expect(moving).to_have_attribute("data-progress","7")
    expect(victim).to_have_attribute("data-progress","-1")
    expect(passed).to_have_attribute("data-progress","31")
    page.wait_for_timeout(650)
    moves=page.evaluate("window.ludoMoveLog")
    own=[int(p) for key,p in moves if key=="0:0"]
    assert all(v in own for v in (4,5,6,7)), moves
    assert moves.index(["0:0","7"])<moves.index(["1:1","-1"]),moves
    reverse=[int(p) for key,p in moves if key=="1:1"]
    assert reverse[reverse.index(32):reverse.index(-1)+1]==list(range(32,-2,-1)),reverse
    # One active pawn: no extra click, but every intermediate cell remains visible.
    from unittest.mock import patch
    with patch("ludo_engine.randbelow", return_value=1):
        page.locator("#ludo-roll").click()
        expect(moving).to_have_attribute("data-progress","9")
    page.wait_for_timeout(250)
    moves=page.evaluate("window.ludoMoveLog")
    assert ["0:0","8"] in moves and ["0:0","9"] in moves,moves
    faces=page.evaluate("window.ludoDiceLog")
    assert len(set(faces))>=4 and faces[-1]=="2",faces
    # A six can release a pawn even onto two rivals on its safe start.
    with db_connection() as conn:
        room=json.loads(conn.execute("SELECT state FROM ludo_rooms WHERE code=?", (code,)).fetchone()["state"])
        room["game"].update(pieces=[[-1]*4,[26,26,-1,-1]],turn=0,die=0,winner=None,ranking=[])
        conn.execute("UPDATE ludo_rooms SET state=? WHERE code=?", (json.dumps(room),code))
    page.reload()
    with patch("ludo_engine.randbelow", return_value=5):
        page.locator("#ludo-roll").click()
        expect(moving).to_be_enabled()
    moving.click()
    expect(moving).to_have_attribute("data-progress","0")
    expect(passed).to_have_attribute("data-progress","26")
    expect(victim).to_have_attribute("data-progress","26")
    expect(page.locator("#ludo-roll")).to_be_enabled()
    # Arriving exactly at the centre grants a new roll, even on a one.
    with db_connection() as conn:
        room=json.loads(conn.execute("SELECT state FROM ludo_rooms WHERE code=?", (code,)).fetchone()["state"])
        room["game"].update(pieces=[[55,-1,-1,-1],[-1]*4],turn=0,die=0,winner=None,ranking=[])
        conn.execute("UPDATE ludo_rooms SET state=? WHERE code=?", (json.dumps(room),code))
    page.reload()
    with patch("ludo_engine.randbelow", return_value=0):
        page.locator("#ludo-roll").click()
        expect(moving).to_have_attribute("data-progress","56")
    expect(page.locator("#ludo-roll")).to_be_enabled()
    expect(page.locator("#ludo-turn")).to_have_text(room["players"][0]["name"])
    # Shared protected start has no blockade marker; final ranking remains visible.
    with db_connection() as conn:
        row=conn.execute("SELECT state FROM ludo_rooms WHERE code=?", (code,)).fetchone()
        room=json.loads(row["state"])
        room["game"].update(pieces=[[0,0,-1,-1],[-1]*4],turn=0,die=0,winner=None,ranking=[])
        conn.execute("UPDATE ludo_rooms SET state=? WHERE code=?", (json.dumps(room),code))
    page.reload()
    expect(page.locator(".ludo-barrier")).to_have_count(0)
    expect(page.locator('[data-piece="0:0"]')).to_have_attribute("data-progress","0")
    expect(page.locator('[data-piece="0:1"]')).to_have_attribute("data-progress","0")
    with db_connection() as conn:
        row=conn.execute("SELECT state FROM ludo_rooms WHERE code=?", (code,)).fetchone()
        room=json.loads(row["state"])
        previous=room["palette"]
        room["game"].update(pieces=[[56,56,56,55],[-1]*4],turn=0,die=1,winner=None,ranking=[])
        conn.execute("UPDATE ludo_rooms SET state=? WHERE code=?", (json.dumps(room),code))
    page.reload()
    stars=page.locator("[data-protected-star]").evaluate_all("(nodes)=>nodes.map(n=>n.getAttribute('points'))")
    final_pawn=page.locator('[data-piece="0:3"]')
    expect(final_pawn).to_be_enabled()
    final_pawn.focus()
    final_pawn.press("Enter")
    expect(page.locator("#ludo-ranking li")).to_have_count(2)
    expect(page.locator("#ludo-ranking li").first).to_contain_text("1re place")
    expect(page.locator("#ludo-ranking li").last).to_contain_text("2e place")
    page.locator("#ludo-rematch").click()
    expect(page.locator('[data-piece="0:0"]')).to_have_attribute("data-progress","-1")
    assert page.locator('[data-piece="0:0"]').get_attribute("data-color")!=str(previous[3])
    assert stars==page.locator("[data-protected-star]").evaluate_all("(nodes)=>nodes.map(n=>n.getAttribute('points'))")
    assert not errors,errors
    page.context.close()
    print("Ludo: déplacement case par case, capture à l'arrivée, départs et étoiles OK")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as temp, sync_playwright() as pw:
        os.environ.update(PLAYBED_SQLITE_PATH=str(Path(temp) / "browser.db"), DATABASE_URL="",
                          SESSION_COOKIE_SECURE="0", SECRET_KEY="browser-tests-only")
        from wsgi import app
        from legacy_identity_fixture import legacy_game_scenarios
        _legacy_fixture = legacy_game_scenarios(app)
        _legacy_fixture.__enter__()
        server = make_server("127.0.0.1", 0, app, threaded=True)
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            browser = launch(pw)
            check_news_release_570(browser, f"http://127.0.0.1:{server.server_port}")
            check_mobile_drawer(browser, f"http://127.0.0.1:{server.server_port}")
            check_pwa_icons(browser, f"http://127.0.0.1:{server.server_port}")
            check_opening(browser, f"http://127.0.0.1:{server.server_port}")
            check_ludo_animation(browser, f"http://127.0.0.1:{server.server_port}")
            check_ludo(browser, f"http://127.0.0.1:{server.server_port}")
            check_class(browser, f"http://127.0.0.1:{server.server_port}")
            check_accounts(browser, f"http://127.0.0.1:{server.server_port}")
            check_party(browser, f"http://127.0.0.1:{server.server_port}")
            check(browser, f"http://127.0.0.1:{server.server_port}")
        finally:
            server.shutdown()
            thread.join()
            server.server_close()

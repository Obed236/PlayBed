"""Verify the bundled app without a Flask server or Internet."""
import json
import hashlib
from functools import partial
from pathlib import Path
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread
from playwright.sync_api import sync_playwright,expect
from sandboxed_chromium import launch

root=Path(__file__).resolve().parent/"www"
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass

def open_profile(page):
    if not page.locator('#local-alias').is_visible():
        page.locator('#local-profile-toggle').click()
    expect(page.locator('#local-alias')).to_be_visible()


def main():
    catalogue=json.loads((root/"catalogue.json").read_text())
    assert len(set(catalogue["games"]))==len(catalogue["games"])
    assert set(catalogue["offline"])=={p.stem for p in (root/"games").glob("*.html")}
    server=ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=str(root)))
    Thread(target=server.serve_forever,daemon=True).start()
    base=f"http://127.0.0.1:{server.server_port}"
    try:
        with sync_playwright() as pw:
            browser=launch(pw)
            page=browser.new_page(viewport={"width":390,"height":844},reduced_motion="no-preference")
            errors=[]; external=[]; failures=[]
            page.on("pageerror",lambda e: errors.append(str(e)))
            page.on("response", lambda r: failures.append(r.url) if r.status>=400 else None)
            def guard(route):
                if route.request.url.startswith(base+"/"): route.continue_()
                else:external.append(route.request.url);route.abort()
            page.route("**/*",guard)
            page.add_init_script("""window.pushPermissionRequests = 0;
                let launches=0;
                const report=()=>document.documentElement?.setAttribute('data-qa-launch-count',String(launches));
                new MutationObserver(records=>{for(const r of records)for(const e of r.addedNodes)if(e.nodeType===1&&e.matches('.pb-game-launch')){launches++;document.documentElement.setAttribute('data-qa-launch-inert',String(e.hasAttribute('inert')&&getComputedStyle(e).pointerEvents==='none'));}report();}).observe(document,{childList:true,subtree:true});
                document.addEventListener('DOMContentLoaded',report);
                if ('Notification' in window) Notification.requestPermission = () => {
                    window.pushPermissionRequests++; return Promise.resolve('denied');
                };""")
            page.goto(base+"/index.html")
            expect(page.locator(".card")).to_have_count(24)
            # First actual catalogue games must be visible without opening either
            # optional form, even on a narrow phone. Measure against dock top,
            # not a theoretical viewport that includes the fixed navigation.
            for width,height in ((320,568),(390,844),(412,915),(430,932)):
                page.set_viewport_size({"width":width,"height":height})
                page.evaluate("window.scrollTo(0,0)")
                expect(page.locator("#local-profile-toggle")).to_have_attribute("aria-expanded","false")
                expect(page.locator("#local-profile-panel")).not_to_have_attribute("open","")
                expect(page.locator("#local-alias")).not_to_be_visible()
                expect(page.locator("#invite-url")).not_to_be_visible()
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                assert page.locator(".card .cover").evaluate_all("""els => {
                    const dock=document.querySelector('.tabs').getBoundingClientRect();
                    return els.slice(0,2).every(e=>{ const r=e.getBoundingClientRect();return r.top>=0 && r.bottom<=dock.top+.25;});
                }"""), (width,height)
                assert page.locator(".home-room, #invitation-entry>summary, #local-profile-toggle, #settings, #search, .filters button, .tabs a").evaluate_all("""els => els.every(e => {
                    const r=e.getBoundingClientRect(); return r.width>=44 && r.height>=44 && r.left>=0 && r.right<=innerWidth+.25;
                })"""), (width,height)
                # Actual text geometry, not simply element dimensions:
                # the whole word must be on one line and leave room for
                # the chevron in the closed control.
                assert page.locator("#invitation-entry > summary").evaluate("""e => {
                    const text=[...e.childNodes].find(n=>n.nodeType===Node.TEXT_NODE && n.textContent.trim());
                    const range=document.createRange(); range.selectNodeContents(text);
                    const rects=[...range.getClientRects()].filter(r=>r.width>0);
                    const box=e.getBoundingClientRect(), style=getComputedStyle(e);
                    const arrow=getComputedStyle(e,'::after');
                    const end=parseFloat(style.paddingRight)+parseFloat(style.borderRightWidth)+parseFloat(arrow.width)+parseFloat(arrow.marginRight)+parseFloat(style.columnGap);
                    return rects.length===1 && rects[0].left>=box.left+parseFloat(style.paddingLeft)-.25
                       && rects[0].right<=box.right-end+.25
                       && rects[0].top>=box.top && rects[0].bottom<=box.bottom
                       && e.scrollWidth<=e.clientWidth;
                }"""), (width,height)
                expect(page.locator('.card .badge-online').first).to_have_text('En ligne')
                expect(page.locator('.card .badge-online-label').first).to_have_text('En ligne, Internet requis')
                expect(page.locator('.card .studio-credit').first).to_have_text('PlayBed Studio')
                expect(page.locator('.card .studio-credit-label').first).to_have_text('Développé par PlayBed Studio')
                assert page.locator('.card .badge-online-label, .card .studio-credit-label').evaluate_all("""els => els.every(e => {
                    const r=e.getBoundingClientRect(); return r.width<=1 && r.height<=1 && !e.hasAttribute('aria-hidden');
                })""")

            page.set_viewport_size({"width":390,"height":844})
            expect(page.locator("#results")).to_have_text(f"{len(catalogue['games'])} jeux · 1 à 24")
            # Compare the complete bundled metadata with the published inventory,
            # then sample page boundaries without rendering the entire catalogue.
            entries=[]
            for path in sorted((root/'catalogue').glob('chunk-*.js')):
                entries.extend(json.loads(path.read_text().split('.push(',1)[1][:-3]))
            assert [g['slug'] for g in entries] == catalogue['games']
            assert sorted(g['slug'] for g in entries if g['offline']) == catalogue['offline']
            assert len(entries)==170 and len(catalogue['offline'])==51
            assert all(g['access']=='direct' for g in entries) and sum(g['online_mode'] for g in entries)==35
            assert sum(g['studio_credit'] for g in entries)==70
            assert all(not g['offline'] or g['access']=='direct' for g in entries)
            assert {g['cover'] for g in entries} == {p.name for p in (root/'covers').glob('*.svg')}
            for path in (root/'covers').glob('*.svg'):
                assert hashlib.sha256(path.read_bytes()).hexdigest()[:24] == path.stem
            assert page.locator('.card').evaluate_all('(cards)=>cards.map(card=>card.dataset.slug)') == catalogue['games'][:24]
            page.locator('#page-next').click()
            assert page.locator('#catalogue-heading').evaluate('e=>e===document.activeElement')
            assert page.locator('.card').evaluate_all('(cards)=>cards.map(card=>card.dataset.slug)') == catalogue['games'][24:48]
            page.locator('#page-prev').click()
            expect(page.locator('#page-number')).to_contain_text('1 /')
            # Sample released Originals, including the latest, remain web-only. Intercept the
            # exact canonical destination in the test browser, without traffic
            # to production or exposing a native bridge to remote game code.
            originals = [('courrier-des-iles', 'Courrier des îles'), ('reflets-polaires', 'Reflets polaires'),
                         ('forge-des-marees', 'Forge des marées'), ('orbite-fugace', 'Orbite fugace'), ('boucle-des-perles','Boucle des perles'), ('grille-binaire','Grille binaire'), ('golf-des-cartes','Golf des cartes'), ('tentes-et-arbres','Tentes et arbres'), ('archipel-des-lagunes','Archipel des lagunes')]
            for slug, title in originals:
                assert slug in catalogue['games'] and slug not in catalogue['offline']
                page.locator('#search').fill(title)
                game=page.locator(f'.card[data-slug="{slug}"]')
                expect(game).to_have_attribute('data-offline','false')
                expect(game.locator('.badge-online')).to_have_text('En ligne')
                expect(game.locator('.badge-online-label')).to_have_text('En ligne, Internet requis')
                expect(game.locator('.studio-credit')).to_have_text('PlayBed Studio')
                expect(game.locator('.studio-credit-label')).to_have_text('Développé par PlayBed Studio')
                expect(game.locator('.badges')).to_contain_text('Invité sur le site')
                target=f'https://playbed.fr/start/{slug}'
                expect(game.locator('.cover')).to_have_attribute('href',target)
                handled=[]
                def mock_online(route):
                    handled.append(route.request.url)
                    route.fulfill(status=200,content_type='text/html',body='<p>Web destination test</p>')
                page.route(target,mock_online)
                game.locator('.cover').click()
                page.wait_for_url(target)
                assert handled==[target]
                page.unroute(target,mock_online)
                page.goto(base+'/index.html')
            # The web-only group games are not mislabeled as account-only.
            for slug in ('imposteur','party-solo','ludo','huit-americain'):
                assert any(g['slug']==slug and g['access']=='direct' and g['online_mode'] for g in entries)
                entry=next(g for g in entries if g['slug']==slug)
                page.locator('#search').fill(entry['name'])
                game=page.locator(f'.card[data-slug="{slug}"]')
                expect(game.locator('.badges')).to_contain_text('Invité sur le site')
                expect(game.locator('.badge-multiplayer')).to_have_text('Multijoueur')
                expect(game.locator('.badge-multiplayer-label')).to_have_text('Multijoueur en ligne')
                expect(game.locator('.cover')).to_have_attribute('href','https://playbed.fr'+entry['path'])
            page.locator('#search').fill('')
            page.locator('.filters [data-filter="online"]').click()
            expect(page.locator('#results')).to_have_text('35 jeux · 1 à 24')
            page.locator('.filters [data-filter="all"]').click()
            page.locator('#search').fill('2048')
            expect(page.locator('.card')).to_have_count(1)
            page.locator('#search').fill('')
            # Optional preferences need explicit local choices. Inactive push
            # never asks OS/browser permissions or registers with a provider.
            page.locator('#settings').click()
            expect(page.locator('#push-service-status')).to_have_text('Service non disponible dans cette version')
            for selector in ('#remember-recent','#notification-invites','#notification-turns'):
                expect(page.locator(selector)).not_to_be_checked()
            page.locator('#notification-invites').check()
            page.locator('#notification-turns').check()
            expect(page.locator('#privacy-save-status')).to_have_text('Préférence enregistrée sur cet appareil.')
            assert page.evaluate('window.pushPermissionRequests') == 0
            page.locator('#close-settings').click()
            page.reload()
            page.locator('#settings').click()
            expect(page.locator('#notification-invites')).to_be_checked()
            expect(page.locator('#notification-turns')).to_be_checked()
            page.locator('#notification-invites').uncheck()
            page.locator('#notification-turns').uncheck()
            assert page.evaluate('window.pushPermissionRequests') == 0
            page.locator('#close-settings-top').click()

            # A web choice is independent of the local display alias. It uses
            # the real server destination (mocked only at the network boundary).
            page.locator("#search").fill("2048")
            expect(page.locator('.card[data-offline="true"]')).to_have_count(1)
            handled=[];target='https://playbed.fr/start/2048'
            page.route(target,lambda route:(handled.append(route.request.url),route.fulfill(status=200,content_type='text/html',body='<p>Web guest/compte destination</p>')))
            page.locator('.card[data-slug="2048"] .web-choice').click();page.wait_for_url(target)
            assert handled==[target]
            page.unroute(target);page.goto(base+'/index.html')
            page.evaluate("""() => {localStorage.setItem('pb-mobile:account',JSON.stringify({handle:'@legacyqa',expiresAt:Date.now()+604800000}));localStorage.setItem('playbed-puzzle-best','42');localStorage.setItem('playbed-action-best:snake','42');}""")
            page.locator("#search").fill("2048");page.locator('.card[data-slug="2048"] .cover').click()
            expect(page.locator('#notice')).to_have_text('Choisis ton pseudo local pour jouer.')
            expect(page.locator('#local-alias')).to_be_focused()
            expect(page.locator('#local-profile-panel')).to_have_attribute('open','')
            page.goto(base+'/games/2048.html')
            expect(page.locator('#account-heading')).to_be_visible()
            assert page.evaluate("localStorage.getItem('pb-mobile:profile:v1')===null")
            expect(page.locator('#local-profile-status')).to_have_text('Choisis ton pseudo local pour jouer à 2048.')
            page.locator('#local-alias').fill('Guest_qa');page.locator('#local-profile-submit').click();page.wait_for_url(base+'/games/2048.html')
            expect(page.locator('.puzzle-tile')).to_have_count(16)
            page.locator('.puzzle-exit').click()
            expect(page.locator('#local-profile-summary')).to_have_text('Pseudo : Guest_qa')
            open_profile(page)
            expect(page.locator('#local-profile-status')).to_contain_text('Guest_qa · Profil sur cet appareil')
            assert page.evaluate("JSON.stringify(JSON.parse(localStorage.getItem('pb-mobile:profile:v1'))) === JSON.stringify({alias:'Guest_qa'})")
            assert page.evaluate("localStorage.getItem('playbed-puzzle-best')==='42' && JSON.parse(localStorage.getItem('pb-mobile:account')).handle==='@legacyqa'")
            page.reload();expect(page.locator('#local-profile-summary')).to_have_text('Pseudo : Guest_qa')
            open_profile(page);expect(page.locator('#local-profile-status')).to_contain_text('Guest_qa')
            page.goto(base+'/games/snake.html')
            expect(page.locator('#arcadeAction')).to_have_attribute('data-player','Guest_qa')
            expect(page.locator('#local-player-label')).to_be_visible()
            expect(page.locator('#local-player-label')).to_have_text('Pseudo local : Guest_qa')
            expect(page.locator('#aaTurn')).to_have_text('Partie solo')
            expect(page.locator('#aaRecord')).to_have_text('42')
            page.locator('[data-mode="duel"]').click()
            expect(page.locator('#aaTurn')).to_have_text('Guest_qa')
            expect(page.locator('#local-player-label')).to_have_text('Pseudo local : Guest_qa')
            page.locator('[data-mode="solo"]').click()
            expect(page.locator('#aaTurn')).to_have_text('Partie solo')
            expect(page.locator('#aaRecord')).to_have_text('42')
            page.locator('.aa-exit').click()
            expect(page.locator('#local-profile-summary')).to_have_text('Pseudo : Guest_qa')
            open_profile(page)
            expect(page.locator('#local-profile-status')).to_contain_text('Guest_qa')
            page.locator('#local-alias').fill('Other_qa');page.locator('#local-profile-submit').click()
            expect(page.locator('#local-profile-status')).to_contain_text('Other_qa')
            assert page.evaluate("localStorage.getItem('playbed-puzzle-best')==='42' && JSON.parse(localStorage.getItem('pb-mobile:account')).handle==='@legacyqa'")
            page.locator('.filters [data-filter="offline"]').click()
            expect(page.locator(".card:visible")).to_have_count(24)
            expect(page.locator("#results")).to_have_text(f"{len(catalogue['offline'])} jeux · 1 à 24")
            page.locator("#search").fill("2048")
            expect(page.locator(".card:visible")).to_have_count(1)
            page.locator('.card[data-slug="2048"] .favorite').click()
            page.locator('.filters [data-filter="favorite"]').click()
            expect(page.locator(".card:visible")).to_have_count(1)
            page.locator('.card[data-slug="2048"] .cover').click()
            expect(page.locator(".puzzle-tile")).to_have_count(16)
            expect(page.locator("html")).to_have_attribute("data-qa-launch-count","1")
            expect(page.locator("html")).to_have_attribute("data-qa-launch-inert","true")
            for key in ["ArrowLeft","ArrowUp","ArrowRight"]:page.keyboard.press(key)
            assert page.locator('.puzzle-tile:not([data-value="0"])').count()>=2
            page.locator("#puzzle-new").click()
            expect(page.locator('#puzzle-score')).to_have_text('0')
            page.reload();expect(page.locator("html")).to_have_attribute("data-qa-launch-count","0")
            page.goto(base+'/index.html');page.go_back();expect(page.locator("html")).to_have_attribute("data-qa-launch-count","0")
            page.locator(".puzzle-exit").click()
            expect(page.locator('#recent')).to_be_hidden()
            assert page.evaluate("localStorage.getItem('pb-mobile:recent')===null")
            page.locator('#settings').click()
            page.locator('#remember-recent').check()
            page.locator('#close-settings').click()
            page.locator("#search").fill("2048")
            page.locator('.card[data-slug="2048"] .cover').click()
            page.locator(".puzzle-exit").click()
            expect(page.locator("#recent-games a").first).to_have_text("2048")
            page.locator("#settings").click()
            page.locator('#remember-recent').uncheck()
            assert page.evaluate("localStorage.getItem('pb-mobile:recent')===null")
            expect(page.locator('#recent')).to_be_hidden()
            assert page.evaluate("localStorage.getItem('pb-mobile:favorites')!==null")

            expect(page.locator("#settings-panel")).to_be_visible()
            page.locator("#haptics").uncheck();page.locator("#close-settings").click()
            page.reload();page.locator("#settings").click()
            expect(page.locator("#haptics")).not_to_be_checked()
            page.locator("#close-settings").click()
            page.context.set_offline(False)
            for path in sorted((root/"games").glob("*.html")):
                before=len(errors)
                result=page.goto(base+"/games/"+path.name)
                assert result.status==200,path.name
                expect(page.locator("main")).to_be_visible()
                expect(page.locator('#local-player-label')).to_be_visible()
                expect(page.locator('#local-player-label')).to_have_text('Pseudo local : Other_qa')
                assert page.locator('#local-player-label').evaluate("e => getComputedStyle(e).position === 'static' && e.getBoundingClientRect().bottom <= document.querySelector('main').getBoundingClientRect().top + .25")
                for slot in page.locator('[data-local-player="true"]').all():expect(slot).to_have_attribute('data-player','Other_qa')
                expect(page.locator("html")).to_have_attribute("data-qa-launch-count","1")
                assert len(errors)==before,(path.name,errors[before:])
            # Actual game engines receive the explicit local display alias
            # before initialization. Historical device records stay untouched.
            page.set_viewport_size({"width":320,"height":700})
            page.goto(base+'/games/snake.html')
            assert page.locator('#local-player-label').evaluate("e => {const r=e.getBoundingClientRect();return r.left>=0 && r.right<=innerWidth+.25 && r.height<44 && r.bottom<=document.querySelector('main').getBoundingClientRect().top+.25}")
            expect(page.locator('#arcadeAction')).to_have_attribute('data-player','Other_qa')
            expect(page.locator('#local-player-label')).to_have_text('Pseudo local : Other_qa')
            expect(page.locator('#aaTurn')).to_have_text('Partie solo')
            expect(page.locator('#aaRecord')).to_have_text('42')
            page.locator('[data-mode="duel"]').click()
            expect(page.locator('#aaTurn')).to_have_text('Other_qa')
            page.locator('[data-mode="solo"]').click()
            expect(page.locator('#aaTurn')).to_have_text('Partie solo')
            expect(page.locator('#aaRecord')).to_have_text('42')
            page.goto(base+'/games/pong.html')
            assert page.locator('#local-player-label').evaluate("e => {const r=e.getBoundingClientRect();return r.left>=0 && r.right<=innerWidth+.25 && r.height<44 && r.bottom<=document.querySelector('main').getBoundingClientRect().top+.25}")
            expect(page.locator('#moreArcade')).to_have_attribute('data-player','Other_qa')
            expect(page.locator('#local-player-label')).to_have_text('Pseudo local : Other_qa')
            expect(page.locator('#maBottomName')).to_have_text('Other_qa')
            expect(page.locator('#maTopName')).to_have_text('Ordinateur')
            page.set_viewport_size({"width":390,"height":844})
            page.goto(base+'/games/yams.html')
            expect(page.locator('.casual-shell')).to_have_attribute('data-player','Other_qa')
            expect(page.locator('#local-player-label')).to_have_text('Pseudo local : Other_qa')
            expect(page.locator('#casual-status')).to_have_text('Tour de Other_qa')
            assert page.evaluate("localStorage.getItem('playbed-puzzle-best')==='42' && JSON.parse(localStorage.getItem('pb-mobile:account')).handle==='@legacyqa'")
            page.emulate_media(reduced_motion="reduce")
            page.goto(base+"/games/morpion.html")
            expect(page.locator('.casual-shell')).to_have_attribute('data-player','Other_qa')
            expect(page.locator("html")).to_have_attribute("data-qa-launch-count","0")
            page.emulate_media(reduced_motion="no-preference")
            page.locator('[data-mode=local]').click()
            for i in [0,3,1,4,2]:page.locator(".casual-cell").nth(i).click()
            expect(page.locator("#casual-status")).to_have_text("X gagne la manche")
            expect(page.locator('#local-player-label')).to_have_text('Pseudo local : Other_qa')
            page.goto(base+"/games/demineur.html")
            expect(page.locator(".puzzle-mine")).to_have_count(64)
            page.locator(".puzzle-mine").first.click()
            assert page.locator(".puzzle-mine.is-revealed").count()>=1
            page.goto(base+"/index.html")
            page.set_viewport_size({"width":320,"height":700})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            page.locator('#settings').click()
            page.locator('#local-forget').click()
            page.locator('#forget-yes').click()
            expect(page.locator('#local-profile-summary')).to_have_text('Pseudo local')
            open_profile(page)
            expect(page.locator('#local-profile-status')).to_contain_text('Choisis un pseudo')
            assert page.evaluate("localStorage.getItem('pb-mobile:profile:v1')===null")
            assert page.evaluate("localStorage.getItem('pb-mobile:account')===null")
            assert page.evaluate("localStorage.getItem('pb-mobile:privacy:v1')===null")
            page.locator('#settings').click()
            for selector in ('#remember-recent','#notification-invites','#notification-turns'):
                expect(page.locator(selector)).not_to_be_checked()
            assert page.evaluate('window.pushPermissionRequests') == 0
            page.locator('#close-settings').click()
            page.goto(base+'/index.html?pseudo=1&game=https%3A%2F%2Fexample.invalid')
            page.locator('#local-alias').fill('NoRedirect_qa');page.locator('#local-profile-submit').click()
            expect(page.locator('#local-profile-status')).to_contain_text('NoRedirect_qa')
            assert page.url.startswith(base+'/index.html?')
            page.evaluate("localStorage.removeItem('pb-mobile:profile:v1')");page.goto(base+'/index.html')
            page.locator('#search').fill('2048');page.evaluate("dispatchEvent(new Event('offline'))")
            page.locator('.card .web-choice').click();expect(page.locator('#notice')).to_contain_text('nécessite Internet')
            page.locator('.card .cover').click();expect(page.locator('#local-alias')).to_be_focused()
            page.locator('#local-alias').fill('Offline_qa');page.locator('#local-profile-submit').click();page.wait_for_url(base+'/games/2048.html')
            expect(page.locator('.puzzle-tile')).to_have_count(16)
            assert not errors,errors
            assert not external,external
            assert not failures,failures
            browser.close()
        print(f"{len(catalogue['games'])} cartes, {len(catalogue['offline'])} jeux embarqués ouverts sans réseau externe ; recherche, favoris, retour, réglages, consentement local, absence de push, signature de jeu et pseudo local, 2048, morpion et démineur testés.")
    finally:server.shutdown()

if __name__=="__main__":main()
